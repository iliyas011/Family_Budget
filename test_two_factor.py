import re
import time
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from test_recovery import HandlerTests

class TwoFactorTests(unittest.TestCase):
    call = HandlerTests.call
    def setUp(self):
        HandlerTests.setUp(self)
        reg = self.call('/api/register', {'username':'Alice','phone':'+7 777 123 45 67','password':'Old-pass123!','password_repeat':'Old-pass123!'})
        self.cookie = reg['headers']['Set-Cookie'].split(';')[0]
        with self.server.auth.users.connect() as db:
            db.execute("INSERT INTO telegram_accounts(username,chat_id) VALUES ('Alice','123')")

    def code(self):
        return re.search(r': ([0-9]{6})', self.server.bot.messages[-1][1]).group(1)

    def clear_rate(self):
        self.server.recovery.limits.clear()

    def setting(self, enabled):
        self.clear_rate()
        r = self.call('/api/2fa/request', {'password':'Old-pass123!','enabled':enabled}, self.cookie)
        self.assertEqual(r['status'],200)
        r = self.call('/api/2fa/confirm', {'challenge':r['data']['challenge'],'code':self.code(),'enabled':enabled}, self.cookie)
        self.assertEqual(r['status'],200)
        self.clear_rate()

    def login(self):
        return self.call('/api/login', {'username':'Alice','phone':'+7 777 123 45 67','password':'Old-pass123!'})

    def test_enable_login_replay_disable(self):
        self.assertIn('Set-Cookie',self.login()['headers'])
        self.setting(True)
        r = self.login()
        self.assertNotIn('Set-Cookie',r['headers'])
        self.assertEqual(self.call('/api/session')['status'],401)
        p = {'challenge':r['data']['challenge'],'code':self.code()}
        verified = self.call('/api/login/verify',p)
        self.assertIn('Set-Cookie',verified['headers'])
        self.assertEqual(self.call('/api/login/verify',p)['status'],400)
        self.assertEqual(self.call('/api/telegram/link', {'password':'Old-pass123!'},self.cookie)['status'],400)
        self.setting(False)
        self.assertIn('Set-Cookie',self.login()['headers'])

    def test_unlink_requires_password_and_invalidates_pending_telegram_actions(self):
        path = '/api/telegram/unlink'
        password = {'password': 'Old-pass123!'}
        self.assertEqual(self.call(path, password)['status'], 401)
        self.assertEqual(self.call(path, {'password': 'wrong'}, self.cookie)['status'], 400)
        self.setting(True)
        self.assertEqual(self.call(path, password, self.cookie)['status'], 400)
        self.assertTrue(self.server.recovery.status('Alice')['two_factor'])
        self.setting(False)

        recovery = self.call('/api/password/request', {'username': 'Alice'})['data']
        code = re.search(r': ([0-9]{4})', self.server.bot.messages[-1][1]).group(1)
        link = self.call('/api/telegram/link', password, self.cookie)['data']['url']
        link_token = parse_qs(urlsplit(link).query)['start'][0].removeprefix('link_')
        self.server.bot.enabled = False
        result = self.call(path, password, self.cookie)
        self.assertEqual(result['status'], 200)
        self.assertFalse(result['data']['linked'])
        self.assertFalse(result['data']['two_factor'])
        self.server.bot.enabled = True

        self.assertIn('истекла', self.server.recovery.bind(link_token, '123'))
        reset = {'challenge': recovery['challenge'], 'code': code,
                 'password': 'New-pass123!', 'password_repeat': 'New-pass123!'}
        self.assertEqual(self.call('/api/password/reset', reset)['status'], 400)
        self.assertFalse(self.call('/api/telegram', cookie=self.cookie)['data']['linked'])
        self.server.bot.messages.clear()
        self.assertIn('Set-Cookie', self.login()['headers'])
        self.assertEqual(self.server.bot.messages, [])

    def test_sign_in_alert_only_after_successful_login(self):
        self.assertEqual(self.call('/api/login', {'username': 'Alice', 'password': 'wrong'})['status'], 401)
        self.assertEqual(self.server.bot.messages, [])
        self.assertIn('Set-Cookie', self.login()['headers'])
        chat, message = self.server.bot.messages.pop()
        self.assertEqual(chat, '123')
        self.assertIn('Someone signed in to your Family Budget account (Alice).', message)
        self.assertIn('UTC', message)
        with patch.object(self.server.bot, 'send', side_effect=OSError):
            self.assertIn('Set-Cookie', self.login()['headers'])

        self.setting(True)
        self.server.bot.messages.clear()
        challenge = self.login()['data']['challenge']
        self.assertEqual(len(self.server.bot.messages), 1)
        login_code = self.code()
        wrong_code = '000000' if login_code != '000000' else '111111'
        self.assertEqual(self.call('/api/login/verify', {'challenge': challenge, 'code': wrong_code})['status'], 400)
        self.assertEqual(len(self.server.bot.messages), 1)
        self.assertEqual(self.call('/api/login/verify', {'challenge': challenge, 'code': login_code})['status'], 200)
        self.assertEqual(len(self.server.bot.messages), 2)
        self.assertIn('Someone signed in', self.server.bot.messages[-1][1])

    def test_attempt_limit_expiry_and_outage(self):
        self.setting(True)
        r=self.login(); p={'challenge':r['data']['challenge'],'code':self.code()}
        for _ in range(5):
            self.assertEqual(self.call('/api/login/verify',dict(p,code='invalid'))['status'],400)
        self.assertEqual(self.call('/api/login/verify',p)['status'],400)
        self.clear_rate(); r=self.login(); p={'challenge':r['data']['challenge'],'code':self.code()}
        for item in self.server.recovery.factors.values(): item['expires']=time.time()-1
        self.assertEqual(self.call('/api/login/verify',p)['status'],400)
        self.clear_rate(); self.server.bot.enabled=False
        r=self.login(); self.assertEqual(r['status'],503); self.assertNotIn('Set-Cookie',r['headers'])

    def test_settings_require_password_code_and_correct_purpose(self):
        self.assertEqual(self.call('/api/2fa/request',{'enabled':True,'password':'wrong'},self.cookie)['status'],401)
        r=self.call('/api/2fa/request',{'enabled':True,'password':'Old-pass123!'},self.cookie)
        p={'challenge':r['data']['challenge'],'code':self.code()}
        self.assertEqual(self.call('/api/login/verify',p)['status'],400)
        self.assertEqual(self.call('/api/2fa/confirm',dict(p,enabled=False),self.cookie)['status'],400)
        self.assertFalse(self.server.recovery.status('Alice')['two_factor'])
        self.assertEqual(self.call('/api/2fa/confirm',dict(p,enabled=True),self.cookie)['status'],200)
        from recovery import Recovery
        self.assertTrue(Recovery(self.server.auth,self.server.bot).status('Alice')['two_factor'])
