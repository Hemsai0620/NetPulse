import pytest

from app import database


def test_get_db_closes_session(monkeypatch):
    class FakeDB:
        closed = False

        def close(self):
            self.closed = True

    fake_db = FakeDB()

    monkeypatch.setattr(
        database,
        "SessionLocal",
        lambda: fake_db
    )

    db_generator = database.get_db()

    db = next(db_generator)

    assert db is fake_db
    assert db.closed is False

    with pytest.raises(StopIteration):
        next(db_generator)

    assert db.closed is True