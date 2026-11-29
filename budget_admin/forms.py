from django import forms

from budget_validation import CATEGORIES


class TransactionForm(forms.Form):
    kind = forms.ChoiceField(label='Тип', choices=[('income', 'Доход'), ('expense', 'Расход')])
    category = forms.ChoiceField(
        label='Категория',
        choices=[('Доходы', [(name, name) for name in CATEGORIES['income']]),
                 ('Расходы', [(name, name) for name in CATEGORIES['expense']])],
    )
    amount = forms.CharField(label='Сумма, ₸', max_length=13)
    date = forms.DateField(label='Дата', widget=forms.DateInput(
        format='%Y-%m-%d', attrs={'type': 'date'}), input_formats=['%Y-%m-%d'])
    category_description = forms.CharField(label='Описание для «Басқа шығыс»', required=False, max_length=120)
    note = forms.CharField(label='Заметка', required=False, max_length=120)


MEMBER_STATES = [('active', 'Активен'), ('blocked', 'Заблокирован'), ('removed', 'Удалён')]


class MemberForm(forms.Form):
    role = forms.ChoiceField(label='Роль', choices=[('parent', 'Parent'), ('child', 'Child')])
    account_state = forms.ChoiceField(label='Статус', choices=MEMBER_STATES)
