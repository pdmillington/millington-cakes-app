"""The inventory export is read by its headers, wherever Holded puts the columns."""
import io

import openpyxl

import millington_db as db


def _xlsx(rows):
    wb = openpyxl.Workbook()
    for r in rows:
        wb.active.append(r)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def test_current_export_with_sku_in_fourth_column():
    head = ["Creado", "Nombre", "Descripción", "SKU", "Código", "Variante", "Tags", "Almacén",
            "Canal", "Cuenta", "Stock", "Coste", "Precio compra", "Valor coste", "Valor venta",
            "Subtotal", "IVA"]
    data = [None, "Pavlova Individual", "x", "PA-02-IN-GW", None, None, None, "A", None, None,
            0, 0, 0, 0, 0, 18.18, 1.82]
    last = ["Informe creado automáticamente con Holded - 11/12/2026"]
    rows = db.parse_inventory_excel(_xlsx([head, data,
                                           [None, "Brownies", "x", "B0-01-DC-MD"] + [None] * 11 + [13.75],
                                           [], last]))
    by_sku = {r["sku"]: r for r in rows}
    assert by_sku["PA-02-IN-GW"]["price_ex_vat"] == 18.18
    assert by_sku["PA-02-IN-GW"]["name"] == "Pavlova Individual"
    assert "BO-01-DC-MD" in by_sku                      # zero typed for the letter O is corrected
    assert len(rows) == 2


def test_old_export_with_sku_first_still_works():
    rows = db.parse_inventory_excel(_xlsx([
        ["SKU", "Nombre", "x", "y", "Precio"],
        ["CE-01-LA-WS", "Chocolate Extravaganza", None, None, 25.0],
    ]))
    assert rows == [{"sku": "CE-01-LA-WS", "name": "Chocolate Extravaganza", "price_ex_vat": 25.0}]


def _report(*data_rows):
    head = ["Nombre", "SKU", "x", "y", "Subtotal"]
    return db.parse_inventory_excel_report(_xlsx([head, *data_rows, ["Informe creado automáticamente con Holded"]]))


def test_size_segment_may_be_digits_and_reaches_name_matching():
    rows, skipped = _report(["Cheesecake 14 cm", "SC-01-14-WS", None, None, 8.2])
    assert [r["sku"] for r in rows] == ["SC-01-14-WS"] and not skipped
    # sales lines carry the SKU in the product name
    assert db._extract_sku("Cheesecake 14 cm - SC-01-14-WS") == ("Cheesecake 14 cm", "SC-01-14-WS")


def test_skipped_rows_are_reported_with_a_reason():
    rows, skipped = _report(
        ["Bombones", None, None, None, 30],
        ["Cookie Box", "CO-03-DC-GW, CO-02-DC-GW", None, None, 14.88],
        ["Banoffee", "BA-01-MI-WS, BA-01-MI-WS", None, None, 0.95],       # same SKU repeated: fine
        ["Raro", "XYZ", None, None, 1],
    )
    assert [r["sku"] for r in rows] == ["BA-01-MI-WS"]
    reasons = {s["name"]: s["reason"] for s in skipped}
    assert reasons["Bombones"] == "sin SKU"
    assert "SKUs distintos" in reasons["Cookie Box"] and "formato" in reasons["Raro"]
    assert all(s["row"] >= 2 for s in skipped)
