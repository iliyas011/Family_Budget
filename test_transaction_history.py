import unittest
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app import BudgetStore
import test_app


PARENT = {'username': 'family', 'role': 'parent'}
ALICE = {'username': 'Alice', 'role': 'child'}
BOB = {'username': 'Bob', 'role': 'child'}


class TransactionHistoryTests(unittest.TestCase):
    setUp = test_app.StoreTests.setUp

    def test_duplicate_create_is_atomic_and_scoped_to_owner(self):
        payload = test_app.entry(amount='12.50', date='2026-11-12')
        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(lambda _: self.store.add(payload, ALICE, reject_duplicate=True), range(4)))
        self.assertEqual(len({row['id'] for row in rows}), 1)
        self.assertEqual(sum(not row['duplicate'] for row in rows), 1)
        self.assertEqual(self.store.snapshot()['summary']['count'], 1)
        self.assertNotEqual(self.store.add(payload, BOB)['id'], rows[0]['id'])
        self.assertEqual(len(self.store.history(rows[0]['id'], ALICE)), 1)

    def test_edit_versions_and_permissions(self):
        row = self.store.add(test_app.entry(amount='5'), ALICE)
        self.store.update(row['id'], test_app.entry(amount='7'), PARENT)
        self.store.update(row['id'], test_app.entry(amount='7'), PARENT)
        current = self.store.snapshot()['transactions'][0]
        self.assertEqual((current['version'], current['updated_by']), (2, 'family'))
        history = self.store.history(row['id'], ALICE)
        self.assertEqual([(item['version'], item['action'], item['actor']) for item in history],
                         [(2, 'edited', 'family'), (1, 'created', 'Alice')])
        with self.assertRaises(PermissionError):
            self.store.history(row['id'], BOB)

    def test_existing_rows_get_initial_version(self):
        row = self.store.add(test_app.entry(amount='2'), ALICE)
        with self.store.connect() as db:
            db.execute('DELETE FROM transaction_versions WHERE transaction_id=?', (row['id'],))
        reopened = BudgetStore(self.path)
        self.assertEqual(reopened.history(row['id'], PARENT)[0]['action'], 'created')

    def test_deleted_transaction_can_be_reentered(self):
        payload = test_app.entry(amount='4')
        original = self.store.add(payload, ALICE)
        self.store.delete(original['id'], ALICE)
        replacement = self.store.add(payload, ALICE)
        self.assertNotEqual(original['id'], replacement['id'])
        with self.assertRaises(LookupError):
            self.store.history(original['id'], ALICE)


class TransactionHistoryAPITests(unittest.TestCase):
    setUp = test_app.APITests.setUp
    tearDown = test_app.APITests.tearDown
    call = test_app.APITests.call

    def test_duplicate_request_and_history_endpoint(self):
        request = json.dumps(test_app.entry(amount='13'))
        headers = {'Content-Type': 'application/json'}
        first_status, _, first_body = self.call('POST', '/api/transactions', request, headers)
        repeat_status, _, repeat_body = self.call('POST', '/api/transactions', request, headers)
        first, repeat = json.loads(first_body), json.loads(repeat_body)
        self.assertEqual((first_status, repeat_status), (201, 200))
        self.assertEqual(first['id'], repeat['id'])
        self.assertTrue(repeat['duplicate'])
        row_id = first['id']
        update = dict(test_app.entry(amount='15'), id=row_id)
        self.assertEqual(self.call('POST', '/api/transactions/update', json.dumps(update), headers)[0], 200)
        status, _, response = self.call(path=f'/api/transactions/history?id={row_id}')
        self.assertEqual(status, 200)
        self.assertEqual([version['action'] for version in json.loads(response)], ['edited', 'created'])
        self.assertEqual(self.call(path=f'/api/transactions/history?id={row_id}', headers={'Cookie': ''})[0], 401)
        self.assertEqual(self.call(path='/api/transactions/history?id=0')[0], 400)


if __name__ == '__main__':
    unittest.main()
