"""Generates a fictitious sample report PDF for manual testing and demos.

Produces a detail table plus vendor ticket pages with random fictitious
data (no real names, plates or tickets). A few rows are deliberately
desynced from their ticket (missing, wrong date, wrong mileage) so the
resulting workbook shows the full green/yellow/red highlighting.

Requires the optional "reportlab" dependency:
    pip install reportlab

Usage:
    python tools/generate_sample_pdf.py [output_path] [--rows N]
"""
import argparse
import os
import random
import sys
from datetime import date, timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_PROJECT_ROOT, "src"))

from fuel_ticket_verifier import config  # noqa: E402

DEFAULT_OUTPUT_PATH = os.path.join(_PROJECT_ROOT, "samples", "sample_report.pdf")

# The fictitious name used for the committed sample. Real testing against
# your own vendor works too: pass vendor_name=None to fall back to
# config.VENDOR_NAME (your local FUEL_VENDOR_NAME / .env setting).
FICTITIOUS_VENDOR_NAME = "PETROLINK S.A."

_DRIVERS = ["JUAN PEREZ", "MARIA GONZALEZ", "CARLOS RAMIREZ", "ANA TORRES", "LUIS CASTRO"]
_DEPARTMENTS = ["FLOTA-NORTE", "FLOTA-SUR", "LOGISTICA-CENTRO"]
_PLATE_PREFIXES = ["ECU", "QUI", "GYE"]
_PRICE_BEFORE = "2.500"
_PRICE_AFTER = "2.700"
_PRICE_CHANGE_DAY = 15
_HEADER = ["NRO", "FECHA", "TICKET", "PLACA", "DEPARTAMENTO", "CONDUCTOR",
           "KILOMETRAJE", "CANTIDAD", "PRECIO", "SUBTOTAL", "IVA", "TOTAL"]


def _random_plate(rng):
    return f"{rng.choice(_PLATE_PREFIXES)}-{rng.randint(1000, 9999)}"


def _random_ticket(rng):
    return f"12-{rng.randint(10 ** 11, 10 ** 12 - 1)}"


def _build_rows(rng, n_rows):
    rows = []
    mileage_by_plate = {}
    start = date(2026, 2, 1)
    for i in range(1, n_rows + 1):
        day = start + timedelta(days=rng.randint(0, 27))
        plate = _random_plate(rng)
        mileage_by_plate.setdefault(plate, rng.randint(50_000, 150_000))
        mileage_by_plate[plate] += rng.randint(200, 600)

        quantity = round(rng.uniform(8, 15), 3)
        price = _PRICE_BEFORE if day.day < _PRICE_CHANGE_DAY else _PRICE_AFTER
        subtotal = round(quantity * float(price), 2)
        tax = round(subtotal * 0.15, 2)
        total = round(subtotal + tax, 2)

        rows.append({
            "number": str(i),
            "date": day.strftime("%Y/%m/%d"),
            "ticket": _random_ticket(rng),
            "plate": plate,
            "department": rng.choice(_DEPARTMENTS),
            "driver": rng.choice(_DRIVERS),
            "mileage": str(mileage_by_plate[plate]),
            "quantity": f"{quantity:.3f}".replace(".", ","),
            "price": price.replace(".", ","),
            "subtotal": f"{subtotal:.2f}".replace(".", ","),
            "tax": f"{tax:.2f}".replace(".", ","),
            "total": f"{total:.2f}".replace(".", ","),
        })
    return rows


def _detail_table_flowable(rows):
    data = [_HEADER] + [
        [r["number"], r["date"], r["ticket"], r["plate"], r["department"], r["driver"],
         r["mileage"], r["quantity"], r["price"], r["subtotal"], r["tax"], r["total"]]
        for r in rows
    ]
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 6),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    return table


def _ticket_paragraph(row, style, vendor_name, rng, mismatch=None):
    year, month, day = row["date"].split("/")
    ticket_date = f"{day}/{month}/{year}"
    plate = row["plate"]
    mileage = row["mileage"]

    if mismatch == "date":
        ticket_date = "01/01/2026"
    elif mismatch == "mileage":
        mileage = str(int(mileage) + 50_000)
    elif mismatch == "plate":
        plate = _random_plate(rng)

    lines = [
        vendor_name,
        "E/S CENTRO",
        "RUC: 0999999999001",
        "MATRIZ: AV SIEMPREVIVA 123, CIUDAD FICTICIA",
        "*********COPIA CERTIFICADA*********",
        f"{config.DISPATCH_NOTE_LABEL}: {row['ticket']}",
        f"Fecha: {ticket_date} 12:00:00",
        "Cliente: DEPARTAMENTO DE FLOTA",
        f"Chofer: {row['driver']}",
        f"Placa: {plate} Kilometraje: {mileage}",
        "PROD CANT PRECIO V.TOTAL",
        f"GAS EXTRA {row['quantity']} {row['price']} {row['total']}",
        f"TOTAL A PAGAR US$ : {row['total']}",
        f"CHOFER: {row['driver']}",
        "CEDULA:",
        "FIRMA:",
    ]
    return Paragraph("<br/>".join(lines), style)


def build_sample_pdf(output_path=DEFAULT_OUTPUT_PATH, n_rows=12, vendor_name=None, seed=42):
    """Build the sample PDF. vendor_name=None uses the active FUEL_VENDOR_NAME
    (your local .env) so the output matches your own test configuration."""
    vendor_name = vendor_name or config.VENDOR_NAME
    rng = random.Random(seed)
    rows = _build_rows(rng, n_rows)

    # A few rows are deliberately desynced so the workbook shows every status.
    outcomes = {}
    if len(rows) > 10:
        outcomes[rows[3]["ticket"]] = "missing"
        outcomes[rows[5]["ticket"]] = "plate"
        outcomes[rows[7]["ticket"]] = "date"
        outcomes[rows[9]["ticket"]] = "mileage"

    styles = getSampleStyleSheet()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc = SimpleDocTemplate(output_path, pagesize=letter,
                             leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                             topMargin=1.5 * cm, bottomMargin=1.5 * cm)

    story = [
        Paragraph("INFORME DE GASTOS DE COMBUSTIBLE (EJEMPLO FICTICIO)", styles["Title"]),
        Spacer(1, 12),
        _detail_table_flowable(rows),
        PageBreak(),
    ]
    for row in rows:
        outcome = outcomes.get(row["ticket"])
        if outcome == "missing":
            continue
        story.append(_ticket_paragraph(row, styles["Code"], vendor_name, rng, mismatch=outcome))
        story.append(PageBreak())
    story.pop()  # drop the trailing page break

    doc.build(story)
    return output_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--rows", type=int, default=12)
    parser.add_argument("--vendor-name", default=None,
                         help="Defaults to your active FUEL_VENDOR_NAME (.env)")
    args = parser.parse_args()

    path = build_sample_pdf(args.output, n_rows=args.rows, vendor_name=args.vendor_name)
    print(f"Sample PDF generated at: {path}")
    print(f"Vendor name used: {args.vendor_name or config.VENDOR_NAME}")


if __name__ == "__main__":
    main()
