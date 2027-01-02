"""Command-line interface for expense-tracker-cli."""

from __future__ import annotations

import argparse
import math
import sys
from datetime import datetime, timezone

from . import __version__
from .store import Expense, ExpenseStore


def _is_month(value: str) -> bool:
    if len(value) != 7 or value[4] != "-":
        return False
    try:
        datetime.strptime(value, "%Y-%m")
    except ValueError:
        return False
    return True


def _sort_totals(
    totals: dict[str, float], sort: str, reverse: bool
) -> dict[str, float]:
    if sort == "total":
        totals = dict(sorted(totals.items(), key=lambda item: (-item[1], item[0])))
    if reverse:
        totals = dict(reversed(list(totals.items())))
    return totals


def _parse_date(value: str) -> str | None:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date().isoformat()
    except ValueError:
        return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="expense", description="Track personal expenses.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Add an expense")
    p_add.add_argument("amount", type=float, help="Amount spent")
    p_add.add_argument("description", help="What it was for")
    p_add.add_argument("--category", default="uncategorized", help="Category")
    p_add.add_argument("--date", help="Date of the expense (YYYY-MM-DD); defaults to today")
    p_add.add_argument("--dry-run", action="store_true", help="Show the expense without saving")
    p_add.add_argument("--json", action="store_true", help="Print the added expense as JSON")

    p_list = sub.add_parser("list", help="List all expenses")
    p_list.add_argument("--category", help="Only show this category")
    p_list.add_argument("--month", help="Only show this month (YYYY-MM)")
    p_list.add_argument("--date", help="Only show this date (YYYY-MM-DD)")
    p_list.add_argument("--year", type=int, help="Only show this year (YYYY)")
    p_list.add_argument(
        "--sort",
        choices=["date", "amount", "description", "category"],
        default="date",
        help="Sort order (default: date)",
    )
    p_list.add_argument("-n", "--limit", type=int, help="Only show the first N expenses")
    p_list.add_argument("--offset", type=int, help="Skip the first N expenses")
    p_list.add_argument("--reverse", action="store_true", help="Reverse the order")
    p_list.add_argument("--min-amount", type=float, help="Only show amounts >= this")
    p_list.add_argument("--max-amount", type=float, help="Only show amounts <= this")
    p_list.add_argument("--json", action="store_true", help="Print as JSON")
    p_total = sub.add_parser("total", help="Show total spent")
    p_total.add_argument("--month", help="Only this month (YYYY-MM)")
    p_total.add_argument("--date", help="Only this date (YYYY-MM-DD)")
    p_total.add_argument("--year", type=int, help="Only this year (YYYY)")
    p_total.add_argument("--category", help="Only this category")
    p_total.add_argument("--min-amount", type=float, help="Only include amounts >= this")
    p_total.add_argument("--max-amount", type=float, help="Only include amounts <= this")
    p_total.add_argument("--with-count", action="store_true", help="Also show the number of expenses")
    p_total.add_argument("--json", action="store_true", help="Print as JSON")

    p_del = sub.add_parser("delete", help="Delete an expense by its position")
    p_del.add_argument("index", type=int, nargs="?", help="1-based position from 'list'")
    p_del.add_argument("--category", help="Delete every expense in this category")
    p_del.add_argument("--month", help="Delete every expense in this month (YYYY-MM)")
    p_del.add_argument("--year", type=int, help="Delete every expense in this year (YYYY)")
    p_del.add_argument("--dry-run", action="store_true", help="Show what would be deleted")
    p_del.add_argument("--json", action="store_true", help="Print as JSON")

    p_edit = sub.add_parser("edit", help="Edit an expense by its position")
    p_edit.add_argument("index", type=int, help="1-based position from 'list'")
    p_edit.add_argument("--amount", type=float, help="New amount")
    p_edit.add_argument("--description", help="New description")
    p_edit.add_argument("--category", help="New category")
    p_edit.add_argument("--date", help="New date (YYYY-MM-DD)")
    p_edit.add_argument("--dry-run", action="store_true", help="Show the update without saving")
    p_edit.add_argument("--json", action="store_true", help="Print the updated expense as JSON")

    p_summary = sub.add_parser("summary", help="Show total spent per month")
    p_summary.add_argument("--month", help="Only this month (YYYY-MM)")
    p_summary.add_argument("--year", type=int, help="Only this year (YYYY)")
    p_summary.add_argument("--category", help="Only this category")
    p_summary.add_argument("--with-count", action="store_true", help="Also show number of expenses")
    p_summary.add_argument("--min-amount", type=float, help="Only include amounts >= this")
    p_summary.add_argument("--max-amount", type=float, help="Only include amounts <= this")
    p_summary.add_argument(
        "--sort",
        choices=["month", "total", "count"],
        default="month",
        help="Sort by month, total spent or expense count (default: month)",
    )
    p_summary.add_argument("--reverse", action="store_true", help="Reverse the order")
    p_summary.add_argument("--json", action="store_true", help="Print as JSON")

    p_categories = sub.add_parser("categories", help="Show total spent per category")
    p_categories.add_argument("--month", help="Only this month (YYYY-MM)")
    p_categories.add_argument("--year", type=int, help="Only this year (YYYY)")
    p_categories.add_argument("--with-count", action="store_true", help="Also show number of expenses")
    p_categories.add_argument("--min-amount", type=float, help="Only include amounts >= this")
    p_categories.add_argument("--max-amount", type=float, help="Only include amounts <= this")
    p_categories.add_argument(
        "--sort",
        choices=["name", "total", "count"],
        default="name",
        help="Sort by category name, total spent or expense count (default: name)",
    )
    p_categories.add_argument("--reverse", action="store_true", help="Reverse the order")
    p_categories.add_argument("--json", action="store_true", help="Print as JSON")

    p_rename = sub.add_parser("rename-category", help="Rename a category on all expenses")
    p_rename.add_argument("old", help="Existing category name")
    p_rename.add_argument("new", help="New category name")
    p_rename.add_argument("--month", help="Only rename expenses in this month (YYYY-MM)")
    p_rename.add_argument("--year", type=int, help="Only rename expenses in this year (YYYY)")
    p_rename.add_argument("--dry-run", action="store_true", help="Show what would change")
    p_rename.add_argument("--json", action="store_true", help="Print as JSON")

    p_stats = sub.add_parser("stats", help="Show count, total, average and largest expense")
    p_stats.add_argument("--month", help="Only this month (YYYY-MM)")
    p_stats.add_argument("--date", help="Only this date (YYYY-MM-DD)")
    p_stats.add_argument("--year", type=int, help="Only this year (YYYY)")
    p_stats.add_argument("--category", help="Only this category")
    p_stats.add_argument("--min-amount", type=float, help="Only include amounts >= this")
    p_stats.add_argument("--max-amount", type=float, help="Only include amounts <= this")
    p_stats.add_argument("--extended", action="store_true", help="Also show smallest and median")
    p_stats.add_argument("--json", action="store_true", help="Print as JSON")

    p_report = sub.add_parser("report", help="Show a monthly report with category breakdown")
    p_report.add_argument("--month", help="Month in YYYY-MM (default: current month)")
    p_report.add_argument("--year", type=int, help="Whole year (YYYY)")
    p_report.add_argument("--category", help="Only this category")
    p_report.add_argument("--min-amount", type=float, help="Only include amounts >= this")
    p_report.add_argument("--max-amount", type=float, help="Only include amounts <= this")
    p_report.add_argument(
        "--sort",
        choices=["name", "total"],
        default="name",
        help="Sort breakdowns by name or total spent (default: name)",
    )
    p_report.add_argument("--reverse", action="store_true", help="Reverse the breakdown order")
    p_report.add_argument("--with-count", action="store_true", help="Also show expense counts")
    p_report.add_argument("--json", action="store_true", help="Print as JSON")

    p_daily = sub.add_parser("daily", help="Show total spent per day for a month")
    p_daily.add_argument("--month", help="Month in YYYY-MM (default: current month)")
    p_daily.add_argument("--year", type=int, help="Whole year (YYYY)")
    p_daily.add_argument("--category", help="Only this category")
    p_daily.add_argument("--min-amount", type=float, help="Only include amounts >= this")
    p_daily.add_argument("--max-amount", type=float, help="Only include amounts <= this")
    p_daily.add_argument("--reverse", action="store_true", help="Reverse the order")
    p_daily.add_argument(
        "--sort",
        choices=["date", "total"],
        default="date",
        help="Sort by date or total spent (default: date)",
    )
    p_daily.add_argument("--json", action="store_true", help="Print as JSON")

    p_weekly = sub.add_parser("weekly", help="Show total spent per ISO week")
    p_weekly.add_argument("--month", help="Month in YYYY-MM (default: current month)")
    p_weekly.add_argument("--year", type=int, help="Whole year (YYYY)")
    p_weekly.add_argument("--category", help="Only this category")
    p_weekly.add_argument("--min-amount", type=float, help="Only include amounts >= this")
    p_weekly.add_argument("--max-amount", type=float, help="Only include amounts <= this")
    p_weekly.add_argument("--reverse", action="store_true", help="Reverse the order")
    p_weekly.add_argument(
        "--sort",
        choices=["date", "total"],
        default="date",
        help="Sort by date or total spent (default: date)",
    )
    p_weekly.add_argument("--json", action="store_true", help="Print as JSON")

    p_dups = sub.add_parser("duplicates", help="List expenses that look duplicated")
    p_dups.add_argument("--month", help="Only this month (YYYY-MM)")
    p_dups.add_argument("--date", help="Only this date (YYYY-MM-DD)")
    p_dups.add_argument("--year", type=int, help="Only this year (YYYY)")
    p_dups.add_argument("--category", help="Only this category")
    p_dups.add_argument("--min-count", type=int, default=2, help="Minimum copies to report (default 2)")
    p_dups.add_argument("--min-amount", type=float, help="Only include amounts >= this")
    p_dups.add_argument("--max-amount", type=float, help="Only include amounts <= this")
    p_dups.add_argument(
        "--by-category",
        action="store_true",
        help="Only group expenses within the same category",
    )
    p_dups.add_argument(
        "--sort",
        choices=["count", "amount", "description"],
        help="Sort groups by copies, amount (descending) or description",
    )
    p_dups.add_argument("--reverse", action="store_true", help="Reverse the order")
    p_dups.add_argument("--json", action="store_true", help="Print as JSON")

    p_budget = sub.add_parser("budget", help="Set or show a monthly budget")
    p_budget.add_argument("amount", nargs="?", type=float, help="Budget amount to set")
    p_budget.add_argument("--month", help="Month in YYYY-MM (default: current month)")
    p_budget.add_argument("--clear", action="store_true", help="Remove the budget for the month")
    p_budget.add_argument("--list", action="store_true", help="Show every configured budget")
    p_budget.add_argument("--year", type=int, help="With --list, only this year (YYYY)")
    p_budget.add_argument(
        "--sort",
        choices=["month", "budget", "spent", "remaining"],
        default="month",
        help="With --list, sort rows by month, budget, spent or remaining (default: month)",
    )
    p_budget.add_argument("--reverse", action="store_true", help="With --list, reverse the order")
    p_budget.add_argument(
        "--over-budget",
        action="store_true",
        help="With --list, only show months where spending exceeds the budget",
    )
    p_budget.add_argument("--copy-from", help="Copy the budget from this month (YYYY-MM)")
    p_budget.add_argument("--dry-run", action="store_true", help="Show the copy without saving")
    p_budget.add_argument("--json", action="store_true", help="Print as JSON")

    p_clear = sub.add_parser("clear", help="Delete all expenses")
    p_clear.add_argument("--yes", action="store_true", help="Confirm deletion")
    p_clear.add_argument("--dry-run", action="store_true", help="Show how many expenses would be cleared")
    p_clear.add_argument("--json", action="store_true", help="Print as JSON")

    p_top = sub.add_parser("top", help="Show the largest expenses")
    p_top.add_argument("-n", type=int, default=5, help="How many to show (default 5)")
    p_top.add_argument("--month", help="Only this month (YYYY-MM)")
    p_top.add_argument("--date", help="Only this date (YYYY-MM-DD)")
    p_top.add_argument("--year", type=int, help="Only this year (YYYY)")
    p_top.add_argument("--category", help="Only this category")
    p_top.add_argument("--min-amount", type=float, help="Only include amounts >= this")
    p_top.add_argument("--max-amount", type=float, help="Only include amounts <= this")
    p_top.add_argument("--offset", type=int, default=0, help="Skip the first N expenses")
    p_top.add_argument("--reverse", action="store_true", help="Show smallest first")
    p_top.add_argument("--json", action="store_true", help="Print as JSON")

    p_find = sub.add_parser("find", help="Find expenses by description text")
    p_find.add_argument("query", help="Text to search for")
    p_find.add_argument("--category", help="Only this category")
    p_find.add_argument("--month", help="Only this month (YYYY-MM)")
    p_find.add_argument("--date", help="Only this date (YYYY-MM-DD)")
    p_find.add_argument("--year", type=int, help="Only this year (YYYY)")
    p_find.add_argument("--min-amount", type=float, help="Only show amounts >= this")
    p_find.add_argument("--max-amount", type=float, help="Only show amounts <= this")
    p_find.add_argument(
        "--sort",
        choices=["date", "amount", "category", "description"],
        default="date",
        help="Sort order (default: date)",
    )
    p_find.add_argument("--reverse", action="store_true", help="Reverse the order")
    p_find.add_argument("--exact", action="store_true", help="Match the whole description")
    p_find.add_argument("-n", "--limit", type=int, help="Only show the first N matches")
    p_find.add_argument("--offset", type=int, help="Skip the first N matches")
    p_find.add_argument("--json", action="store_true", help="Print as JSON")

    p_export = sub.add_parser("export", help="Export expenses to a CSV file")
    p_export.add_argument("path", help="Destination CSV path")
    p_export.add_argument("--month", help="Only this month (YYYY-MM)")
    p_export.add_argument("--date", help="Only this date (YYYY-MM-DD)")
    p_export.add_argument("--year", type=int, help="Only this year (YYYY)")
    p_export.add_argument("--category", help="Only this category")
    p_export.add_argument("--min-amount", type=float, help="Only include amounts >= this")
    p_export.add_argument("--max-amount", type=float, help="Only include amounts <= this")
    p_export.add_argument(
        "--sort",
        choices=["date", "amount", "category", "description"],
        help="Sort rows before exporting (default: current order)",
    )
    p_export.add_argument("--reverse", action="store_true", help="Reverse the export order")
    p_export.add_argument(
        "--format",
        choices=["csv", "json"],
        default="csv",
        help="Output format (default: csv)",
    )
    p_export.add_argument("--json", action="store_true", help="Print export summary as JSON")

    p_import = sub.add_parser("import", help="Import expenses from a CSV file")
    p_import.add_argument("path", help="Source CSV or JSON path")
    p_import.add_argument(
        "--format",
        choices=["csv", "json"],
        default="csv",
        help="Input format (default: csv)",
    )
    p_import.add_argument("--dry-run", action="store_true", help="Check the file without saving")
    p_import.add_argument("--skip-duplicates", action="store_true", help="Skip rows already in the store")
    p_import.add_argument("--skip-invalid", action="store_true", help="Skip rows that cannot be parsed")
    p_import.add_argument("--json", action="store_true", help="Print import result as JSON")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    month = getattr(args, "month", None)
    if month is not None and not _is_month(month):
        print("error: --month must be YYYY-MM", file=sys.stderr)
        return 1
    copy_from = getattr(args, "copy_from", None)
    if copy_from is not None and not _is_month(copy_from):
        print("error: --copy-from must be YYYY-MM", file=sys.stderr)
        return 1
    year = getattr(args, "year", None)
    if year is not None and not (1 <= year <= 9999):
        print("error: --year must be between 1 and 9999", file=sys.stderr)
        return 1
    min_amount = getattr(args, "min_amount", None)
    max_amount = getattr(args, "max_amount", None)
    if (min_amount is not None and not math.isfinite(min_amount)) or (
        max_amount is not None and not math.isfinite(max_amount)
    ):
        print("error: amount filters must be finite numbers", file=sys.stderr)
        return 1
    if min_amount is not None and max_amount is not None and min_amount > max_amount:
        print("error: --min-amount must be <= --max-amount", file=sys.stderr)
        return 1
    store = ExpenseStore()

    if args.command == "add":
        if not math.isfinite(args.amount) or args.amount <= 0:
            print("error: amount must be positive and finite", file=sys.stderr)
            return 1
        if not args.description.strip():
            print("error: description must not be empty", file=sys.stderr)
            return 1
        if not args.category.strip():
            print("error: category must not be empty", file=sys.stderr)
            return 1
        kwargs: dict = {}
        if args.date:
            try:
                parsed_date = datetime.strptime(args.date, "%Y-%m-%d").date().isoformat()
            except ValueError:
                print("error: date must be YYYY-MM-DD", file=sys.stderr)
                return 1
            kwargs["created_at"] = f"{parsed_date}T00:00:00+00:00"
        expense = Expense(
            amount=args.amount,
            description=args.description.strip(),
            category=args.category.strip(),
            **kwargs,
        )
        if args.dry_run:
            if args.json:
                import json

                print(json.dumps(expense.to_dict(), indent=2))
                return 0
            print(f"Would add: {args.description} ({args.amount:.2f})")
            return 0
        store.add(expense)
        if args.json:
            import json

            print(json.dumps(expense.to_dict(), indent=2))
            return 0
        print(f"Added: {args.description} ({args.amount:.2f})")
        return 0

    if args.command == "list":
        date_filter = None
        if args.date is not None:
            date_filter = _parse_date(args.date)
            if date_filter is None:
                print("error: --date must be YYYY-MM-DD", file=sys.stderr)
                return 1
        expenses = store.list()
        if args.category:
            expenses = [e for e in expenses if e.category == args.category]
        if args.month:
            expenses = [e for e in expenses if e.created_at[:7] == args.month]
        if date_filter is not None:
            expenses = [e for e in expenses if e.created_at[:10] == date_filter]
        if args.year is not None:
            expenses = [e for e in expenses if e.created_at[:4] == f"{args.year:04d}"]
        if args.min_amount is not None:
            expenses = [e for e in expenses if e.amount >= args.min_amount]
        if args.max_amount is not None:
            expenses = [e for e in expenses if e.amount <= args.max_amount]
        if args.sort == "date":
            expenses = sorted(expenses, key=lambda e: e.created_at)
        elif args.sort == "amount":
            expenses = sorted(expenses, key=lambda e: e.amount, reverse=True)
        elif args.sort == "description":
            expenses = sorted(expenses, key=lambda e: e.description.lower())
        elif args.sort == "category":
            expenses = sorted(expenses, key=lambda e: (e.category.lower(), e.created_at))
        if args.reverse:
            expenses = list(reversed(expenses))
        if args.offset is not None:
            if args.offset < 0:
                print("error: --offset must be >= 0", file=sys.stderr)
                return 1
            expenses = expenses[args.offset :]
        if args.limit is not None:
            if args.limit < 0:
                print("error: --limit must be >= 0", file=sys.stderr)
                return 1
            expenses = expenses[: args.limit]
        if not expenses:
            if args.json:
                import json

                print(json.dumps([], indent=2))
                return 0
            print("No expenses yet.")
            return 0
        if args.json:
            import json

            print(json.dumps([e.to_dict() for e in expenses], indent=2))
            return 0
        for i, e in enumerate(expenses, start=1):
            print(f"{i}. {e.created_at[:10]}  {e.amount:8.2f}  [{e.category}] {e.description}")
        return 0

    if args.command == "delete":
        if args.index is not None and (
            args.category or args.month or args.year is not None
        ):
            print("error: use either an index or filters", file=sys.stderr)
            return 1
        if args.year is not None and args.month:
            print("error: use --year alone or with --category", file=sys.stderr)
            return 1
        if args.year is not None and args.category:
            prefix = f"{args.year:04d}-"
            matches = [
                e
                for e in store.list()
                if e.created_at.startswith(prefix) and e.category == args.category
            ]
            if args.dry_run:
                if args.json:
                    import json

                    print(
                        json.dumps(
                            {
                                "would_delete": len(matches),
                                "year": args.year,
                                "category": args.category,
                            },
                            indent=2,
                        )
                    )
                    return 0
                print(
                    f"Would delete {len(matches)} expense(s) in category "
                    f"'{args.category}' for {args.year}"
                )
                return 0
            removed = store.delete_filtered(year=args.year, category=args.category)
            if args.json:
                import json

                print(
                    json.dumps(
                        {
                            "deleted": removed,
                            "year": args.year,
                            "category": args.category,
                        },
                        indent=2,
                    )
                )
                return 0
            print(
                f"Deleted {removed} expense(s) in category "
                f"'{args.category}' for {args.year}"
            )
            return 0
        if args.year is not None:
            if args.dry_run:
                count = len([e for e in store.list() if e.created_at[:4] == f"{args.year:04d}"])
                if args.json:
                    import json

                    print(json.dumps({"would_delete": count, "year": args.year}, indent=2))
                    return 0
                print(f"Would delete {count} expense(s) in {args.year}")
                return 0
            removed = store.delete_year(args.year)
            if args.json:
                import json

                print(json.dumps({"deleted": removed, "year": args.year}, indent=2))
                return 0
            print(f"Deleted {removed} expense(s) in {args.year}")
            return 0
        if args.category and args.month:
            matches = [
                e
                for e in store.list()
                if e.created_at[:7] == args.month and e.category == args.category
            ]
            if args.dry_run:
                if args.json:
                    import json

                    print(
                        json.dumps(
                            {
                                "would_delete": len(matches),
                                "month": args.month,
                                "category": args.category,
                            },
                            indent=2,
                        )
                    )
                    return 0
                print(
                    f"Would delete {len(matches)} expense(s) in category "
                    f"'{args.category}' for {args.month}"
                )
                return 0
            removed = store.delete_filtered(month=args.month, category=args.category)
            if args.json:
                import json

                print(
                    json.dumps(
                        {
                            "deleted": removed,
                            "month": args.month,
                            "category": args.category,
                        },
                        indent=2,
                    )
                )
                return 0
            print(
                f"Deleted {removed} expense(s) in category "
                f"'{args.category}' for {args.month}"
            )
            return 0
        if args.month:
            if args.dry_run:
                count = len([e for e in store.list() if e.created_at[:7] == args.month])
                if args.json:
                    import json

                    print(json.dumps({"would_delete": count, "month": args.month}, indent=2))
                    return 0
                print(f"Would delete {count} expense(s) in {args.month}")
                return 0
            removed = store.delete_month(args.month)
            if args.json:
                import json

                print(json.dumps({"deleted": removed, "month": args.month}, indent=2))
                return 0
            print(f"Deleted {removed} expense(s) in {args.month}")
            return 0
        if args.category:
            if args.dry_run:
                count = len(store.by_category(args.category))
                if args.json:
                    import json

                    print(
                        json.dumps(
                            {"would_delete": count, "category": args.category}, indent=2
                        )
                    )
                    return 0
                print(f"Would delete {count} expense(s) in category '{args.category}'")
                return 0
            removed = store.delete_category(args.category)
            if args.json:
                import json

                print(
                    json.dumps(
                        {"deleted": removed, "category": args.category}, indent=2
                    )
                )
                return 0
            print(f"Deleted {removed} expense(s) in category '{args.category}'")
            return 0
        if args.index is None:
            print("error: provide an index or --category", file=sys.stderr)
            return 1
        if args.dry_run:
            expenses = store.list()
            if args.index < 1 or args.index > len(expenses):
                print(f"error: no expense at position {args.index}", file=sys.stderr)
                return 1
            expense = expenses[args.index - 1]
            if args.json:
                import json

                print(json.dumps({"would_delete": expense.to_dict()}, indent=2))
                return 0
            print(f"Would delete: {expense.description} ({expense.amount:.2f})")
            return 0
        try:
            removed = store.delete(args.index)
        except IndexError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        if args.json:
            import json

            print(json.dumps(removed.to_dict(), indent=2))
            return 0
        print(f"Deleted: {removed.description} ({removed.amount:.2f})")
        return 0

    if args.command == "edit":
        if (
            args.amount is None
            and args.description is None
            and args.category is None
            and args.date is None
        ):
            print("error: provide at least one field to update", file=sys.stderr)
            return 1
        if args.amount is not None and (
            not math.isfinite(args.amount) or args.amount <= 0
        ):
            print("error: amount must be positive and finite", file=sys.stderr)
            return 1
        if args.description is not None and not args.description.strip():
            print("error: description must not be empty", file=sys.stderr)
            return 1
        if args.category is not None and not args.category.strip():
            print("error: category must not be empty", file=sys.stderr)
            return 1
        new_description = (
            args.description.strip() if args.description is not None else None
        )
        new_category = args.category.strip() if args.category is not None else None
        new_date: str | None = None
        if args.date:
            try:
                new_date = datetime.strptime(args.date, "%Y-%m-%d").date().isoformat()
            except ValueError:
                print("error: date must be YYYY-MM-DD", file=sys.stderr)
                return 1
        if args.dry_run:
            expenses = store.list()
            if args.index < 1 or args.index > len(expenses):
                print(f"error: no expense at position {args.index}", file=sys.stderr)
                return 1
            e = expenses[args.index - 1]
            new_amount = args.amount if args.amount is not None else e.amount
            new_desc = new_description if new_description is not None else e.description
            new_cat = new_category if new_category is not None else e.category
            new_date = new_date if new_date is not None else e.created_at[:10]
            if args.json:
                import json

                print(
                    json.dumps(
                        {
                            "would_update": {
                                "index": args.index,
                                "amount": new_amount,
                                "description": new_desc,
                                "category": new_cat,
                                "date": new_date,
                            }
                        },
                        indent=2,
                    )
                )
                return 0
            print(
                f"Would update #{args.index}: {new_desc} ({new_amount:.2f}) "
                f"[{new_cat}] on {new_date}"
            )
            return 0
        try:
            updated = store.edit(
                args.index,
                amount=args.amount,
                description=new_description,
                category=new_category,
                date=new_date,
            )
        except IndexError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        if args.json:
            import json

            print(json.dumps(updated.to_dict(), indent=2))
            return 0
        print(f"Updated #{args.index}: {updated.description} ({updated.amount:.2f}) [{updated.category}]")
        return 0

    if args.command == "total":
        date_filter = None
        if args.date is not None:
            date_filter = _parse_date(args.date)
            if date_filter is None:
                print("error: --date must be YYYY-MM-DD", file=sys.stderr)
                return 1
        expenses = store.list()
        if args.month:
            expenses = [e for e in expenses if e.created_at[:7] == args.month]
        if date_filter is not None:
            expenses = [e for e in expenses if e.created_at[:10] == date_filter]
        if args.year is not None:
            expenses = [e for e in expenses if e.created_at[:4] == f"{args.year:04d}"]
        if args.category:
            expenses = [e for e in expenses if e.category == args.category]
        if args.min_amount is not None:
            expenses = [e for e in expenses if e.amount >= args.min_amount]
        if args.max_amount is not None:
            expenses = [e for e in expenses if e.amount <= args.max_amount]
        total = round(sum(e.amount for e in expenses), 2)
        if args.json:
            import json

            payload = {"total": total}
            if args.with_count:
                payload["count"] = len(expenses)
            print(json.dumps(payload, indent=2))
            return 0
        if args.with_count:
            print(f"Total: {total:.2f} ({len(expenses)} expense(s))")
        else:
            print(f"Total: {total:.2f}")
        return 0

    if args.command == "summary":
        summary = store.monthly_summary(
            args.category,
            min_amount=args.min_amount,
            max_amount=args.max_amount,
        )
        if args.month:
            summary = {m: t for m, t in summary.items() if m == args.month}
        if args.year:
            prefix = f"{args.year:04d}-"
            summary = {m: t for m, t in summary.items() if m.startswith(prefix)}
        counts = (
            store.monthly_counts(
                args.category,
                min_amount=args.min_amount,
                max_amount=args.max_amount,
            )
            if args.sort == "count" or args.with_count
            else {}
        )
        if args.sort == "total":
            summary = dict(sorted(summary.items(), key=lambda item: (-item[1], item[0])))
        elif args.sort == "count":
            summary = dict(
                sorted(summary.items(), key=lambda item: (-counts.get(item[0], 0), item[0]))
            )
        if args.reverse:
            summary = dict(reversed(list(summary.items())))
        if not summary:
            if args.json:
                import json

                print(json.dumps({}, indent=2))
                return 0
            print("No expenses yet.")
            return 0
        if args.json:
            import json

            if args.with_count:
                payload = {
                    month: {"total": total, "count": counts.get(month, 0)}
                    for month, total in summary.items()
                }
                print(json.dumps(payload, indent=2))
                return 0
            print(json.dumps(summary, indent=2))
            return 0
        for month, total in summary.items():
            if args.with_count:
                print(f"{month}  {total:8.2f}  ({counts.get(month, 0)})")
            else:
                print(f"{month}  {total:8.2f}")
        return 0

    if args.command == "export":
        date_filter = None
        if args.date is not None:
            date_filter = _parse_date(args.date)
            if date_filter is None:
                print("error: --date must be YYYY-MM-DD", file=sys.stderr)
                return 1
        expenses = store.list()
        if args.month:
            expenses = [e for e in expenses if e.created_at[:7] == args.month]
        if date_filter is not None:
            expenses = [e for e in expenses if e.created_at[:10] == date_filter]
        if args.year is not None:
            expenses = [e for e in expenses if e.created_at[:4] == f"{args.year:04d}"]
        if args.category:
            expenses = [e for e in expenses if e.category == args.category]
        if args.min_amount is not None:
            expenses = [e for e in expenses if e.amount >= args.min_amount]
        if args.max_amount is not None:
            expenses = [e for e in expenses if e.amount <= args.max_amount]
        if args.sort == "amount":
            expenses = sorted(expenses, key=lambda e: e.amount, reverse=True)
        elif args.sort == "description":
            expenses = sorted(expenses, key=lambda e: e.description.lower())
        elif args.sort == "category":
            expenses = sorted(expenses, key=lambda e: (e.category.lower(), e.created_at))
        elif args.sort == "date":
            expenses = sorted(expenses, key=lambda e: e.created_at)
        if args.reverse:
            expenses = list(reversed(expenses))
        try:
            if args.format == "json":
                count = store.export_json(args.path, expenses)
            else:
                count = store.export_csv(args.path, expenses)
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        if args.json:
            import json

            print(
                json.dumps(
                    {"path": args.path, "count": count, "format": args.format},
                    indent=2,
                )
            )
            return 0
        print(f"Exported {count} expense(s) to {args.path}")
        return 0

    if args.command == "import":
        importer = store.import_json if args.format == "json" else store.import_csv
        try:
            count = importer(
                args.path,
                dry_run=args.dry_run,
                skip_duplicates=args.skip_duplicates,
                skip_invalid=args.skip_invalid,
            )
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        if args.json:
            import json

            print(json.dumps({"path": args.path, "count": count, "dry_run": args.dry_run}, indent=2))
            return 0
        if args.dry_run:
            print(f"Would import {count} expense(s) from {args.path}")
            return 0
        print(f"Imported {count} expense(s) from {args.path}")
        return 0

    if args.command == "categories":
        totals = store.category_totals(
            args.month,
            args.year,
            min_amount=args.min_amount,
            max_amount=args.max_amount,
        )
        counts = (
            store.category_counts(
                args.month,
                args.year,
                min_amount=args.min_amount,
                max_amount=args.max_amount,
            )
            if args.sort == "count" or args.with_count
            else {}
        )
        if args.sort == "total":
            totals = dict(sorted(totals.items(), key=lambda item: (-item[1], item[0])))
        elif args.sort == "count":
            totals = dict(sorted(totals.items(), key=lambda item: (-counts.get(item[0], 0), item[0])))
        if args.reverse:
            totals = dict(reversed(list(totals.items())))
        if not totals:
            if args.json:
                import json

                print(json.dumps({}, indent=2))
                return 0
            print("No expenses yet.")
            return 0
        if args.json:
            import json

            if args.with_count:
                payload = {
                    category: {"total": total, "count": counts.get(category, 0)}
                    for category, total in totals.items()
                }
                print(json.dumps(payload, indent=2))
                return 0
            print(json.dumps(totals, indent=2))
            return 0
        for category, total in totals.items():
            if args.with_count:
                print(f"{category:15} {total:8.2f}  ({counts.get(category, 0)})")
            else:
                print(f"{category:15} {total:8.2f}")
        return 0

    if args.command == "rename-category":
        if args.year is not None and args.month:
            print("error: use --month or --year, not both", file=sys.stderr)
            return 1
        old = args.old.strip()
        new = args.new.strip()
        if not old or not new:
            print("error: category names must not be empty", file=sys.stderr)
            return 1
        if old == new:
            print("error: old and new category are the same", file=sys.stderr)
            return 1
        scope = f" in {args.month}" if args.month else (
            f" in {args.year}" if args.year is not None else ""
        )
        if args.dry_run:
            count = len(store.by_category(old, month=args.month, year=args.year))
            if args.json:
                import json

                payload = {"would_rename": count, "from": old, "to": new}
                if args.month:
                    payload["month"] = args.month
                if args.year is not None:
                    payload["year"] = args.year
                print(json.dumps(payload, indent=2))
                return 0
            print(f"Would rename {count} expense(s) from '{old}' to '{new}'{scope}")
            return 0
        changed = store.rename_category(
            old, new, month=args.month, year=args.year
        )
        if args.json:
            import json

            payload = {"renamed": changed, "from": old, "to": new}
            if args.month:
                payload["month"] = args.month
            if args.year is not None:
                payload["year"] = args.year
            print(json.dumps(payload, indent=2))
            return 0
        print(f"Renamed {changed} expense(s) from '{old}' to '{new}'{scope}")
        return 0

    if args.command == "find":
        query = args.query.strip()
        if not query:
            print("error: query must not be empty", file=sys.stderr)
            return 1
        date_filter = None
        if args.date is not None:
            date_filter = _parse_date(args.date)
            if date_filter is None:
                print("error: --date must be YYYY-MM-DD", file=sys.stderr)
                return 1
        matches = store.find(query, args.exact)
        if args.category:
            matches = [e for e in matches if e.category == args.category]
        if args.month:
            matches = [e for e in matches if e.created_at[:7] == args.month]
        if date_filter is not None:
            matches = [e for e in matches if e.created_at[:10] == date_filter]
        if args.year is not None:
            matches = [e for e in matches if e.created_at[:4] == f"{args.year:04d}"]
        if args.min_amount is not None:
            matches = [e for e in matches if e.amount >= args.min_amount]
        if args.max_amount is not None:
            matches = [e for e in matches if e.amount <= args.max_amount]
        if args.sort == "amount":
            matches = sorted(matches, key=lambda e: e.amount, reverse=True)
        elif args.sort == "category":
            matches = sorted(matches, key=lambda e: (e.category.lower(), e.created_at))
        elif args.sort == "description":
            matches = sorted(matches, key=lambda e: e.description.lower())
        else:
            matches = sorted(matches, key=lambda e: e.created_at)
        if args.reverse:
            matches = list(reversed(matches))
        if args.offset is not None:
            if args.offset < 0:
                print("error: --offset must be >= 0", file=sys.stderr)
                return 1
            matches = matches[args.offset :]
        if args.limit is not None:
            if args.limit < 0:
                print("error: --limit must be >= 0", file=sys.stderr)
                return 1
            matches = matches[: args.limit]
        if not matches:
            if args.json:
                import json

                print(json.dumps([], indent=2))
                return 0
            print("No matching expenses.")
            return 0
        if args.json:
            import json

            print(json.dumps([e.to_dict() for e in matches], indent=2))
            return 0
        for e in matches:
            print(f"{e.created_at[:10]}  {e.amount:8.2f}  [{e.category}] {e.description}")
        return 0

    if args.command == "stats":
        date_filter = None
        if args.date is not None:
            date_filter = _parse_date(args.date)
            if date_filter is None:
                print("error: --date must be YYYY-MM-DD", file=sys.stderr)
                return 1
        s = store.stats(
            args.month,
            args.category,
            args.year,
            args.extended,
            min_amount=args.min_amount,
            max_amount=args.max_amount,
            date=date_filter,
        )
        if args.json:
            import json

            print(json.dumps(s, indent=2))
            return 0
        print(f"Count:   {s['count']}")
        print(f"Total:   {s['total']:.2f}")
        print(f"Average: {s['average']:.2f}")
        print(f"Largest: {s['largest']:.2f}")
        if args.extended:
            print(f"Smallest: {s['smallest']:.2f}")
            print(f"Median:  {s['median']:.2f}")
        return 0

    if args.command == "top":
        date_filter = None
        if args.date is not None:
            date_filter = _parse_date(args.date)
            if date_filter is None:
                print("error: --date must be YYYY-MM-DD", file=sys.stderr)
                return 1
        if args.n < 0:
            print("error: -n must be >= 0", file=sys.stderr)
            return 1
        if args.offset < 0:
            print("error: --offset must be >= 0", file=sys.stderr)
            return 1
        items = store.top(
            args.n,
            args.month,
            args.category,
            args.year,
            min_amount=args.min_amount,
            max_amount=args.max_amount,
            offset=args.offset,
            date=date_filter,
        )
        if args.reverse:
            items = list(reversed(items))
        if args.json:
            import json

            print(json.dumps([e.to_dict() for e in items], indent=2))
            return 0
        for e in items:
            print(f"{e.amount:8.2f}  [{e.category}] {e.description}")
        return 0

    if args.command == "weekly":
        if args.year is not None and args.month:
            print("error: use --month or --year, not both", file=sys.stderr)
            return 1
        if args.year is not None:
            totals = store.weekly_totals(
                year=args.year,
                category=args.category,
                min_amount=args.min_amount,
                max_amount=args.max_amount,
            )
        else:
            month = args.month or datetime.now(timezone.utc).strftime("%Y-%m")
            totals = store.weekly_totals(
                month=month,
                category=args.category,
                min_amount=args.min_amount,
                max_amount=args.max_amount,
            )
        if args.sort == "total":
            totals = dict(
                sorted(totals.items(), key=lambda item: (-item[1], item[0]))
            )
        if args.reverse:
            totals = dict(reversed(list(totals.items())))
        if not totals:
            if args.json:
                import json

                print(json.dumps({}, indent=2))
                return 0
            print("No expenses yet.")
            return 0
        if args.json:
            import json

            print(json.dumps(totals, indent=2))
            return 0
        for week, total in totals.items():
            print(f"{week}  {total:8.2f}")
        return 0

    if args.command == "report":
        if args.year is not None and args.month:
            print("error: use --month or --year, not both", file=sys.stderr)
            return 1
        if args.year is not None:
            r = store.yearly_report(
                args.year,
                args.category,
                min_amount=args.min_amount,
                max_amount=args.max_amount,
                with_count=args.with_count,
            )
            r["months"] = _sort_totals(r["months"], args.sort, args.reverse)
            r["categories"] = _sort_totals(r["categories"], args.sort, args.reverse)
            if args.with_count:
                r["month_counts"] = {
                    month: r["month_counts"][month] for month in r["months"]
                }
                r["category_counts"] = {
                    category: r["category_counts"][category]
                    for category in r["categories"]
                }
            if args.json:
                import json

                print(json.dumps(r, indent=2))
                return 0
            print(f"Report for {r['year']}: {r['count']} expense(s), total {r['total']:.2f}")
            for month, total in r["months"].items():
                if args.with_count:
                    print(
                        f"  {month:15} {total:8.2f}  ({r['month_counts'][month]})"
                    )
                else:
                    print(f"  {month:15} {total:8.2f}")
            for category, total in r["categories"].items():
                if args.with_count:
                    print(
                        f"  {category:15} {total:8.2f}  "
                        f"({r['category_counts'][category]})"
                    )
                else:
                    print(f"  {category:15} {total:8.2f}")
            return 0
        month = args.month or datetime.now(timezone.utc).strftime("%Y-%m")
        r = store.report(
            month,
            args.category,
            min_amount=args.min_amount,
            max_amount=args.max_amount,
            with_count=args.with_count,
        )
        r["categories"] = _sort_totals(r["categories"], args.sort, args.reverse)
        if args.with_count:
            r["category_counts"] = {
                category: r["category_counts"][category] for category in r["categories"]
            }
        if args.json:
            import json

            print(json.dumps(r, indent=2))
            return 0
        print(f"Report for {r['month']}: {r['count']} expense(s), total {r['total']:.2f}")
        for category, total in r["categories"].items():
            if args.with_count:
                print(
                    f"  {category:15} {total:8.2f}  "
                    f"({r['category_counts'][category]})"
                )
            else:
                print(f"  {category:15} {total:8.2f}")
        return 0

    if args.command == "daily":
        if args.year is not None and args.month:
            print("error: use --month or --year, not both", file=sys.stderr)
            return 1
        if args.year is not None:
            totals = store.daily_totals_year(
                args.year,
                args.category,
                min_amount=args.min_amount,
                max_amount=args.max_amount,
            )
        else:
            month = args.month or datetime.now(timezone.utc).strftime("%Y-%m")
            totals = store.daily_totals(
                month,
                args.category,
                min_amount=args.min_amount,
                max_amount=args.max_amount,
            )
        if args.sort == "total":
            totals = dict(
                sorted(totals.items(), key=lambda item: (-item[1], item[0]))
            )
        if args.reverse:
            totals = dict(reversed(list(totals.items())))
        if not totals:
            if args.json:
                import json

                print(json.dumps({}, indent=2))
                return 0
            print("No expenses yet.")
            return 0
        if args.json:
            import json

            print(json.dumps(totals, indent=2))
            return 0
        for day, total in totals.items():
            print(f"{day}  {total:8.2f}")
        return 0

    if args.command == "duplicates":
        date_filter = None
        if args.date is not None:
            date_filter = _parse_date(args.date)
            if date_filter is None:
                print("error: --date must be YYYY-MM-DD", file=sys.stderr)
                return 1
        if args.min_count < 2:
            print("error: --min-count must be at least 2", file=sys.stderr)
            return 1
        groups = store.duplicates(
            args.month,
            args.category,
            args.min_count,
            args.year,
            by_category=args.by_category,
            min_amount=args.min_amount,
            max_amount=args.max_amount,
            date=date_filter,
        )
        if args.sort == "count":
            groups = sorted(groups, key=lambda g: (-len(g), -g[0].amount))
        elif args.sort == "amount":
            groups = sorted(groups, key=lambda g: (-g[0].amount, -len(g)))
        elif args.sort == "description":
            groups = sorted(groups, key=lambda g: g[0].description.lower())
        if args.reverse:
            groups = list(reversed(groups))
        if not groups:
            if args.json:
                import json

                print(json.dumps([], indent=2))
                return 0
            print("No duplicates found.")
            return 0
        if args.json:
            import json

            print(json.dumps([[e.to_dict() for e in g] for g in groups], indent=2))
            return 0
        for group in groups:
            print(f"{group[0].amount:8.2f}  {group[0].description}  (x{len(group)})")
        return 0

    if args.command == "budget":
        month = args.month or datetime.now(timezone.utc).strftime("%Y-%m")
        if args.year is not None and not args.list:
            print("error: use --year with --list", file=sys.stderr)
            return 1
        if not args.list and (args.sort != "month" or args.reverse):
            print("error: use --sort and --reverse with --list", file=sys.stderr)
            return 1
        if args.over_budget and not args.list:
            print("error: use --over-budget with --list", file=sys.stderr)
            return 1
        if args.dry_run and not args.copy_from and not args.clear:
            print("error: use --dry-run with --copy-from", file=sys.stderr)
            return 1
        if args.copy_from:
            if args.amount is not None or args.clear or args.list:
                print("error: use --copy-from alone with --month", file=sys.stderr)
                return 1
            if args.copy_from == month:
                print(
                    "error: target month must differ from --copy-from",
                    file=sys.stderr,
                )
                return 1
            source = store.get_budget(args.copy_from)
            if source is None:
                print(f"No budget set for {args.copy_from}.", file=sys.stderr)
                return 1
            if args.dry_run:
                if args.json:
                    import json

                    print(
                        json.dumps(
                            {
                                "month": month,
                                "budget": source,
                                "copied_from": args.copy_from,
                                "dry_run": True,
                            },
                            indent=2,
                        )
                    )
                    return 0
                print(f"Would copy budget {source:.2f} from {args.copy_from} to {month}")
                return 0
            store.set_budget(month, source)
            if args.json:
                import json

                print(
                    json.dumps(
                        {"month": month, "budget": source, "copied_from": args.copy_from},
                        indent=2,
                    )
                )
                return 0
            print(f"Copied budget {source:.2f} from {args.copy_from} to {month}")
            return 0
        if args.list:
            if args.amount is not None or args.clear:
                print("error: use --list alone", file=sys.stderr)
                return 1
            budgets = store.list_budgets()
            if args.year is not None:
                prefix = f"{args.year:04d}-"
                budgets = {m: b for m, b in budgets.items() if m.startswith(prefix)}
            if not budgets:
                if args.json:
                    import json

                    print(json.dumps({}, indent=2))
                    return 0
                print("No budgets set.")
                return 0
            rows = {}
            for m, b in budgets.items():
                spent = store.month_total(m)
                rows[m] = {
                    "budget": b,
                    "spent": spent,
                    "remaining": round(b - spent, 2),
                }
            if args.over_budget:
                rows = {
                    m: row for m, row in rows.items() if row["remaining"] < 0
                }
            if not rows:
                if args.json:
                    import json

                    print(json.dumps({}, indent=2))
                    return 0
                print("No matching budgets.")
                return 0
            if args.sort == "budget":
                rows = dict(
                    sorted(rows.items(), key=lambda item: (-item[1]["budget"], item[0]))
                )
            elif args.sort == "spent":
                rows = dict(
                    sorted(rows.items(), key=lambda item: (-item[1]["spent"], item[0]))
                )
            elif args.sort == "remaining":
                rows = dict(
                    sorted(rows.items(), key=lambda item: (-item[1]["remaining"], item[0]))
                )
            if args.reverse:
                rows = dict(reversed(list(rows.items())))
            if args.json:
                import json

                print(json.dumps(rows, indent=2))
                return 0
            for m, row in rows.items():
                print(
                    f"{m}: budget {row['budget']:.2f}, spent {row['spent']:.2f}, "
                    f"remaining {row['remaining']:.2f}"
                )
            return 0
        if args.clear:
            if args.amount is not None:
                print("error: provide an amount or --clear, not both", file=sys.stderr)
                return 1
            if args.dry_run:
                current = store.get_budget(month)
                if args.json:
                    import json

                    print(
                        json.dumps(
                            {"month": month, "budget": current, "dry_run": True},
                            indent=2,
                        )
                    )
                    return 0
                if current is None:
                    print(f"No budget set for {month}.")
                else:
                    print(f"Would clear budget {current:.2f} for {month}")
                return 0
            removed = store.clear_budget(month)
            if args.json:
                import json

                print(json.dumps({"month": month, "budget": None}, indent=2))
                return 0
            print(f"Budget for {month} cleared" if removed else f"No budget set for {month}.")
            return 0
        if args.amount is not None:
            if not math.isfinite(args.amount) or args.amount <= 0:
                print("error: budget must be positive and finite", file=sys.stderr)
                return 1
            store.set_budget(month, args.amount)
            if args.json:
                import json

                print(json.dumps({"month": month, "budget": args.amount}, indent=2))
                return 0
            print(f"Budget for {month} set to {args.amount:.2f}")
            return 0
        budget = store.get_budget(month)
        spent = store.month_total(month)
        if args.json:
            import json

            remaining = round(budget - spent, 2) if budget is not None else None
            print(json.dumps({"month": month, "budget": budget, "spent": spent, "remaining": remaining}, indent=2))
            return 0
        if budget is None:
            print(f"No budget set for {month}. Spent: {spent:.2f}")
        else:
            remaining = budget - spent
            print(f"{month}: spent {spent:.2f} of {budget:.2f} -> {remaining:.2f} remaining")
        return 0

    if args.command == "clear":
        if args.dry_run:
            count = len(store.list())
            if args.json:
                import json

                print(json.dumps({"would_clear": count}, indent=2))
                return 0
            print(f"Would clear {count} expense(s)")
            return 0
        if not args.yes:
            print("refusing to clear without --yes", file=sys.stderr)
            return 1
        removed = store.clear()
        if args.json:
            import json

            print(json.dumps({"cleared": removed}, indent=2))
            return 0
        print(f"Cleared {removed} expense(s)")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())