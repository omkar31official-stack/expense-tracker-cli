import expense_tracker.cli as cli
from expense_tracker.store import ExpenseStore


def _use_tmp_store(monkeypatch, tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    monkeypatch.setattr(cli, "ExpenseStore", lambda *a, **k: store)
    return store


def test_add_and_list(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    assert cli.main(["add", "12.5", "Lunch", "--category", "food"]) == 0
    assert cli.main(["list"]) == 0
    out = capsys.readouterr().out
    assert "Lunch" in out and "12.50" in out


def test_add_rejects_non_positive(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    assert cli.main(["add", "-5", "Bad"]) == 1
    assert "must be positive" in capsys.readouterr().err


def test_add_rejects_empty_description(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    assert cli.main(["add", "5", "   "]) == 1
    assert "must not be empty" in capsys.readouterr().err


def test_delete_flow(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee"])
    assert cli.main(["delete", "1"]) == 0
    assert "Deleted" in capsys.readouterr().out
    assert cli.main(["total"]) == 0
    assert "Total: 0.00" in capsys.readouterr().out


def test_list_sort_amount(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "cheap"])
    cli.main(["add", "50", "pricey"])
    capsys.readouterr()  # clear add output
    assert cli.main(["list", "--sort", "amount"]) == 0
    out = capsys.readouterr().out
    assert out.index("pricey") < out.index("cheap")


def test_clear_requires_yes(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee"])
    capsys.readouterr()
    assert cli.main(["clear"]) == 1
    assert "without --yes" in capsys.readouterr().err
    assert cli.main(["clear", "--yes"]) == 0
    assert "Cleared 1" in capsys.readouterr().out


def test_list_limit(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    for i in range(5):
        cli.main(["add", str(i + 1), f"item{i}"])
    capsys.readouterr()
    assert cli.main(["list", "-n", "2"]) == 0
    out = capsys.readouterr().out
    assert "item0" in out and "item1" in out and "item2" not in out


def test_list_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee"])
    capsys.readouterr()
    assert cli.main(["list", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert isinstance(data, list) and len(data) == 1
    assert data[0]["description"] == "Coffee"


def test_total_filters(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food"])
    cli.main(["add", "5", "Bus", "--category", "travel"])
    capsys.readouterr()
    assert cli.main(["total", "--category", "food"]) == 0
    assert "Total: 10.00" in capsys.readouterr().out
    assert cli.main(["total"]) == 0
    assert "Total: 15.00" in capsys.readouterr().out


def test_report_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food"])
    capsys.readouterr()
    assert cli.main(["report", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert "month" in data and "total" in data and "categories" in data
    assert data["total"] == 10.0


def test_version_flag(capsys):
    import pytest

    with pytest.raises(SystemExit) as exc:
        cli.main(["--version"])
    assert exc.value.code == 0
    assert "expense" in capsys.readouterr().out


def test_export_filters(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food"])
    cli.main(["add", "5", "Bus", "--category", "travel"])
    capsys.readouterr()
    out = tmp_path / "food.csv"
    assert cli.main(["export", str(out), "--category", "food"]) == 0
    text = out.read_text()
    assert "Coffee" in text and "Bus" not in text


def test_summary_month(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "A"])
    capsys.readouterr()
    # current month only; filter to a month with no expenses
    assert cli.main(["summary", "--month", "1999-01"]) == 0
    assert "No expenses yet." in capsys.readouterr().out


def test_stats_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "A"])
    cli.main(["add", "20", "B"])
    capsys.readouterr()
    assert cli.main(["stats", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["count"] == 2 and data["total"] == 30.0 and data["largest"] == 20.0


def test_categories_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food"])
    cli.main(["add", "5", "Bus", "--category", "travel"])
    capsys.readouterr()
    assert cli.main(["categories", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {"food": 10.0, "travel": 5.0}


def test_top_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "cheap"])
    cli.main(["add", "50", "pricey"])
    capsys.readouterr()
    assert cli.main(["top", "--json", "-n", "1"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 1 and data[0]["description"] == "pricey"


def test_duplicates_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee"])
    cli.main(["add", "10", "coffee"])
    capsys.readouterr()
    assert cli.main(["duplicates", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 1 and len(data[0]) == 2


def test_list_reverse(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "1", "first"])
    cli.main(["add", "2", "second"])
    capsys.readouterr()
    assert cli.main(["list", "--reverse"]) == 0
    out = capsys.readouterr().out
    assert out.index("second") < out.index("first")

def test_add_with_date(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    assert cli.main(["add", "10", "Backdated", "--date", "2026-01-15"]) == 0
    capsys.readouterr()
    expenses = store.list()
    assert len(expenses) == 1 and expenses[0].created_at[:10] == "2026-01-15"
    assert cli.main(["add", "10", "Bad", "--date", "15-01-2026"]) == 1
    assert "YYYY-MM-DD" in capsys.readouterr().err


def test_list_amount_range(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "cheap"])
    cli.main(["add", "50", "mid"])
    cli.main(["add", "500", "pricey"])
    capsys.readouterr()
    assert cli.main(["list", "--min-amount", "10", "--max-amount", "100"]) == 0
    out = capsys.readouterr().out
    assert "mid" in out and "cheap" not in out and "pricey" not in out


def test_summary_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "A", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["summary", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {"2026-02": 10.0}


def test_find_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee"])
    cli.main(["add", "5", "Bus"])
    capsys.readouterr()
    assert cli.main(["find", "COFFEE", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 1 and data[0]["description"] == "Coffee"


def test_total_json_with_month(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan", "--date", "2026-01-05"])
    cli.main(["add", "5", "Feb", "--date", "2026-02-05"])
    capsys.readouterr()
    assert cli.main(["total", "--month", "2026-01", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"total": 10.0}


def test_stats_month_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan", "--date", "2026-01-05"])
    cli.main(["add", "30", "Jan too", "--date", "2026-01-20"])
    cli.main(["add", "5", "Feb", "--date", "2026-02-05"])
    capsys.readouterr()
    assert cli.main(["stats", "--month", "2026-01", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {"count": 2, "total": 40.0, "average": 20.0, "largest": 30.0}


def test_categories_month_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan food", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "7", "Jan bus", "--category", "travel", "--date", "2026-01-06"])
    cli.main(["add", "5", "Feb food", "--category", "food", "--date", "2026-02-05"])
    capsys.readouterr()
    assert cli.main(["categories", "--month", "2026-01", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"food": 10.0, "travel": 7.0}


def test_top_month_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan", "--date", "2026-01-05"])
    cli.main(["add", "90", "Feb big", "--date", "2026-02-05"])
    cli.main(["add", "50", "Jan big", "--date", "2026-01-25"])
    capsys.readouterr()
    assert cli.main(["top", "-n", "1", "--month", "2026-01", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 1 and data[0]["description"] == "Jan big"


def test_find_filters_category_and_month(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "5", "Coffee", "--category", "travel", "--date", "2026-01-10"])
    cli.main(["add", "7", "Coffee", "--category", "food", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["find", "coffee", "--category", "food", "--month", "2026-01", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 1 and data[0]["amount"] == 10.0


def test_budget_json_set_and_show(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    assert cli.main(["budget", "100", "--month", "2026-03", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"month": "2026-03", "budget": 100.0}
    cli.main(["add", "40", "Lunch", "--date", "2026-03-05"])
    capsys.readouterr()
    assert cli.main(["budget", "--month", "2026-03", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "month": "2026-03",
        "budget": 100.0,
        "spent": 40.0,
        "remaining": 60.0,
    }


def test_edit_date_moves_expense_between_months(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--date", "2026-01-05"])
    capsys.readouterr()
    assert cli.main(["edit", "1", "--date", "2026-02-10"]) == 0
    assert store.list()[0].created_at[:10] == "2026-02-10"
    assert cli.main(["edit", "1", "--date", "10-02-2026"]) == 1
    assert "YYYY-MM-DD" in capsys.readouterr().err


def test_list_sort_description(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    for description in ("Zebra", "apple", "Mango"):
        cli.main(["add", "1", description])
    capsys.readouterr()
    assert cli.main(["list", "--sort", "description", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert [e["description"] for e in data] == ["apple", "Mango", "Zebra"]


def test_duplicates_month_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    for day in ("2026-01-05", "2026-01-06", "2026-02-05", "2026-02-06"):
        cli.main(["add", "4", "Tea", "--date", day])
    capsys.readouterr()
    assert cli.main(["duplicates", "--month", "2026-01", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert len(groups) == 1 and len(groups[0]) == 2
    assert {e["created_at"][:7] for e in groups[0]} == {"2026-01"}


def test_top_category_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "50", "Dinner", "--category", "food"])
    cli.main(["add", "200", "Flight", "--category", "travel"])
    cli.main(["add", "30", "Lunch", "--category", "food"])
    capsys.readouterr()
    assert cli.main(["top", "-n", "1", "--category", "food", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 1 and data[0]["description"] == "Dinner"


def test_summary_year_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    for day in ("2025-12-05", "2026-01-05", "2026-02-05"):
        cli.main(["add", "10", "Item", "--date", day])
    capsys.readouterr()
    assert cli.main(["summary", "--year", "2026", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"2026-01": 10.0, "2026-02": 10.0}


def test_categories_sort_by_total(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "22", "A", "--category", "food"])
    cli.main(["add", "50", "B", "--category", "travel"])
    cli.main(["add", "22", "C", "--category", "misc"])
    capsys.readouterr()
    assert cli.main(["categories", "--sort", "total", "--json"]) == 0
    data = json.loads(capsys.readouterr().out, object_pairs_hook=list)
    assert data == [("travel", 50.0), ("food", 22.0), ("misc", 22.0)]


def test_import_dry_run_does_not_save(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    csv_path = tmp_path / "in.csv"
    csv_path.write_text(
        "created_at,amount,category,description\n"
        "2026-01-05T00:00:00+00:00,10,food,Tea\n"
        "2026-01-06T00:00:00+00:00,5,travel,Bus\n",
        encoding="utf-8",
    )
    assert cli.main(["import", str(csv_path), "--dry-run"]) == 0
    assert "Would import 2 expense(s)" in capsys.readouterr().out
    assert store.list() == []
    assert cli.main(["import", str(csv_path)]) == 0
    assert len(store.list()) == 2


def test_daily_category_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Lunch", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "7", "Bus", "--category", "travel", "--date", "2026-01-05"])
    cli.main(["add", "3", "Coffee", "--category", "food", "--date", "2026-01-06"])
    capsys.readouterr()
    assert cli.main(["daily", "--month", "2026-01", "--category", "food", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"2026-01-05": 10.0, "2026-01-06": 3.0}


def test_stats_category_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "40", "Dinner", "--category", "food"])
    cli.main(["add", "10", "Lunch", "--category", "food"])
    cli.main(["add", "200", "Flight", "--category", "travel"])
    capsys.readouterr()
    assert cli.main(["stats", "--category", "food", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "count": 2,
        "total": 50.0,
        "average": 25.0,
        "largest": 40.0,
    }


def test_find_sort_amount_and_date(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Tea", "--date", "2026-01-03"])
    cli.main(["add", "50", "Tea", "--date", "2026-01-01"])
    cli.main(["add", "30", "Tea", "--date", "2026-01-02"])
    capsys.readouterr()
    assert cli.main(["find", "tea", "--sort", "amount", "--json"]) == 0
    by_amount = json.loads(capsys.readouterr().out)
    assert [e["amount"] for e in by_amount] == [50.0, 30.0, 10.0]
    assert cli.main(["find", "tea", "--sort", "date", "--json"]) == 0
    by_date = json.loads(capsys.readouterr().out)
    assert [e["created_at"][:10] for e in by_date] == ["2026-01-01", "2026-01-02", "2026-01-03"]


def test_budget_clear(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    store.set_budget("2026-03", 100.0)
    capsys.readouterr()
    assert cli.main(["budget", "--month", "2026-03", "--clear", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"month": "2026-03", "budget": None}
    assert store.get_budget("2026-03") is None
    assert cli.main(["budget", "--month", "2026-03", "--clear"]) == 0
    assert "No budget set" in capsys.readouterr().out


def test_import_skip_duplicates(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    csv_path = tmp_path / "in.csv"
    csv_path.write_text(
        "created_at,amount,category,description\n"
        "2026-01-05T00:00:00+00:00,10,food,Tea\n"
        "2026-01-06T00:00:00+00:00,5,travel,Bus\n",
        encoding="utf-8",
    )
    assert cli.main(["import", str(csv_path)]) == 0
    capsys.readouterr()
    assert cli.main(["import", str(csv_path), "--skip-duplicates"]) == 0
    assert "Imported 0 expense(s)" in capsys.readouterr().out
    assert len(store.list()) == 2


def test_delete_dry_run_changes_nothing(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food"])
    cli.main(["add", "5", "Bus", "--category", "travel"])
    capsys.readouterr()
    assert cli.main(["delete", "1", "--dry-run"]) == 0
    assert "Would delete: Coffee (10.00)" in capsys.readouterr().out
    assert cli.main(["delete", "--category", "food", "--dry-run"]) == 0
    assert "Would delete 1 expense(s)" in capsys.readouterr().out
    assert len(store.list()) == 2
    assert cli.main(["delete", "9", "--dry-run"]) == 1
    assert "no expense at position 9" in capsys.readouterr().err


def test_list_year_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old", "--date", "2025-12-31"])
    cli.main(["add", "20", "New", "--date", "2026-01-01"])
    capsys.readouterr()
    assert cli.main(["list", "--year", "2026", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["New"]


def test_list_sort_category(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "Late food", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "7", "Bus", "--category", "travel", "--date", "2026-01-02"])
    cli.main(["add", "3", "Early food", "--category", "food", "--date", "2026-01-01"])
    capsys.readouterr()
    assert cli.main(["list", "--sort", "category", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [(r["category"], r["description"]) for r in rows] == [
        ("food", "Early food"),
        ("food", "Late food"),
        ("travel", "Bus"),
    ]


def test_total_year_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old", "--date", "2025-12-31"])
    cli.main(["add", "20", "New", "--date", "2026-01-01"])
    cli.main(["add", "5", "Also new", "--date", "2026-06-01"])
    capsys.readouterr()
    assert cli.main(["total", "--year", "2026", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"total": 25.0}


def test_find_amount_range(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "4", "Tea"])
    cli.main(["add", "12", "Tea"])
    cli.main(["add", "30", "Tea"])
    capsys.readouterr()
    assert cli.main(["find", "tea", "--min-amount", "5", "--max-amount", "20", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["amount"] for r in rows] == [12.0]


def test_duplicates_category_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Tea", "--category", "food"])
    cli.main(["add", "10", "Tea", "--category", "food"])
    cli.main(["add", "10", "Tea", "--category", "travel"])
    cli.main(["add", "10", "Tea", "--category", "travel"])
    capsys.readouterr()
    assert cli.main(["duplicates", "--category", "food", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert len(groups) == 1
    assert [row["category"] for row in groups[0]] == ["food", "food"]


def test_delete_month(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan one", "--date", "2026-01-05"])
    cli.main(["add", "20", "Jan two", "--date", "2026-01-20"])
    cli.main(["add", "30", "Feb", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["delete", "--month", "2026-01", "--dry-run"]) == 0
    assert "Would delete 2 expense(s)" in capsys.readouterr().out
    assert len(store.list()) == 3
    assert cli.main(["delete", "--month", "2026-01"]) == 0
    assert "Deleted 2 expense(s)" in capsys.readouterr().out
    assert [e.description for e in store.list()] == ["Feb"]
    assert cli.main(["delete", "--month", "2026-01", "--category", "food"]) == 0
    assert "Deleted 0 expense(s)" in capsys.readouterr().out


def test_categories_year_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old food", "--category", "food", "--date", "2025-12-31"])
    cli.main(["add", "20", "New food", "--category", "food", "--date", "2026-01-01"])
    cli.main(["add", "5", "Trip", "--category", "travel", "--date", "2026-06-01"])
    capsys.readouterr()
    assert cli.main(["categories", "--year", "2026", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"food": 20.0, "travel": 5.0}


def test_stats_year_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old", "--date", "2025-12-31"])
    cli.main(["add", "20", "New", "--date", "2026-01-01"])
    cli.main(["add", "40", "Also new", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["stats", "--year", "2026", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "count": 2,
        "total": 60.0,
        "average": 30.0,
        "largest": 40.0,
    }


def test_top_year_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old big", "--date", "2025-12-31"])
    cli.main(["add", "20", "New small", "--date", "2026-01-01"])
    cli.main(["add", "40", "New big", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["top", "--year", "2026", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["New big", "New small"]


def test_export_year_filter(monkeypatch, tmp_path, capsys):
    import csv

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old", "--date", "2025-12-31"])
    cli.main(["add", "20", "New", "--date", "2026-01-01"])
    capsys.readouterr()
    out = tmp_path / "out.csv"
    assert cli.main(["export", str(out), "--year", "2026"]) == 0
    with out.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert [r["description"] for r in rows] == ["New"]


def test_budget_list(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    store.set_budget("2026-01", 100.0)
    store.set_budget("2026-02", 50.0)
    cli.main(["add", "30", "Jan", "--date", "2026-01-10"])
    cli.main(["add", "60", "Feb", "--date", "2026-02-10"])
    capsys.readouterr()
    assert cli.main(["budget", "--list", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows["2026-01"] == {"budget": 100.0, "spent": 30.0, "remaining": 70.0}
    assert rows["2026-02"] == {"budget": 50.0, "spent": 60.0, "remaining": -10.0}
    assert cli.main(["budget", "--list"]) == 0
    assert "2026-01: budget 100.00" in capsys.readouterr().out


def test_clear_dry_run(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee"])
    cli.main(["add", "5", "Bus"])
    capsys.readouterr()
    assert cli.main(["clear", "--dry-run"]) == 0
    assert "Would clear 2 expense(s)" in capsys.readouterr().out
    assert len(store.list()) == 2
    assert cli.main(["clear", "--dry-run", "--yes"]) == 0
    assert len(store.list()) == 2
    assert cli.main(["clear", "--yes"]) == 0
    assert store.list() == []


def test_summary_category_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan food", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "5", "Jan travel", "--category", "travel", "--date", "2026-01-06"])
    cli.main(["add", "20", "Feb food", "--category", "food", "--date", "2026-02-05"])
    capsys.readouterr()
    assert cli.main(["summary", "--category", "food", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"2026-01": 10.0, "2026-02": 20.0}


def test_report_category_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Lunch", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "5", "Coffee", "--category", "food", "--date", "2026-01-06"])
    cli.main(["add", "30", "Train", "--category", "travel", "--date", "2026-01-07"])
    capsys.readouterr()
    assert cli.main(["report", "--month", "2026-01", "--category", "food", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "month": "2026-01",
        "count": 2,
        "total": 15.0,
        "categories": {"food": 15.0},
    }


def test_edit_dry_run(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food", "--date", "2026-01-01"])
    capsys.readouterr()
    assert cli.main(["edit", "1", "--amount", "12", "--dry-run"]) == 0
    assert "Would update #1: Coffee (12.00) [food] on 2026-01-01" in capsys.readouterr().out
    assert store.list()[0].amount == 10
    assert cli.main(["edit", "9", "--amount", "5", "--dry-run"]) == 1
    assert "no expense at position 9" in capsys.readouterr().err


def test_duplicates_min_count(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    for _ in range(3):
        cli.main(["add", "10", "Tea", "--category", "food"])
    for _ in range(2):
        cli.main(["add", "5", "Bus", "--category", "travel"])
    capsys.readouterr()
    assert cli.main(["duplicates", "--min-count", "3", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert len(groups) == 1
    assert len(groups[0]) == 3
    assert groups[0][0]["description"] == "Tea"
    assert cli.main(["duplicates", "--min-count", "1"]) == 1
    assert "at least 2" in capsys.readouterr().err


def test_find_sort_category(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "Tea late", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "7", "Tea trip", "--category", "travel", "--date", "2026-01-02"])
    cli.main(["add", "3", "Tea early", "--category", "food", "--date", "2026-01-01"])
    capsys.readouterr()
    assert cli.main(["find", "tea", "--sort", "category", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [(r["category"], r["description"]) for r in rows] == [
        ("food", "Tea early"),
        ("food", "Tea late"),
        ("travel", "Tea trip"),
    ]


def test_delete_combined_month_category(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan food", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "20", "Jan travel", "--category", "travel", "--date", "2026-01-06"])
    cli.main(["add", "30", "Feb food", "--category", "food", "--date", "2026-02-05"])
    capsys.readouterr()
    assert cli.main(["delete", "--month", "2026-01", "--category", "food", "--dry-run"]) == 0
    assert "Would delete 1 expense(s) in category 'food' for 2026-01" in capsys.readouterr().out
    assert len(store.list()) == 3
    assert cli.main(["delete", "--month", "2026-01", "--category", "food"]) == 0
    assert "Deleted 1 expense(s) in category 'food' for 2026-01" in capsys.readouterr().out
    assert [e.description for e in store.list()] == ["Jan travel", "Feb food"]


def test_find_year_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old tea", "--date", "2025-12-31"])
    cli.main(["add", "20", "New tea", "--date", "2026-01-01"])
    capsys.readouterr()
    assert cli.main(["find", "tea", "--year", "2026", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["New tea"]


def test_duplicates_year_filter(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Tea", "--date", "2025-05-01"])
    cli.main(["add", "10", "Tea", "--date", "2025-06-01"])
    cli.main(["add", "10", "Tea", "--date", "2026-01-01"])
    cli.main(["add", "10", "Tea", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["duplicates", "--year", "2026", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert len(groups) == 1
    assert [row["created_at"][:4] for row in groups[0]] == ["2026", "2026"]


def test_stats_extended(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    for amount in ("10", "20", "40", "50"):
        cli.main(["add", amount, "Item"])
    capsys.readouterr()
    assert cli.main(["stats", "--extended", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {
        "count": 4,
        "total": 120.0,
        "average": 30.0,
        "largest": 50.0,
        "smallest": 10.0,
        "median": 30.0,
    }
    assert cli.main(["stats", "--json"]) == 0
    assert "smallest" not in json.loads(capsys.readouterr().out)
    assert cli.main(["stats", "--extended"]) == 0
    out = capsys.readouterr().out
    assert "Smallest: 10.00" in out and "Median:  30.00" in out


def test_add_json_output(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    assert cli.main(["add", "12.5", "Lunch", "--category", "food", "--date", "2026-03-01", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["amount"] == 12.5
    assert data["description"] == "Lunch"
    assert data["category"] == "food"
    assert data["created_at"] == "2026-03-01T00:00:00+00:00"
    assert len(store.list()) == 1


def test_import_json_output(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    csv_path = tmp_path / "in.csv"
    csv_path.write_text(
        "created_at,amount,category,description\n"
        "2026-01-05T00:00:00+00:00,10,food,Tea\n"
        "2026-01-06T00:00:00+00:00,5,travel,Bus\n",
        encoding="utf-8",
    )
    assert cli.main(["import", str(csv_path), "--dry-run", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {"path": str(csv_path), "count": 2, "dry_run": True}
    assert store.list() == []
    assert cli.main(["import", str(csv_path), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {"path": str(csv_path), "count": 2, "dry_run": False}
    assert len(store.list()) == 2


def test_list_offset(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "1", "One"])
    cli.main(["add", "2", "Two"])
    cli.main(["add", "3", "Three"])
    capsys.readouterr()
    assert cli.main(["list", "--offset", "1", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["Two", "Three"]
    assert cli.main(["list", "--offset", "1", "--limit", "1", "--json"]) == 0
    assert [r["description"] for r in json.loads(capsys.readouterr().out)] == ["Two"]
    assert cli.main(["list", "--offset", "-1"]) == 1
    assert "must be >= 0" in capsys.readouterr().err


def test_find_reverse(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Tea", "--date", "2026-01-01"])
    cli.main(["add", "30", "Tea", "--date", "2026-01-02"])
    cli.main(["add", "20", "Tea", "--date", "2026-01-03"])
    capsys.readouterr()
    assert cli.main(["find", "tea", "--sort", "amount", "--reverse", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["amount"] for r in rows] == [10.0, 20.0, 30.0]


def test_report_year(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old", "--category", "food", "--date", "2025-12-31"])
    cli.main(["add", "10", "Lunch", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "30", "Train", "--category", "travel", "--date", "2026-01-06"])
    cli.main(["add", "20", "Dinner", "--category", "food", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["report", "--year", "2026", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "year": 2026,
        "count": 3,
        "total": 60.0,
        "months": {"2026-01": 40.0, "2026-02": 20.0},
        "categories": {"food": 30.0, "travel": 30.0},
    }
    assert cli.main(["report", "--year", "2026", "--category", "food", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["count"] == 2 and data["months"] == {"2026-01": 10.0, "2026-02": 20.0}
    assert cli.main(["report", "--year", "2026", "--month", "2026-01"]) == 1


def test_clear_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee"])
    cli.main(["add", "5", "Bus"])
    capsys.readouterr()
    assert cli.main(["clear", "--dry-run", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"would_clear": 2}
    assert cli.main(["clear", "--yes", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"cleared": 2}


def test_edit_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food", "--date", "2026-01-01"])
    capsys.readouterr()
    assert cli.main(["edit", "1", "--amount", "12.5", "--category", "drinks", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {
        "amount": 12.5,
        "description": "Coffee",
        "category": "drinks",
        "created_at": "2026-01-01T00:00:00+00:00",
    }


def test_duplicates_sort(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    for _ in range(3):
        cli.main(["add", "10", "Tea"])
    for _ in range(2):
        cli.main(["add", "50", "Bus"])
    capsys.readouterr()
    assert cli.main(["duplicates", "--sort", "count", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert [g[0]["description"] for g in groups] == ["Tea", "Bus"]
    assert cli.main(["duplicates", "--sort", "amount", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert [g[0]["description"] for g in groups] == ["Bus", "Tea"]


def test_delete_year(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old one", "--date", "2025-05-01"])
    cli.main(["add", "20", "Old two", "--date", "2025-06-01"])
    cli.main(["add", "30", "New", "--date", "2026-01-01"])
    capsys.readouterr()
    assert cli.main(["delete", "--year", "2025", "--dry-run"]) == 0
    assert "Would delete 2 expense(s) in 2025" in capsys.readouterr().out
    assert len(store.list()) == 3
    assert cli.main(["delete", "--year", "2025"]) == 0
    assert "Deleted 2 expense(s) in 2025" in capsys.readouterr().out
    assert [e.description for e in store.list()] == ["New"]
    assert cli.main(["delete", "--year", "2025", "--month", "2025-05"]) == 1
    assert "use --year alone" in capsys.readouterr().err


def test_budget_copy_from(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    store.set_budget("2026-01", 100.0)
    capsys.readouterr()
    assert cli.main(["budget", "--month", "2026-02", "--copy-from", "2026-01", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "month": "2026-02",
        "budget": 100.0,
        "copied_from": "2026-01",
    }
    assert store.get_budget("2026-02") == 100.0
    assert cli.main(["budget", "--month", "2026-03", "--copy-from", "2025-01"]) == 1
    assert "No budget set for 2025-01" in capsys.readouterr().err
    assert cli.main(["budget", "--month", "2026-03", "--copy-from", "2026-01", "--clear"]) == 1
    assert "copy-from alone" in capsys.readouterr().err


def test_summary_sort_total(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan", "--date", "2026-01-01"])
    cli.main(["add", "50", "Feb", "--date", "2026-02-01"])
    cli.main(["add", "30", "Mar", "--date", "2026-03-01"])
    capsys.readouterr()
    assert cli.main(["summary", "--sort", "total", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data) == ["2026-02", "2026-03", "2026-01"]
    assert data == {"2026-02": 50.0, "2026-03": 30.0, "2026-01": 10.0}


def test_top_reverse(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Small"])
    cli.main(["add", "30", "Big"])
    cli.main(["add", "20", "Mid"])
    capsys.readouterr()
    assert cli.main(["top", "-n", "2", "--reverse", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["amount"] for r in rows] == [20.0, 30.0]


def test_daily_year(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old", "--category", "food", "--date", "2025-12-31"])
    cli.main(["add", "10", "Lunch", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "5", "Coffee", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "30", "Train", "--category", "travel", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["daily", "--year", "2026", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "2026-01-05": 15.0,
        "2026-02-01": 30.0,
    }
    assert cli.main(["daily", "--year", "2026", "--category", "food", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"2026-01-05": 15.0}
    assert cli.main(["daily", "--year", "2026", "--month", "2026-01"]) == 1


def test_find_limit(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Tea", "--date", "2026-01-01"])
    cli.main(["add", "20", "Tea", "--date", "2026-01-02"])
    cli.main(["add", "30", "Tea", "--date", "2026-01-03"])
    capsys.readouterr()
    assert cli.main(["find", "tea", "--limit", "2", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["amount"] for r in rows] == [10.0, 20.0]
    assert cli.main(["find", "tea", "--limit", "-1"]) == 1
    assert "must be >= 0" in capsys.readouterr().err


def test_find_offset(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Tea", "--date", "2026-01-01"])
    cli.main(["add", "20", "Tea", "--date", "2026-01-02"])
    cli.main(["add", "30", "Tea", "--date", "2026-01-03"])
    capsys.readouterr()
    assert cli.main(["find", "tea", "--offset", "1", "--limit", "1", "--json"]) == 0
    assert [r["amount"] for r in json.loads(capsys.readouterr().out)] == [20.0]
    assert cli.main(["find", "tea", "--offset", "-1"]) == 1
    assert "must be >= 0" in capsys.readouterr().err


def test_categories_sort_count(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Food one", "--category", "food"])
    cli.main(["add", "10", "Food two", "--category", "food"])
    cli.main(["add", "10", "Food three", "--category", "food"])
    cli.main(["add", "100", "Flight", "--category", "travel"])
    capsys.readouterr()
    assert cli.main(["categories", "--sort", "count", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data) == ["food", "travel"]
    assert data == {"food": 30.0, "travel": 100.0}


def test_import_skip_invalid(monkeypatch, tmp_path, capsys):
    import pytest

    store = _use_tmp_store(monkeypatch, tmp_path)
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text(
        "created_at,amount,category,description\n"
        "2026-01-01T00:00:00+00:00,10,food,Tea\n"
        "2026-01-02T00:00:00+00:00,oops,food,Bad\n"
        "2026-01-03T00:00:00+00:00,5,travel,Bus\n",
        encoding="utf-8",
    )
    capsys.readouterr()
    assert cli.main(["import", str(csv_path), "--skip-invalid"]) == 0
    assert "Imported 2 expense(s)" in capsys.readouterr().out
    assert [e.description for e in store.list()] == ["Tea", "Bus"]
    with pytest.raises(ValueError):
        store.import_csv(csv_path)


def test_total_amount_range(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "Small"])
    cli.main(["add", "15", "Mid"])
    cli.main(["add", "50", "Big"])
    capsys.readouterr()
    assert cli.main(["total", "--min-amount", "10", "--max-amount", "20", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"total": 15.0}


def test_export_json_format(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old", "--category", "food", "--date", "2025-12-31"])
    cli.main(["add", "20", "New", "--category", "travel", "--date", "2026-01-01"])
    capsys.readouterr()
    out = tmp_path / "out.json"
    assert cli.main(["export", str(out), "--format", "json", "--year", "2026"]) == 0
    assert "Exported 1 expense(s)" in capsys.readouterr().out
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data == [
        {
            "amount": 20.0,
            "description": "New",
            "category": "travel",
            "created_at": "2026-01-01T00:00:00+00:00",
        }
    ]


def test_import_json_format(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Tea", "--category", "food", "--date", "2026-01-01"])
    cli.main(["add", "5", "Bus", "--category", "travel", "--date", "2026-01-02"])
    out = tmp_path / "backup.json"
    assert cli.main(["export", str(out), "--format", "json"]) == 0
    store.clear()
    capsys.readouterr()
    assert cli.main(["import", str(out), "--format", "json"]) == 0
    assert "Imported 2 expense(s)" in capsys.readouterr().out
    assert [(e.description, e.category) for e in store.list()] == [
        ("Tea", "food"),
        ("Bus", "travel"),
    ]
    store.clear()
    assert cli.main(["import", str(out), "--format", "json", "--dry-run"]) == 0
    assert "Would import 2 expense(s)" in capsys.readouterr().out
    assert store.list() == []


def test_find_sort_description(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Cherry tea", "--date", "2026-01-03"])
    cli.main(["add", "10", "Apple tea", "--date", "2026-01-01"])
    cli.main(["add", "10", "Banana tea", "--date", "2026-01-02"])
    capsys.readouterr()
    assert cli.main(["find", "tea", "--sort", "description", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["Apple tea", "Banana tea", "Cherry tea"]


def test_budget_list_year(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    store.set_budget("2025-12", 50.0)
    store.set_budget("2026-01", 100.0)
    store.set_budget("2026-02", 200.0)
    capsys.readouterr()
    assert cli.main(["budget", "--list", "--year", "2026", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data) == ["2026-01", "2026-02"]
    assert cli.main(["budget", "--year", "2026"]) == 1
    assert "use --year with --list" in capsys.readouterr().err


def test_delete_json(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "5", "Bus", "--category", "travel", "--date", "2026-01-06"])
    capsys.readouterr()
    assert cli.main(["delete", "1", "--dry-run", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["would_delete"]["description"] == "Coffee"
    assert cli.main(["delete", "1", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["description"] == "Coffee" and data["amount"] == 10.0
    assert cli.main(["delete", "--category", "travel", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"deleted": 1, "category": "travel"}
    assert cli.main(["delete", "--month", "2026-01", "--dry-run", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"would_delete": 0, "month": "2026-01"}
    assert cli.main(["delete", "--year", "2026", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"deleted": 0, "year": 2026}


def test_list_limit_validation(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee"])
    capsys.readouterr()
    assert cli.main(["list", "--limit", "-1"]) == 1
    assert "--limit must be >= 0" in capsys.readouterr().err


def test_import_skip_duplicates_respects_category(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    csv_path = tmp_path / "in.csv"
    csv_path.write_text(
        "created_at,amount,category,description\n"
        "2026-01-05T00:00:00+00:00,10,food,Tea\n"
        "2026-01-05T00:00:00+00:00,10,travel,Tea\n",
        encoding="utf-8",
    )
    capsys.readouterr()
    assert cli.main(["import", str(csv_path), "--skip-duplicates"]) == 0
    assert "Imported 2 expense(s)" in capsys.readouterr().out
    assert [e.category for e in store.list()] == ["food", "travel"]
    assert cli.main(["import", str(csv_path), "--skip-duplicates"]) == 0
    assert "Imported 0 expense(s)" in capsys.readouterr().out


def test_import_validates_rows(monkeypatch, tmp_path, capsys):
    import json

    import pytest

    store = _use_tmp_store(monkeypatch, tmp_path)
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text(
        "created_at,amount,category,description\n"
        "2026-01-01T00:00:00+00:00,10,food,Good\n"
        "2026-01-02T00:00:00+00:00,-5,food,Neg\n"
        "2026-01-03T00:00:00+00:00,0,food,Zero\n"
        "2026-01-04T00:00:00+00:00,5,food,\n",
        encoding="utf-8",
    )
    capsys.readouterr()
    assert cli.main(["import", str(csv_path), "--skip-invalid"]) == 0
    assert "Imported 1 expense(s)" in capsys.readouterr().out
    assert [e.description for e in store.list()] == ["Good"]
    store.clear()
    with pytest.raises(ValueError):
        store.import_csv(csv_path)
    store.clear()
    json_path = tmp_path / "bad.json"
    json_path.write_text(
        json.dumps(
            [
                {"amount": 10, "description": "Good", "category": "food", "created_at": "2026-01-01T00:00:00+00:00"},
                {"amount": -1, "description": "Neg", "category": "food", "created_at": "2026-01-01T00:00:00+00:00"},
                {"amount": 5, "description": "  ", "category": "food", "created_at": "2026-01-01T00:00:00+00:00"},
            ]
        ),
        encoding="utf-8",
    )
    capsys.readouterr()
    assert cli.main(["import", str(json_path), "--format", "json", "--skip-invalid"]) == 0
    assert "Imported 1 expense(s)" in capsys.readouterr().out
    assert [e.description for e in store.list()] == ["Good"]


def test_top_negative_count(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee"])
    capsys.readouterr()
    assert cli.main(["top", "-n", "-1"]) == 1
    assert "-n must be >= 0" in capsys.readouterr().err
    assert cli.main(["top", "-n", "0", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_find_exact(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Tea"])
    cli.main(["add", "20", "Tea time"])
    cli.main(["add", "30", "Green tea"])
    capsys.readouterr()
    assert cli.main(["find", "tea", "--exact", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["Tea"]
    assert cli.main(["find", "TEA", "--exact", "--json"]) == 0
    assert [r["amount"] for r in json.loads(capsys.readouterr().out)] == [10.0]


def test_categories_with_count(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Food one", "--category", "food"])
    cli.main(["add", "20", "Food two", "--category", "food"])
    cli.main(["add", "50", "Flight", "--category", "travel"])
    capsys.readouterr()
    assert cli.main(["categories", "--with-count", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "food": {"total": 30.0, "count": 2},
        "travel": {"total": 50.0, "count": 1},
    }
    assert cli.main(["categories", "--with-count"]) == 0
    out = capsys.readouterr().out
    assert "food" in out and "(2)" in out


def test_top_amount_range(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "Small"])
    cli.main(["add", "50", "Middle"])
    cli.main(["add", "500", "Big"])
    capsys.readouterr()
    assert cli.main(["top", "-n", "5", "--min-amount", "10", "--max-amount", "100", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["Middle"]


def test_weekly_totals(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "A", "--category", "food", "--date", "2026-01-01"])
    cli.main(["add", "20", "B", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "5", "C", "--category", "travel", "--date", "2026-01-08"])
    cli.main(["add", "7", "D", "--category", "food", "--date", "2026-01-12"])
    capsys.readouterr()
    assert cli.main(["weekly", "--month", "2026-01", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "2026-W01": 10.0,
        "2026-W02": 25.0,
        "2026-W03": 7.0,
    }
    assert cli.main(["weekly", "--month", "2026-01", "--category", "food", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "2026-W01": 10.0,
        "2026-W02": 20.0,
        "2026-W03": 7.0,
    }
    assert cli.main(["weekly", "--year", "2026", "--category", "travel", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"2026-W02": 5.0}
    assert cli.main(["weekly", "--year", "2026", "--month", "2026-01"]) == 1
    assert "use --month or --year" in capsys.readouterr().err


def test_add_dry_run(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    capsys.readouterr()
    assert cli.main(["add", "12.5", "Lunch", "--category", "food", "--dry-run"]) == 0
    assert "Would add: Lunch (12.50)" in capsys.readouterr().out
    assert store.list() == []
    assert cli.main(["add", "9", "Tea", "--date", "2026-02-01", "--dry-run", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["amount"] == 9.0
    assert data["description"] == "Tea"
    assert data["category"] == "uncategorized"
    assert data["created_at"] == "2026-02-01T00:00:00+00:00"
    assert store.list() == []
    assert cli.main(["add", "3", "Coffee"]) == 0
    assert [e.description for e in store.list()] == ["Coffee"]


def test_edit_validates_blank_fields(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food"])
    capsys.readouterr()
    assert cli.main(["edit", "1", "--description", "   "]) == 1
    assert "description must not be empty" in capsys.readouterr().err
    assert cli.main(["edit", "1", "--category", ""]) == 1
    assert "category must not be empty" in capsys.readouterr().err
    assert [(e.description, e.category) for e in store.list()] == [("Coffee", "food")]
    assert cli.main(["edit", "1", "--description", "  Espresso  ", "--category", " drinks "]) == 0
    assert [(e.description, e.category) for e in store.list()] == [("Espresso", "drinks")]


def test_add_validates_and_trims_category(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    capsys.readouterr()
    assert cli.main(["add", "10", "Coffee", "--category", "   "]) == 1
    assert "category must not be empty" in capsys.readouterr().err
    assert store.list() == []
    assert cli.main(["add", "10", "Coffee", "--category", " food "]) == 0
    assert [e.category for e in store.list()] == ["food"]


def test_stats_amount_range(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "Small"])
    cli.main(["add", "20", "Middle"])
    cli.main(["add", "80", "Large"])
    capsys.readouterr()
    assert cli.main(["stats", "--min-amount", "10", "--max-amount", "90", "--extended", "--json"]) == 0
    s = json.loads(capsys.readouterr().out)
    assert s == {
        "count": 2,
        "total": 100.0,
        "average": 50.0,
        "largest": 80.0,
        "smallest": 20.0,
        "median": 50.0,
    }


def test_rejects_invalid_month(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    capsys.readouterr()
    assert cli.main(["report", "--month", "2026-13"]) == 1
    assert "--month must be YYYY-MM" in capsys.readouterr().err
    assert cli.main(["weekly", "--month", "2026-1"]) == 1
    assert "--month must be YYYY-MM" in capsys.readouterr().err
    assert cli.main(["budget", "100", "--month", "2026-00"]) == 1
    assert store.list_budgets() == {}
    assert cli.main(["budget", "--month", "2026-02", "--copy-from", "2026-13"]) == 1
    assert "--copy-from must be YYYY-MM" in capsys.readouterr().err
    assert cli.main(["add", "10", "Coffee", "--date", "2026-01-05"]) == 0
    capsys.readouterr()
    assert cli.main(["report", "--month", "2026-01", "--json"]) == 0
    assert '"total": 10.0' in capsys.readouterr().out


def test_export_amount_range(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "Small"])
    cli.main(["add", "50", "Middle"])
    cli.main(["add", "500", "Large"])
    capsys.readouterr()
    out = tmp_path / "range.json"
    assert cli.main(["export", str(out), "--format", "json", "--min-amount", "10", "--max-amount", "100"]) == 0
    assert "Exported 1 expense(s)" in capsys.readouterr().out
    data = json.loads(out.read_text(encoding="utf-8"))
    assert [item["description"] for item in data] == ["Middle"]


def test_rejects_non_finite_amounts(monkeypatch, tmp_path, capsys):
    import pytest

    store = _use_tmp_store(monkeypatch, tmp_path)
    capsys.readouterr()
    assert cli.main(["add", "nan", "Coffee"]) == 1
    assert "must be positive" in capsys.readouterr().err
    assert cli.main(["add", "inf", "Coffee"]) == 1
    assert "must be positive" in capsys.readouterr().err
    assert store.list() == []
    assert cli.main(["add", "10", "Coffee"]) == 0
    capsys.readouterr()
    assert cli.main(["edit", "1", "--amount", "nan"]) == 1
    assert "must be positive" in capsys.readouterr().err
    assert cli.main(["budget", "inf", "--month", "2026-01"]) == 1
    assert "budget must be positive" in capsys.readouterr().err
    assert store.list_budgets() == {}
    assert [e.amount for e in store.list()] == [10.0]
    csv_path = tmp_path / "nan.csv"
    csv_path.write_text(
        "created_at,amount,category,description\n"
        "2026-01-01T00:00:00+00:00,nan,food,Bad\n"
        "2026-01-02T00:00:00+00:00,5,food,Good\n",
        encoding="utf-8",
    )
    store.clear()
    with pytest.raises(ValueError):
        store.import_csv(csv_path)
    store.clear()
    capsys.readouterr()
    assert cli.main(["import", str(csv_path), "--skip-invalid"]) == 0
    assert "Imported 1 expense(s)" in capsys.readouterr().out
    assert [e.description for e in store.list()] == ["Good"]


def test_top_offset(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    for amount, name in [(10, "A"), (20, "B"), (30, "C"), (40, "D")]:
        cli.main(["add", str(amount), name])
    capsys.readouterr()
    assert cli.main(["top", "-n", "2", "--offset", "1", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["C", "B"]
    assert cli.main(["top", "-n", "5", "--offset", "10", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []
    assert cli.main(["top", "--offset", "-1"]) == 1
    assert "--offset must be >= 0" in capsys.readouterr().err


def test_delete_category_in_year(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Old food", "--category", "food", "--date", "2025-05-01"])
    cli.main(["add", "20", "Old travel", "--category", "travel", "--date", "2025-06-01"])
    cli.main(["add", "30", "New food", "--category", "food", "--date", "2026-01-01"])
    capsys.readouterr()
    assert cli.main(["delete", "--year", "2025", "--category", "food", "--dry-run"]) == 0
    assert "Would delete 1 expense(s) in category 'food' for 2025" in capsys.readouterr().out
    assert cli.main(["delete", "--year", "2025", "--category", "food", "--dry-run", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "would_delete": 1,
        "year": 2025,
        "category": "food",
    }
    assert len(store.list()) == 3
    assert cli.main(["delete", "--year", "2025", "--category", "food", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "deleted": 1,
        "year": 2025,
        "category": "food",
    }
    assert sorted(e.description for e in store.list()) == ["New food", "Old travel"]


def test_rejects_invalid_year(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--date", "2026-01-05"])
    capsys.readouterr()
    assert cli.main(["list", "--year", "0"]) == 1
    assert "--year must be between 1 and 9999" in capsys.readouterr().err
    assert cli.main(["report", "--year", "10000"]) == 1
    assert "--year must be between 1 and 9999" in capsys.readouterr().err
    assert cli.main(["total", "--year", "-1"]) == 1
    assert "--year must be between 1 and 9999" in capsys.readouterr().err
    assert cli.main(["budget", "--list", "--year", "0"]) == 1
    assert "--year must be between 1 and 9999" in capsys.readouterr().err
    assert cli.main(["total", "--year", "2026", "--json"]) == 0
    assert '"total": 10.0' in capsys.readouterr().out


def test_edit_requires_a_field(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee"])
    capsys.readouterr()
    assert cli.main(["edit", "1"]) == 1
    assert "provide at least one field to update" in capsys.readouterr().err
    assert cli.main(["edit", "1", "--dry-run"]) == 1
    assert "provide at least one field to update" in capsys.readouterr().err
    assert [e.description for e in store.list()] == ["Coffee"]


def test_import_export_errors_are_reported(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    capsys.readouterr()
    assert cli.main(["import", str(tmp_path / "missing.csv")]) == 1
    assert "error:" in capsys.readouterr().err
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert cli.main(["import", str(bad), "--format", "json"]) == 1
    assert "error:" in capsys.readouterr().err
    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_text(
        "created_at,amount,category,description\n"
        "2026-01-01T00:00:00+00:00,-5,food,Neg\n",
        encoding="utf-8",
    )
    assert cli.main(["import", str(bad_csv)]) == 1
    assert "error:" in capsys.readouterr().err
    assert store.list() == []
    assert cli.main(["export", str(tmp_path)]) == 1
    assert "error:" in capsys.readouterr().err


def test_summary_with_count(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "A", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "20", "B", "--category", "travel", "--date", "2026-01-10"])
    cli.main(["add", "7", "C", "--category", "food", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["summary", "--year", "2026", "--with-count", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "2026-01": {"total": 30.0, "count": 2},
        "2026-02": {"total": 7.0, "count": 1},
    }
    assert cli.main(["summary", "--category", "food", "--with-count", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "2026-01": {"total": 10.0, "count": 1},
        "2026-02": {"total": 7.0, "count": 1},
    }
    assert cli.main(["summary", "--year", "2026", "--with-count"]) == 0
    out = capsys.readouterr().out
    assert "2026-01" in out and "(2)" in out


def test_amount_filter_validation(monkeypatch, tmp_path, capsys):
    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "25", "Coffee"])
    capsys.readouterr()
    assert cli.main(["list", "--min-amount", "50", "--max-amount", "10"]) == 1
    assert "--min-amount must be <= --max-amount" in capsys.readouterr().err
    assert cli.main(["find", "coffee", "--min-amount", "nan"]) == 1
    assert "amount filters must be finite" in capsys.readouterr().err
    assert cli.main(["total", "--max-amount", "inf"]) == 1
    assert "amount filters must be finite" in capsys.readouterr().err
    assert cli.main(["stats", "--min-amount", "100", "--max-amount", "5"]) == 1
    assert "--min-amount must be <= --max-amount" in capsys.readouterr().err
    assert cli.main(["top", "--min-amount", "100", "--max-amount", "5"]) == 1
    assert "--min-amount must be <= --max-amount" in capsys.readouterr().err
    out = tmp_path / "r.csv"
    assert cli.main(["export", str(out), "--min-amount", "100", "--max-amount", "5"]) == 1
    assert "--min-amount must be <= --max-amount" in capsys.readouterr().err
    assert not out.exists()
    assert cli.main(["total", "--min-amount", "10", "--max-amount", "30", "--json"]) == 0
    assert '"total": 25.0' in capsys.readouterr().out


def test_edit_dry_run_json(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food", "--date", "2026-01-05"])
    capsys.readouterr()
    assert cli.main(["edit", "1", "--amount", "12.5", "--dry-run", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {
        "would_update": {
            "index": 1,
            "amount": 12.5,
            "description": "Coffee",
            "category": "food",
            "date": "2026-01-05",
        }
    }
    assert [(e.amount, e.description) for e in store.list()] == [(10.0, "Coffee")]


def test_import_is_atomic_on_failure(monkeypatch, tmp_path, capsys):
    import json

    import pytest

    store = _use_tmp_store(monkeypatch, tmp_path)
    csv_path = tmp_path / "partial.csv"
    csv_path.write_text(
        "created_at,amount,category,description\n"
        "2026-01-01T00:00:00+00:00,10,food,Good\n"
        "2026-01-02T00:00:00+00:00,-5,food,Bad\n",
        encoding="utf-8",
    )
    capsys.readouterr()
    with pytest.raises(ValueError):
        store.import_csv(csv_path)
    assert store.list() == []
    assert cli.main(["import", str(csv_path)]) == 1
    assert "error:" in capsys.readouterr().err
    assert store.list() == []
    json_path = tmp_path / "partial.json"
    json_path.write_text(
        json.dumps(
            [
                {"amount": 10, "description": "Good", "category": "food", "created_at": "2026-01-01T00:00:00+00:00"},
                {"amount": -1, "description": "Bad", "category": "food", "created_at": "2026-01-02T00:00:00+00:00"},
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        store.import_json(json_path)
    assert store.list() == []
    assert cli.main(["import", str(json_path), "--format", "json"]) == 1
    assert store.list() == []
    capsys.readouterr()
    assert cli.main(["import", str(csv_path), "--skip-invalid"]) == 0
    assert [e.description for e in store.list()] == ["Good"]


def test_import_validates_created_at(monkeypatch, tmp_path, capsys):
    import json
    from datetime import datetime

    store = _use_tmp_store(monkeypatch, tmp_path)
    csv_path = tmp_path / "dates.csv"
    csv_path.write_text(
        "created_at,amount,category,description\n"
        "not-a-date,10,food,Bad date\n"
        "2026-01-05T00:00:00+00:00,5,food,Good date\n",
        encoding="utf-8",
    )
    capsys.readouterr()
    assert cli.main(["import", str(csv_path), "--skip-invalid"]) == 0
    assert "Imported 1 expense(s)" in capsys.readouterr().out
    assert [e.description for e in store.list()] == ["Good date"]
    store.clear()
    blank_csv = tmp_path / "blank.csv"
    blank_csv.write_text(
        "created_at,amount,category,description\n"
        ",10,food,No date\n",
        encoding="utf-8",
    )
    assert cli.main(["import", str(blank_csv)]) == 0
    expense = store.list()[0]
    assert expense.description == "No date"
    assert datetime.fromisoformat(expense.created_at)
    store.clear()
    json_path = tmp_path / "dates.json"
    json_path.write_text(
        json.dumps(
            [
                {"amount": 10, "description": "Bad", "category": "food", "created_at": "13-13-2026"},
                {"amount": 5, "description": "Good", "category": "food", "created_at": "2026-02-01"},
            ]
        ),
        encoding="utf-8",
    )
    capsys.readouterr()
    assert cli.main(["import", str(json_path), "--format", "json", "--skip-invalid"]) == 0
    assert [e.description for e in store.list()] == ["Good"]
    assert store.list()[0].created_at == "2026-02-01"


def test_report_amount_range(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "Tea", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "50", "Dinner", "--category", "travel", "--date", "2026-01-10"])
    cli.main(["add", "5", "Bus", "--category", "food", "--date", "2026-02-01"])
    cli.main(["add", "500", "Flight", "--category", "travel", "--date", "2026-02-10"])
    capsys.readouterr()
    assert cli.main(
        ["report", "--month", "2026-01", "--min-amount", "10", "--max-amount", "100", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {
        "month": "2026-01",
        "count": 1,
        "total": 50.0,
        "categories": {"travel": 50.0},
    }
    assert cli.main(["report", "--year", "2026", "--max-amount", "100", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "year": 2026,
        "count": 3,
        "total": 60.0,
        "months": {"2026-01": 55.0, "2026-02": 5.0},
        "categories": {"food": 10.0, "travel": 50.0},
    }


def test_import_requires_required_columns(monkeypatch, tmp_path, capsys):
    import pytest

    store = _use_tmp_store(monkeypatch, tmp_path)
    csv_path = tmp_path / "wrong_headers.csv"
    csv_path.write_text(
        "date,value,note\n"
        "2026-01-01,10,Coffee\n",
        encoding="utf-8",
    )
    capsys.readouterr()
    with pytest.raises(ValueError):
        store.import_csv(csv_path)
    assert cli.main(["import", str(csv_path), "--skip-invalid", "--dry-run"]) == 1
    assert "amount and description" in capsys.readouterr().err
    assert store.list() == []


def test_import_trims_and_validates_fields(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    csv_path = tmp_path / "spaces.csv"
    csv_path.write_text(
        "created_at,amount,category,description\n"
        "2026-01-01T00:00:00+00:00,10, food ,  Coffee  \n"
        "2026-01-02T00:00:00+00:00,5,   ,  Blank category  \n",
        encoding="utf-8",
    )
    capsys.readouterr()
    assert cli.main(["import", str(csv_path), "--skip-invalid"]) == 0
    assert "Imported 1 expense(s)" in capsys.readouterr().out
    assert [(e.description, e.category) for e in store.list()] == [("Coffee", "food")]
    store.clear()
    json_path = tmp_path / "spaces.json"
    json_path.write_text(
        json.dumps(
            [
                {"amount": 10, "description": "  Tea  ", "category": " drinks ", "created_at": "2026-01-03"},
                {"amount": 5, "description": " ", "category": "food", "created_at": "2026-01-04"},
                {"amount": 7, "description": "Bus", "category": "  ", "created_at": "2026-01-04"},
            ]
        ),
        encoding="utf-8",
    )
    capsys.readouterr()
    assert cli.main(["import", str(json_path), "--format", "json", "--skip-invalid"]) == 0
    assert "Imported 1 expense(s)" in capsys.readouterr().out
    assert [(e.description, e.category) for e in store.list()] == [("Tea", "drinks")]


def test_duplicates_by_category(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Tea", "--category", "food"])
    cli.main(["add", "10", "Tea", "--category", "travel"])
    cli.main(["add", "10", "Tea", "--category", "food"])
    capsys.readouterr()
    assert cli.main(["duplicates", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert len(groups) == 1 and len(groups[0]) == 3
    assert cli.main(["duplicates", "--by-category", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert len(groups) == 1
    assert [e["category"] for e in groups[0]] == ["food", "food"]
    assert cli.main(["duplicates", "--category", "travel", "--by-category"]) == 0
    assert "No duplicates found." in capsys.readouterr().out


def test_categories_amount_range(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "Tea", "--category", "food"])
    cli.main(["add", "20", "Dinner", "--category", "food"])
    cli.main(["add", "50", "Flight", "--category", "travel"])
    capsys.readouterr()
    assert cli.main(
        ["categories", "--min-amount", "10", "--max-amount", "30", "--with-count", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {
        "food": {"total": 20.0, "count": 1}
    }
    assert cli.main(["categories", "--min-amount", "10", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "food": 20.0,
        "travel": 50.0,
    }
    assert cli.main(["categories", "--min-amount", "100", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {}


def test_empty_json_outputs(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    capsys.readouterr()
    cases = [
        (["list", "--json"], []),
        (["find", "nothing", "--json"], []),
        (["summary", "--month", "1999-01", "--json"], {}),
        (["categories", "--month", "1999-01", "--json"], {}),
        (["daily", "--month", "1999-01", "--json"], {}),
        (["weekly", "--month", "1999-01", "--json"], {}),
        (["duplicates", "--json"], []),
        (["budget", "--list", "--json"], {}),
    ]
    for args, expected in cases:
        assert cli.main(args) == 0, args
        out = capsys.readouterr().out
        assert json.loads(out) == expected, args
    assert cli.main(["list"]) == 0
    assert "No expenses yet." in capsys.readouterr().out
    assert cli.main(["budget", "--list"]) == 0
    assert "No budgets set." in capsys.readouterr().out


def test_delete_rejects_index_with_filters(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food", "--date", "2026-01-05"])
    capsys.readouterr()
    for extra in (["--category", "food"], ["--month", "2026-01"], ["--year", "2026"]):
        assert cli.main(["delete", "1", *extra]) == 1
        assert "use either an index or filters" in capsys.readouterr().err
    assert [e.description for e in store.list()] == ["Coffee"]
    assert cli.main(["delete", "1"]) == 0
    assert store.list() == []


def test_summary_amount_range(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "A", "--date", "2026-01-05"])
    cli.main(["add", "50", "B", "--date", "2026-01-10"])
    cli.main(["add", "20", "C", "--date", "2026-02-01"])
    cli.main(["add", "100", "D", "--date", "2026-02-10"])
    capsys.readouterr()
    assert cli.main(
        ["summary", "--min-amount", "10", "--max-amount", "60", "--with-count", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {
        "2026-01": {"total": 50.0, "count": 1},
        "2026-02": {"total": 20.0, "count": 1},
    }
    assert cli.main(["summary", "--min-amount", "10", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "2026-01": 50.0,
        "2026-02": 120.0,
    }


def test_daily_weekly_amount_range(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "A", "--date", "2026-01-05"])
    cli.main(["add", "20", "B", "--date", "2026-01-05"])
    cli.main(["add", "50", "C", "--date", "2026-01-06"])
    cli.main(["add", "500", "D", "--date", "2026-01-12"])
    capsys.readouterr()
    assert cli.main(
        ["daily", "--month", "2026-01", "--min-amount", "10", "--max-amount", "60", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {
        "2026-01-05": 20.0,
        "2026-01-06": 50.0,
    }
    assert cli.main(
        ["weekly", "--month", "2026-01", "--min-amount", "10", "--max-amount", "60", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {"2026-W02": 70.0}
    assert cli.main(
        ["daily", "--year", "2026", "--min-amount", "100", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {"2026-01-12": 500.0}


def test_budget_copy_from_dry_run(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    store.set_budget("2026-01", 100.0)
    capsys.readouterr()
    assert cli.main(["budget", "--month", "2026-02", "--copy-from", "2026-01", "--dry-run"]) == 0
    assert "Would copy budget 100.00 from 2026-01 to 2026-02" in capsys.readouterr().out
    assert cli.main(["budget", "--month", "2026-02", "--copy-from", "2026-01", "--dry-run", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "month": "2026-02",
        "budget": 100.0,
        "copied_from": "2026-01",
        "dry_run": True,
    }
    assert store.get_budget("2026-02") is None
    assert cli.main(["budget", "50", "--dry-run"]) == 1
    assert "use --dry-run with --copy-from" in capsys.readouterr().err
    assert cli.main(["budget", "--month", "2026-02", "--copy-from", "2026-01"]) == 0
    assert store.get_budget("2026-02") == 100.0


def test_summary_sort_by_count(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "5", "A", "--date", "2026-01-05"])
    cli.main(["add", "10", "B", "--date", "2026-01-06"])
    cli.main(["add", "50", "C", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["summary", "--sort", "count", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data) == ["2026-01", "2026-02"]
    assert data == {"2026-01": 15.0, "2026-02": 50.0}
    assert cli.main(["summary", "--sort", "count", "--with-count", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data) == ["2026-01", "2026-02"]
    assert data["2026-01"] == {"total": 15.0, "count": 2}
    assert data["2026-02"] == {"total": 50.0, "count": 1}


def test_duplicates_reverse(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    for _ in range(2):
        cli.main(["add", "10", "Tea"])
        cli.main(["add", "50", "Dinner"])
    capsys.readouterr()
    assert cli.main(["duplicates", "--sort", "amount", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert [g[0]["amount"] for g in groups] == [50.0, 10.0]
    assert cli.main(["duplicates", "--sort", "amount", "--reverse", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert [g[0]["amount"] for g in groups] == [10.0, 50.0]


def test_export_sort_and_reverse(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "30", "C", "--date", "2026-01-03"])
    cli.main(["add", "10", "A", "--date", "2026-01-01"])
    cli.main(["add", "20", "B", "--date", "2026-01-02"])
    capsys.readouterr()

    def exported(*extra):
        out = tmp_path / ("out_" + "_".join(extra or ["default"]) + ".json")
        assert cli.main(["export", str(out), "--format", "json", *extra]) == 0
        return [item["description"] for item in json.loads(out.read_text(encoding="utf-8"))]

    assert exported() == ["C", "A", "B"]
    assert exported("--sort", "date") == ["A", "B", "C"]
    assert exported("--sort", "amount") == ["C", "B", "A"]
    assert exported("--sort", "description") == ["A", "B", "C"]
    assert exported("--sort", "date", "--reverse") == ["C", "B", "A"]


def test_rename_category(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food"])
    cli.main(["add", "5", "Bus", "--category", "travel"])
    cli.main(["add", "7", "Tea", "--category", " food "])
    capsys.readouterr()
    assert cli.main(["rename-category", "food", "groceries", "--dry-run", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "would_rename": 2,
        "from": "food",
        "to": "groceries",
    }
    assert [e.category for e in store.list()] == ["food", "travel", "food"]
    assert cli.main(["rename-category", " food ", " groceries "]) == 0
    assert "Renamed 2 expense(s) from 'food' to 'groceries'" in capsys.readouterr().out
    assert [(e.description, e.category) for e in store.list()] == [
        ("Coffee", "groceries"),
        ("Bus", "travel"),
        ("Tea", "groceries"),
    ]
    assert cli.main(["rename-category", "travel", "travel"]) == 1
    assert "old and new category are the same" in capsys.readouterr().err
    assert cli.main(["rename-category", " ", "x"]) == 1
    assert "category names must not be empty" in capsys.readouterr().err


def test_categories_reverse(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "20", "A", "--category", "food"])
    cli.main(["add", "50", "B", "--category", "travel"])
    cli.main(["add", "5", "C", "--category", "drinks"])
    capsys.readouterr()
    assert cli.main(["categories", "--sort", "total", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == ["travel", "food", "drinks"]
    assert cli.main(["categories", "--sort", "total", "--reverse", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == ["drinks", "food", "travel"]
    assert cli.main(["categories", "--sort", "name", "--reverse", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == ["travel", "food", "drinks"]


def test_summary_reverse(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "A", "--date", "2026-01-05"])
    cli.main(["add", "5", "B", "--date", "2026-01-06"])
    cli.main(["add", "50", "C", "--date", "2026-02-01"])
    capsys.readouterr()
    assert cli.main(["summary", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == ["2026-01", "2026-02"]
    assert cli.main(["summary", "--reverse", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == ["2026-02", "2026-01"]
    assert cli.main(["summary", "--sort", "total", "--reverse", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == ["2026-01", "2026-02"]


def test_find_trims_and_rejects_blank_query(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Green tea"])
    capsys.readouterr()
    assert cli.main(["find", " tea ", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["Green tea"]
    assert cli.main(["find", "   "]) == 1
    assert "query must not be empty" in capsys.readouterr().err


def test_list_sort_date_orders_by_date(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Late", "--date", "2026-01-10"])
    cli.main(["add", "20", "Early", "--date", "2026-01-01"])
    capsys.readouterr()
    assert cli.main(["list", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["Early", "Late"]
    assert cli.main(["list", "--sort", "date", "--reverse", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["description"] for r in rows] == ["Late", "Early"]


def test_duplicates_amount_range(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    for description, amount in (("Tea", "5"), ("Coffee", "50"), ("Dinner", "500")):
        cli.main(["add", amount, description])
        cli.main(["add", amount, description])
    capsys.readouterr()
    assert cli.main(
        ["duplicates", "--min-amount", "10", "--max-amount", "100", "--json"]
    ) == 0
    groups = json.loads(capsys.readouterr().out)
    assert len(groups) == 1 and groups[0][0]["description"] == "Coffee"
    assert cli.main(["duplicates", "--max-amount", "10", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert len(groups) == 1 and groups[0][0]["description"] == "Tea"


def test_rename_category_scoped_to_month_and_year(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan food", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "20", "Feb food", "--category", "food", "--date", "2026-02-05"])
    cli.main(["add", "30", "Old food", "--category", "food", "--date", "2025-12-05"])
    cli.main(["add", "5", "Jan bus", "--category", "travel", "--date", "2026-01-06"])
    capsys.readouterr()
    assert cli.main(
        ["rename-category", "food", "groceries", "--month", "2026-01", "--dry-run", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {
        "would_rename": 1,
        "from": "food",
        "to": "groceries",
        "month": "2026-01",
    }
    assert [e.category for e in store.list()] == ["food", "food", "food", "travel"]
    assert cli.main(["rename-category", "food", "groceries", "--month", "2026-01"]) == 0
    assert "Renamed 1 expense(s) from 'food' to 'groceries' in 2026-01" in capsys.readouterr().out
    assert [e.category for e in store.list()] == ["groceries", "food", "food", "travel"]
    assert cli.main(
        ["rename-category", "food", "meals", "--year", "2025", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {
        "renamed": 1,
        "from": "food",
        "to": "meals",
        "year": 2025,
    }
    assert [e.category for e in store.list()] == ["groceries", "food", "meals", "travel"]
    assert cli.main(
        ["rename-category", "food", "meals", "--month", "2026-01", "--year", "2026"]
    ) == 1
    assert "use --month or --year, not both" in capsys.readouterr().err


def test_daily_weekly_reverse(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "A", "--date", "2026-01-01"])
    cli.main(["add", "20", "B", "--date", "2026-01-05"])
    cli.main(["add", "30", "C", "--date", "2026-01-12"])
    capsys.readouterr()
    assert cli.main(["daily", "--month", "2026-01", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-01-01",
        "2026-01-05",
        "2026-01-12",
    ]
    assert cli.main(["daily", "--month", "2026-01", "--reverse", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-01-12",
        "2026-01-05",
        "2026-01-01",
    ]
    assert cli.main(["weekly", "--month", "2026-01", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-W01",
        "2026-W02",
        "2026-W03",
    ]
    assert cli.main(["weekly", "--month", "2026-01", "--reverse", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-W03",
        "2026-W02",
        "2026-W01",
    ]


def test_budget_list_sort_and_reverse(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    store.set_budget("2026-01", 100.0)
    store.set_budget("2026-02", 300.0)
    store.set_budget("2026-03", 200.0)
    cli.main(["add", "80", "Jan", "--date", "2026-01-05"])
    cli.main(["add", "50", "Feb", "--date", "2026-02-05"])
    cli.main(["add", "150", "Mar", "--date", "2026-03-05"])
    capsys.readouterr()
    assert cli.main(["budget", "--list", "--sort", "budget", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-02",
        "2026-03",
        "2026-01",
    ]
    assert cli.main(["budget", "--list", "--sort", "spent", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-03",
        "2026-01",
        "2026-02",
    ]
    assert cli.main(["budget", "--list", "--sort", "remaining", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-02",
        "2026-03",
        "2026-01",
    ]
    assert cli.main(
        ["budget", "--list", "--sort", "remaining", "--reverse", "--json"]
    ) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-01",
        "2026-03",
        "2026-02",
    ]
    assert cli.main(["budget", "50", "--sort", "budget"]) == 1
    assert "use --sort and --reverse with --list" in capsys.readouterr().err


def test_report_sort_and_reverse(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan food", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "50", "Jan travel", "--category", "travel", "--date", "2026-01-06"])
    cli.main(["add", "100", "Feb food", "--category", "food", "--date", "2026-02-05"])
    cli.main(["add", "30", "Feb travel", "--category", "travel", "--date", "2026-02-06"])
    capsys.readouterr()
    assert cli.main(["report", "--month", "2026-01", "--sort", "total", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data["categories"]) == ["travel", "food"]
    assert cli.main(
        ["report", "--month", "2026-01", "--sort", "total", "--reverse", "--json"]
    ) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data["categories"]) == ["food", "travel"]
    assert cli.main(["report", "--year", "2026", "--sort", "total", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data["months"]) == ["2026-02", "2026-01"]
    assert list(data["categories"]) == ["food", "travel"]
    assert cli.main(
        ["report", "--year", "2026", "--sort", "total", "--reverse", "--json"]
    ) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data["months"]) == ["2026-01", "2026-02"]
    assert list(data["categories"]) == ["travel", "food"]


def test_total_with_count(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "A", "--category", "food"])
    cli.main(["add", "20", "B", "--category", "travel"])
    cli.main(["add", "5", "C", "--category", "food"])
    capsys.readouterr()
    assert cli.main(["total", "--category", "food", "--with-count", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"total": 15.0, "count": 2}
    assert cli.main(["total", "--category", "food", "--with-count"]) == 0
    assert "Total: 15.00 (2 expense(s))" in capsys.readouterr().out
    assert cli.main(["total", "--category", "food", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"total": 15.0}


def test_duplicates_sort_description(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    for description in ("tea", "Coffee", "Apple"):
        cli.main(["add", "10", description])
        cli.main(["add", "10", description])
    capsys.readouterr()
    assert cli.main(["duplicates", "--sort", "description", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert [g[0]["description"] for g in groups] == ["Apple", "Coffee", "tea"]
    assert cli.main(
        ["duplicates", "--sort", "description", "--reverse", "--json"]
    ) == 0
    groups = json.loads(capsys.readouterr().out)
    assert [g[0]["description"] for g in groups] == ["tea", "Coffee", "Apple"]


def test_export_json_output(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "20", "Bus", "--category", "travel", "--date", "2026-02-05"])
    capsys.readouterr()
    out_csv = tmp_path / "food.csv"
    assert cli.main(["export", str(out_csv), "--category", "food", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "path": str(out_csv),
        "count": 1,
        "format": "csv",
    }
    assert "Coffee" in out_csv.read_text(encoding="utf-8")
    out_json = tmp_path / "all.json"
    assert cli.main(["export", str(out_json), "--format", "json", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "path": str(out_json),
        "count": 2,
        "format": "json",
    }


def test_daily_weekly_sort_total(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "A", "--date", "2026-01-01"])
    cli.main(["add", "30", "B", "--date", "2026-01-05"])
    cli.main(["add", "20", "C", "--date", "2026-01-12"])
    capsys.readouterr()
    assert cli.main(["daily", "--month", "2026-01", "--sort", "total", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-01-05",
        "2026-01-12",
        "2026-01-01",
    ]
    assert cli.main(
        ["daily", "--month", "2026-01", "--sort", "total", "--reverse", "--json"]
    ) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-01-01",
        "2026-01-12",
        "2026-01-05",
    ]
    assert cli.main(["weekly", "--month", "2026-01", "--sort", "total", "--json"]) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-W02",
        "2026-W03",
        "2026-W01",
    ]
    assert cli.main(
        ["weekly", "--month", "2026-01", "--sort", "total", "--reverse", "--json"]
    ) == 0
    assert list(json.loads(capsys.readouterr().out)) == [
        "2026-W01",
        "2026-W03",
        "2026-W02",
    ]


def test_report_with_count(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Jan food 1", "--category", "food", "--date", "2026-01-05"])
    cli.main(["add", "5", "Jan food 2", "--category", "food", "--date", "2026-01-06"])
    cli.main(["add", "50", "Jan travel", "--category", "travel", "--date", "2026-01-07"])
    cli.main(["add", "100", "Feb food", "--category", "food", "--date", "2026-02-05"])
    cli.main(["add", "30", "Feb travel", "--category", "travel", "--date", "2026-02-06"])
    capsys.readouterr()
    assert cli.main(["report", "--month", "2026-01", "--with-count", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["categories"] == {"food": 15.0, "travel": 50.0}
    assert data["category_counts"] == {"food": 2, "travel": 1}
    assert cli.main(
        ["report", "--month", "2026-01", "--with-count", "--sort", "total", "--json"]
    ) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data["categories"]) == ["travel", "food"]
    assert list(data["category_counts"]) == ["travel", "food"]
    assert cli.main(["report", "--year", "2026", "--with-count", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["month_counts"] == {"2026-01": 3, "2026-02": 2}
    assert data["category_counts"] == {"food": 3, "travel": 2}
    assert cli.main(
        ["report", "--year", "2026", "--with-count", "--sort", "total", "--json"]
    ) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data["months"]) == ["2026-02", "2026-01"]
    assert list(data["month_counts"]) == ["2026-02", "2026-01"]
    assert list(data["category_counts"]) == ["food", "travel"]
    assert cli.main(["report", "--month", "2026-01", "--with-count"]) == 0
    out = capsys.readouterr().out
    assert "food" in out and "(2)" in out


def test_budget_list_over_budget(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    for month in ("2026-01", "2026-02", "2026-03"):
        store.set_budget(month, 100.0)
    cli.main(["add", "80", "Jan", "--date", "2026-01-05"])
    cli.main(["add", "120", "Feb", "--date", "2026-02-05"])
    cli.main(["add", "100", "Mar", "--date", "2026-03-05"])
    capsys.readouterr()
    assert cli.main(["budget", "--list", "--over-budget", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert list(data) == ["2026-02"]
    assert data["2026-02"]["remaining"] == -20.0
    assert cli.main(["budget", "--list", "--over-budget"]) == 0
    out = capsys.readouterr().out
    assert "2026-02" in out and "2026-01" not in out
    assert cli.main(["budget", "--over-budget"]) == 1
    assert "use --over-budget with --list" in capsys.readouterr().err
    assert cli.main(["clear", "--yes"]) == 0
    capsys.readouterr()
    assert cli.main(["budget", "--list", "--over-budget", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {}
    assert cli.main(["budget", "--list", "--over-budget"]) == 0
    assert "No matching budgets." in capsys.readouterr().out


def test_date_filter_list_total_find_export(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "Coffee", "--date", "2026-01-05"])
    cli.main(["add", "20", "Tea", "--date", "2026-01-06"])
    cli.main(["add", "30", "Coffee", "--date", "2026-01-06"])
    capsys.readouterr()
    assert cli.main(["list", "--date", "2026-01-05", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert len(rows) == 1 and rows[0]["description"] == "Coffee"
    assert cli.main(["total", "--date", "2026-01-06", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"total": 50.0}
    assert cli.main(["find", "Coffee", "--date", "2026-01-06", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert len(rows) == 1 and rows[0]["amount"] == 30.0
    out = tmp_path / "day.json"
    assert cli.main(
        ["export", str(out), "--format", "json", "--date", "2026-01-06", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {
        "path": str(out),
        "count": 2,
        "format": "json",
    }
    exported = json.loads(out.read_text(encoding="utf-8"))
    assert [item["amount"] for item in exported] == [20.0, 30.0]
    assert cli.main(["list", "--date", "2026-13-01"]) == 1
    assert "--date must be YYYY-MM-DD" in capsys.readouterr().err


def test_date_filter_top_stats_duplicates(monkeypatch, tmp_path, capsys):
    import json

    _use_tmp_store(monkeypatch, tmp_path)
    cli.main(["add", "10", "A", "--date", "2026-01-05"])
    cli.main(["add", "50", "B", "--date", "2026-01-05"])
    cli.main(["add", "30", "C", "--date", "2026-01-06"])
    cli.main(["add", "50", "B", "--date", "2026-01-06"])
    cli.main(["add", "50", "B", "--date", "2026-01-06"])
    capsys.readouterr()
    assert cli.main(["top", "-n", "2", "--date", "2026-01-05", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [row["description"] for row in rows] == ["B", "A"]
    assert cli.main(["stats", "--date", "2026-01-06", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "count": 3,
        "total": 130.0,
        "average": 43.33,
        "largest": 50.0,
    }
    assert cli.main(["duplicates", "--date", "2026-01-06", "--json"]) == 0
    groups = json.loads(capsys.readouterr().out)
    assert len(groups) == 1 and len(groups[0]) == 2
    assert all(row["description"] == "B" for row in groups[0])
    assert cli.main(["duplicates", "--date", "2026-01-05", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_budget_copy_from_rejects_same_month(monkeypatch, tmp_path, capsys):
    store = _use_tmp_store(monkeypatch, tmp_path)
    store.set_budget("2026-01", 100.0)
    capsys.readouterr()
    assert cli.main(["budget", "--month", "2026-01", "--copy-from", "2026-01"]) == 1
    assert "target month must differ from --copy-from" in capsys.readouterr().err
    assert cli.main(
        [
            "budget",
            "--month",
            "2026-01",
            "--copy-from",
            "2026-01",
            "--dry-run",
            "--json",
        ]
    ) == 1
    assert "target month must differ from --copy-from" in capsys.readouterr().err
    assert store.get_budget("2026-01") == 100.0


def test_budget_clear_dry_run(monkeypatch, tmp_path, capsys):
    import json

    store = _use_tmp_store(monkeypatch, tmp_path)
    store.set_budget("2026-04", 250.0)
    capsys.readouterr()
    assert cli.main(
        ["budget", "--month", "2026-04", "--clear", "--dry-run", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {
        "month": "2026-04",
        "budget": 250.0,
        "dry_run": True,
    }
    assert store.get_budget("2026-04") == 250.0
    assert cli.main(["budget", "--month", "2026-04", "--clear", "--dry-run"]) == 0
    assert "Would clear budget 250.00 for 2026-04" in capsys.readouterr().out
    assert store.get_budget("2026-04") == 250.0
    assert cli.main(
        ["budget", "--month", "2026-05", "--clear", "--dry-run", "--json"]
    ) == 0
    assert json.loads(capsys.readouterr().out) == {
        "month": "2026-05",
        "budget": None,
        "dry_run": True,
    }
    assert cli.main(["budget", "--month", "2026-05", "--clear", "--dry-run"]) == 0
    assert "No budget set for 2026-05." in capsys.readouterr().out
    assert cli.main(["budget", "--month", "2026-04", "--clear"]) == 0
    assert store.get_budget("2026-04") is None
