"""BudgetTracker activity and management in Django Admin."""
import sqlite3
from contextlib import closing
from datetime import datetime
from decimal import Decimal

from django.contrib.admin import AdminSite
from django.contrib import messages
from django.contrib.admin.forms import AdminAuthenticationForm
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_safe

from budget_validation import ValidationError as BudgetValidationError
from .forms import MEMBER_STATES, MemberForm, TransactionForm

ACTIONS = {
    'login': 'Вход', 'logout': 'Выход', 'register': 'Регистрация',
    'transaction_create': 'Добавление операции', 'transaction_update': 'Изменение операции',
    'transaction_delete': 'Удаление операции', 'transaction_restore': 'Восстановление операции',
    'transaction_purge': 'Удаление навсегда', 'trash_empty': 'Очистка корзины',
    'goal_create': 'Создание цели', 'goal_contribute': 'Пополнение цели', 'goal_delete': 'Удаление цели',
    'member_block': 'Блокировка участника', 'member_enable': 'Активация участника',
    'member_remove': 'Удаление участника', 'role_change': 'Изменение роли', 'category_limit_set': 'Лимит категории',
    'category_limit_delete': 'Удаление лимита категории', 'personal_limit': 'Личный лимит',
    'challenge_create': 'Создание челленджа', 'quest_contribute': 'Взнос в квест',
}


def read_db(path):
    db = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    return closing(db)


def local_stamp(stamp):
    return timezone.localtime(datetime.fromisoformat(stamp.replace('Z', '+00:00'))) if stamp else None


class BudgetAdminLogin(AdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_superuser:
            raise ValidationError(self.error_messages['invalid_login'], code='invalid_login',
                                  params={'username': self.username_field.verbose_name})


class BudgetAdmin(AdminSite):
    login_form = BudgetAdminLogin
    site_header = 'Family Budget · Администрирование'
    site_title = 'Family Budget Admin'

    def has_permission(self, request):
        return super().has_permission(request) and request.user.is_superuser

    def get_urls(self):
        list_view = lambda view: self.admin_view(require_safe(view))
        edit_view = lambda view: self.admin_view(require_http_methods(['GET', 'HEAD', 'POST'])(view))
        return [
            path('members/', list_view(self.member_list), name='budget_members'),
            path('members/<int:member_id>/', edit_view(self.member_change), name='budget_member_change'),
            path('transactions/', list_view(self.transaction_list), name='budget_transactions'),
            path('transactions/<int:transaction_id>/', edit_view(self.transaction_change), name='budget_transaction_change'),
            path('transactions/<int:transaction_id>/trash/', edit_view(self.transaction_trash), name='budget_transaction_trash'),
        ] + super().get_urls()

    def render(self, request, template, title, **context):
        request.current_app = self.name
        return TemplateResponse(request, 'admin/' + template + '.html', {
            **self.each_context(request), 'title': title, **context,
        })

    @staticmethod
    def audit_name(request):
        return f'Django: {request.user.get_username()}'

    def member_list(self, request):
        auth = request.META['budget.auth']
        with auth.store.connect() as db:
            built_in = db.execute('SELECT username FROM account WHERE id=1').fetchone()['username']
        with auth.users.connect() as db:
            labels = dict(MEMBER_STATES)
            members = [dict(row, state_label=labels[row['account_state']]) for row in db.execute(
                'SELECT id, username, role, account_state FROM users ORDER BY username COLLATE NOCASE')]
        return self.render(request, 'budget_members', 'Участники семьи', built_in=built_in, members=members)

    def member_change(self, request, member_id):
        auth = request.META['budget.auth']
        with auth.users.connect() as db:
            member = db.execute('SELECT username, role, account_state FROM users WHERE id=?', (member_id,)).fetchone()
        if member is None:
            raise Http404
        form = MemberForm(request.POST if request.method == 'POST' else None, initial=dict(member))
        if form.is_valid():
            role, state = form.cleaned_data['role'], form.cleaned_data['account_state']
            recovery = request.META['budget.recovery']
            try:
                with recovery.lock:
                    name = auth.admin_update_member(member_id, role, state, self.audit_name(request))
                    if state != 'active':
                        for pending in (recovery.codes, recovery.links, recovery.factors):
                            for key, event in list(pending.items()):
                                if event['username'] == name:
                                    del pending[key]
            except LookupError as error:
                raise Http404 from error
            messages.success(request, 'Изменения сохранены.')
            return redirect('admin:budget_members')
        return self.render(request, 'budget_change', 'Управление участником',
                           back='admin:budget_members', subject=member['username'], form=form, member=True)

    def transaction_list(self, request):
        store = request.META['budget.auth'].store
        trashed = request.GET.get('trash') == '1'
        condition = 'IS NOT NULL' if trashed else 'IS NULL'
        with store.connect() as db:
            db.execute('BEGIN')
            count = db.execute(f'SELECT COUNT(*) FROM transactions WHERE deleted_at {condition}').fetchone()[0]
            page = Paginator(range(count), 30).get_page(request.GET.get('page'))
            rows = [dict(row, amount=f"{Decimal(row['amount_minor']) / 100:.2f}") for row in db.execute(
                f'''SELECT id, owner, kind, category, date, amount_minor FROM transactions WHERE deleted_at {condition}
                    ORDER BY date DESC, id DESC LIMIT ? OFFSET ?''', (30, (page.number - 1) * 30))]
        return self.render(request, 'budget_transactions', 'Операции и корзина', rows=rows, page=page, trashed=trashed)

    def transaction_change(self, request, transaction_id):
        store = request.META['budget.auth'].store
        with store.connect() as db:
            row = db.execute(
                '''SELECT t.*, c.description AS category_description FROM transactions t
                   LEFT JOIN category c ON c.transaction_id=t.id WHERE t.id=? AND t.deleted_at IS NULL''',
                (transaction_id,),
            ).fetchone()
        if row is None:
            raise Http404
        initial = dict(row, amount=f"{Decimal(row['amount_minor']) / 100:.2f}")
        form = TransactionForm(request.POST if request.method == 'POST' else None, initial=initial)
        if form.is_valid():
            payload = dict(form.cleaned_data, date=form.cleaned_data['date'].isoformat())
            actor = {'username': self.audit_name(request), 'role': 'parent'}
            try:
                store.update(transaction_id, payload, actor=actor)
            except BudgetValidationError as error:
                form.add_error(None, str(error))
            except LookupError as error:
                raise Http404 from error
            else:
                messages.success(request, 'Операция изменена.')
                return redirect('admin:budget_transactions')
        return self.render(request, 'budget_change', 'Изменение операции',
                           back='admin:budget_transactions', subject=f"№ {transaction_id} · {row['owner']}", form=form)

    def transaction_trash(self, request, transaction_id):
        store = request.META['budget.auth'].store
        restore = request.GET.get('restore') == '1'
        with store.connect() as db:
            row = db.execute('SELECT owner, deleted_at FROM transactions WHERE id=?', (transaction_id,)).fetchone()
        if row is None or (row['deleted_at'] is not None) != restore:
            raise Http404
        error_message = None
        if request.method == 'POST':
            actor = {'username': self.audit_name(request), 'role': 'parent'}
            try:
                (store.restore if restore else store.delete)(transaction_id, actor)
            except LookupError as error:
                raise Http404 from error
            except BudgetValidationError as error:
                error_message = str(error)
            else:
                messages.success(request, 'Операция восстановлена.' if restore else 'Операция перемещена в корзину.')
                return redirect('admin:budget_transactions')
        title = 'Восстановить операцию' if restore else 'Переместить операцию в корзину'
        return self.render(request, 'budget_change', title, back='admin:budget_transactions',
                           subject=f"№ {transaction_id} · {row['owner']}", confirm=title, error_message=error_message)

    def index(self, request, extra_context=None):
        auth = request.META['budget.auth']
        actor = request.GET.get('actor', '')
        action = request.GET.get('action', '')
        clauses, params = [], []
        if actor:
            clauses.append('actor = ?')
            params.append(actor)
        if action:
            clauses.append('action = ?')
            params.append(action)
        where = ' WHERE ' + ' AND '.join(clauses) if clauses else ''
        with read_db(auth.users.path.resolve()) as users, read_db(auth.store.path.resolve()) as budget:
            parent = budget.execute('SELECT username FROM account WHERE id=1').fetchone()['username']
            members = [(parent, 'parent')] + [tuple(row) for row in users.execute(
                "SELECT username, role FROM users WHERE account_state != 'removed' ORDER BY username")]
            counts = dict(budget.execute('SELECT kind, COUNT(*) FROM transactions WHERE deleted_at IS NULL GROUP BY kind'))
            totals = dict(budget.execute('SELECT action, COUNT(*) FROM activity GROUP BY action'))
            logins = {row['actor']: (row['n'], local_stamp(row['latest'])) for row in budget.execute(
                "SELECT actor, COUNT(*) AS n, MAX(created_at) AS latest FROM activity WHERE action='login' GROUP BY actor"
            )}
            count = budget.execute('SELECT COUNT(*) FROM activity' + where, params).fetchone()[0]
            page = Paginator(range(count), 30).get_page(request.GET.get('page'))
            events = [dict(row, label=ACTIONS.get(row['action'], row['action']), timestamp=local_stamp(row['created_at']))
                      for row in budget.execute('SELECT * FROM activity' + where + ' ORDER BY id DESC LIMIT ? OFFSET ?',
                                                (*params, 30, (page.number - 1) * 30))]
        request.current_app = self.name
        return TemplateResponse(request, 'admin/budget_dashboard.html', {
            **self.each_context(request),
            'title': 'Статистика и журнал действий',
            'subtitle': None,
            'members': [{'name': name, 'role': role, 'count': logins.get(name, (0, None))[0],
                         'last_login': logins.get(name, (0, None))[1]} for name, role in members],
            'counts': counts,
            'totals': totals,
            'events': events,
            'page': page,
            'actions': ACTIONS,
            'selected_actor': actor,
            'selected_action': action,
            'audit_actors': sorted(set(logins) | {row['actor'] for row in events} | {name for name, _ in members}
                                   | {self.audit_name(request)}, key=str.casefold),
        })


site = BudgetAdmin(name='admin')
urlpatterns = [path('admin/', site.urls)]
