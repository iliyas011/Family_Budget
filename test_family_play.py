import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from app import Auth, BudgetStore, CATEGORIES, UserStore, ValidationError
from family_play import FamilyPlay


class FamilyPlayTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        directory = Path(temp.name)
        self.store = BudgetStore(directory / 'budget.sqlite3')
        users = UserStore(directory / 'users.sqlite3')
        with users.connect() as db:
            db.execute("INSERT INTO users (username, salt, password_hash) VALUES ('Alice', '', '')")
        self.play = FamilyPlay(self.store, Auth(self.store, users), CATEGORIES['expense'], ValidationError)
        self.parent = {'username': 'family', 'role': 'parent'}
        self.child = {'username': 'Alice', 'role': 'child'}
        self.today = date(2026, 11, 10)
        for module in ('family_play', 'app'):
            mock = patch(module + '.local_today', return_value=self.today)
            mock.start()
            self.addCleanup(mock.stop)

    def add(self, actor, amount, day='2026-11-10', kind='expense', note='такси'):
        return self.store.add(dict(kind=kind, category='Көлік' if kind == 'expense' else 'Жалақы',
                                   date=day, amount=amount, note=note), actor)

    def test_quest_stays_at_zero_until_everyone_contributes(self):
        payload = dict(name='Ужин', kind='quest', period='week', start_date='2026-11-10', target='100')
        with self.assertRaises(PermissionError):
            self.play.create(payload, self.child)
        quest = self.play.create(payload, self.parent)
        self.play.contribute(dict(quest, amount='100'), self.parent)
        self.assertEqual(self.play.dashboard('family')['challenges'][0]['progress_minor'], 0)
        self.assertEqual(self.play.dashboard('family')['xp'], 0)
        self.play.contribute(dict(quest, amount='1'), self.child)
        self.assertEqual(self.play.dashboard('Alice')['challenges'][0]['progress_minor'], 10_000)
        self.assertEqual(self.play.dashboard('Alice')['xp'], 150)
        self.assertEqual(self.play.dashboard('family')['xp'], 150)
        with self.assertRaises(ValidationError):
            self.play.contribute(dict(quest, amount='1'), self.child)

    def test_leaderboard_ranks_percent_and_uses_real_expenses(self):
        self.play.save_limit({'limit': '500'}, self.parent)
        self.play.save_limit({'limit': '200'}, self.child)
        with self.assertRaises(ValidationError):
            self.play.save_limit({'limit': '300'}, self.child)
        self.add(self.parent, '200')
        self.add(self.child, '60')
        self.add(self.child, '300', day='2026-11-11')
        data = json.loads(json.dumps(self.play.dashboard('Alice')))
        self.assertEqual(data['leaderboard'], [
            {'name': 'Alice', 'percent': 70}, {'name': 'family', 'percent': 60},
        ])
        self.assertEqual(self.play.dashboard('Alice', '2026-10')['leaderboard'], [])

    def test_xp_follows_transactions_and_awards_each_goal_once(self):
        expense = self.add(self.child, '10')
        self.add(self.child, '10', day='2026-11-09')
        self.add(self.child, '50', day='2026-10-01', kind='income')
        self.add(self.child, '500', kind='income')
        goal = self.store.add_goal({'name': 'Книга', 'target': '2'}, self.child)
        for amount in ('1', '1', '1'):
            self.store.contribute_goal({'id': goal['id'], 'amount': amount}, self.child)
        self.assertEqual(self.play.dashboard('Alice')['xp'], 260)
        self.store.delete(expense['id'], self.child)
        self.assertEqual(self.play.dashboard('Alice')['xp'], 250)
        self.store.restore(expense['id'], self.child)
        self.assertEqual(self.play.dashboard('Alice')['xp'], 260)

    def test_reduce_compares_matching_expenses_in_previous_period(self):
        self.add(self.child, '50', day='2026-11-04')
        self.add(self.child, '100', day='2026-11-04', note='автобус')
        self.add(self.child, '40', note='ТАКСИ')
        self.play.create(dict(name='Меньше такси', kind='reduce', period='week',
                              start_date='2026-11-10', category='Көлік', keyword='такси', percent=20), self.parent)
        challenge = self.play.dashboard('Alice')['challenges'][0]
        self.assertEqual(challenge['baseline_minor'], 5_000)
        self.assertEqual(challenge['spent_minor'], 4_000)
        self.assertTrue(challenge['met'])
