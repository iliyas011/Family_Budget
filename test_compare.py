"""Compare Report: expense arithmetic, boundary cases and API integration."""
import json
import unittest
from test_app import StoreTests, APITests, entry
from app import ValidationError


class CompareStoreTests(unittest.TestCase):
    setUp = StoreTests.setUp

    def expenses(self, first='50000', second='60000'):
        self.store.add(entry(amount=first, date='2026-10-01'))
        self.store.add(entry(amount=second, date='2026-11-30'))
        return self.store.compare('2026-10', '2026-11')

    def test_increase(self):
        result = self.expenses()
        self.assertEqual((result['expense_a_minor'], result['expense_b_minor']), (5000000, 6000000))
        self.assertEqual(result['difference_minor'], 1000000)
        self.assertEqual(result['change_percent'], 20)

    def test_decrease(self):
        result = self.expenses('60000', '30000')
        self.assertEqual(result['difference_minor'], -3000000)
        self.assertEqual(result['change_percent'], -50)

    def test_equal_expenses(self):
        self.assertEqual(self.expenses('25.50', '25.50')['change_percent'], 0)

    def test_both_empty(self):
        result = self.store.compare('2026-10', '2026-11')
        self.assertEqual((result['difference_minor'], result['change_percent']), (0, 0))

    def test_zero_baseline(self):
        self.store.add(entry(amount='10', date='2026-11-01'))
        result = self.store.compare('2026-10', '2026-11')
        self.assertEqual(result['difference_minor'], 1000)
        self.assertIsNone(result['change_percent'])

    def test_empty_second_month(self):
        self.store.add(entry(amount='10', date='2026-10-01'))
        self.assertEqual(self.store.compare('2026-10', '2026-11')['change_percent'], -100)

    def test_same_month(self):
        self.expenses()
        with self.assertRaisesRegex(ValidationError, 'Choose two different months'):
            self.store.compare('2026-10', '2026-10')

    def test_income_is_excluded(self):
        self.expenses()
        self.store.add(entry(kind='income', category='Жалақы', date='2026-10-01', amount='99999'))
        self.assertEqual(self.store.compare('2026-10', '2026-11')['expense_a_minor'], 5000000)

    def test_year_boundary_and_leap_day(self):
        for day in ('2024-02-01', '2024-02-29', '2025-02-28'):
            self.store.add(entry(date=day, amount='1.11'))
        result = self.store.compare('2024-02', '2025-02')
        self.assertEqual((result['expense_a_minor'], result['expense_b_minor']), (222, 111))

    def test_percentage_rounding(self):
        result = self.expenses('3', '4')
        self.assertEqual(result['change_percent'], 33.33)
        self.assertEqual(result['difference_minor'], 100)

    def test_invalid_months(self):
        for value in ('', '2026-13', '2026-00', '0000-01', '2026-1', '2026-11-01', None, True, [], '2026-11 OR 1=1'):
            for a,b in ((value,'2026-11'),('2026-10',value)):
                with self.subTest(a=a,b=b), self.assertRaises(ValidationError):
                    self.store.compare(a,b)

    def test_report_filters_do_not_modify_comparison(self):
        self.expenses()
        before = self.store.compare('2026-10', '2026-11')
        self.store.snapshot({'month':'2020-01', 'kind':'income'})
        self.assertEqual(self.store.compare('2026-10', '2026-11'), before)


class CompareAPITests(unittest.TestCase):
    setUp = APITests.setUp
    tearDown = APITests.tearDown
    call = APITests.call

    def test_authenticated_comparison(self):
        for month,amount in (('10','50'),('11','60')):
            self.assertEqual(self.call('POST','/api/transactions',json.dumps(entry(date=f'2026-{month}-01',amount=amount)),{'Content-Type':'application/json'})[0],201)
        status,_,body = self.call(path='/api/compare?month_a=2026-10&month_b=2026-11')
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)['change_percent'],20)

    def test_comparison_requires_login(self):
        self.assertEqual(self.call(path='/api/compare?month_a=2026-10&month_b=2026-11',headers={'Cookie':''})[0],401)

    def test_bad_queries(self):
        for query in ('', 'month_a=2026-10', 'month_a=&month_b=2026-11', 'month_a=2026-13&month_b=2026-11', 'month_a=2026-10&month_a=2026-11&month_b=2026-11', 'month_a=2026-10&month_b=2026-11&kind=income'):
            with self.subTest(query=query):
                self.assertEqual(self.call(path='/api/compare?'+query)[0],400)

    def test_preferences_asset_is_public(self):
        status, headers, body = self.call(path='/preferences.js',headers={'Cookie':''})
        self.assertEqual(status,200)
        self.assertIn('javascript',headers['Content-Type'])
        self.assertIn(b'budget-language',body)
        self.assertIn(b'budget-theme',body)


del StoreTests, APITests
if __name__ == '__main__': unittest.main(verbosity=2)
