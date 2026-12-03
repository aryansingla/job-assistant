from pathlib import Path

import yaml

from jobhunt.apply.resume import cover_note, ensure_master_pdf


def test_cover_note():
    note = cover_note(
        {"full_name": "Aryan Singla", "email": "a@b.com", "phone": "1", "linkedin": "x"},
        "Software Engineer",
        "Acme",
        ["Python", "AWS"],
    )
    assert "Acme" in note
    assert "Python" in note


def test_ensure_pdf():
    root = Path(__file__).resolve().parents[1]
    cfg = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))
    # run from repo root semantics via absolute paths inside ensure_master_pdf
    pdf = ensure_master_pdf(cfg)
    assert pdf.exists()
    assert pdf.stat().st_size > 1000
