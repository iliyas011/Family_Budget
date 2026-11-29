"""Command line for the BudgetTracker Django admin."""
import os
import sys

from django.core.management import execute_from_command_line

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'budget_admin.settings')
    if sys.argv[1:2] == ['migrate']:
        from django.conf import settings

        settings.BUDGET_DB.parent.mkdir(parents=True, exist_ok=True)
    execute_from_command_line(sys.argv)
