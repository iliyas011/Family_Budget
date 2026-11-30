"""Shared categories and validation errors for the budget and its admin."""
CATEGORIES = {
    'income': ['Жалақы', 'Қосымша табыс', 'Басқа кіріс'],
    'expense': ['Азық-түлік', 'Көлік', 'Коммуналдық', 'Демалыс', 'Басқа шығыс'],
}


class ValidationError(ValueError):
    pass

