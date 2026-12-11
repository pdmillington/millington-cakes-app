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
