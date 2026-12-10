"""Lote numbers come from numbers already issued, not from production dates."""
from datetime import date

import millington_db as db


class _Query:
    def __init__(self, rows):
        self.rows = rows

    def select(self, *_):
        return self

    def gte(self, col, value):
        return _Query([r for r in self.rows if r[col] >= value])

    def lte(self, col, value):
        return _Query([r for r in self.rows if r[col] <= value])

    def execute(self):
        return type("R", (), {"data": self.rows})


class _Client:
    def __init__(self, *lotes, production_date="2026-12-04"):
        self.rows = [{"lote_number": x, "production_date": production_date} for x in lotes]

    def table(self, _):
        return _Query(self.rows)


def test_number_is_not_reused_after_the_date_was_corrected():
    # Saved as 11 Dec, later corrected to 4 Dec: the numbers stay taken.
    sb = _Client("MC-261211-001", "MC-261211-002")
    assert db._next_lote_number(sb, date(2026, 12, 11)) == "MC-261211-003"


def test_gaps_are_not_refilled_and_other_days_are_ignored():
    sb = _Client("MC-261211-003", "MC-261210-007", "MC-261212-009")
    assert db._next_lote_number(sb, date(2026, 12, 11)) == "MC-261211-004"


def test_first_lote_of_a_day():
    assert db._next_lote_number(_Client(), date(2026, 12, 11)) == "MC-261211-001"
