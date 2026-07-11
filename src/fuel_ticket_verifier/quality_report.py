"""Post-hoc quality checks on a generated verification workbook.

Checks and messages stay in Spanish since the report is read by the tool's
end users. Thresholds below are placeholders: adjust them per audit period
via the QualityCheckSettings passed to run_quality_checks.
"""
import os
import re
import sys
from collections import defaultdict, Counter
from dataclasses import dataclass, field
from datetime import datetime

import openpyxl
from openpyxl.styles import PatternFill, Font

_RED = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
_YELLOW = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
_BOLD = Font(bold=True)

# Two-or-three-digit prefix, dash, digits (e.g. "12-1242000017305").
_TICKET_RE = re.compile(r"^\d{2}-\d+$")

_ISSUE_DESCRIPTIONS = {
    "A1": "Ticket con formato invalido / datos corruptos",
    "B0": "Campos financieros nulos",
    "B1": "TOTAL != CANTIDAD x PRECIO",
    "B2": "SUBTOTAL + IVA != TOTAL",
    "B3": "IVA no es el porcentaje esperado del SUBTOTAL",
    "C1": "Fecha fuera del rango del periodo auditado",
    "D1": "Precio unitario fuera de los valores esperados",
    "D2": "Precio anterior usado despues de la fecha de cambio (AVISO)",
    "E1": "Kilometraje decreciente para el mismo vehiculo",
    "E2": "Salto de kilometraje sospechoso",
    "F1": "Estado incorrecto (deberia ser OK)",
    "F2": "Estado OK con campo discrepante (AVISO)",
    "G1": "Ticket duplicado",
    "H1": "Ticket no hallado en los comprobantes del proveedor (SIN TICKET)",
}


@dataclass
class QualityCheckSettings:
    """Thresholds for one audit period. Values below are illustrative
    placeholders — replace them with the real period, prices and tolerances
    before running an audit."""
    date_min: str = "2026-01-01"
    date_max: str = "2026-01-31"
    price_change_date: str = "2026-01-15"
    price_before: str = "2.890"
    price_after: str = "3.024"
    valid_prices: set = field(default_factory=lambda: {"2.890", "3.024"})
    amount_tolerance: float = 0.02
    sum_tolerance: float = 0.01
    tax_rate: float = 0.15
    tax_rate_tolerance: float = 0.01
    max_mileage_jump: int = 100_000


def _to_float(value):
    try:
        return float(str(value).replace(",", ".").strip())
    except (TypeError, ValueError):
        return None


def _normalize_date(value):
    if value is None:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return text


def _is_valid_date(value):
    return _normalize_date(value) is not None and value is not None


def load_workbook_rows(path):
    wb = openpyxl.load_workbook(path)
    ws = wb["Verificacion"]
    columns = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
    rows = []
    for r in range(2, ws.max_row + 1):
        row = {columns[c]: ws.cell(r, c + 1).value for c in range(len(columns))}
        row["_row"] = r
        rows.append(row)
    return wb, ws, rows


def _is_real_ticket(row):
    return bool(_TICKET_RE.match(str(row.get("TICKET") or "").strip()))


def run_quality_checks(rows, settings=None):
    """Return a list of {row, number, code, description, severity} issues.
    severity is either 'ERROR' or 'AVISO'."""
    settings = settings or QualityCheckSettings()
    issues = []

    def add(row, number, code, description, severity="ERROR"):
        issues.append({"row": row, "number": number, "code": code,
                        "description": description, "severity": severity})

    # A -- Ticket format (PDF extraction sanity check)
    for row in rows:
        ticket = row.get("TICKET")
        if not ticket or not _TICKET_RE.match(str(ticket).strip()):
            add(row["_row"], row.get("NRO"), "A1",
                f"Formato de ticket invalido: {str(ticket)[:40]!r}")

    # B -- Financial math
    for row in rows:
        if not _is_real_ticket(row):
            continue

        quantity = _to_float(row.get("CANTIDAD"))
        unit_price = _to_float(row.get("PRECIO"))
        subtotal = _to_float(row.get("SUBTOTAL"))
        tax = _to_float(row.get("IVA"))
        total = _to_float(row.get("TOTAL"))

        if any(v is None for v in (quantity, unit_price, subtotal, tax, total)):
            add(row["_row"], row.get("NRO"), "B0",
                "Campos financieros con valor nulo o no numerico", "AVISO")
            continue

        expected_total = round(quantity * unit_price, 2)
        if abs(expected_total - total) > settings.amount_tolerance:
            add(row["_row"], row.get("NRO"), "B1",
                f"TOTAL ({total}) != CANTIDADxPRECIO ({quantity}x{unit_price}={expected_total})")

        if abs(subtotal + tax - total) > settings.sum_tolerance:
            add(row["_row"], row.get("NRO"), "B2",
                f"SUBTOTAL+IVA ({subtotal}+{tax}={round(subtotal + tax, 2)}) != TOTAL ({total})")

        if subtotal > 0:
            rate = tax / subtotal
            if abs(rate - settings.tax_rate) > settings.tax_rate_tolerance:
                add(row["_row"], row.get("NRO"), "B3",
                    f"IVA ({tax}) es {rate * 100:.1f}% del SUBTOTAL ({subtotal}), "
                    f"se espera {settings.tax_rate * 100:.0f}%", "AVISO")

    # C -- Dates within the audited period
    for row in rows:
        if not _is_real_ticket(row):
            continue
        date = _normalize_date(row.get("FECHA F5"))
        if date is None:
            add(row["_row"], row.get("NRO"), "C1",
                f"Fecha F5 invalida o nula: {row.get('FECHA F5')!r}")
        elif date < settings.date_min or date > settings.date_max:
            add(row["_row"], row.get("NRO"), "C1",
                f"Fecha F5 fuera de rango: {date}")

    # D -- Unit price consistent with the price-change date
    for row in rows:
        if not _is_real_ticket(row):
            continue
        price = str(row.get("PRECIO") or "").strip()
        date = _normalize_date(row.get("FECHA F5"))
        if not date:
            continue
        if price not in settings.valid_prices:
            add(row["_row"], row.get("NRO"), "D1",
                f"Precio invalido: {price!r} (se esperaba {' o '.join(sorted(settings.valid_prices))})")
        elif price == settings.price_before and date >= settings.price_change_date:
            add(row["_row"], row.get("NRO"), "D2",
                f"Precio {settings.price_before} en fecha {date} "
                f"(cambio de precio fue el {settings.price_change_date})", "AVISO")

    # E -- Mileage progression per vehicle
    by_plate = defaultdict(list)
    for row in rows:
        if not _is_real_ticket(row):
            continue
        plate = str(row.get("PLACA F5") or "").strip()
        mileage = row.get("KM F5")
        date = _normalize_date(row.get("FECHA F5")) or ""
        if plate and mileage is not None:
            try:
                by_plate[plate].append((date, int(mileage), row["_row"], row.get("NRO")))
            except (TypeError, ValueError):
                pass

    for plate, records in by_plate.items():
        records.sort(key=lambda r: r[0])
        for i in range(1, len(records)):
            prev_date, prev_mileage, _, prev_number = records[i - 1]
            curr_date, curr_mileage, curr_row, curr_number = records[i]
            if curr_mileage < prev_mileage:
                add(curr_row, curr_number, "E1",
                    f"KM decrece en {plate}: "
                    f"NRO {prev_number} ({prev_date}) km={prev_mileage} -> "
                    f"NRO {curr_number} ({curr_date}) km={curr_mileage}")
            elif curr_mileage - prev_mileage > settings.max_mileage_jump:
                add(curr_row, curr_number, "E2",
                    f"Salto de KM sospechoso en {plate}: "
                    f"+{curr_mileage - prev_mileage:,} km entre NRO {prev_number} y {curr_number}",
                    "AVISO")

    # F -- Status consistency
    for row in rows:
        if not _is_real_ticket(row):
            continue
        date_ok = str(row.get("FECHA OK") or "").upper().strip()
        plate_ok = str(row.get("PLACA OK") or "").upper().strip()
        mileage_ok = str(row.get("KM OK") or "").upper().strip()
        status = str(row.get("ESTADO") or "").upper().strip()

        all_ok = date_ok == "SI" and plate_ok == "SI" and mileage_ok == "SI"
        any_no = "NO" in (date_ok, plate_ok, mileage_ok)

        if all_ok and status != "OK":
            add(row["_row"], row.get("NRO"), "F1",
                f"FECHA/PLACA/KM OK=SI pero ESTADO={status!r} (deberia ser OK)")
        if any_no and status == "OK" and "NO ENCONTRADO" not in str(row.get("FECHA PROVEEDOR")):
            add(row["_row"], row.get("NRO"), "F2",
                f"Algun campo es NO pero ESTADO=OK "
                f"(FECHA={date_ok}, PLACA={plate_ok}, KM={mileage_ok})", "AVISO")

    # G -- Duplicate tickets
    seen = defaultdict(list)
    for row in rows:
        ticket = str(row.get("TICKET") or "").strip()
        if _TICKET_RE.match(ticket):
            seen[ticket].append(row["_row"])
    for ticket, row_numbers in seen.items():
        if len(row_numbers) > 1:
            add(row_numbers[1], "-", "G1",
                f"Ticket duplicado {ticket!r} en filas {row_numbers}")

    # H -- Legitimate "SIN TICKET" rows (well-formed ticket, not found in vendor data)
    for row in rows:
        if _is_real_ticket(row) and str(row.get("ESTADO") or "").upper() == "SIN TICKET":
            add(row["_row"], row.get("NRO"), "H1",
                f"Ticket {row['TICKET']!r} no encontrado en los comprobantes del proveedor",
                "AVISO")

    return issues


def print_report(issues, total_rows):
    errors = [i for i in issues if i["severity"] == "ERROR"]
    warnings = [i for i in issues if i["severity"] == "AVISO"]
    separator = "=" * 70

    print(separator)
    print("  REPORTE DE CALIDAD -- VERIFICACION DE COMBUSTIBLE")
    print(separator)
    print(f"  Total filas analizadas : {total_rows}")
    print(f"  Total problemas ERROR  : {len(errors)}")
    print(f"  Total AVISOS           : {len(warnings)}")
    print()

    groups = {
        "A -- Formato de datos (extraccion PDF)": [i for i in issues if i["code"].startswith("A")],
        "B -- Matematica financiera": [i for i in issues if i["code"].startswith("B")],
        "C -- Fechas": [i for i in issues if i["code"].startswith("C")],
        "D -- Precio vs fecha": [i for i in issues if i["code"].startswith("D")],
        "E -- Kilometraje por vehiculo": [i for i in issues if i["code"].startswith("E")],
        "F -- Consistencia de estado": [i for i in issues if i["code"].startswith("F")],
        "G -- Duplicados": [i for i in issues if i["code"].startswith("G")],
        "H -- Tickets SIN TICKET": [i for i in issues if i["code"].startswith("H")],
    }

    for title, group in groups.items():
        if not group:
            print(f"  [OK]  {title}: sin problemas")
            continue
        has_error = any(i["severity"] == "ERROR" for i in group)
        icon = "[X]" if has_error else "[!]"
        print(f"\n  {icon} {title}")
        print(f"     {len(group)} problema(s):")
        for issue in group[:20]:
            row_icon = "  [X]" if issue["severity"] == "ERROR" else "  [!]"
            print(f"{row_icon} [{issue['code']}] NRO {str(issue['number']):>4}  {issue['description']}")
        if len(group) > 20:
            print(f"     ... y {len(group) - 20} mas")

    print()
    print(separator)
    print("  RESUMEN POR CODIGO")
    print(separator)
    counts = Counter(i["code"] for i in issues)
    for code, count in sorted(counts.items()):
        print(f"  {code}: {count:>4}  -- {_ISSUE_DESCRIPTIONS.get(code, '')}")
    print(separator)


def annotate_workbook(wb, ws, issues):
    """Add a 'QA' sheet listing every issue and highlight affected cells."""
    status_col = ws.max_column
    for issue in issues:
        row = issue["row"]
        fill = _RED if issue["severity"] == "ERROR" else _YELLOW
        ws.cell(row, status_col).fill = fill
        if issue["code"].startswith("B"):
            for c in range(14, 19):  # CANTIDAD..TOTAL
                ws.cell(row, c).fill = fill
        elif issue["code"].startswith("E"):
            ws.cell(row, 9).fill = fill  # KM F5

    if "QA" in wb.sheetnames:
        del wb["QA"]
    qa_ws = wb.create_sheet("QA")
    qa_ws.append(["FILA", "NRO", "CODIGO", "SEVERIDAD", "DESCRIPCION"])
    for c in range(1, 6):
        qa_ws.cell(1, c).font = _BOLD

    fill_by_severity = {"ERROR": _RED, "AVISO": _YELLOW}
    for issue in sorted(issues, key=lambda i: i["row"]):
        qa_ws.append([issue["row"], issue["number"], issue["code"],
                      issue["severity"], issue["description"]])
        fill = fill_by_severity[issue["severity"]]
        for c in range(1, 6):
            qa_ws.cell(qa_ws.max_row, c).fill = fill

    for column, width in zip("ABCDE", (6, 6, 8, 10, 80)):
        qa_ws.column_dimensions[column].width = width


def _find_latest_report(folder):
    candidates = [f for f in os.listdir(folder)
                  if f.startswith("Verificacion_") and f.endswith(".xlsx")]
    if not candidates:
        return None
    candidates.sort(key=lambda f: os.path.getmtime(os.path.join(folder, f)), reverse=True)
    return os.path.join(folder, candidates[0])


def main():
    if len(sys.argv) < 2:
        folder = os.getcwd()
        path = _find_latest_report(folder)
        if not path:
            print("Uso: python check_quality.py <ruta_Verificacion_xxxx.xlsx>")
            sys.exit(1)
        print(f"[check_quality] Usando: {os.path.basename(path)}\n")
    else:
        path = sys.argv[1]

    if not os.path.isfile(path):
        print(f"ERROR: No se encuentra el archivo: {path}")
        sys.exit(1)

    wb, ws, rows = load_workbook_rows(path)
    issues = run_quality_checks(rows)
    print_report(issues, len(rows))

    output_path = path.replace(".xlsx", "_QA.xlsx")
    annotate_workbook(wb, ws, issues)
    wb.save(output_path)
    print(f"\n  Excel anotado guardado en:\n  {output_path}\n")


if __name__ == "__main__":
    main()
