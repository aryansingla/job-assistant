from pathlib import Path

from jobhunt.store.db import Store


def test_store_roundtrip(tmp_path: Path):
    db = Store(tmp_path / "t.db")
    assert not db.is_seen("a")
    db.mark_seen("a")
    assert db.is_seen("a")
    db.log_application(
        job_id="b",
        company="C",
        title="T",
        url="u",
        source="greenhouse",
        track="india",
        status="applied",
        detail="ok",
    )
    assert db.already_applied("b")
    assert db.count_today("applied") >= 1
    db.close()
