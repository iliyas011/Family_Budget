"""Trash (soft delete / restore) and savings goals."""
import json
import tempfile
import unittest
from pathlib import Path
from test_app import StoreTests, entry
from app import BudgetStore, ValidationError

PARENT = {'username': 'family', 'role': 'parent'}
ALICE = {'username': 'Alice', 'role': 'child'}
BOB = {'username': 'Bob', 'role': 'child'}


class TrashTests(unittest.TestCase):
    setUp = StoreTests.setUp

    def test_delete_moves_to_trash_and_restore_brings_back(self):
        row = self.store.add(entry(amount='100'), ALICE)
        self.store.delete(row['id'], ALICE)
        self.assertEqual(self.store.snapshot()['summary']['count'], 0)
        self.assertEqual(self.store.snapshot()['summary']['expense_minor'], 0)
        self.assertEqual([r['id'] for r in self.store.trash()], [row['id']])
        self.store.restore(row['id'], ALICE)
        self.assertEqual(self.store.snapshot()['summary']['count'], 1)
        self.assertEqual(self.store.trash(), [])

    def test_purge_and_empty(self):
        a = self.store.add(entry(), ALICE); b = self.store.add(entry(), ALICE)
        self.store.delete(a['id'], ALICE); self.store.delete(b['id'], ALICE)
        self.store.purge(a['id'], ALICE)
        self.assertEqual(len(self.store.trash()), 1)
        self.assertEqual(self.store.empty_trash(PARENT), 1)
        self.assertEqual(self.store.trash(), [])

    def test_cannot_purge_or_restore_live_record_or_edit_trashed(self):
        row = self.store.add(entry(), ALICE)
        for method in (self.store.restore, self.store.purge):
            with self.assertRaises(LookupError): method(row['id'], ALICE)
        self.store.delete(row['id'], ALICE)
        with self.assertRaises(LookupError): self.store.delete(row['id'], ALICE)
        with self.assertRaises(LookupError): self.store.update(row['id'], entry(), ALICE)

    def test_permissions(self):
        row = self.store.add(entry(), ALICE)
        self.store.delete(row['id'], ALICE)
        self.assertEqual(len(self.store.trash(BOB)), 0)
        with self.assertRaises(PermissionError): self.store.restore(row['id'], BOB)
        with self.assertRaises(PermissionError): self.store.purge(row['id'], BOB)
        self.store.restore(row['id'], PARENT)

    def test_migration_adds_columns_to_old_database(self):
        import sqlite3
        path = Path(self.tmp.name) / 'old.sqlite3' if hasattr(self, 'tmp') else Path(tempfile.mkdtemp()) / 'old.sqlite3'
        db = sqlite3.connect(path)
        db.execute("CREATE TABLE transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, category TEXT, amount_minor INTEGER, date TEXT, note TEXT DEFAULT '', owner TEXT DEFAULT 'family', created_at TEXT DEFAULT '')")
        db.execute("INSERT INTO transactions (kind, category, amount_minor, date) VALUES ('expense','Көлік',100,'2026-11-01')")
        db.commit(); db.close()
        store = BudgetStore(path)
        self.assertEqual(store.snapshot()['summary']['count'], 1)
        store.delete(1); self.assertEqual(len(store.trash()), 1)


class GoalTests(unittest.TestCase):
    setUp = StoreTests.setUp

    def test_create_contribute_delete(self):
        goal = self.store.add_goal({'name': ' Car ', 'target': '5000000', 'icon': 'car', 'deadline': '2027-12-01'}, ALICE)
        self.assertEqual((goal['name'], goal['target_minor'], goal['saved_minor']), ('Car', 500000000, 0))
        goal = self.store.contribute_goal({'id': goal['id'], 'amount': '1000,50'}, ALICE)
        self.assertEqual(goal['saved_minor'], 100050)
        self.store.delete_goal(goal['id'], ALICE)
        self.assertEqual(self.store.goals(), [])

    def test_validation(self):
        for bad in ({'name': '', 'target': '10'}, {'name': 'x', 'target': '0'}, {'name': 'x', 'target': 'abc'},
                    {'name': 'x', 'target': '10', 'icon': 'bad'}, {'name': 'x', 'target': '10', 'deadline': '2026-13-45'},
                    {'name': 'x' * 61, 'target': '10'}):
            with self.assertRaises(ValidationError): self.store.add_goal(bad, ALICE)
        goal = self.store.add_goal({'name': 'x', 'target': '10'}, ALICE)
        with self.assertRaises(ValidationError): self.store.contribute_goal({'id': goal['id'], 'amount': '-5'}, ALICE)

    def test_goal_permissions(self):
        goal = self.store.add_goal({'name': 'Trip to Dubai', 'target': '1000', 'icon': 'plane'}, ALICE)
        self.assertEqual(len(self.store.goals(BOB)), 0)
        self.assertEqual(len(self.store.goals(PARENT)), 1)
        with self.assertRaises(PermissionError): self.store.contribute_goal({'id': goal['id'], 'amount': '1'}, BOB)
        with self.assertRaises(PermissionError): self.store.delete_goal(goal['id'], BOB)
        self.store.contribute_goal({'id': goal['id'], 'amount': '1'}, PARENT)


if __name__ == '__main__':
    unittest.main()
