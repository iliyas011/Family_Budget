"""Telegram account binding and one-time password recovery; standard library only."""
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import threading
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone

from password_policy import PASSWORD_REQUIREMENTS, valid_password


class RecoveryError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def load_env(path):
    import os
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                if key in ('TELEGRAM_BOT_TOKEN', 'TELEGRAM_BOT_USERNAME'):
                    os.environ.setdefault(key, value.strip().strip('"').strip("'"))


class TelegramBot:
    def __init__(self, token='', username=''):
        self.token = token
        self.username = username.lstrip('@')
        self.enabled = bool(token)
        self.stop = threading.Event()

    def api(self, method, **payload):
        request = urllib.request.Request(
            'https://api.telegram.org/bot' + self.token + '/' + method,
            data=json.dumps(payload).encode(),
            headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)
        if not data.get('ok'):
            raise RuntimeError('Telegram request failed')
        return data['result']

    def send(self, chat_id, text):
        self.api('sendMessage', chat_id=chat_id, text=text)

    def handle(self, update, recovery):
        message = update.get('message', {})
        chat = message.get('chat', {})
        if chat.get('type') != 'private':
            return
        text = message.get('text', '')
        if not isinstance(text, str):
            return
        parts = text.split()
        if len(parts) == 2 and parts[0] == '/start' and parts[1].startswith('link_'):
            reply = recovery.bind(parts[1][5:], str(chat['id']))
        else:
            reply = ('Привяжите Telegram из своего аккаунта на сайте: введите текущий пароль, '
                     'откройте ссылку и нажмите Start. Для восстановления нажмите «Забыли пароль?» на сайте. '
                     'Поддержка: обратитесь к владельцу сайта.')
        self.send(chat['id'], reply)

    def run(self, recovery):
        offset = 0
        try:
            info = self.api('getMe')
            self.username = info['username']
        except Exception:
            print('Telegram bot unavailable: check token and internet connection.', flush=True)
            return
        while not self.stop.is_set():
            try:
                updates = self.api('getUpdates', offset=offset, timeout=20,
                                   allowed_updates=['message'])
                for update in updates:
                    self.handle(update, recovery)
                    offset = update['update_id'] + 1
            except Exception:
                # Never print exception objects: their URL can contain the bot token.
                print('Telegram connection unavailable; retrying.', flush=True)
                self.stop.wait(5)


class Recovery:
    TTL = 300
    MAX_ATTEMPTS = 5

    def __init__(self, auth, bot):
        self.auth = auth
        self.bot = bot
        self.lock = threading.RLock()
        self.key = secrets.token_bytes(32)
        self.links = {}
        self.codes = {}
        self.factors = {}
        self.limits = defaultdict(list)
        with auth.users.connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS telegram_accounts (
                username TEXT PRIMARY KEY COLLATE NOCASE,
                chat_id TEXT NOT NULL UNIQUE)''')
            if 'two_factor' not in [r[1] for r in db.execute('PRAGMA table_info(telegram_accounts)')]:
                db.execute('ALTER TABLE telegram_accounts ADD COLUMN two_factor INTEGER NOT NULL DEFAULT 0')

    def digest(self, value):
        return hmac.new(self.key, value.encode(), hashlib.sha256).hexdigest()

      def require_bot(self):
        if not self.bot.enabled:
            raise RecoveryError('Telegram-бот ещё не настроен владельцем сайта.', 503)
        if not self.bot.username:
            raise RecoveryError('Бот ещё подключается. Повторите через несколько секунд.', 503)


    def account(self, username):
        if not isinstance(username, str) or not 1 <= len(username.strip()) <= 80:
            raise RecoveryError('Введите логин.')
        username = username.strip()
        with self.auth.store.connect() as db:
            row = db.execute('SELECT * FROM account WHERE username = ? COLLATE NOCASE', (username,)).fetchone()
        return row or self.auth.users.find_identity(username)

    def throttle(self, key, count, seconds):
        now = time.time()
        # Remove idle entries so random usernames cannot grow memory indefinitely.
        self.limits = defaultdict(list, {k: [t for t in v if now-t < 900]
                                        for k, v in self.limits.items() if any(now-t < 900 for t in v)})
        stamps = [t for t in self.limits[key] if now-t < seconds]
        if len(stamps) >= count:
            raise RecoveryError('Слишком много попыток. Попробуйте позже.', 429)
        stamps.append(now)
        self.limits[key] = stamps

    def cleanup(self):
        now = time.time()
        self.factors = {k: v for k, v in self.factors.items() if v['expires'] > now}
        self.links = {k: v for k, v in self.links.items() if v['expires'] > now}
        self.codes = {k: v for k, v in self.codes.items() if v['expires'] > now}

      def status(self, username):
        with self.auth.users.connect() as db:
            linked = db.execute('SELECT two_factor FROM telegram_accounts WHERE username=?', (username,)).fetchone()
        return {'enabled': self.bot.enabled and bool(self.bot.username), 'linked': bool(linked), 'two_factor': bool(linked and linked['two_factor'])}


    def notify_login(self, username):
        if not self.bot.enabled:
            return
        try:
            with self.auth.users.connect() as db:
                chat = db.execute('SELECT chat_id FROM telegram_accounts WHERE username=?', (username,)).fetchone()
            if chat:
                timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
                self.bot.send(chat['chat_id'],
                              f'Someone signed in to your Family Budget account ({username}).\n'
                              f'Time: {timestamp}\n'
                              'If this was not you, reset your password immediately.')
        except Exception:
            # Delivery is best-effort. Exception details may contain the bot token.
            print('Could not send Telegram sign-in notification.', flush=True)

     def link(self, username, password):
        self.require_bot()
        with self.lock:
            self.cleanup()
            if self.status(username)['two_factor']:
                raise RecoveryError('Сначала отключите 2FA, подтвердив код из Telegram.')
            self.throttle('link:' + username.casefold(), 5, 300)
            row = self.account(username)
            if not isinstance(password, str) or len(password) > 128 or not row:
                raise RecoveryError('Введите текущий пароль.', 401)
            hashed = self.auth.hash_password(password, row['salt'])
            if not hmac.compare_digest(hashed, row['password_hash']):
                raise RecoveryError('Неверный текущий пароль.', 401)
            self.links = {k: v for k, v in self.links.items() if v['username'] != row['username']}
            token = secrets.token_urlsafe(24)
            self.links[self.digest(token)] = {'username': row['username'], 'expires': time.time() + self.TTL}
            return {'url': 'https://t.me/' + self.bot.username + '?start=link_' + token}

    def unlink(self, token, password):
        with self.lock:
            username = self.auth.username(token)
            if not username:
                raise RecoveryError('Please sign in to continue.', 401)
            canonical = username.casefold()
            self.throttle('unlink:' + canonical, 5, 60)
            self.verify_current_password(username, password)
            if self.status(username)['two_factor']:
                raise RecoveryError('Turn off 2FA before unlinking Telegram.')
            with self.auth.users.connect() as db:
                db.execute('DELETE FROM telegram_accounts WHERE username=?', (username,))
            for pending in (self.links, self.codes, self.factors):
                for key, item in list(pending.items()):
                    if item['username'].casefold() == canonical:
                        del pending[key]
            return self.status(username)

    def bind(self, token, chat_id):
        with self.lock:
            self.cleanup()
            link = self.links.pop(self.digest(token), None)
            if not link:
                return 'Ссылка недействительна или истекла. Создайте новую на сайте.'
            if self.status(link['username'])['two_factor']:
                return 'Сначала отключите 2FA на сайте.'
            try:
                with self.auth.users.connect() as db:
                    db.execute('''INSERT INTO telegram_accounts(username, chat_id) VALUES (?, ?)
                        ON CONFLICT(username) DO UPDATE SET chat_id=excluded.chat_id''',
                               (link['username'], chat_id))
            except sqlite3.IntegrityError:
                return 'Этот Telegram уже привязан к другому аккаунту.'
            self.codes = {k: v for k, v in self.codes.items() if v['username'] != link['username']}
            return 'Telegram привязан. Теперь здесь можно получать коды восстановления пароля.'

    def request(self, payload, client):
        self.require_bot()
        with self.lock:
            self.cleanup()
            self.throttle('request-ip:' + client, 10, 900)
            username = payload.get('username')
            row = self.account(username)
            canonical = row['username'] if row else username.strip()
            self.throttle('request-user:' + canonical.casefold(), 1, 60)
            challenge = secrets.token_urlsafe(32)
            code = str(secrets.randbelow(10000)).zfill(4)
            with self.auth.users.connect() as db:
                chat = db.execute('SELECT chat_id FROM telegram_accounts WHERE username=?', (canonical,)).fetchone()
            # Invalidate prior codes on resend, even when the send fails.
            self.codes = {k: v for k, v in self.codes.items()
                          if v['username'].casefold() != canonical.casefold()}
            if row and chat:
                try:
                    self.bot.send(chat['chat_id'], 'Код восстановления Family Budget: ' + code +
                                  '\nДействует 5 минут. Никому не сообщайте код.')
                except Exception:
                    raise RecoveryError('Не удалось отправить код. Повторите через минуту.', 503) from None
            expires_at = time.time() + self.TTL
            if row and chat:
                self.codes[self.digest(challenge)] = {
                    'username': canonical, 'hash': self.digest(challenge + ':' + code),
                    'expires': expires_at, 'attempts': 0}
            return {'challenge': challenge, 'expires_in': self.TTL, 'message':
                    'Если аккаунт существует и Telegram привязан, код отправлен в бот. Код действует 5 минут.'}

    def reset(self, payload, client):
        with self.lock:
            self.cleanup()
            self.throttle('reset-ip:' + client, 30, 900)
            challenge, code = payload.get('challenge'), payload.get('code')
            if not isinstance(challenge, str) or len(challenge) > 128 or not isinstance(code, str) or not re.fullmatch(r'[0-9]{4}', code):
                raise RecoveryError('Введите код из четырёх цифр.')
            key = self.digest(challenge)
            item = self.codes.get(key)
            if not item:
                raise RecoveryError('Код неверный или истёк.')
            item['attempts'] += 1
            if not hmac.compare_digest(self.digest(challenge + ':' + code), item['hash']):
                if item['attempts'] >= self.MAX_ATTEMPTS:
                    self.codes.pop(key, None)
                raise RecoveryError('Код неверный или истёк.')
            if item['attempts'] >= self.MAX_ATTEMPTS:
                self.codes.pop(key, None)
            with self.auth.lock:
                self.replace_password(item['username'], self.new_password(payload))

    @staticmethod
    def new_password(payload):
        password = payload.get('password')
        if not valid_password(password):
            raise RecoveryError(PASSWORD_REQUIREMENTS)
        if password != payload.get('password_repeat'):
            raise RecoveryError('Passwords do not match. Please repeat the password.')
        return password

    def verify_current_password(self, username, password):
        row = self.account(username)
        if (not row or not isinstance(password, str) or len(password) > 128
                or not hmac.compare_digest(self.auth.hash_password(password, row['salt']), row['password_hash'])):
            raise RecoveryError('Current password is incorrect.')

    def change_password(self, token, payload):
        with self.lock:
            username = self.auth.username(token)
            if not username:
                raise RecoveryError('Please sign in to continue.', 401)
            self.throttle('change:' + username.casefold(), 5, 60)
            self.verify_current_password(username, payload.get('current_password'))
            with self.auth.lock:
                self.replace_password(username, self.new_password(payload))

    def replace_password(self, username, password):
        # Callers hold the recovery and authentication locks.
        salt = secrets.token_hex(16)
        hashed = self.auth.hash_password(password, salt)
        with self.auth.store.connect() as db:
            updated = db.execute('UPDATE account SET salt=?, password_hash=? WHERE username=? COLLATE NOCASE',
                                 (salt, hashed, username)).rowcount
        if not updated:
            with self.auth.users.connect() as db:
                db.execute('UPDATE users SET salt=?, password_hash=? WHERE username=?', (salt, hashed, username))
        for session_key, name in list(self.auth.session_users.items()):
            if name.casefold() == username.casefold():
                self.auth.sessions.pop(session_key, None)
                self.auth.session_users.pop(session_key, None)
        self.codes = {k: v for k, v in self.codes.items() if v['username'] != username}
        self.links = {k: v for k, v in self.links.items() if v['username'] != username}
        self.factors = {k: v for k, v in self.factors.items() if v['username'] != username}

    def issue_factor(self, username, purpose):
        self.require_bot()
        with self.lock:
            self.cleanup()
            self.throttle('factor:' + username.casefold(), 1, 60)
            with self.auth.users.connect() as db:
                chat = db.execute('SELECT chat_id FROM telegram_accounts WHERE username=?', (username,)).fetchone()
            if not chat:
                raise RecoveryError('Сначала привяжите Telegram.')
            self.factors = {k: v for k, v in self.factors.items() if v['username'].casefold() != username.casefold()}
            challenge = secrets.token_urlsafe(32)
            code = str(secrets.randbelow(1000000)).zfill(6)
            action = {'login': 'входа', 'enable': 'включения 2FA', 'disable': 'отключения 2FA'}[purpose]
            try:
                self.bot.send(chat['chat_id'], 'Код ' + action + ' Family Budget: ' + code + '\nДействует 5 минут. Никому не сообщайте код.')
            except Exception:
                raise RecoveryError('Не удалось отправить код. Повторите через минуту.', 503) from None
            row = self.account(username)
            self.factors[self.digest(challenge)] = dict(username=row['username'], purpose=purpose,
                hash=self.digest(challenge + ':' + code), expires=time.time() + self.TTL,
                attempts=0, password_hash=row['password_hash'])
            return {'two_factor_required': True, 'challenge': challenge}

    def verify_factor(self, payload, purpose, client, username=None):
        with self.lock:
            self.cleanup()
            self.throttle('verify-factor:' + client, 30, 900)
            challenge, code = payload.get('challenge'), payload.get('code')
            if not isinstance(challenge, str) or len(challenge) > 128 or not isinstance(code, str) or len(code) > 128:
                raise RecoveryError('Введите код из Telegram.')
            key = self.digest(challenge)
            item = self.factors.get(key)
            if not item or item['purpose'] != purpose or (username and item['username'].casefold() != username.casefold()):
                raise RecoveryError('Код неверный или истёк. Начните заново.')
            item['attempts'] += 1
            if not hmac.compare_digest(item['hash'], self.digest(challenge + ':' + code)):
                if item['attempts'] >= self.MAX_ATTEMPTS:
                    self.factors.pop(key, None)
                raise RecoveryError('Код неверный или истёк.')
            self.factors.pop(key, None)
            row = self.account(item['username'])
            if not row or row['password_hash'] != item['password_hash']:
                raise RecoveryError('Пароль изменён. Начните заново.')
            return item['username']

    def request_setting(self, username, payload):
        with self.lock:
            self.throttle('setting:' + username.casefold(), 5, 300)
            enabled = payload.get('enabled')
            if not isinstance(enabled, bool):
                raise RecoveryError('Выберите включение или отключение 2FA.')
            row = self.account(username)
            password = payload.get('password')
            if not isinstance(password, str) or len(password) > 128 or not row or not hmac.compare_digest(self.auth.hash_password(password, row['salt']), row['password_hash']):
                raise RecoveryError('Неверный текущий пароль.', 401)
            return self.issue_factor(username, 'enable' if enabled else 'disable')

    def confirm_setting(self, username, payload):
        with self.lock:
            if not isinstance(payload.get('enabled'), bool):
                raise RecoveryError('Выберите включение или отключение 2FA.')
            enabled = payload['enabled']
            self.verify_factor(payload, 'enable' if enabled else 'disable', 'setting:' + username.casefold(), username)
            with self.auth.users.connect() as db:
                db.execute('UPDATE telegram_accounts SET two_factor=? WHERE username=?', (int(enabled), username))
            self.factors = {k: v for k, v in self.factors.items() if v['username'].casefold() != username.casefold()}
            self.links = {k: v for k, v in self.links.items() if v['username'].casefold() != username.casefold()}
            return self.status(username)
