"""ENTREGAR A block on the label, and recipients in the monthly report."""
import io
from datetime import date

import pdfplumber

import monthly_report as mr
import screen_production as sp

SHIP = {"client_name": "Restaurante El Olivo, S.L.",
        "address": "Calle de los Reyes Católicos 6, Nave 12\n28108 Alcobendas, Madrid"}
LONG_ING = ("Harina de trigo, azúcar, mantequilla, huevo, nata, " * 12).strip()


def _label(ship_to, size=(101.6, 152.4), variant=None, n=1):
    return sp._generate_labels_pdf(
        recipe_name="Tarta de limón", fmt="standard", lote="MC-261216-001",
        prod_date=date(2026, 12, 16), best_before=date(2027, 3, 16), variant=variant,
        n_labels=n, label_width_mm=size[0], label_height_mm=size[1], ship_to=ship_to)


def _words(pdf):
    with pdfplumber.open(io.BytesIO(pdf)) as f:
        return f.pages[0], f.pages[0].extract_words(), len(f.pages)


def test_ship_to_is_at_the_very_top_above_everything_else():
    page, words, _ = _words(_label(SHIP))
    top = {}
    for w in words:                                  # first occurrence: the footer repeats "Calle"
        top.setdefault(w["text"], w["top"])
    assert top["ENTREGAR"] < top["Restaurante"] < top["Calle"] < top["Tarta"]
    text = page.extract_text()
    assert "Alcobendas, Madrid" in text and "Lote:" in text and "Millington Cakes" in text


def test_no_recipient_leaves_the_label_as_before():
    page, _, _ = _words(_label(None))
    assert "ENTREGAR" not in page.extract_text()


def test_long_ingredient_list_and_short_roll_stay_inside_the_label():
    variant = {"ingredient_label_es": LONG_ING, "ref_weight_g": 1200}
    for size in ((101.6, 152.4), (101.6, 127.0), (101.6, 101.6)):
        page, words, _ = _words(_label(SHIP, size, variant))
        assert all(0 <= w["top"] and w["bottom"] <= page.height for w in words), size
        assert "Lote:" in page.extract_text() and "CONSERVACIÓN:" in page.extract_text()


def test_one_page_per_label():
    assert _words(_label(SHIP, n=3))[2] == 3


def test_report_lists_recipients_per_lote():
    run = {"id": "a", "lote_number": "MC-261216-001", "production_date": "2026-12-16",
           "recipe_name": "Lemon Pie", "format": "individual", "quantity": 20,
           "quantity_unit": "units", "created_at": "2026-12-16T09:00:00+00:00",
           "elaborated_by": "Blanca Sánchez", "ingredient_refs": [], "pcc_log": None}
    other = {**run, "id": "b", "lote_number": "MC-261217-001", "production_date": "2026-12-17"}
    prints = [{"lote_number": "MC-261216-001", "client_name": "El Olivo", "address_label": "Principal",
               "address_text": "Calle 1\n28108 Madrid", "n_labels": 4,
               "printed_at": "2026-12-16T10:00:00+00:00"}]
    data = mr.collect(2026, 12, [run, other], [], [], [], prints)
    assert data["forward"][0]["client"] == "El Olivo" and data["forward"][0]["boxes"] == 4
    assert data["forward_missing"] == ["MC-261217-001"]
    assert any("sin destinatario" in c["issue"] for c in data["completeness"])
    text = "\n".join(p.extract_text() or "" for p in pdfplumber.open(io.BytesIO(mr.build_pdf(data, "Peter"))).pages)
    assert "El Olivo" in text and "destinatarios de cada lote" in text
