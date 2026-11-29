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