"""Family Budget Tracker: Python 3.10+ standard library, local classroom demo."""
import argparse
import os
import hashlib
import hmac
import secrets
import threading
import time
from http.cookies import SimpleCookie
import json
import re
import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from budget_validation import CATEGORIES, ValidationError
from budget_admin.mount import BudgetRequestHandler, build_admin, serve_admin
from family_play import FamilyPlay, award, local_today, log_activity
from password_policy import PASSWORD_REQUIREMENTS, valid_password
from recovery import Recovery, TelegramBot, RecoveryError, load_env

ROOT = Path(__file__).resolve().parent
GOAL_ICONS = ['target', 'car', 'plane', 'home', 'laptop', 'gift']


class UsernameTaken(ValueError):
    pass


def hash_password(password, salt, iterations=600_000):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), iterations).hex()


def validate(payload):
    if not isinstance(payload, dict):
        raise ValidationError('The record must be a JSON object.')
    kind = payload.get('kind')
    if not isinstance(kind, str) or kind not in CATEGORIES:
        raise ValidationError('Choose income or expense.')
    category = payload.get('category')
    if category not in CATEGORIES[kind]:
        raise ValidationError('Choose a category that matches the transaction type.')
    amount = payload.get('amount')
    if not isinstance(amount, str) or not re.fullmatch(r'[0-9]{1,10}([.,][0-9]{1,2})?', amount.strip()):
        raise ValidationError('Enter a positive amount with up to two decimal places (for example, 1500.50).')
    parts = amount.strip().replace(',', '.').split('.')
    minor = int(parts[0]) * 100 + int((parts[1] if len(parts) == 2 else '').ljust(2, '0'))
    if not 1 <= minor <= 100_000_000_000:
        raise ValidationError('Amount must be between 0.01 and 1,000,000,000 KZT.')
    day = payload.get('date')
    try:
        if not isinstance(day, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', day):
            raise ValueError()
        date.fromisoformat(day)
    except ValueError:
        raise ValidationError('Enter a valid date in YYYY-MM-DD format.') from None
    note = payload.get('note', '')
    if not isinstance(note, str) or len(note.strip()) > 120:
        raise ValidationError('Note must contain no more than 120 characters.')
    return kind, category, minor, day, note.strip()


class ClosingConnection(sqlite3.Connection):
    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.close()


def normalize_phone(value):
    if not isinstance(value, str) or len(value) > 40 or not re.fullmatch(r'[+0-9 ()-]+', value):
        raise ValidationError('Введите номер в международном формате, например +7 777 123 45 67.')
    value = re.sub(r'[ ()-]', '', value)
    if not re.fullmatch(r'\+[1-9][0-9]{7,14}', value):
        raise ValidationError('Нужен код страны и знак +, например +7 777 123 45 67.')
    return value


class BudgetStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript((ROOT / 'schema.sql').read_text(encoding='utf-8'))
            columns = {row['name'] for row in db.execute('PRAGMA table_info(transactions)')}
            if 'owner' not in columns:
                db.execute("ALTER TABLE transactions ADD COLUMN owner TEXT NOT NULL DEFAULT 'family'")
                account = db.execute('SELECT username FROM account WHERE id=1').fetchone()
                if account:
                    db.execute('UPDATE transactions SET owner=?', (account['username'],))
            # Trash: deleted transactions are kept with a timestamp so they can be restored.
            if 'deleted_at' not in columns:
                db.execute('ALTER TABLE transactions ADD COLUMN deleted_at TEXT')
                db.execute('ALTER TABLE transactions ADD COLUMN deleted_by TEXT')
            if 'version' not in columns:
                db.execute('ALTER TABLE transactions ADD COLUMN version INTEGER NOT NULL DEFAULT 1')
            if 'updated_at' not in columns:
                db.execute('ALTER TABLE transactions ADD COLUMN updated_at TEXT')
            if 'updated_by' not in columns:
                db.execute('ALTER TABLE transactions ADD COLUMN updated_by TEXT')
            db.execute('''
                INSERT OR IGNORE INTO transaction_versions
                    (transaction_id, version, action, actor, changed_at, kind, category,
                     amount_minor, date, note, category_description)
                SELECT t.id, 1, 'created', t.owner, t.created_at, t.kind, t.category,
                       t.amount_minor, t.date, t.note, COALESCE(c.description, '')
                FROM transactions t LEFT JOIN category c ON c.transaction_id = t.id
            ''')

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10, factory=ClosingConnection)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON')
        return db

    @staticmethod
    def entry_values(payload):
        values = validate(payload)
        description = payload.get('category_description', '')
        if not isinstance(description, str) or len(description.strip()) > 120:
            raise ValidationError('Description must contain no more than 120 characters.')
        description = description.strip()
        if values[1] == 'Басқа шығыс' and not description:
            raise ValidationError('Please describe what you spent money on.')
        if description and values[1] != 'Басқа шығыс':
            raise ValidationError('A custom description is only allowed for Other expenses.')
        return values, description

    @staticmethod
    def duplicate_row(db, owner, values, description, exclude_id=0):
        return db.execute('''
            SELECT t.*, COALESCE(c.description, '') AS category_description
            FROM transactions t LEFT JOIN category c ON c.transaction_id = t.id
            WHERE t.deleted_at IS NULL AND t.id != ? AND t.owner = ? COLLATE NOCASE
              AND t.kind=? AND t.category=? AND t.amount_minor=? AND t.date=? AND t.note=?
              AND COALESCE(c.description, '')=?
            ORDER BY t.id LIMIT 1
        ''', (exclude_id, owner, *values, description)).fetchone()

    def add(self, payload, actor=None, reject_duplicate=False):
        values, description = self.entry_values(payload)
        owner = actor['username'] if actor else 'family'
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if reject_duplicate:
                existing = self.duplicate_row(db, owner, values, description)
                if existing:
                    return dict(existing, duplicate=True)
            self.check_expense_limit(db, *values[:4])
            cur = db.execute('INSERT INTO transactions (kind, category, amount_minor, date, note, owner) VALUES (?, ?, ?, ?, ?, ?)', (*values, owner))
            transaction_id = cur.lastrowid
            if description:
                db.execute('INSERT INTO category (transaction_id, description) VALUES (?, ?)', (transaction_id, description))
            row = dict(db.execute('SELECT * FROM transactions WHERE id = ?', (transaction_id,)).fetchone())
            row['category_description'] = description
            row['duplicate'] = False
            self.record_version(db, row, 'created', owner)
            if actor:
                log_activity(db, owner, 'transaction_create', transaction_id)
                if values[0] == 'expense' and values[3] == local_today().isoformat():
                    award(db, owner, 'expense', transaction_id, 10)
            return row

    def import_kaspi(self, digest, rows, selection, actor):
        if not isinstance(selection, dict) or not selection:
            raise ValidationError('Select at least one transaction.')
        selected = []
        for key, category in selection.items():
            if not re.fullmatch(r'[0-9]{1,3}', key) or int(key) >= len(rows) or str(int(key)) != key:
                raise ValidationError('Invalid selection.')
            row = dict(rows[int(key)], category=category)
            if category == 'Басқа шығыс':
                row['category_description'] = row['note']
            selected.append((int(key), self.entry_values(row)))
        owner = actor['username']
        added = duplicates = 0
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            for index, (values, description) in selected:
                result = db.execute(
                    'INSERT OR IGNORE INTO kaspi_imports VALUES (?, ?, ?)', (owner, digest, index))
                if not result.rowcount:
                    duplicates += 1
                    continue
                if self.duplicate_row(db, owner, values, description):
                    duplicates += 1
                    continue
                self.check_expense_limit(db, *values[:4])
                cur = db.execute('INSERT INTO transactions (kind, category, amount_minor, date, note, owner) VALUES (?, ?, ?, ?, ?, ?)', (*values, owner))
                if description:
                    db.execute('INSERT INTO category (transaction_id, description) VALUES (?, ?)', (cur.lastrowid, description))
                created = dict(db.execute('SELECT * FROM transactions WHERE id=?', (cur.lastrowid,)).fetchone())
                created['category_description'] = description
                self.record_version(db, created, 'created', owner)
                log_activity(db, owner, 'transaction_create', cur.lastrowid)
                added += 1
        return {'added': added, 'duplicates': duplicates}

    @staticmethod
    def record_version(db, row, action, actor):
        db.execute('''
            INSERT INTO transaction_versions
                (transaction_id, version, action, actor, kind, category,
                 amount_minor, date, note, category_description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (row['id'], row['version'], action, actor, row['kind'], row['category'],
              row['amount_minor'], row['date'], row['note'], row['category_description']))

    def history(self, transaction_id, actor=None):
        transaction_id = self.checked_id(transaction_id)
        with self.connect() as db:
            row = db.execute('SELECT * FROM transactions WHERE id=? AND deleted_at IS NULL',
                             (transaction_id,)).fetchone()
            if row is None:
                raise LookupError('Transaction not found.')
            if actor and actor['role'] == 'child' and not self.can_edit(row, actor):
                raise PermissionError('You can only view your own transactions.')
            return [dict(version) for version in db.execute('''
                SELECT version, action, actor, changed_at, kind, category, amount_minor,
                       date, note, category_description
                FROM transaction_versions WHERE transaction_id=? ORDER BY version DESC
            ''', (transaction_id,))]

    def snapshot(self, filters=None, actor=None):
        with self.connect() as db:
            rows = [dict(row) for row in db.execute('''
                SELECT transactions.*, category.description AS category_description
                FROM transactions
                LEFT JOIN category ON category.transaction_id = transactions.id
                WHERE transactions.deleted_at IS NULL
                ORDER BY transactions.date DESC, transactions.id DESC
            ''')]
        if actor and actor['role'] == 'child':
            rows = [row for row in rows if row['owner'].casefold() == actor['username'].casefold()]
        activity = {'transactions': len(rows), 'days': len({row['date'] for row in rows})}
        filters = filters or {}
        allowed = {'month', 'from', 'to', 'kind', 'category', 'min', 'max', 'q'}
        if set(filters) - allowed or any(not isinstance(v, str) for v in filters.values()):
            raise ValidationError('Invalid report filters.')
        month = filters.get('month', '')
        if month:
            if not re.fullmatch(r'[0-9]{4}-[0-9]{2}', month):
                raise ValidationError('Use YYYY-MM for month.')
            try:
                date.fromisoformat(month + '-01')
            except ValueError:
                raise ValidationError('Invalid month.') from None
        for key in ('from', 'to'):
            if filters.get(key):
                validate({'kind': 'income', 'category': CATEGORIES['income'][0], 'amount': '1', 'date': filters[key]})
        if filters.get('from') and filters.get('to') and filters['from'] > filters['to']:
            raise ValidationError('Start date must not follow end date.')
        if filters.get('kind') and filters['kind'] not in CATEGORIES:
            raise ValidationError('Invalid transaction type.')
        if filters.get('category') and filters['category'] not in sum(CATEGORIES.values(), []):
            raise ValidationError('Invalid category.')
        bounds = {}
        for key in ('min', 'max'):
            value = filters.get(key, '')
            if value:
                if not re.fullmatch(r'[0-9]{1,10}([.,][0-9]{1,2})?', value):
                    raise ValidationError('Invalid amount filter.')
                whole, _, fraction = value.replace(',', '.').partition('.')
                bounds[key] = int(whole) * 100 + int(fraction.ljust(2, '0'))
                if bounds[key] > 100_000_000_000:
                    raise ValidationError('Amount filter is too large.')
        if bounds.get('min', 0) > bounds.get('max', 100_000_000_000):
            raise ValidationError('Minimum amount must not exceed maximum.')
        if len(filters.get('q', '')) > 120:
            raise ValidationError('Search must contain no more than 120 characters.')
        rows = [r for r in rows if
                (not month or r['date'].startswith(month + '-')) and
                (not filters.get('from') or r['date'] >= filters['from']) and
                (not filters.get('to') or r['date'] <= filters['to']) and
                (not filters.get('kind') or r['kind'] == filters['kind']) and
                (not filters.get('category') or r['category'] == filters['category']) and
                ('min' not in bounds or r['amount_minor'] >= bounds['min']) and
                ('max' not in bounds or r['amount_minor'] <= bounds['max']) and
                (filters.get('q', '').casefold() in r['note'].casefold())]
        income = sum(row['amount_minor'] for row in rows if row['kind'] == 'income')
        expense = sum(row['amount_minor'] for row in rows if row['kind'] == 'expense')
        grouped = {}
        for row in rows:
            if row['kind'] == 'expense':
                grouped[row['category']] = grouped.get(row['category'], 0) + row['amount_minor']
        return {'transactions': rows, 'details': self.report_details(rows), 'activity': activity, 'summary': {'income_minor': income, 'expense_minor': expense,
                'balance_minor': income - expense, 'count': len(rows)},
                'expenses_by_category': dict(sorted(grouped.items(), key=lambda pair: -pair[1]))}

    @staticmethod
    def report_details(rows):
        categories, months, members = {}, {}, {}
        for row in rows:
            key = (row['kind'], row['category'])
            bucket = categories.setdefault(key, {'kind': row['kind'], 'category': row['category'], 'count': 0, 'total_minor': 0})
            bucket['count'] += 1
            bucket['total_minor'] += row['amount_minor']
            for grouping, key, label in ((months, row['date'][:7], 'month'), (members, row['owner'], 'owner')):
                item = grouping.setdefault(key, {label: key, 'income_minor': 0, 'expense_minor': 0, 'count': 0})
                item[row['kind'] + '_minor'] += row['amount_minor']
                item['count'] += 1
        for grouping in (months, members):
            for item in grouping.values():
                item['balance_minor'] = item['income_minor'] - item['expense_minor']
        expenses = [row['amount_minor'] for row in rows if row['kind'] == 'expense']
        total = sum(expenses)
        expense_count = len(expenses)
        return {'categories': sorted(categories.values(), key=lambda x: (x['kind'], -x['total_minor'], x['category'])),
                'months': sorted(months.values(), key=lambda x: x['month'], reverse=True),
                'members': sorted(members.values(), key=lambda x: x['owner'].casefold()),
                'expense_count': expense_count, 'largest_expense_minor': max(expenses, default=0),
                'average_expense_minor': int((Decimal(total) / expense_count).quantize(Decimal('1'), rounding=ROUND_HALF_UP)) if expense_count else 0}

    def compare(self, month_a, month_b, actor=None):
        for month in (month_a, month_b):
            if not isinstance(month, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}', month):
                raise ValidationError('Select two valid months in YYYY-MM format.')
            try:
                date.fromisoformat(month + '-01')
            except ValueError:
                raise ValidationError('Select two valid months in YYYY-MM format.') from None
        if month_a == month_b:
            raise ValidationError('Choose two different months.')
        # One snapshot keeps the two monthly totals consistent.
        rows = self.snapshot(actor=actor)['transactions']
        totals = [sum(row['amount_minor'] for row in rows
                      if row['kind'] == 'expense' and row['date'].startswith(month + '-'))
                  for month in (month_a, month_b)]
        first, second = totals
        difference = second - first
        percent = (float((Decimal(difference) * 100 / Decimal(first)).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP)) if first else (0.0 if second == 0 else None))
        categories = []
        for category in CATEGORIES['expense']:
            amounts = [sum(row['amount_minor'] for row in rows if row['kind'] == 'expense' and
                           row['category'] == category and row['date'].startswith(month + '-'))
                       for month in (month_a, month_b)]
            categories.append({'category': category, 'expense_a_minor': amounts[0],
                               'expense_b_minor': amounts[1], 'difference_minor': amounts[1] - amounts[0]})
        return {'categories': categories, 'month_a': month_a, 'month_b': month_b,
                'expense_a_minor': first, 'expense_b_minor': second,
                'difference_minor': difference, 'change_percent': percent}

    def seed(self):
        entries = json.loads((ROOT / 'demo-data.json').read_text(encoding='utf-8'))
        values = [validate(entry) for entry in entries]
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT COUNT(*) FROM transactions').fetchone()[0]:
                return False
            for value in values:
                self.check_expense_limit(db, *value[:4])
                cur = db.execute('INSERT INTO transactions (kind, category, amount_minor, date, note) VALUES (?, ?, ?, ?, ?)', value)
                created = dict(db.execute('SELECT * FROM transactions WHERE id=?', (cur.lastrowid,)).fetchone())
                created['category_description'] = ''
                self.record_version(db, created, 'created', created['owner'])
        return True

    @staticmethod
    def checked_id(transaction_id):
        if type(transaction_id) is not int or transaction_id <= 0:
            raise ValidationError('Invalid transaction ID.')
        return transaction_id

    @staticmethod
    def can_edit(row, actor):
        return actor is None or actor['role'] == 'parent' or row['owner'].casefold() == actor['username'].casefold()

    def update(self, transaction_id, payload, actor=None, reject_duplicate=False):
        transaction_id = self.checked_id(transaction_id)
        values, description = self.entry_values(payload)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM transactions WHERE id=?', (transaction_id,)).fetchone()
            if row is None or row['deleted_at'] is not None:
                raise LookupError('Transaction not found.')
            if not self.can_edit(row, actor):
                raise PermissionError('You can only change your own transactions.')
            previous_description = db.execute('SELECT description FROM category WHERE transaction_id=?',
                                              (transaction_id,)).fetchone()
            if tuple(row[key] for key in ('kind', 'category', 'amount_minor', 'date', 'note')) == values \
                    and (previous_description['description'] if previous_description else '') == description:
                return dict(row, category_description=description)
            if reject_duplicate and self.duplicate_row(db, row['owner'], values, description, transaction_id):
                raise ValidationError('This transaction already exists.')
            self.check_expense_limit(db, *values[:4], previous=row)
            changed_by = actor['username'] if actor else 'family'
            db.execute('''UPDATE transactions
                          SET kind=?, category=?, amount_minor=?, date=?, note=?,
                              version=version+1, updated_by=?, updated_at=strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                          WHERE id=?''', (*values, changed_by, transaction_id))
            db.execute('DELETE FROM category WHERE transaction_id=?', (transaction_id,))
            if description:
                db.execute('INSERT INTO category(transaction_id, description) VALUES (?, ?)', (transaction_id, description))
            result = dict(db.execute('SELECT * FROM transactions WHERE id=?', (transaction_id,)).fetchone())
            result['category_description'] = description
            self.record_version(db, result, 'edited', changed_by)
            if actor:
                log_activity(db, actor['username'], 'transaction_update', transaction_id)
            return result

    def delete(self, transaction_id, actor=None):
        """Move a transaction to the trash (soft delete). It can be restored later."""
        transaction_id = self.checked_id(transaction_id)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM transactions WHERE id=?', (transaction_id,)).fetchone()
            if row is None or row['deleted_at'] is not None:
                raise LookupError('Transaction not found.')
            if not self.can_edit(row, actor):
                raise PermissionError('You can only change your own transactions.')
            db.execute("UPDATE transactions SET deleted_at=strftime('%Y-%m-%dT%H:%M:%fZ', 'now'), deleted_by=? WHERE id=?",
                       (actor['username'] if actor else 'family', transaction_id))
            if actor:
                log_activity(db, actor['username'], 'transaction_delete', transaction_id)

    # trash
    def trash(self, actor=None):
        with self.connect() as db:
            rows = [dict(row) for row in db.execute('''
                SELECT transactions.*, category.description AS category_description
                FROM transactions
                LEFT JOIN category ON category.transaction_id = transactions.id
                WHERE transactions.deleted_at IS NOT NULL
                ORDER BY transactions.deleted_at DESC, transactions.id DESC
            ''')]
        if actor and actor['role'] == 'child':
            rows = [row for row in rows if row['owner'].casefold() == actor['username'].casefold()]
        return rows

    def _trashed_row(self, db, transaction_id, actor):
        transaction_id = self.checked_id(transaction_id)
        row = db.execute('SELECT * FROM transactions WHERE id=? AND deleted_at IS NOT NULL', (transaction_id,)).fetchone()
        if row is None:
            raise LookupError('Transaction not found in trash.')
        if not self.can_edit(row, actor):
            raise PermissionError('You can only change your own transactions.')
        return row

    def restore(self, transaction_id, actor=None):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = self._trashed_row(db, transaction_id, actor)
            category = db.execute('SELECT description FROM category WHERE transaction_id=?',
                                  (transaction_id,)).fetchone()
            values = tuple(row[key] for key in ('kind', 'category', 'amount_minor', 'date', 'note'))
            description = category['description'] if category else ''
            if self.duplicate_row(db, row['owner'], values, description, transaction_id):
                raise ValidationError('This transaction already exists.')
            self.check_expense_limit(db, row['kind'], row['category'], row['amount_minor'], row['date'])
            db.execute('UPDATE transactions SET deleted_at=NULL, deleted_by=NULL WHERE id=?', (transaction_id,))
            if actor:
                log_activity(db, actor['username'], 'transaction_restore', transaction_id)

    def purge(self, transaction_id, actor=None):
        """Delete a transaction from the trash forever."""
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            self._trashed_row(db, transaction_id, actor)
            db.execute('DELETE FROM transactions WHERE id=?', (transaction_id,))
            if actor:
                log_activity(db, actor['username'], 'transaction_purge', transaction_id)

    def empty_trash(self, actor=None):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            ids = [row['id'] for row in db.execute('SELECT * FROM transactions WHERE deleted_at IS NOT NULL')
                   if self.can_edit(row, actor)]
            db.executemany('DELETE FROM transactions WHERE id=?', [(i,) for i in ids])
            if actor and ids:
                log_activity(db, actor['username'], 'trash_empty', len(ids))
            return len(ids)

    # goals
    @staticmethod
    def parse_money(value, minimum=1):
        if not isinstance(value, str) or not re.fullmatch(r'[0-9]{1,10}([.,][0-9]{1,2})?', value.strip()):
            raise ValidationError('Enter a positive amount with up to two decimal places (for example, 1500.50).')
        whole, _, fraction = value.strip().replace(',', '.').partition('.')
        minor = int(whole) * 100 + int(fraction.ljust(2, '0'))
        if not minimum <= minor <= 100_000_000_000:
            raise ValidationError('Amount must be between 0.01 and 1,000,000,000 KZT.')
        return minor

    @staticmethod
    def goal_row(row):
        return dict(row)

    def goals(self, actor=None):
        with self.connect() as db:
            rows = [self.goal_row(row) for row in db.execute('SELECT * FROM goals ORDER BY id DESC')]
        if actor and actor['role'] == 'child':
            rows = [row for row in rows if row['owner'].casefold() == actor['username'].casefold()]
        return rows

    def add_goal(self, payload, actor=None):
        name = payload.get('name')
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
            raise ValidationError('Goal name must contain 1 to 60 characters.')
        icon = payload.get('icon', 'target')
        if icon not in GOAL_ICONS:
            raise ValidationError('Choose a goal icon from the list.')
        target = self.parse_money(payload.get('target'))
        deadline = payload.get('deadline') or None
        if deadline is not None:
            try:
                if not isinstance(deadline, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', deadline):
                    raise ValueError()
                date.fromisoformat(deadline)
            except ValueError:
                raise ValidationError('Enter a valid date in YYYY-MM-DD format.') from None
        owner = actor['username'] if actor else 'family'
        with self.connect() as db:
            cur = db.execute('INSERT INTO goals (name, icon, target_minor, deadline, owner) VALUES (?, ?, ?, ?, ?)',
                             (name.strip(), icon, target, deadline, owner))
            if actor:
                log_activity(db, owner, 'goal_create', cur.lastrowid)
            return self.goal_row(db.execute('SELECT * FROM goals WHERE id=?', (cur.lastrowid,)).fetchone())

    def _goal(self, db, goal_id, actor):
        goal_id = self.checked_id(goal_id)
        row = db.execute('SELECT * FROM goals WHERE id=?', (goal_id,)).fetchone()
        if row is None:
            raise LookupError('Goal not found.')
        if not self.can_edit(row, actor):
            raise PermissionError('You can only change your own goals.')
        return row

    def contribute_goal(self, payload, actor=None):
        amount = self.parse_money(payload.get('amount'))
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = self._goal(db, payload.get('id'), actor)
            saved = row['saved_minor'] + amount
            if saved > 100_000_000_000:
                raise ValidationError('Amount must be between 0.01 and 1,000,000,000 KZT.')
            db.execute('UPDATE goals SET saved_minor=? WHERE id=?', (saved, row['id']))
            if actor:
                log_activity(db, actor['username'], 'goal_contribute', row['id'])
                if row['saved_minor'] < row['target_minor'] <= saved:
                    award(db, row['owner'], 'goal', row['id'], 150)
            return self.goal_row(db.execute('SELECT * FROM goals WHERE id=?', (row['id'],)).fetchone())

    def delete_goal(self, goal_id, actor=None):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = self._goal(db, goal_id, actor)
            db.execute('DELETE FROM goals WHERE id=?', (row['id'],))
            if actor:
                log_activity(db, actor['username'], 'goal_delete', row['id'])

    # limit 
    def get_limits(self):
        with self.connect() as db:
            rows = db.execute('SELECT category, limit_minor FROM category_limits').fetchall()
            return {row['category']: row['limit_minor'] for row in rows}
    
    def limit_usage(self, month, actor=None):
        if not isinstance(month, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}', month):
            raise ValidationError('Use YYYY-MM for month.')
        try:
            date.fromisoformat(month + '-01')
        except ValueError:
            raise ValidationError('Invalid month.') from None
        owner = actor['username'] if actor and actor['role'] == 'child' else None
        with self.connect() as db:
            rows = db.execute('''
                SELECT limits.category, limits.limit_minor,
                       COALESCE(SUM(tx.amount_minor), 0) AS spent_minor
                FROM category_limits AS limits
                LEFT JOIN transactions AS tx ON tx.category = limits.category
                    AND tx.kind = 'expense' AND tx.deleted_at IS NULL
                    AND substr(tx.date, 1, 7) = ?
                    AND (? IS NULL OR tx.owner = ?)
                GROUP BY limits.category, limits.limit_minor
                ORDER BY limits.category
            ''', (month, owner, owner)).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def check_expense_limit(db, kind, category, amount, day, previous=None):
        # Call within the same write transaction as the insert, update or restore.
        if kind != 'expense':
            return
        month = day[:7]
        if (previous is not None and previous['kind'] == 'expense'
                and previous['category'] == category and previous['date'][:7] == month):
            amount -= previous['amount_minor']
            if amount <= 0:
                return
        usage = db.execute('''
            SELECT limit_minor,
                   (SELECT COALESCE(SUM(amount_minor), 0) FROM transactions
                    WHERE kind='expense' AND category=limits.category
                    AND deleted_at IS NULL AND substr(date, 1, 7)=?) AS spent_minor
            FROM category_limits AS limits
            WHERE category=?
        ''', (month, category)).fetchone()
        if usage is not None and usage['spent_minor'] + amount > usage['limit_minor']:
            raise ValidationError('Expense blocked. This would exceed the monthly family limit for this category.')

    def delete_limit(self, category, actor=None):
        if category not in CATEGORIES['expense']:
            raise ValidationError('Лимит можно установить только для категорий расходов.')
        with self.connect() as db:
            removed = db.execute('DELETE FROM category_limits WHERE category = ?', (category,))
            if actor and removed.rowcount:
                log_activity(db, actor['username'], 'category_limit_delete', category)

    def set_limit(self, payload, actor=None):
        category = payload.get('category')
        if category not in CATEGORIES['expense']:
            raise ValidationError('Лимит можно установить только для категорий расходов.')
        amount = payload.get('limit')
        if not isinstance(amount, str) or not re.fullmatch(r'[0-9]{1,10}([.,][0-9]{1,2})?', amount.strip()):
            raise ValidationError('Введите корректную сумму лимита.')
        parts = amount.strip().replace(',', '.').split('.')
        minor = int(parts[0]) * 100 + int((parts[1] if len(parts) == 2 else '').ljust(2, '0'))
        if minor == 0:
            raise ValidationError('Enter a spending limit greater than zero.')
        if minor > 100_000_000_000:
            raise ValidationError('Сумма лимита вне допустимого диапазона.')
        with self.connect() as db:
            inserted = db.execute(
                'INSERT INTO category_limits (category, limit_minor) VALUES (?, ?) ON CONFLICT(category) DO NOTHING',
                (category, minor)
            )
            if inserted.rowcount == 0:
                raise ValidationError('This category already has a limit. Remove it with your password to set a new one.')
            if actor:
                log_activity(db, actor['username'], 'category_limit_set', category)
        return {'category': category, 'limit_minor': minor}


class UserStore:
    """Separate SQLite file (data/users.sqlite3) with accounts created through registration."""
    USERNAME_RE = re.compile(r'[\w.\-]{3,40}')
    RESERVED = {'family'}  # the built-in household account

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )""")
            columns = {row['name'] for row in db.execute('PRAGMA table_info(users)')}
            if 'role' not in columns:
                db.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'child' CHECK (role IN ('parent','child'))")
            if 'account_state' not in columns:
                db.execute("ALTER TABLE users ADD COLUMN account_state TEXT NOT NULL DEFAULT 'active' "
                           "CHECK (account_state IN ('active', 'blocked', 'removed'))")
            if 'phone' not in columns:
                db.execute('ALTER TABLE users ADD COLUMN phone TEXT')
            db.execute('CREATE UNIQUE INDEX IF NOT EXISTS users_phone_unique ON users(phone) WHERE phone IS NOT NULL')

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10, factory=ClosingConnection)
        db.row_factory = sqlite3.Row
        return db

    def register(self, username, password, repeat, phone=None):
        if not isinstance(username, str) or not isinstance(password, str) or not isinstance(repeat, str):
            raise ValidationError('Enter a username and a password twice.')
        username = username.strip()
        if not self.USERNAME_RE.fullmatch(username):
            raise ValidationError('Username must be 3 to 40 characters: letters, digits, dot, dash or underscore.')
        if not valid_password(password):
            raise ValidationError(PASSWORD_REQUIREMENTS)
        if password != repeat:
            raise ValidationError('Passwords do not match. An error occurred when repeating the password, please enter it again.')
        if username.lower() in self.RESERVED:
            raise UsernameTaken('This username is already in use. Please choose another one.')
        phone = normalize_phone(phone)
        salt = secrets.token_hex(16)
        try:
            with self.connect() as db:
                db.execute('INSERT INTO users (username, salt, password_hash, phone) VALUES (?, ?, ?, ?)',
                           (username, salt, hash_password(password, salt), phone))
        except sqlite3.IntegrityError:
            raise UsernameTaken('Username or phone is already in use. Логин или номер уже занят.') from None
        return username

    def find(self, username):
        with self.connect() as db:
            return db.execute('SELECT * FROM users WHERE username = ?', (username.strip(),)).fetchone()


    def find_identity(self, value):
        value = value.strip()
        if value.startswith('+'):
            try:
                phone = normalize_phone(value)
            except ValidationError:
                return None
            with self.connect() as db:
                return db.execute('SELECT * FROM users WHERE phone=?', (phone,)).fetchone()
        return self.find(value)


class Auth:
    """One household account. Salted password hash on disk; expiring sessions in memory."""
    ITERATIONS = 600_000
    SESSION_SECONDS = 8 * 60 * 60

    def __init__(self, store, users=None):
        self.store = store
        self.users = users
        self.lock = threading.Lock()
        self.sessions = {}
        self.session_users = {}
        self.failures = []
        self.registrations = []
        with store.connect() as db:
            if not db.execute('SELECT 1 FROM account WHERE id=1').fetchone():
                salt = secrets.token_hex(16)
                db.execute('INSERT INTO account VALUES (1, ?, ?, ?)',
                           ('family', salt, self.hash_password('Budget2026!', salt)))

    @classmethod
    def hash_password(cls, password, salt):
        return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), cls.ITERATIONS).hex()

    def change_password(self, password):
        if not valid_password(password):
            raise ValidationError(PASSWORD_REQUIREMENTS)
        salt = secrets.token_hex(16)
        with self.lock, self.store.connect() as db:
            db.execute('UPDATE account SET salt=?, password_hash=? WHERE id=1',
                       (salt, self.hash_password(password, salt)))
            self.sessions.clear()
            self.session_users.clear()

    def login(self, payload, verify_only=False):
        if not isinstance(payload, dict):
            raise ValidationError('Enter your username and password.')
        username, password = payload.get('username'), payload.get('password')
        if not isinstance(username, str) or not isinstance(password, str) or len(username) > 80 or len(password) > 128:
            raise ValidationError('Enter your username and password.')
        username = username.strip()
        with self.lock:
            now = time.time()
            self.failures = [stamp for stamp in self.failures if now - stamp < 60]
            if len(self.failures) >= 5:
                return 429, None
            with self.store.connect() as db:
                account = db.execute('SELECT * FROM account WHERE id=1').fetchone()
            registered = None if username.casefold() == account['username'].casefold() or not self.users else self.users.find_identity(username)
            record = registered or account
            valid_password = hmac.compare_digest(self.hash_password(password, record['salt']), record['password_hash'])
            if not valid_password or (not registered and username.casefold() != account['username'].casefold()):
                self.failures.append(now)
                return 401, None
            if registered and registered['account_state'] != 'active':
                return 403, None
            self.failures.clear()
            return 200, record['username'] if verify_only else self._new_session(now, record['username'])

    def _new_session(self, now, username):
        self.sessions = {key: expiry for key, expiry in self.sessions.items() if expiry > now}
        self.session_users = {key: name for key, name in self.session_users.items() if key in self.sessions}
        token = secrets.token_urlsafe(32)
        self.session_users[hashlib.sha256(token.encode()).hexdigest()] = username
        self.sessions[hashlib.sha256(token.encode()).hexdigest()] = now + self.SESSION_SECONDS
        return token

    def register(self, payload):
        """Returns (status, token_or_None, username_or_None). Signs the new user in on success."""
        if not isinstance(payload, dict):
            raise ValidationError('Enter a username and a password twice.')
        if self.users is None:
            raise ValidationError('Registration is not available.')
        with self.lock:
            now = time.time()
            self.registrations = [stamp for stamp in self.registrations if now - stamp < 60]
            if len(self.registrations) >= 10:
                return 429, None, None
            self.registrations.append(now)
            name = self.users.register(payload.get('username'), payload.get('password'), payload.get('password_repeat'), payload.get('phone'))
            return 201, self._new_session(now, name), name

    def authenticated(self, token):
        if not token:
            return False
        key = hashlib.sha256(token.encode()).hexdigest()
        with self.lock:
            expiry = self.sessions.get(key, 0)
            if expiry <= time.time():
                self.sessions.pop(key, None)
                return False
            return True

    def username(self, token):
        if not self.authenticated(token):
            return None
        with self.lock:
            return self.session_users.get(hashlib.sha256(token.encode()).hexdigest())

    def profile(self, token):
        name = self.username(token)
        if name is None:
            raise PermissionError('Please sign in to continue.')
        with self.store.connect() as db:
            built_in = db.execute('SELECT username FROM account WHERE id=1').fetchone()['username']
        if name.casefold() == built_in.casefold():
            return {'username': built_in, 'role': 'parent'}
        row = self.users.find(name) if self.users else None
        if row is None:
            raise PermissionError('Please sign in to continue.')
        return {'username': row['username'], 'role': row['role']}

    def members(self, actor):
        if actor['role'] != 'parent':
            raise PermissionError('Only Parent can manage members and spending limits.')
        with self.store.connect() as db:
            built_in = db.execute('SELECT username FROM account WHERE id=1').fetchone()['username']
        with self.users.connect() as db:
            rows = [dict(row) for row in db.execute(
                "SELECT username, role FROM users WHERE account_state != 'removed' ORDER BY username COLLATE NOCASE")]
        return [{'username': built_in, 'role': 'parent', 'protected': True},
                *[dict(row, protected=False) for row in rows]]

    def set_role(self, actor, payload):
        if actor['role'] != 'parent':
            raise PermissionError('Only Parent can manage members and spending limits.')
        role, name = payload.get('role'), payload.get('username')
        if not isinstance(role, str) or role not in ('parent', 'child') or not isinstance(name, str):
            raise ValidationError('Choose a valid member and role.')
        if name.casefold() == actor['username'].casefold():
            raise ValidationError('You cannot change your own role.')
        with self.users.connect() as db:
            result = db.execute('UPDATE users SET role=? WHERE username=? COLLATE NOCASE AND account_state != ?', (role, name, 'removed'))
            if not result.rowcount:
                raise LookupError('Member not found or protected.')
        return {'username': name, 'role': role}

    def admin_update_member(self, member_id, role, state, administrator):
        # Change the account and its audit record in one SQLite transaction.
        if role not in ('parent', 'child') or state not in ('active', 'blocked', 'removed'):
            raise ValidationError('Выберите роль и статус.')
        with self.lock:
            with self.store.connect() as db:
                db.execute('ATTACH DATABASE ? AS members_db', (str(self.users.path),))
                db.execute('BEGIN IMMEDIATE')
                member = db.execute('SELECT username, role, account_state FROM members_db.users WHERE id=?',
                                    (member_id,)).fetchone()
                if member is None:
                    raise LookupError('Участник не найден.')
                name = member['username']
                db.execute('UPDATE members_db.users SET role=?, account_state=? WHERE id=?',
                           (role, state, member_id))
                if role != member['role']:
                    log_activity(db, administrator, 'role_change', name)
                if state != member['account_state']:
                    action = {'active': 'member_enable', 'blocked': 'member_block', 'removed': 'member_remove'}
                    log_activity(db, administrator, action[state], name)
            if state != 'active':
                for key, username in list(self.session_users.items()):
                    if username == name:
                        self.session_users.pop(key, None)
                        self.sessions.pop(key, None)
            return name

    def logout(self, token):
        with self.lock:
            key = hashlib.sha256(token.encode()).hexdigest()
            self.sessions.pop(key, None)
            self.session_users.pop(key, None)


def make_server(db_path, port=8000, users_path=None, bot=None, demo=False,
                host='127.0.0.1', allowed_hosts=(), admin_app=None):
    store = BudgetStore(db_path)
    users = None if demo else UserStore(users_path or Path(db_path).with_name('users.sqlite3'))
    auth = Auth(store, users)
    bot = bot or TelegramBot(
        "" if demo else os.environ.get("TELEGRAM_BOT_TOKEN", ""),
        "" if demo else os.environ.get("TELEGRAM_BOT_USERNAME", ""),
    )
    recovery = None if demo else Recovery(auth, bot)

    play = FamilyPlay(store, auth, CATEGORIES['expense'], ValidationError)

    class Handler(BudgetRequestHandler):
        def send(self, status, body, mime='application/json; charset=utf-8', headers=None):
            if isinstance(body, (dict, list)):
                body = json.dumps(body, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            for name, value in (headers or {}).items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def trusted_host(self):
            host_header = self.headers.get('Host', '')
            return host_header in self.server.allowed_hosts

        def token(self):
            cookie = SimpleCookie()
            try:
                cookie.load(self.headers.get('Cookie', ''))
                return cookie['budget_session'].value if 'budget_session' in cookie else ''
            except Exception:
                return ''

        def actor(self):
            return None if self.server.demo else auth.profile(self.token())

        def do_GET(self):
            if serve_admin(self):
                return
            if not self.trusted_host():
                return self.send(403, {'error': 'Use the local server address.'})
            path = urlsplit(self.path).path
            if self.server.demo and path in ('/login', '/register', '/forgot-password'):
                return self.send(303, b'', headers={'Location': '/'})
            signed_in = auth.authenticated(self.token())
            if path == '/' and not self.server.demo:
                if not signed_in:
                    return self.send(303, b'', headers={'Location': '/login'})
            elif path.startswith('/api/') and not self.server.demo and not signed_in:
                return self.send(401, {'error': 'Please sign in to continue.'})
            if path == '/api/transactions/history':
                try:
                    query = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
                    if set(query) != {'id'} or len(query['id']) != 1 or not re.fullmatch(r'[1-9][0-9]*', query['id'][0]):
                        raise ValidationError('Invalid transaction ID.')
                    return self.send(200, store.history(int(query['id'][0]), actor=self.actor()))
                except ValidationError as error:
                    return self.send(400, {'error': str(error)})
                except PermissionError as error:
                    return self.send(403, {'error': str(error)})
                except LookupError as error:
                    return self.send(404, {'error': str(error)})
                except sqlite3.Error:
                    return self.send(503, {'error': 'Database unavailable. Please try again.'})
            if path in ('/api/budget', '/api/report'):
                try:
                    query = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
                    if any(len(v) != 1 for v in query.values()):
                        raise ValidationError('Repeated report filters are not allowed.')
                    return self.send(200, store.snapshot({k: v[0] for k, v in query.items()}, actor=self.actor()))
                except ValidationError as error:
                    return self.send(400, {'error': str(error)})
                except sqlite3.Error:
                    return self.send(503, {'error': 'Database unavailable. Please try again.'})
            if path == '/api/compare':
                try:
                    query = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
                    if set(query) != {'month_a', 'month_b'} or any(len(v) != 1 for v in query.values()):
                        raise ValidationError('Select two valid months in YYYY-MM format.')
                    return self.send(200, store.compare(query['month_a'][0], query['month_b'][0], actor=self.actor()))
                except ValidationError as error:
                    return self.send(400, {'error': str(error)})
                except sqlite3.Error:
                    return self.send(503, {'error': 'Database unavailable. Please try again.'})
            if path == '/api/members':
                if self.server.demo:
                    return self.send(403, {'error': 'This read-only demo does not accept changes.'})
                try:
                    return self.send(200, auth.members(self.actor()))
                except PermissionError as error:
                    return self.send(403, {'error': str(error)})
            if path == '/api/family-play' and not self.server.demo:
                try:
                    query = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
                    months = query.get('month', [None])
                    if len(months) != 1:
                        raise ValidationError('Выберите один месяц.')
                    return self.send(200, play.dashboard(self.actor()['username'], months[0]))
                except ValidationError as error:
                    return self.send(400, {'error': str(error)})
                except PermissionError as error:
                    return self.send(403, {'error': str(error)})
                except sqlite3.Error:
                    return self.send(503, {'error': 'Database unavailable. Please try again.'})
            if path == '/api/categories':
                return self.send(200, CATEGORIES)
            
            if path == '/api/limits':
                query = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
                if not query:
                    return self.send(200, store.get_limits())
                try:
                    if set(query) != {'month'} or len(query['month']) != 1:
                        raise ValidationError('Use YYYY-MM for month.')
                    return self.send(200, store.limit_usage(query['month'][0], self.actor()))
                except ValidationError as error:
                    return self.send(400, {'error': str(error)})
                except sqlite3.Error:
                    return self.send(503, {'error': 'Database unavailable. Please try again.'})

            if path == '/api/trash':
                return self.send(200, store.trash(actor=self.actor()))
            if path == '/api/goals':
                return self.send(200, store.goals(actor=self.actor()))

            if path == '/api/telegram' and self.server.demo:
                return self.send(200, {'enabled': False, 'linked': False, 'two_factor': False})
            if path == '/api/telegram':
                return self.send(200, recovery.status(auth.username(self.token())))
            if path == '/api/session':
                return self.send(200, {'username': 'Demo'} if self.server.demo else auth.profile(self.token()))
            if path in ('/login', '/register') and signed_in:
                return self.send(303, b'', headers={'Location': '/'})
            static = {'/preferences.js': ('preferences.js', 'text/javascript; charset=utf-8'),'/forgot-password': ('forgot-password.html', 'text/html; charset=utf-8'),
                      '/forgot-password.js': ('forgot-password.js', 'text/javascript; charset=utf-8'),
                      '/': ('index.html', 'text/html; charset=utf-8'),
                      '/login': ('login.html', 'text/html; charset=utf-8'),
                      '/login.js': ('login.js', 'text/javascript; charset=utf-8'),
                      '/register': ('register.html', 'text/html; charset=utf-8'),
                      '/register.js': ('register.js', 'text/javascript; charset=utf-8'),
                      '/demo.js': ('demo.js', 'text/javascript; charset=utf-8'),
                      '/family-play.js': ('family-play.js', 'text/javascript; charset=utf-8'),
                      '/dashboard-nav.js': ('dashboard-nav.js', 'text/javascript; charset=utf-8'),
                      '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
                      '/style.css': ('style.css', 'text/css; charset=utf-8')}
            if path not in static:
                return self.send(404, {'error': 'Page not found.'})
            name, mime = static[path]
            try:
                content = (ROOT / 'static' / name).read_bytes()
                if self.server.demo and path == '/':
                    content = content.replace(b'<body>', b'<body class="readonly-demo">', 1)
                return self.send(200, content, mime)
            except OSError:
                return self.send(503, {'error': 'Missing site files. Keep the static folder beside app.py.'})

        def do_POST(self):
            if serve_admin(self):
                return
            if not self.trusted_host():
                return self.send(403, {'error': 'Use the local server address.'})
            if self.server.demo:
                return self.send(403, {'error': 'This read-only demo does not accept changes.'})
            origin = self.headers.get('Origin')
            if origin and origin != 'http://' + self.headers.get('Host', ''):
                return self.send(403, {'error': 'Requests from other sites are not allowed.'})
            path = urlsplit(self.path).path
            public_routes = ('/api/login/verify', '/api/login', '/api/register', '/api/password/request', '/api/password/reset')
            
            family_routes = {
                '/api/family-play/limit': play.save_limit,
                '/api/family-play/challenges': play.create,
                '/api/family-play/contribute': play.contribute,
            }
            if path not in family_routes and path not in public_routes + ('/api/logout', '/api/password/change', '/api/2fa/request', '/api/2fa/confirm', '/api/telegram/link', '/api/telegram/unlink', '/api/transactions', '/api/transactions/delete', '/api/transactions/update', '/api/kaspi/preview', '/api/kaspi/import', '/api/members/role', '/api/limits', '/api/limits/delete', '/api/trash/restore', '/api/trash/purge', '/api/trash/empty', '/api/goals', '/api/goals/contribute', '/api/goals/delete'):
                return self.send(404, {'error': 'Route not found.'})

            if path not in public_routes and not auth.authenticated(self.token()):
                return self.send(401, {'error': 'Please sign in to continue.'})
            if self.headers.get('Content-Type', '').split(';')[0].strip() != 'application/json':
                return self.send(415, {'error': 'JSON content type is required.'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
            except ValueError:
                return self.send(400, {'error': 'Invalid request size.'})
            if not 0 < length <= (2_720_000 if path in ('/api/kaspi/preview', '/api/kaspi/import') else 8192):
                return self.send(413, {'error': 'Request is empty or too large.'})
            try:
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValidationError('The request must be a JSON object.')
                if path in ('/api/kaspi/preview', '/api/kaspi/import'):
                    from kaspi_import import read_statement
                    digest, rows, skipped = read_statement(payload.get('pdf'))
                    if path.endswith('/preview'):
                        return self.send(200, {'rows': rows, 'skipped': skipped})
                    return self.send(200, store.import_kaspi(digest, rows, payload.get('selection'), self.actor()))
                if path in family_routes:
                    status = 201 if path.endswith('/challenges') else 200
                    return self.send(status, family_routes[path](payload, self.actor()))
                if path == '/api/2fa/request':
                    return self.send(200, recovery.request_setting(auth.username(self.token()), payload))
                if path == '/api/2fa/confirm':
                    return self.send(200, recovery.confirm_setting(auth.username(self.token()), payload))
                if path == '/api/telegram/link':
                    return self.send(200, recovery.link(auth.username(self.token()), payload.get('password')))
                if path == '/api/telegram/unlink':
                    return self.send(200, recovery.unlink(self.token(), payload.get('password')))
                if path == '/api/password/request':
                    return self.send(200, recovery.request(payload, self.client_address[0]))
                if path == '/api/password/change':
                    recovery.change_password(self.token(), payload)
                    return self.send(200, {'ok': True}, headers={'Set-Cookie': 'budget_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0'})
                if path == '/api/password/reset':
                    recovery.reset(payload, self.client_address[0])
                    return self.send(200, {'ok': True})
                if path in ('/api/login', '/api/login/verify'):
                    with recovery.lock:
                        if path == '/api/login/verify':
                            name = recovery.verify_factor(payload, 'login', self.client_address[0])
                        else:
                            status, name = auth.login(payload, verify_only=True)
                            if status != 200:
                                error = {401: 'Incorrect username or password.',
                                         403: 'This account is inactive. Contact the administrator.',
                                         429: 'Too many attempts. Try again in 60 seconds.'}
                                return self.send(status, {'error': error[status]})
                            if recovery.status(name)['two_factor']:
                                return self.send(200, recovery.issue_factor(name, 'login'))
                        with store.connect() as db:
                            log_activity(db, name, 'login')
                        with auth.lock:
                            token = auth._new_session(time.time(), name)
                    self.send(200, {'username': name}, headers={'Set-Cookie': f'budget_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={auth.SESSION_SECONDS}'})
                    recovery.notify_login(name)
                    return
                if path == '/api/register':
                    status, token, name = auth.register(payload)
                    if status != 201:
                        return self.send(status, {'error': 'Too many attempts. Try again in 60 seconds.'})
                    with store.connect() as db:
                        log_activity(db, name, 'register')
                    return self.send(201, {'username': name}, headers={'Set-Cookie': f'budget_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={auth.SESSION_SECONDS}'})
                if path == '/api/logout':
                    with store.connect() as db:
                        log_activity(db, self.actor()['username'], 'logout')
                    auth.logout(self.token())
                    return self.send(200, {'ok': True}, headers={'Set-Cookie': 'budget_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0'})
                if path == '/api/members/role':
                    actor = self.actor()
                    role = auth.set_role(actor, payload)
                    with store.connect() as db:
                        log_activity(db, actor['username'], 'role_change', role['username'])
                    return self.send(200, role)
                if path == '/api/transactions/update':
                    return self.send(200, store.update(payload.get('id'), payload, actor=self.actor(), reject_duplicate=True))
                if path == '/api/transactions/delete':
                    tx_id = payload.get('id')
                    if not isinstance(tx_id, int):
                        return self.send(400, {'error': 'Invalid transaction ID.'})
                    store.delete(tx_id, actor=self.actor())
                    return self.send(200, {'ok': True})
                if path in ('/api/limits', '/api/limits/delete'):
                    actor = self.actor()
                    if actor['role'] != 'parent':
                        raise PermissionError('Only Parent can manage members and spending limits.')
                    if path == '/api/limits':
                        return self.send(200, store.set_limit(payload, actor))
                    with recovery.lock:
                        username = auth.username(self.token())
                        if username != actor['username']:
                            return self.send(401, {'error': 'Please sign in to continue.'})
                        recovery.throttle('delete-limit:' + username.casefold(), 5, 60)
                        recovery.verify_current_password(username, payload.get('password'))
                        store.delete_limit(payload.get('category'), actor)
                    return self.send(200, {'ok': True})

                # trash and goals
                if path in ('/api/trash/restore', '/api/trash/purge'):
                    tx_id = payload.get('id')
                    if type(tx_id) is not int:
                        return self.send(400, {'error': 'Invalid transaction ID.'})
                    (store.restore if path.endswith('restore') else store.purge)(tx_id, actor=self.actor())
                    return self.send(200, {'ok': True})
                if path == '/api/trash/empty':
                    return self.send(200, {'ok': True, 'removed': store.empty_trash(actor=self.actor())})
                if path == '/api/goals':
                    return self.send(201, store.add_goal(payload, actor=self.actor()))
                if path == '/api/goals/contribute':
                    return self.send(200, store.contribute_goal(payload, actor=self.actor()))
                if path == '/api/goals/delete':
                    if type(payload.get('id')) is not int:
                        return self.send(400, {'error': 'Invalid goal ID.'})
                    store.delete_goal(payload['id'], actor=self.actor())
                    return self.send(200, {'ok': True})

                transaction = store.add(payload, actor=self.actor(), reject_duplicate=True)
                return self.send(200 if transaction['duplicate'] else 201, transaction)
            except (json.JSONDecodeError, UnicodeDecodeError):
                return self.send(400, {'error': 'Invalid JSON.'})
            except RecoveryError as error:
                return self.send(error.status, {'error': str(error)})
            except PermissionError as error:
                return self.send(403, {'error': str(error)})
            except LookupError as error:
                return self.send(404, {'error': str(error)})
            except UsernameTaken as error:
                return self.send(409, {'error': str(error)})
            except ValidationError as error:
                return self.send(400, {'error': str(error)})
            except sqlite3.Error:
                return self.send(503, {'error': 'Database operation failed. Please try again.'})

    server = ThreadingHTTPServer((host, port), Handler)
    server.admin_app = None if demo else admin_app
    server.base_environ = {
        'SERVER_NAME': host,
        'SERVER_PORT': str(server.server_port),
        'GATEWAY_INTERFACE': 'CGI/1.1',
        'SCRIPT_NAME': '',
    }
    server.auth = auth
    server.recovery = recovery
    server.bot = bot
    server.demo = demo
    server.allowed_hosts = {
        f'127.0.0.1:{server.server_port}',
        f'localhost:{server.server_port}',
        *allowed_hosts,
    }
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--demo', action='store_true', help='Serve seeded sample data as a public read-only demo')
    parser.add_argument('--set-password', action='store_true', help='Set the family account password interactively and exit; stop the server first')
    parser.add_argument('--seed', action='store_true', help='Load demo records only when the database is empty')
    args = parser.parse_args()
    if not args.demo:
        load_env(ROOT / '.env')
    db_path = args.db or ROOT / 'data' / ('demo.sqlite3' if args.demo else 'budget.sqlite3')
    if args.demo and db_path.resolve() == (ROOT / 'data' / 'budget.sqlite3').resolve():
        parser.error('--demo cannot use the family budget database.')
    if args.demo and args.set_password:
        parser.error('--set-password is unavailable in read-only demo mode.')
    store = BudgetStore(db_path)
    if args.set_password:
        from getpass import getpass
        print(PASSWORD_REQUIREMENTS)
        password = getpass('New password: ')
        if password != getpass('Repeat password: '):
            parser.error('Passwords do not match.')
        try:
            Auth(store).change_password(password)
        except ValidationError as error:
            parser.error(str(error))
        print('Password updated. Start the server again.')
        return
    if args.seed or args.demo:
        try:
            seeded = store.seed()
        except ValidationError as error:
            parser.error(str(error))
        print('Demo records loaded.' if seeded else 'Records already exist; demo data was not added again.', flush=True)
    render_hostname = os.environ.get('RENDER_EXTERNAL_HOSTNAME', '')
    try:
        admin_app = build_admin(db_path) if not args.demo and args.host == '127.0.0.1' else None
    except ImportError as error:
        parser.error(f'Install the admin dependencies with python3 -m pip install -r requirements.txt ({error}).')
    server = make_server(
        db_path,
        args.port,
        demo=args.demo,
        host=args.host,
        admin_app=admin_app,
        allowed_hosts=(render_hostname,) if render_hostname else (),
    )
    if render_hostname:
        print(f'Family Budget Tracker → https://{render_hostname}', flush=True)
    else:
        print(f'Family Budget Tracker → http://127.0.0.1:{server.server_port}', flush=True)
    print(f'Database: {db_path.resolve()} | Stop: Ctrl+C', flush=True)
    if args.demo:
        print('Read-only demo mode enabled; changes, accounts, and Telegram recovery are disabled.', flush=True)
    elif server.bot.enabled:
        threading.Thread(target=server.bot.run, args=(server.recovery,), daemon=True).start()
        print('Telegram recovery bot enabled.', flush=True)
    else:
        print('Telegram recovery disabled: set TELEGRAM_BOT_TOKEN in .env.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.bot.stop.set()
        server.server_close()


if __name__ == '__main__':
    main()
