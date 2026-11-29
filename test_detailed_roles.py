"""Detailed reports, edits, migrations and server-side Parent/Child permissions."""
import json
import sqlite3
import unittest
from pathlib import Path
from test_app import StoreTests, APITests, entry
from app import BudgetStore, ValidationError

PARENT = {'username': 'family', 'role': 'parent'}
ALICE = {'username': 'Alice', 'role': 'child'}
BOB = {'username': 'Bob', 'role': 'child'}


class DetailedStoreTests(unittest.TestCase):
    setUp = StoreTests.setUp

    def populate(self):
        self.store.add(entry(amount='10', date='2026-10-01'), ALICE)
        self.store.add(entry(amount='20', date='2026-11-01', category='Көлік'), BOB)
        self.store.add(entry(kind='income', category='Жалақы', amount='100', date='2026-11-02'), PARENT)

    def test_detailed_aggregates(self):
        self.populate(); data = self.store.snapshot()
        details = data['details']
        self.assertEqual(details['expense_count'], 2)
        self.assertEqual(details['average_expense_minor'], 1500)
        self.assertEqual(details['largest_expense_minor'], 2000)
        self.assertEqual(sum(x['total_minor'] for x in details['categories'] if x['kind']=='expense'), data['summary']['expense_minor'])
        self.assertEqual(sum(x['balance_minor'] for x in details['members']), data['summary']['balance_minor'])
        self.assertEqual(sum(x['count'] for x in details['months']), data['summary']['count'])

    def test_filtered_details_match_rows(self):
        self.populate(); data = self.store.snapshot({'month':'2026-11', 'kind':'expense'})
        self.assertEqual(data['details']['average_expense_minor'],2000)
        self.assertEqual(data['details']['members'][0]['owner'],'Bob')
        self.assertEqual(len(data['details']['months']),1)
        self.assertEqual(data['summary']['count'],1)

    def test_empty_details(self):
        details=self.store.snapshot()['details']
        self.assertEqual(details,dict(categories=[],months=[],members=[],expense_count=0,largest_expense_minor=0,average_expense_minor=0))

    def test_average_uses_half_up_minor_units(self):
        self.store.add(entry(amount='0.01'));self.store.add(entry(amount='0.02'))
        self.assertEqual(self.store.snapshot()['details']['average_expense_minor'],2)

    def test_child_scope_including_activity_and_compare(self):
        self.populate(); data=self.store.snapshot(actor=ALICE)
        self.assertEqual(data['summary']['count'],1)
        self.assertEqual(data['activity'],dict(transactions=1,days=1))
        self.assertEqual([r['owner'] for r in data['details']['members']],['Alice'])
        compared=self.store.compare('2026-10','2026-11',ALICE)
        self.assertEqual((compared['expense_a_minor'],compared['expense_b_minor']),(1000,0))

    def test_category_compare_totals_reconcile(self):
        self.populate(); data=self.store.compare('2026-10','2026-11')
        self.assertEqual(sum(r['expense_a_minor'] for r in data['categories']),data['expense_a_minor'])
        self.assertEqual(sum(r['difference_minor'] for r in data['categories']),data['difference_minor'])

    def test_edit_all_fields_preserves_author(self):
        row=self.store.add(entry(),ALICE)
        result=self.store.update(row['id'],entry(kind='income',category='Жалақы',amount='12.34',date='2026-10-01',note='Changed',owner='Bob'),PARENT)
        self.assertEqual((result['owner'],result['amount_minor'],result['date'],result['note']),('Alice',1234,'2026-10-01','Changed'))
        self.assertEqual(self.store.snapshot()['summary']['income_minor'],1234)
        self.assertEqual(self.store.snapshot()['expenses_by_category'],{})

    def test_description_edit_and_category_transition(self):
        row=self.store.add(entry(category='Басқа шығыс',category_description='Medicine'),ALICE)
        self.store.update(row['id'],entry(category='Басқа шығыс',category_description='Cinema'),ALICE)
        self.assertEqual(self.store.snapshot()['transactions'][0]['category_description'],'Cinema')
        self.store.update(row['id'],entry(),ALICE)
        with self.store.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM category').fetchone()[0],0)

    def test_invalid_edit_is_atomic(self):
        row=self.store.add(entry(category='Басқа шығыс',category_description='Medicine'),ALICE)
        before=self.store.snapshot()
        with self.assertRaises(ValidationError):self.store.update(row['id'],entry(amount='0'),ALICE)
        self.assertEqual(self.store.snapshot(),before)

    def test_child_cannot_edit_or_delete_another_author(self):
        row=self.store.add(entry(),ALICE)
        with self.assertRaises(PermissionError):self.store.update(row['id'],entry(),BOB)
        with self.assertRaises(PermissionError):self.store.delete(row['id'],BOB)
        self.assertEqual(self.store.snapshot()['summary']['count'],1)

    def test_edit_persists_and_moves_month(self):
        row=self.store.add(entry(),ALICE)
        self.store.update(row['id'],entry(date='2026-12-01',amount='0.25'),ALICE)
        reopened=BudgetStore(self.path)
        self.assertEqual(reopened.snapshot({'month':'2026-11'})['summary']['count'],0)
        self.assertEqual(reopened.snapshot({'month':'2026-12'})['summary']['expense_minor'],25)

    def test_legacy_database_migration(self):
        path=Path(self.tmp.name)/'legacy.sqlite3'
        with sqlite3.connect(path) as db:
            db.executescript("CREATE TABLE transactions(id INTEGER PRIMARY KEY,kind TEXT,category TEXT,amount_minor INTEGER,date TEXT,note TEXT,created_at TEXT); INSERT INTO transactions VALUES(7,'expense','Көлік',1200,'2026-11-01','Original','2026-11-01');")
        store=BudgetStore(path); reopened=BudgetStore(path)
        row=reopened.snapshot()['transactions'][0]
        self.assertEqual((row['id'],row['note'],row['owner']),(7,'Original','family'))
        self.assertEqual(reopened.snapshot(actor=ALICE)['summary']['count'],0)
        self.assertEqual(store.snapshot()['summary']['expense_minor'],1200)


class RoleAPITests(unittest.TestCase):
    setUp = APITests.setUp
    tearDown = APITests.tearDown
    call = APITests.call

    def post(self,path,payload,cookie=None,**extra):
        headers={'Content-Type':'application/json',**extra}
        if cookie is not None:headers['Cookie']=cookie
        return self.call('POST',path,json.dumps(payload),headers)

    def child(self,name='Alice',phone='+77771234567'):
        status,headers,body=self.post('/api/register',dict(username=name,phone=phone,password='Child-pass123!',password_repeat='Child-pass123!',role='parent'))
        self.assertEqual(status,201,body)
        return headers['Set-Cookie'].split(';')[0]

    def get(self,path,cookie=None):
        return self.call(path=path,headers={} if cookie is None else {'Cookie':cookie})

    def add(self,cookie=None,**kw):
        status,_,body=self.post('/api/transactions',entry(**kw),cookie)
        self.assertEqual(status,201,body)
        return json.loads(body)

    def test_default_child_and_trusted_parent_session(self):
        child=self.child()
        self.assertEqual(json.loads(self.get('/api/session',child)[2])['role'],'child')
        self.assertEqual(json.loads(self.get('/api/session')[2])['role'],'parent')

    def test_ownership_is_derived_from_session(self):
        child=self.child();row=self.add(child,owner='family',role='parent')
        self.assertEqual(row['owner'],'Alice')

    def test_child_reports_hide_foreign_records_and_totals(self):
        child=self.child();self.add(amount='999');self.add(child,amount='10')
        for endpoint in ('/api/budget','/api/report'):
            status,_,body=self.get(endpoint,child);data=json.loads(body)
            self.assertEqual(status,200)
            self.assertEqual(data['summary']['expense_minor'],1000)
            self.assertEqual([r['owner'] for r in data['transactions']],['Alice'])
            self.assertEqual(data['activity']['transactions'],1)
            self.assertEqual([r['owner'] for r in data['details']['members']],['Alice'])

    def test_child_compare_hides_foreign_expenses(self):
        child=self.child();self.add(amount='999',date='2026-10-01');self.add(child,amount='10',date='2026-11-01')
        data=json.loads(self.get('/api/compare?month_a=2026-10&month_b=2026-11',child)[2])
        self.assertEqual((data['expense_a_minor'],data['expense_b_minor']),(0,1000))
        self.assertEqual(sum(r['expense_a_minor'] for r in data['categories']),0)

    def test_parent_sees_all_and_edits_child_record(self):
        child=self.child();row=self.add(child)
        status,_,body=self.post('/api/transactions/update',dict(entry(amount='8.25'),id=row['id']))
        self.assertEqual(status,200,body)
        self.assertEqual(json.loads(body)['owner'],'Alice')
        self.assertEqual(json.loads(self.get('/api/report',child)[2])['summary']['expense_minor'],825)

    def test_child_own_edit_and_delete(self):
        child=self.child();row=self.add(child)
        self.assertEqual(self.post('/api/transactions/update',dict(entry(amount='7'),id=row['id']),child)[0],200)
        self.assertEqual(self.post('/api/transactions/delete',dict(id=row['id']),child)[0],200)
        self.assertEqual(json.loads(self.get('/api/budget',child)[2])['summary']['count'],0)

    def test_foreign_edit_and_delete_forbidden(self):
        child=self.child();row=self.add()
        for path,payload in [('/api/transactions/update',dict(entry(),id=row['id'])),('/api/transactions/delete',dict(id=row['id']))]:
            self.assertEqual(self.post(path,payload,child)[0],403)
        self.assertEqual(json.loads(self.get('/api/budget')[2])['summary']['count'],1)

    def test_parent_can_delete_child_record(self):
        child=self.child();row=self.add(child)
        self.assertEqual(self.post('/api/transactions/delete',{'id':row['id']})[0],200)

    def test_member_and_limit_management_parent_only(self):
        child=self.child()
        self.assertEqual(self.get('/api/members',child)[0],403)
        self.assertEqual(self.post('/api/members/role',dict(username='Alice',role='parent'),child)[0],403)
        self.assertEqual(self.post('/api/limits',dict(category='Көлік',limit='100'),child)[0],403)
        self.assertEqual(self.post('/api/limits',dict(category='Көлік',limit='100'))[0],200)
        status,_,body=self.get('/api/members');self.assertEqual(status,200)
        self.assertNotIn('password',body.decode());self.assertNotIn('phone',body.decode())

    def test_role_change_applies_to_existing_session(self):
        child=self.child();self.add(amount='10')
        self.assertEqual(self.post('/api/members/role',dict(username='Alice',role='parent'))[0],200)
        self.assertEqual(json.loads(self.get('/api/session',child)[2])['role'],'parent')
        self.assertEqual(json.loads(self.get('/api/report',child)[2])['summary']['count'],1)
        self.assertEqual(self.post('/api/members/role',dict(username='Alice',role='child'))[0],200)
        self.assertEqual(json.loads(self.get('/api/report',child)[2])['summary']['count'],0)
        self.assertEqual(self.get('/api/members',child)[0],403)
        self.assertEqual(self.server.auth.users.find('Alice')['role'],'child')

    def test_invalid_roles_and_protected_parent(self):
        self.child()
        for payload in [dict(username='Alice',role='admin'),dict(username='family',role='child'),dict(username='Alice',role=[]),dict(role='parent')]:
            self.assertEqual(self.post('/api/members/role',payload)[0],400)
        self.assertEqual(self.post('/api/members/role',dict(username='missing',role='child'))[0],404)

    def test_new_routes_require_login(self):
        self.assertEqual(self.get('/api/report','')[0],401)
        self.assertEqual(self.get('/api/members','')[0],401)
        self.assertEqual(self.post('/api/transactions/update',dict(entry(),id=1),'')[0],401)
        self.assertEqual(self.post('/api/members/role',dict(username='Alice',role='parent'),'')[0],401)

    def test_id_validation_and_no_record_corruption(self):
        row=self.add()
        for value in (True,0,-1,None,'1',1.2):
            for path,payload in [('/api/transactions/update',dict(entry(),id=value)),('/api/transactions/delete',dict(id=value))]:
                self.assertEqual(self.post(path,payload)[0],400)
        self.assertEqual(self.post('/api/transactions/update',dict(entry(),id=999))[0],404)
        self.assertEqual(json.loads(self.get('/api/report')[2])['summary']['count'],1)

    def test_edit_origin_guard(self):
        row=self.add()
        self.assertEqual(self.post('/api/transactions/update',dict(entry(),id=row['id']),Origin='https://example.com')[0],403)

    def test_filtered_detailed_endpoint(self):
        self.add(amount='10',date='2026-10-01');self.add(amount='20',date='2026-11-01')
        status,_,body=self.get('/api/report?month=2026-11')
        self.assertEqual(status,200)
        data=json.loads(body)
        self.assertEqual(data['details']['largest_expense_minor'],2000)
        self.assertEqual(data['details']['months'][0]['month'],'2026-11')
        self.assertEqual(self.get('/api/report?month=2026-13')[0],400)


del StoreTests, APITests
if __name__ == '__main__':unittest.main(verbosity=2)
