# Family_Budget

Family_Budget is a household finance system for recording income and expenses in Kazakhstani tenge (KZT). A parent can review spending across the household, while a child can manage their own entries. Each transaction has an author, so a family can trace a change in its monthly balance back to the entries that produced it.

[Project repository](https://github.com/iliyas011/Family_Budget)

## Quick start

Use a Python 3.12 virtual environment for the commands below. From the cloned repository, open the directory containing `app.py`, `manage.py` and `requirements.txt`. The activation command shown is for macOS and Linux.

```sh
git clone https://github.com/iliyas011/Family_Budget.git
cd Family_Budget
# If the application is in a subdirectory, enter that directory first.
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python app.py --set-password
python app.py
```

On Windows PowerShell, create the environment with `py -3 -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`. Then continue with the `python` commands above.

| Where to sign in | Account to use |
| --- | --- |
| [Family dashboard](http://127.0.0.1:8000/) | Sign in as `family` with the password set by `--set-password` to use the Parent account. A newly registered member starts as Child. |
| [Administration](http://127.0.0.1:8000/admin/) | Use the Django superuser created by `manage.py createsuperuser`. Household roles govern access to the family dashboard. |

To explore sample records, run `python app.py --demo --port 8001` and visit [the read-only demo](http://127.0.0.1:8001/). Demo mode uses a separate SQLite database. If port 8000 is already in use, start the regular application with `python app.py --port 8002` and use that port in both sign-in URLs.

## Household workflows

| Area | What a member can do |
| --- | --- |
| Transactions and trash | Record income or an expense with a date, category and note. The server assigns the signed-in member as the author. Cancel an unsaved edit to discard the draft. Move a saved entry to the trash and restore it later. |
| Financial reports | Filter by month or date range, income or expense, category, amount range and text in the note. The list, charts and totals use the same selection. Open the detailed report to see the average and largest expenses, group results by category, month or member, and edit an underlying entry within the account's permissions. |
| Month comparison | Select two different months to compare total spending and category changes. This view uses the selected months independently of the dashboard filters. If the first month has zero expenses, the percentage change is shown as unavailable. |
| Limits and goals | Set category spending limits, see warnings and track savings goals. The server checks an expense against the applicable limit before accepting it. Removing a category limit requires password confirmation. |
| Family challenges | Set a weekly or monthly challenge, compare savings as a percentage of each member's personal limit, or contribute to a shared goal. A shared quest shows progress once every participant has contributed. XP rewards habits such as recording an expense on the purchase date. |
| Language and display | Switch between Kazakh, Russian and English, choose a light or dark theme, and use the dashboard on a phone. |
| Administration | Review sign-in counts, last sign-in times and an activity log filtered by member or action. A Django superuser can change a member's role or status, block access, and manage transactions in the trash. |

**Report download — [нақтылау қажет].** The dashboard loads report data from the server. A user-facing file export and its download format still need confirmation in the release build.

## Telegram sign-in and recovery

Telegram is optional for the basic dashboard. To enable bot delivery locally, create a file named `.env` next to `app.py` and set the two values below. Keep the actual token out of version control.

```dotenv
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_BOT_USERNAME=your_bot_username
```

1. Start the application, sign in to the family dashboard and open the Telegram settings. Confirm the current password, follow the link and start the bot to connect the account.
2. Enable two-factor authentication (2FA) to receive a Telegram code after the password step. A linked account can also receive sign-in alerts and password-recovery codes. Recovery codes expire after five minutes, and the recovery screen shows the remaining time.
3. Use **Unlink Telegram** to disconnect the account. To diagnose a local setup, run `python check_telegram.py` while the application is running on its default port.

New passwords must contain 10–128 printable characters, including an uppercase English letter, a lowercase English letter, a digit and a punctuation character.

## Technology and project structure

The browser runs HTML, CSS and JavaScript. A Python HTTP server in `app.py` serves the interface and budget API. The same process mounts the Django 5.2 administration site at `/admin/`. SQLite stores the budget locally, and Django migrations initialize the separate administration database.

| Path from the application directory | Responsibility |
| --- | --- |
| `app.py` | HTTP entry point, budget operations, authentication, role checks and reporting. |
| `schema.sql` | Core budget tables, including transactions, category limits, goals, challenges and XP awards. |
| `recovery.py`, `password_policy.py` | Telegram account linking, verification codes, password recovery and password rules. |
| `family_play.py` | Challenge progress, personal limits, savings rankings and XP. |
| `budget_admin/`, `manage.py` | Django settings, admin views, templates, migrations command and superuser setup. |
| `static/` | Sign-in, registration and recovery pages, dashboard scripts, language preferences and styles. |
| `data/` | Runtime SQLite files. The default household database is `budget.sqlite3`. |
| `test_*.py` | Automated tests for budgets, roles, reports, trash, goals, challenges and authentication. |

Run the tests from the application directory with the virtual environment active:

```sh
python -m unittest discover -v
```

## Team contributions

| Contributor | Project responsibilities |
| --- | --- |
| Kenzhebay Zharkyn | Database design for unique users, categories and new tables. Developed server-side budget features, the trash archive, savings goals and visual elements for the user dashboard. |
| Dauren Shaldarbek | Developed report filters, month comparisons, detailed reports with transaction editing, and Parent/Child access rules. Worked on report loading and analysis. File download status is noted above. |
| Nursapa Zhanela | Worked on transaction cancellation, backend and database changes, and spending limits. Investigated five usability issues and their fixes, including Telegram unlinking and the recovery-code countdown. |
| Seitkamal Iliyas | Developed the registration interface, password recovery, password rules, Telegram authentication and sign-in alerts. Worked on gamification and the admin panel for statistics, sign-in history and activity review. |
| Samira Urmanova | Designed the profile icon, dashboard styling, language and theme controls, mobile layout and animations. Worked on backend support for mobile workflows, transaction authorship and transaction editing. |
