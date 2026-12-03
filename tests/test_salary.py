from jobhunt.salary import from_text, parse_floors


def test_lpa():
    assert "LPA" in from_text("Compensation 25-30 LPA")
    inr, _ = parse_floors("25-30 LPA")
    assert inr == 25


def test_usd_range():
    text = from_text("Salary $120,000 - $150,000 USD per year")
    assert "120,000" in text
    _, usd = parse_floors(text)
    assert usd == 120000
