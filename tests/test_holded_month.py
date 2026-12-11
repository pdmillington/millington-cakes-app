"""Holded documents are assigned to months by their Madrid date."""
from datetime import datetime

import holded_api as h


def _doc(id_, when, subtotal):
    return {"id": id_, "date": int(when.timestamp()), "subtotal": subtotal,
            "_doc_type": "invoice", "products": []}


def test_document_dated_the_first_counts_in_its_own_month(monkeypatch):
    now = datetime.now(tz=h._MADRID)
    first = datetime(now.year, now.month, 1, tzinfo=h._MADRID)          # midnight Madrid
    previous = datetime.fromtimestamp(first.timestamp() - 3600, tz=h._MADRID)
    monkeypatch.setattr(h, "_fetch_all_pages", lambda t: (
        [_doc("a", first, 109.10), _doc("b", previous, 500.0)] if t == "invoice" else []))
    monkeypatch.setattr(h.st, "session_state", {})

    result = h.get_current_month_supplement(force_refresh=True)

    assert result["doc_count"] == 1 and result["revenue"] == 109.10
