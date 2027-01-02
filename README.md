# Expense Tracker CLI

Expense Tracker CLI is a small, dependency-free command-line tool for recording
and reviewing your personal expenses. It is built for people who want a fast,
local-first alternative to spreadsheet or cloud expense apps: no account, no
network connection, and no telemetry.

Expenses are stored in a plain JSON file on your own machine, so your data
stays private and is easy to back up or move between computers. The CLI covers
day-to-day tracking as well as lightweight reporting:

- Add, list, edit, find, and delete expenses with date, category, and amount filters
- Summaries and reports by day, week, month, year, and category
- Monthly budgets with remaining-balance tracking
- Duplicate detection for reviewing imported or repeated entries
- CSV and JSON import/export, including dry runs and duplicate skipping
- Machine-readable `--json` output on commands for scripting

## Install (dev)

```bash
pip install -e .
```

## Usage

```bash
# Add an expense
expense add 12.50 "Lunch" --category food

# Add an expense and print the saved record as JSON
expense add 12.50 "Lunch" --category food --json

# Preview an expense without saving it
expense add 12.50 "Lunch" --category food --dry-run

# Import a CSV and print the result as JSON
expense import backup.csv --json

# Import a CSV, skipping rows that cannot be parsed
expense import backup.csv --skip-invalid

# Import a JSON backup
expense import backup.json --format json

# List all expenses (numbered)
expense list

# List only one category
expense list --category food

# List only one year
expense list --year 2026

# List only one date
expense list --date 2026-01-05

# Skip the first 10 expenses
expense list --offset 10

# Sort by category, then date
expense list --sort category

# Find a description, limited to an amount range
expense find lunch --min-amount 5 --max-amount 20

# Find on one date
expense find lunch --date 2026-01-05

# Show duplicates in one category
expense duplicates --category food

# Show duplicates on one date
expense duplicates --date 2026-01-05

# Only flag duplicates within an amount range
expense duplicates --min-amount 10 --max-amount 100

# Only flag duplicates within the same category
expense duplicates --by-category

# Show the smallest duplicate groups first
expense duplicates --sort amount --reverse

# Sort duplicate groups by description
expense duplicates --sort description

# Show category totals for one year
expense categories --year 2026

# Sort categories by number of expenses
expense categories --sort count

# Show the smallest category totals first
expense categories --sort total --reverse

# Also show the number of expenses per category
expense categories --with-count

# Only count expenses in an amount range
expense categories --min-amount 10 --max-amount 100

# Rename a category on every expense (preview first)
expense rename-category food groceries --dry-run
expense rename-category food groceries

# Rename a category only within one month or year
expense rename-category food groceries --month 2026-01
expense rename-category food groceries --year 2026

# Show stats for one year
expense stats --year 2026

# Show stats for one date
expense stats --date 2026-01-05

# Include smallest and median in stats
expense stats --extended

# Only include expenses in an amount range
expense stats --min-amount 10 --max-amount 100

# Show the largest expenses in one year
expense top -n 5 --year 2026

# Show the largest expenses on one date
expense top -n 5 --date 2026-01-05

# Show the smallest of the top expenses first
expense top -n 5 --reverse

# Only consider expenses in an amount range
expense top -n 5 --min-amount 10 --max-amount 100

# Skip the first 5 largest expenses
expense top -n 5 --offset 5

# Export only one year to CSV
expense export out.csv --year 2026

# Export only one date
expense export out.csv --date 2026-01-05

# Export to JSON instead of CSV
expense export backup.json --format json

# Export only expenses in an amount range
expense export out.csv --min-amount 10 --max-amount 100

# Export rows sorted by date, newest first
expense export out.csv --sort date --reverse

# Print an export summary as JSON
expense export out.csv --json

# Delete an expense by its position from 'list'
expense delete 2

# Delete every expense in a month (preview first)
expense delete --month 2026-01 --dry-run
expense delete --month 2026-01

# Delete one category in one month
expense delete --month 2026-01 --category food

# Delete every expense in a year (preview first)
expense delete --year 2025 --dry-run
expense delete --year 2025

# Delete one category in one year (preview first)
expense delete --year 2025 --category food --dry-run
expense delete --year 2025 --category food

# Delete and print the result as JSON
expense delete 1 --json

# Show daily totals for a whole year
expense daily --year 2026

# Show weekly totals for a whole year
expense weekly --year 2026

# Show weekly totals for one category
expense weekly --month 2026-01 --category food

# Only include expenses in an amount range
expense daily --month 2026-01 --min-amount 10 --max-amount 100
expense weekly --month 2026-01 --min-amount 10 --max-amount 100

# Show the newest days or weeks first
expense daily --month 2026-01 --reverse
expense weekly --month 2026-01 --reverse

# Sort days or weeks by total spent
expense daily --month 2026-01 --sort total
expense weekly --month 2026-01 --sort total

# Show every configured monthly budget
expense budget --list

# Show only 2026 budgets
expense budget --list --year 2026

# Sort budgets by remaining amount
expense budget --list --sort remaining

# Show the smallest remaining balances first
expense budget --list --sort remaining --reverse

# Only show months where spending exceeded the budget
expense budget --list --over-budget

# Copy last month's budget to this month
expense budget --month 2026-02 --copy-from 2026-01

# Preview copying a budget without saving
expense budget --month 2026-02 --copy-from 2026-01 --dry-run

# Clear a monthly budget (preview first)
expense budget --month 2026-01 --clear --dry-run
expense budget --month 2026-01 --clear

# Preview clearing all expenses
expense clear --dry-run

# Clear all expenses and print the result as JSON
expense clear --yes --json

# Monthly summary for one category
expense summary --category food

# Sort monthly summary by total spent
expense summary --sort total

# Sort monthly summary by number of expenses
expense summary --sort count

# Show the newest months first
expense summary --sort month --reverse

# Also show the number of expenses per month
expense summary --with-count

# Only include expenses in an amount range
expense summary --min-amount 10 --max-amount 100

# Monthly report for one category
expense report --month 2026-01 --category food

# Report only expenses in an amount range
expense report --month 2026-01 --min-amount 10 --max-amount 100

# Sort report breakdowns by total spent
expense report --month 2026-01 --sort total

# Show the smallest totals first
expense report --month 2026-01 --sort total --reverse

# Show counts alongside report totals
expense report --month 2026-01 --with-count
expense report --year 2026 --with-count

# Yearly report with monthly and category totals
expense report --year 2026

# Preview an edit without saving
expense edit 1 --amount 12.50 --dry-run

# Edit an expense and print the updated record as JSON
expense edit 1 --amount 12.50 --json

# Show only items repeated at least 3 times
expense duplicates --min-count 3

# Show duplicates from one year
expense duplicates --year 2026

# Sort duplicate groups by number of copies
expense duplicates --sort count

# Find matching expenses sorted by category
expense find tea --sort category

# Find matching expenses sorted by description
expense find tea --sort description

# Find matching expenses from one year
expense find tea --year 2026

# Match the whole description exactly
expense find tea --exact

# Reverse the find results
expense find tea --sort amount --reverse

# Show only the first 5 matches
expense find tea -n 5

# Skip the first 5 matches
expense find tea --offset 5

# Show total spent
expense total

# Show total spent in one year
expense total --year 2026

# Show total spent on one date
expense total --date 2026-01-05

# Show total spent on amounts between 10 and 50
expense total --min-amount 10 --max-amount 50

# Show total spent and the number of matching expenses
expense total --with-count

# Show total spent per month
expense summary
```

## Development

```bash
pip install -e .
python -m pytest
```

## Why

Tracking day-to-day spending is a common problem and most existing tools are
overkill or cloud-bound. This is a minimal, local-first alternative.

## License

Expense Tracker CLI is released under the [MIT License](LICENSE).