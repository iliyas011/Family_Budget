"""Family competitions and rewards using the existing household database."""
from datetime import date, datetime, timedelta
from fractions import Fraction
from zoneinfo import ZoneInfo

ALMATY = ZoneInfo('Asia/Almaty')
MONEY_CAP = 100_000_000_000


def local_today():
    return datetime.now(ALMATY).date()


def log_activity(db, actor, action, subject=None):
    db.execute('INSERT INTO activity (actor, action, subject) VALUES (?, ?, ?)',
               (actor, action, None if subject is None else str(subject)))


def award(db, owner, reason, source, points):
    db.execute('INSERT OR IGNORE INTO xp_awards VALUES (?, ?, ?, ?)',
               (owner, reason, source, points))


class FamilyPlay:
    def __init__(self, store, auth, categories, validation_error):
        self.store = store
        self.auth = auth
        self.categories = categories
        self.invalid = validation_error

    def save_limit(self, payload, actor):
        limit = self.store.parse_money(payload.get('limit'))
        month = local_today().strftime('%Y-%m')
        with self.store.connect() as db:
            result = db.execute('INSERT OR IGNORE INTO personal_limits VALUES (?, ?, ?)',
                                (actor['username'], month, limit))
            if not result.rowcount:
                raise self.invalid('Личный лимит на этот месяц уже установлен.')
            log_activity(db, actor['username'], 'personal_limit', month)
        return {'ok': True}

    def create(self, payload, actor):
        if actor['role'] != 'parent':
            raise PermissionError('Создавать челленджи может только Parent.')
        name, kind, period = (payload.get(key) for key in ('name', 'kind', 'period'))
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
            raise self.invalid('Введите название до 60 символов.')
        if kind not in ('avoid', 'reduce', 'quest') or period not in ('week', 'month'):
            raise self.invalid('Выберите тип и срок челленджа.')
        try:
            value = payload.get('start_date', '')
            start = date.fromisoformat(value)
            today = local_today()
            if start.isoformat() != value or not today <= start <= today + timedelta(days=365):
                raise ValueError()
        except (TypeError, ValueError):
            raise self.invalid('Выберите дату старта в пределах ближайшего года.') from None
        if period == 'week':
            end = start + timedelta(days=7)
            baseline = start - timedelta(days=7)
        else:
            if start.day != 1:
                raise self.invalid('Месячный челлендж начинается первого числа.')
            end = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
            baseline = (start - timedelta(days=1)).replace(day=1)
        category = keyword = None
        target = 0
        if kind == 'quest':
            target = self.store.parse_money(payload.get('target'))
        else:
            category = payload.get('category')
            keyword = payload.get('keyword', '')
            if category not in self.categories or not isinstance(keyword, str) or len(keyword.strip()) > 60:
                raise self.invalid('Выберите категорию и укажите до 60 символов для фильтра.')
            keyword = keyword.strip().casefold()
            if kind == 'reduce':
                target = payload.get('percent')
                if type(target) is not int or not 1 <= target <= 100:
                    raise self.invalid('Введите процент снижения от 1 до 100.')
        members = self.auth.members(actor)
        with self.store.connect() as db:
            cursor = db.execute(
                '''INSERT INTO challenges (name, kind, start_date, end_date, baseline_start, category, keyword, target)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                (name.strip(), kind, start.isoformat(), end.isoformat(), baseline.isoformat(), category, keyword, target),
            )
            challenge_id = cursor.lastrowid
            db.executemany('INSERT INTO challenge_members (challenge_id, owner) VALUES (?, ?)',
                           [(challenge_id, member['username']) for member in members])
            log_activity(db, actor['username'], 'challenge_create', challenge_id)
        return {'id': challenge_id}

    def contribute(self, payload, actor):
        challenge_id = self.store.checked_id(payload.get('id'))
        amount = self.store.parse_money(payload.get('amount'))
        owner = actor['username']
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            challenge = db.execute("SELECT * FROM challenges WHERE id=? AND kind='quest'", (challenge_id,)).fetchone()
            if not challenge:
                raise LookupError('Квест не найден.')
            today = local_today().isoformat()
            if not challenge['start_date'] <= today < challenge['end_date']:
                raise self.invalid('Вносы доступны во время квеста.')
            members = db.execute('SELECT owner, saved_minor FROM challenge_members WHERE challenge_id=?',
                                 (challenge_id,)).fetchall()
            balances = {row['owner']: row['saved_minor'] for row in members}
            if owner not in balances:
                raise PermissionError('Вы не входите в состав участников этого квеста.')
            total = sum(balances.values())
            if all(balances.values()) and total >= challenge['target']:
                raise self.invalid('Квест уже выполнен.')
            if total + amount > MONEY_CAP:
                raise self.invalid('Сумма взносов не может превышать 1 000 000 000 ₸.')
            if total + amount + sum(not value for name, value in balances.items() if name != owner) > MONEY_CAP:
                raise self.invalid('Оставьте место для минимального взноса остальных участников.')
            db.execute('UPDATE challenge_members SET saved_minor=saved_minor+? WHERE challenge_id=? AND owner=?',
                       (amount, challenge_id, owner))
            balances[owner] += amount
            if all(balances.values()) and total + amount >= challenge['target']:
                for member in balances:
                    award(db, member, 'quest', challenge_id, 150)
            log_activity(db, owner, 'quest_contribute', challenge_id)
        return {'ok': True}

    @staticmethod
    def expenses(db, challenge, start, end, cutoff):
        rows = db.execute(
            '''SELECT t.amount_minor, t.note, c.description FROM transactions t
               JOIN challenge_members m ON m.owner=t.owner AND m.challenge_id=?
               LEFT JOIN category c ON c.transaction_id=t.id
               WHERE t.deleted_at IS NULL AND t.kind='expense' AND t.category=?
                 AND t.date>=? AND t.date<? AND t.date<=?''',
            (challenge['id'], challenge['category'], start, end, cutoff),
        )
        keyword = challenge['keyword']
        return sum(row['amount_minor'] for row in rows
                   if not keyword or any(keyword in value.casefold() for value in (row['note'], row['description'] or '')))

    def challenge_status(self, db, challenge, today, owner):
        result = dict(challenge)
        start, end = result['start_date'], result['end_date']
        result['phase'] = 'upcoming' if today < start else 'active' if today < end else 'ended'
        result['last_date'] = (date.fromisoformat(end) - timedelta(days=1)).isoformat()
        if result['kind'] == 'quest':
            members = db.execute('SELECT owner, saved_minor FROM challenge_members WHERE challenge_id=? ORDER BY owner',
                                 (result['id'],)).fetchall()
            result['members'] = [{'name': row['owner'], 'contributed': bool(row['saved_minor'])} for row in members]
            all_paid = all(member['contributed'] for member in result['members'])
            total = sum(row['saved_minor'] for row in members)
            result['progress_minor'] = min(total, result['target']) if all_paid else 0
            result['met'] = all_paid and total >= result['target']
            result['can_contribute'] = (result['phase'] == 'active' and not result['met']
                                        and any(row['owner'] == owner for row in members))
        else:
            spent = self.expenses(db, challenge, start, end, today)
            result['spent_minor'] = spent
            result['baseline_minor'] = None
            if result['kind'] == 'avoid':
                result['met'] = spent == 0
            else:
                baseline = self.expenses(db, challenge, result['baseline_start'], start, today)
                result['baseline_minor'] = baseline
                result['met'] = None if not baseline else spent * 100 <= baseline * (100 - result['target'])
        return result

    def dashboard(self, owner, month=None):
        today = local_today().isoformat()
        current_month = today[:7]
        month = current_month if month is None else month
        try:
            parsed = date.fromisoformat(month + '-01')
            if parsed.isoformat()[:7] != month or month > current_month:
                raise ValueError()
        except (TypeError, ValueError):
            raise self.invalid('Выберите текущий или прошедший месяц.') from None
        with self.store.connect() as db:
            db.execute('BEGIN')
            rankings = db.execute(
                '''SELECT p.owner, p.limit_minor, COALESCE(SUM(t.amount_minor), 0) AS spent
                   FROM personal_limits p LEFT JOIN transactions t ON t.owner=p.owner AND t.kind='expense'
                     AND t.deleted_at IS NULL AND substr(t.date, 1, 7)=p.month AND t.date<=?
                   WHERE p.month=? GROUP BY p.owner, p.limit_minor''', (today, month),
            ).fetchall()
            ranked = [(Fraction(row['limit_minor'] - row['spent'], row['limit_minor']), row['owner']) for row in rankings]
            ranked.sort(key=lambda row: (-row[0], row[1].casefold()))
            leaderboard = [{'name': name, 'percent': float(round(percent * 100, 2))} for percent, name in ranked]
            personal_limit = db.execute('SELECT limit_minor FROM personal_limits WHERE owner=? AND month=?',
                                        (owner, current_month)).fetchone()
            rewards = dict(db.execute(
                '''SELECT a.reason, SUM(a.xp) FROM xp_awards a
                   LEFT JOIN transactions t ON a.reason='expense' AND a.source_id=t.id
                   WHERE a.owner=? AND (a.reason!='expense' OR (t.kind='expense' AND t.deleted_at IS NULL))
                   GROUP BY a.reason''', (owner,),
            ))
            positive_months = db.execute(
                '''SELECT COUNT(*) FROM (SELECT 1 FROM transactions WHERE owner=?
                   AND deleted_at IS NULL AND date<? GROUP BY substr(date, 1, 7)
                   HAVING SUM(CASE kind WHEN 'income' THEN amount_minor ELSE -amount_minor END)>0)''',
                (owner, current_month + '-01'),
            ).fetchone()[0]
            rewards['month'] = positive_months * 100
            challenges = [self.challenge_status(db, row, today, owner)
                          for row in db.execute('SELECT * FROM challenges ORDER BY id DESC')]
        xp = sum(rewards.values())
        level = 1 + xp // 200
        rank = 'Новичок' if level < 3 else 'Планировщик' if level < 6 else 'Мастер бюджета'
        return {'today': today, 'current_month': current_month, 'month': month,
                'personal_limit_minor': personal_limit[0] if personal_limit else None,
                'leaderboard': leaderboard, 'challenges': challenges, 'xp': xp,
                'rewards': rewards, 'level': level, 'rank': rank}
