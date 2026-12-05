from expense_tracker.store import Expense, ExpenseStore


def test_add_and_total(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Coffee", category="food"))
    store.add(Expense(amount=5.5, description="Bus", category="travel"))
    assert store.total() == 15.5
    assert len(store.list()) == 2


def test_empty_store(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    assert store.list() == []
    assert store.total() == 0


def test_delete(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Coffee"))
    store.add(Expense(amount=5.0, description="Bus"))
    removed = store.delete(1)
    assert removed.description == "Coffee"
    assert store.total() == 5.0
    assert len(store.list()) == 1


def test_delete_out_of_range(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Coffee"))
    try:
        store.delete(5)
    except IndexError:
        pass
    else:
        raise AssertionError("expected IndexError")


def test_by_category(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Coffee", category="food"))
    store.add(Expense(amount=5.0, description="Bus", category="travel"))
    food = store.by_category("food")
    assert len(food) == 1
    assert food[0].description == "Coffee"


def test_monthly_summary(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="A", created_at="2026-01-15T10:00:00+00:00"))
    store.add(Expense(amount=5.0, description="B", created_at="2026-01-20T10:00:00+00:00"))
    store.add(Expense(amount=7.0, description="C", created_at="2026-02-01T10:00:00+00:00"))
    summary = store.monthly_summary()
    assert summary == {"2026-01": 15.0, "2026-02": 7.0}


def test_export_csv(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Coffee", category="food"))
    out = tmp_path / "out.csv"
    count = store.export_csv(out)
    assert count == 1
    text = out.read_text(encoding="utf-8")
    assert "created_at,amount,category,description" in text
    assert "Coffee" in text


def test_category_totals(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Coffee", category="food"))
    store.add(Expense(amount=5.0, description="Bus", category="travel"))
    store.add(Expense(amount=2.5, description="Tea", category="food"))
    assert store.category_totals() == {"food": 12.5, "travel": 5.0}


def test_find(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Morning Coffee"))
    store.add(Expense(amount=5.0, description="Bus ticket"))
    store.add(Expense(amount=3.0, description="coffee beans"))
    found = store.find("COFFEE")
    assert len(found) == 2
    assert all("coffee" in e.description.lower() for e in found)


def test_in_month(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="A", created_at="2026-01-15T10:00:00+00:00"))
    store.add(Expense(amount=5.0, description="B", created_at="2026-02-20T10:00:00+00:00"))
    jan = store.in_month("2026-01")
    assert len(jan) == 1 and jan[0].description == "A"


def test_edit(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Coffee", category="food"))
    updated = store.edit(1, amount=12.0, description="Big coffee")
    assert updated.amount == 12.0
    assert updated.description == "Big coffee"
    assert store.total() == 12.0
    # partial edit leaves other fields intact
    store.edit(1, category="drinks")
    assert store.list()[0].category == "drinks"
    assert store.list()[0].description == "Big coffee"


def test_stats(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    assert store.stats() == {"count": 0, "total": 0, "average": 0.0, "largest": 0.0}
    store.add(Expense(amount=10.0, description="A"))
    store.add(Expense(amount=20.0, description="B"))
    store.add(Expense(amount=30.0, description="C"))
    s = store.stats()
    assert s["count"] == 3
    assert s["total"] == 60.0
    assert s["average"] == 20.0
    assert s["largest"] == 30.0


def test_top(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="A"))
    store.add(Expense(amount=30.0, description="C"))
    store.add(Expense(amount=20.0, description="B"))
    top = store.top(2)
    assert [e.description for e in top] == ["C", "B"]
    assert len(store.top(10)) == 3


def test_budget(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=40.0, description="A", created_at="2026-03-10T10:00:00+00:00"))
    assert store.get_budget("2026-03") is None
    store.set_budget("2026-03", 100.0)
    assert store.get_budget("2026-03") == 100.0
    assert store.month_total("2026-03") == 40.0


def test_clear(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="A"))
    store.add(Expense(amount=20.0, description="B"))
    assert store.clear() == 2
    assert store.list() == []
    assert store.total() == 0


def test_import_csv_roundtrip(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Coffee", category="food"))
    store.add(Expense(amount=5.0, description="Bus", category="travel"))
    out = tmp_path / "out.csv"
    store.export_csv(out)
    store.clear()
    assert store.import_csv(out) == 2
    assert store.total() == 15.0
    assert store.by_category("food")[0].description == "Coffee"


def test_report(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="A", category="food", created_at="2026-05-01T10:00:00+00:00"))
    store.add(Expense(amount=5.0, description="B", category="travel", created_at="2026-05-02T10:00:00+00:00"))
    store.add(Expense(amount=7.0, description="C", category="food", created_at="2026-06-01T10:00:00+00:00"))
    r = store.report("2026-05")
    assert r["count"] == 2
    assert r["total"] == 15.0
    assert r["categories"] == {"food": 10.0, "travel": 5.0}


def test_duplicates(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Coffee"))
    store.add(Expense(amount=10.0, description="coffee"))
    store.add(Expense(amount=5.0, description="Bus"))
    groups = store.duplicates()
    assert len(groups) == 1
    assert len(groups[0]) == 2


def test_delete_category(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="Coffee", category="food"))
    store.add(Expense(amount=5.0, description="Bus", category="travel"))
    store.add(Expense(amount=3.0, description="Tea", category="food"))
    assert store.delete_category("food") == 2
    remaining = store.list()
    assert len(remaining) == 1 and remaining[0].category == "travel"


def test_daily_totals(tmp_path):
    store = ExpenseStore(tmp_path / "data.json")
    store.add(Expense(amount=10.0, description="A", created_at="2026-07-01T10:00:00+00:00"))
    store.add(Expense(amount=5.0, description="B", created_at="2026-07-01T12:00:00+00:00"))
    store.add(Expense(amount=7.0, description="C", created_at="2026-07-02T10:00:00+00:00"))
    assert store.daily_totals("2026-07") == {"2026-07-01": 15.0, "2026-07-02": 7.0}