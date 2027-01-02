"""Core storage and expense logic for expense-tracker-cli."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DATA_FILE = Path(__file__).resolve().parent.parent / "data.json"


def _normalize_created_at(value: object) -> str:
    """Validate an imported timestamp, defaulting blank values to now."""
    if value is None:
        return datetime.now(timezone.utc).isoformat()
    if not isinstance(value, str):
        raise ValueError("created_at must be an ISO date or datetime")
    if not value.strip():
        return datetime.now(timezone.utc).isoformat()
    try:
        datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("created_at must be an ISO date or datetime") from exc
    return value


@dataclass
class Expense:
    amount: float
    description: str
    category: str = "uncategorized"
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Expense":
        return cls(
            amount=float(data["amount"]),
            description=data["description"],
            category=data.get("category", "uncategorized"),
            created_at=data.get("created_at", ""),
        )


class ExpenseStore:
    """Reads and writes expenses to a JSON file."""

    def __init__(self, path: Path | str = DEFAULT_DATA_FILE) -> None:
        self.path = Path(path)

    def _load(self) -> list[Expense]:
        if not self.path.exists():
            return []
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        return [Expense.from_dict(item) for item in raw]

    def _save(self, expenses: list[Expense]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [e.to_dict() for e in expenses]
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def add(self, expense: Expense) -> Expense:
        expenses = self._load()
        expenses.append(expense)
        self._save(expenses)
        return expense

    def list(self) -> list[Expense]:
        return self._load()

    def in_month(self, month: str) -> list[Expense]:
        """Return expenses whose created_at falls in the given YYYY-MM month."""
        return [e for e in self._load() if e.created_at[:7] == month]

    def delete(self, index: int) -> Expense:
        """Delete the expense at the given 1-based index and return it."""
        expenses = self._load()
        if index < 1 or index > len(expenses):
            raise IndexError(f"no expense at position {index}")
        removed = expenses.pop(index - 1)
        self._save(expenses)
        return removed

    def edit(
        self,
        index: int,
        *,
        amount: float | None = None,
        description: str | None = None,
        category: str | None = None,
        date: str | None = None,
    ) -> Expense:
        """Update fields of the expense at the given 1-based index."""
        expenses = self._load()
        if index < 1 or index > len(expenses):
            raise IndexError(f"no expense at position {index}")
        expense = expenses[index - 1]
        if amount is not None:
            expense.amount = amount
        if description is not None:
            expense.description = description
        if category is not None:
            expense.category = category
        if date is not None:
            expense.created_at = f"{date}T00:00:00+00:00"
        self._save(expenses)
        return expense

    def total(self) -> float:
        return round(sum(e.amount for e in self._load()), 2)

    def stats(
        self,
        month: str | None = None,
        category: str | None = None,
        year: int | None = None,
        extended: bool = False,
        min_amount: float | None = None,
        max_amount: float | None = None,
        date: str | None = None,
    ) -> dict[str, float | int]:
        """Return count, total, average and largest expense, optionally filtered."""
        expenses = self.in_month(month) if month else self._load()
        if year is not None:
            prefix = f"{year:04d}-"
            expenses = [e for e in expenses if e.created_at.startswith(prefix)]
        if category:
            expenses = [e for e in expenses if e.category == category]
        if date is not None:
            expenses = [e for e in expenses if e.created_at[:10] == date]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        count = len(expenses)
        amounts = sorted(e.amount for e in expenses)
        total = round(sum(amounts), 2)
        average = round(total / count, 2) if count else 0.0
        largest = max(amounts, default=0.0)
        result: dict[str, float | int] = {
            "count": count,
            "total": total,
            "average": average,
            "largest": largest,
        }
        if extended:
            if count:
                mid = count // 2
                median = amounts[mid] if count % 2 else (amounts[mid - 1] + amounts[mid]) / 2
            else:
                median = 0.0
            result["smallest"] = min(amounts, default=0.0)
            result["median"] = round(median, 2)
        return result

    def top(
        self,
        n: int,
        month: str | None = None,
        category: str | None = None,
        year: int | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
        offset: int = 0,
        date: str | None = None,
    ) -> list[Expense]:
        """Return the n largest expenses, biggest first, optionally filtered."""
        expenses = self.in_month(month) if month else self._load()
        if year is not None:
            prefix = f"{year:04d}-"
            expenses = [e for e in expenses if e.created_at.startswith(prefix)]
        if category:
            expenses = [e for e in expenses if e.category == category]
        if date is not None:
            expenses = [e for e in expenses if e.created_at[:10] == date]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        return sorted(expenses, key=lambda e: e.amount, reverse=True)[offset : offset + n]

    def _budget_path(self) -> Path:
        return self.path.parent / "budget.json"

    def _load_budgets(self) -> dict[str, float]:
        if not self._budget_path().exists():
            return {}
        return json.loads(self._budget_path().read_text(encoding="utf-8"))

    def set_budget(self, month: str, amount: float) -> None:
        budgets = self._load_budgets()
        budgets[month] = amount
        self._budget_path().write_text(json.dumps(budgets, indent=2), encoding="utf-8")

    def get_budget(self, month: str) -> float | None:
        return self._load_budgets().get(month)

    def list_budgets(self) -> dict[str, float]:
        """Return every configured monthly budget, sorted by month."""
        return dict(sorted(self._load_budgets().items()))

    def clear_budget(self, month: str) -> bool:
        """Remove the budget for a month. Returns whether one was set."""
        budgets = self._load_budgets()
        if month not in budgets:
            return False
        del budgets[month]
        self._budget_path().write_text(json.dumps(budgets, indent=2), encoding="utf-8")
        return True

    def month_total(self, month: str) -> float:
        return round(sum(e.amount for e in self.in_month(month)), 2)

    def clear(self) -> int:
        """Delete all expenses. Returns the number removed."""
        expenses = self._load()
        self._save([])
        return len(expenses)

    def rename_category(
        self,
        old: str,
        new: str,
        month: str | None = None,
        year: int | None = None,
    ) -> int:
        """Rename a category on matching expenses. Returns the number changed."""
        expenses = self._load()
        prefix = f"{year:04d}-" if year is not None else None
        changed = 0
        for e in expenses:
            if (
                e.category == old
                and (month is None or e.created_at[:7] == month)
                and (prefix is None or e.created_at.startswith(prefix))
            ):
                e.category = new
                changed += 1
        if changed:
            self._save(expenses)
        return changed

    def delete_category(self, category: str) -> int:
        """Delete every expense in the given category. Returns the number removed."""
        expenses = self._load()
        kept = [e for e in expenses if e.category != category]
        removed = len(expenses) - len(kept)
        self._save(kept)
        return removed

    def delete_month(self, month: str) -> int:
        """Delete every expense in the given YYYY-MM month. Returns the number removed."""
        expenses = self._load()
        kept = [e for e in expenses if e.created_at[:7] != month]
        removed = len(expenses) - len(kept)
        self._save(kept)
        return removed

    def delete_year(self, year: int) -> int:
        """Delete every expense in the given YYYY year. Returns the number removed."""
        prefix = f"{year:04d}-"
        expenses = self._load()
        kept = [e for e in expenses if not e.created_at.startswith(prefix)]
        removed = len(expenses) - len(kept)
        self._save(kept)
        return removed

    def delete_filtered(
        self,
        *,
        month: str | None = None,
        category: str | None = None,
        year: int | None = None,
    ) -> int:
        """Delete expenses matching the given month/year and category filters."""
        expenses = self._load()
        prefix = f"{year:04d}-" if year is not None else None
        kept = [
            e
            for e in expenses
            if not (
                (month is None or e.created_at[:7] == month)
                and (prefix is None or e.created_at.startswith(prefix))
                and (category is None or e.category == category)
            )
        ]
        removed = len(expenses) - len(kept)
        self._save(kept)
        return removed

    def report(
        self,
        month: str,
        category: str | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
        with_count: bool = False,
    ) -> dict:
        """Return a summary for a month: count, total and per-category totals."""
        expenses = self.in_month(month)
        if category:
            expenses = [e for e in expenses if e.category == category]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        totals: dict[str, float] = {}
        counts: dict[str, int] = {}
        for e in expenses:
            totals[e.category] = round(totals.get(e.category, 0.0) + e.amount, 2)
            counts[e.category] = counts.get(e.category, 0) + 1
        result = {
            "month": month,
            "count": len(expenses),
            "total": round(sum(e.amount for e in expenses), 2),
            "categories": dict(sorted(totals.items())),
        }
        if with_count:
            result["category_counts"] = dict(sorted(counts.items()))
        return result

    def yearly_report(
        self,
        year: int,
        category: str | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
        with_count: bool = False,
    ) -> dict:
        """Return a summary for a year: count, total, monthly and category totals."""
        prefix = f"{year:04d}-"
        expenses = [e for e in self._load() if e.created_at.startswith(prefix)]
        if category:
            expenses = [e for e in expenses if e.category == category]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        months: dict[str, float] = {}
        categories: dict[str, float] = {}
        month_counts: dict[str, int] = {}
        category_counts: dict[str, int] = {}
        for e in expenses:
            month = e.created_at[:7]
            months[month] = round(months.get(month, 0.0) + e.amount, 2)
            categories[e.category] = round(categories.get(e.category, 0.0) + e.amount, 2)
            month_counts[month] = month_counts.get(month, 0) + 1
            category_counts[e.category] = category_counts.get(e.category, 0) + 1
        result = {
            "year": year,
            "count": len(expenses),
            "total": round(sum(e.amount for e in expenses), 2),
            "months": dict(sorted(months.items())),
            "categories": dict(sorted(categories.items())),
        }
        if with_count:
            result["month_counts"] = dict(sorted(month_counts.items()))
            result["category_counts"] = dict(sorted(category_counts.items()))
        return result

    def daily_totals(
        self,
        month: str,
        category: str | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
    ) -> dict[str, float]:
        """Return total spent per day (YYYY-MM-DD) for the given month."""
        totals: dict[str, float] = {}
        expenses = self.in_month(month)
        if category:
            expenses = [e for e in expenses if e.category == category]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        for e in expenses:
            day = e.created_at[:10]
            totals[day] = round(totals.get(day, 0.0) + e.amount, 2)
        return dict(sorted(totals.items()))

    def daily_totals_year(
        self,
        year: int,
        category: str | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
    ) -> dict[str, float]:
        """Return total spent per day (YYYY-MM-DD) for the given year."""
        prefix = f"{year:04d}-"
        totals: dict[str, float] = {}
        expenses = [e for e in self._load() if e.created_at.startswith(prefix)]
        if category:
            expenses = [e for e in expenses if e.category == category]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        for e in expenses:
            day = e.created_at[:10]
            totals[day] = round(totals.get(day, 0.0) + e.amount, 2)
        return dict(sorted(totals.items()))

    def weekly_totals(
        self,
        month: str | None = None,
        year: int | None = None,
        category: str | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
    ) -> dict[str, float]:
        """Return total spent per ISO week (YYYY-Www) for a month or year."""
        expenses = self._load()
        if month:
            expenses = [e for e in expenses if e.created_at[:7] == month]
        if year is not None:
            prefix = f"{year:04d}-"
            expenses = [e for e in expenses if e.created_at.startswith(prefix)]
        if category:
            expenses = [e for e in expenses if e.category == category]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        totals: dict[str, float] = {}
        for e in expenses:
            try:
                iso = datetime.fromisoformat(e.created_at[:10]).isocalendar()
            except ValueError:
                continue
            week = f"{iso.year}-W{iso.week:02d}"
            totals[week] = round(totals.get(week, 0.0) + e.amount, 2)
        return dict(sorted(totals.items()))

    def duplicates(
        self,
        month: str | None = None,
        category: str | None = None,
        min_count: int = 2,
        year: int | None = None,
        by_category: bool = False,
        min_amount: float | None = None,
        max_amount: float | None = None,
        date: str | None = None,
    ) -> list[list[Expense]]:
        """Return groups of expenses that share the same amount and description."""
        groups: dict[tuple, list[Expense]] = {}
        expenses = self.in_month(month) if month else self._load()
        if year is not None:
            prefix = f"{year:04d}-"
            expenses = [e for e in expenses if e.created_at.startswith(prefix)]
        if category:
            expenses = [e for e in expenses if e.category == category]
        if date is not None:
            expenses = [e for e in expenses if e.created_at[:10] == date]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        for e in expenses:
            key: tuple = (e.amount, e.description.lower())
            if by_category:
                key = (e.amount, e.description.lower(), e.category)
            groups.setdefault(key, []).append(e)
        return [g for g in groups.values() if len(g) >= min_count]

    def by_category(
        self,
        category: str,
        month: str | None = None,
        year: int | None = None,
    ) -> list[Expense]:
        expenses = self._load()
        if month is not None:
            expenses = [e for e in expenses if e.created_at[:7] == month]
        if year is not None:
            prefix = f"{year:04d}-"
            expenses = [e for e in expenses if e.created_at.startswith(prefix)]
        return [e for e in expenses if e.category == category]

    def category_totals(
        self,
        month: str | None = None,
        year: int | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
    ) -> dict[str, float]:
        """Return total spent per category, sorted by category name."""
        totals: dict[str, float] = {}
        expenses = self.in_month(month) if month else self._load()
        if year is not None:
            prefix = f"{year:04d}-"
            expenses = [e for e in expenses if e.created_at.startswith(prefix)]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        for e in expenses:
            totals[e.category] = round(totals.get(e.category, 0.0) + e.amount, 2)
        return dict(sorted(totals.items()))

    def category_counts(
        self,
        month: str | None = None,
        year: int | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
    ) -> dict[str, int]:
        """Return number of expenses per category, sorted by category name."""
        counts: dict[str, int] = {}
        expenses = self.in_month(month) if month else self._load()
        if year is not None:
            prefix = f"{year:04d}-"
            expenses = [e for e in expenses if e.created_at.startswith(prefix)]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        for e in expenses:
            counts[e.category] = counts.get(e.category, 0) + 1
        return dict(sorted(counts.items()))

    def find(self, query: str, exact: bool = False) -> list[Expense]:
        """Return expenses whose description contains query (case-insensitive)."""
        q = query.lower()
        if exact:
            return [e for e in self._load() if e.description.strip().lower() == q]
        return [e for e in self._load() if q in e.description.lower()]

    def monthly_summary(
        self,
        category: str | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
    ) -> dict[str, float]:
        """Return total spent per YYYY-MM month, sorted by month."""
        totals: dict[str, float] = {}
        expenses = self._load()
        if category:
            expenses = [e for e in expenses if e.category == category]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        for e in expenses:
            month = e.created_at[:7] or "unknown"
            totals[month] = round(totals.get(month, 0.0) + e.amount, 2)
        return dict(sorted(totals.items()))

    def monthly_counts(
        self,
        category: str | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
    ) -> dict[str, int]:
        """Return number of expenses per YYYY-MM month, sorted by month."""
        counts: dict[str, int] = {}
        expenses = self._load()
        if category:
            expenses = [e for e in expenses if e.category == category]
        if min_amount is not None:
            expenses = [e for e in expenses if e.amount >= min_amount]
        if max_amount is not None:
            expenses = [e for e in expenses if e.amount <= max_amount]
        for e in expenses:
            month = e.created_at[:7] or "unknown"
            counts[month] = counts.get(month, 0) + 1
        return dict(sorted(counts.items()))

    def export_csv(self, path: Path | str, expenses: list[Expense] | None = None) -> int:
        """Write expenses to a CSV file. Returns the number of rows."""
        import csv

        if expenses is None:
            expenses = self._load()
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["created_at", "amount", "category", "description"])
            for e in expenses:
                writer.writerow([e.created_at, e.amount, e.category, e.description])
        return len(expenses)

    def export_json(self, path: Path | str, expenses: list[Expense] | None = None) -> int:
        """Write expenses to a JSON file. Returns the number of rows."""
        if expenses is None:
            expenses = self._load()
        payload = [e.to_dict() for e in expenses]
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, indent=2))
        return len(expenses)

    def import_csv(
        self,
        path: Path | str,
        dry_run: bool = False,
        skip_duplicates: bool = False,
        skip_invalid: bool = False,
    ) -> int:
        """Import expenses from a CSV file. Returns the number of rows imported."""
        import csv

        existing = self._load()
        seen = {
            (e.created_at, e.amount, e.category, e.description.lower())
            for e in existing
        } if skip_duplicates else set()
        to_add: list[Expense] = []
        added = 0
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            fields = reader.fieldnames or []
            if "amount" not in fields or "description" not in fields:
                raise ValueError("CSV must include amount and description columns")
            for row in reader:
                try:
                    expense = Expense(
                        amount=float(row["amount"]),
                        description=row["description"],
                        category=row.get("category") or "uncategorized",
                        created_at=_normalize_created_at(row.get("created_at")),
                    )
                    expense.description = expense.description.strip()
                    expense.category = expense.category.strip()
                    if not math.isfinite(expense.amount) or expense.amount <= 0:
                        raise ValueError("amount must be positive and finite")
                    if not expense.description:
                        raise ValueError("description must not be empty")
                    if not expense.category:
                        raise ValueError("category must not be empty")
                except (AttributeError, KeyError, TypeError, ValueError):
                    if skip_invalid:
                        continue
                    raise
                key = (expense.created_at, expense.amount, expense.category, expense.description.lower())
                if skip_duplicates and key in seen:
                    continue
                seen.add(key)
                to_add.append(expense)
                added += 1
        if not dry_run and to_add:
            self._save(existing + to_add)
        return added

    def import_json(
        self,
        path: Path | str,
        dry_run: bool = False,
        skip_duplicates: bool = False,
        skip_invalid: bool = False,
    ) -> int:
        """Import expenses from a JSON file. Returns the number of rows imported."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON import expects a list of expenses")
        existing = self._load()
        seen = {
            (e.created_at, e.amount, e.category, e.description.lower())
            for e in existing
        } if skip_duplicates else set()
        to_add: list[Expense] = []
        added = 0
        for item in data:
            try:
                expense = Expense.from_dict(item)
                expense.created_at = _normalize_created_at(expense.created_at)
                expense.description = expense.description.strip()
                expense.category = expense.category.strip()
                if not math.isfinite(expense.amount) or expense.amount <= 0:
                    raise ValueError("amount must be positive and finite")
                if not expense.description:
                    raise ValueError("description must not be empty")
                if not expense.category:
                    raise ValueError("category must not be empty")
            except (AttributeError, KeyError, TypeError, ValueError):
                if skip_invalid:
                    continue
                raise
            key = (expense.created_at, expense.amount, expense.category, expense.description.lower())
            if skip_duplicates and key in seen:
                continue
            seen.add(key)
            to_add.append(expense)
            added += 1
        if not dry_run and to_add:
            self._save(existing + to_add)
        return added