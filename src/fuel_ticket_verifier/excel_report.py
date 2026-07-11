"""Generation of the verification workbook.

Sheet and column labels are kept in Spanish since they are read directly by
the tool's end users.
"""
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side

from .normalization import normalize_date, normalize_mileage

YELLOW = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
GREEN  = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
RED    = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF")
BOLD_FONT = Font(bold=True)

_THIN_SIDE = Side(style="thin")
BORDER = Border(left=_THIN_SIDE, right=_THIN_SIDE, top=_THIN_SIDE, bottom=_THIN_SIDE)

_HEADERS = [
    "NRO", "TICKET",
    "FECHA F5", "FECHA PROVEEDOR", "FECHA OK",
    "PLACA F5", "PLACA PROVEEDOR", "PLACA OK",
    "KM F5", "KM PROVEEDOR", "KM OK",
    "CONDUCTOR", "DPTO",
    "CANTIDAD", "PRECIO", "SUBTOTAL", "IVA", "TOTAL",
    "ESTADO",
]
_COLUMN_WIDTHS = [5, 22, 13, 13, 10, 12, 12, 10, 12, 12, 8, 22, 14, 10, 8, 10, 8, 10, 14]

STATUS_OK = "OK"
STATUS_MISMATCH = "DISCREPANCIA"
STATUS_MISSING = "SIN TICKET"


def _write_header(ws):
    ws.append(_HEADERS)
    for col in range(1, len(_HEADERS) + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
        cell.border = BORDER


def _compare_row(detail_row, vendor_ticket):
    report_date = normalize_date(detail_row["report_date"])
    plate = detail_row["plate"].upper().strip()
    mileage = normalize_mileage(detail_row["mileage"])

    if vendor_ticket:
        vendor_date = normalize_date(vendor_ticket["vendor_date"])
        vendor_plate = vendor_ticket["vendor_plate"].upper().strip()
        vendor_mileage = normalize_mileage(vendor_ticket["vendor_mileage"])
    else:
        vendor_date = vendor_plate = vendor_mileage = "NO ENCONTRADO"

    return {
        "report_date": report_date, "vendor_date": vendor_date,
        "date_ok": bool(vendor_ticket) and report_date == vendor_date,
        "plate": plate, "vendor_plate": vendor_plate,
        "plate_ok": bool(vendor_ticket) and plate == vendor_plate,
        "mileage": mileage, "vendor_mileage": vendor_mileage,
        "mileage_ok": bool(vendor_ticket) and mileage == vendor_mileage,
    }


def _row_status(vendor_ticket, comparison):
    if not vendor_ticket:
        return STATUS_MISSING
    if not (comparison["date_ok"] and comparison["plate_ok"] and comparison["mileage_ok"]):
        return STATUS_MISMATCH
    return STATUS_OK


def _append_row(ws, detail_row, comparison, status):
    ws.append([
        detail_row["number"], detail_row["ticket"],
        comparison["report_date"], comparison["vendor_date"], "SI" if comparison["date_ok"] else "NO",
        comparison["plate"], comparison["vendor_plate"], "SI" if comparison["plate_ok"] else "NO",
        comparison["mileage"], comparison["vendor_mileage"], "SI" if comparison["mileage_ok"] else "NO",
        detail_row["driver"], detail_row["department"],
        detail_row["quantity"], detail_row["unit_price"], detail_row["subtotal"], detail_row["tax"], detail_row["total"],
        status,
    ])
    row_num = ws.max_row

    if status == STATUS_MISSING:
        for col in range(1, len(_HEADERS) + 1):
            ws.cell(row=row_num, column=col).fill = RED
    else:
        for col in (3, 4, 5):
            ws.cell(row=row_num, column=col).fill = GREEN if comparison["date_ok"] else YELLOW
        for col in (6, 7, 8):
            ws.cell(row=row_num, column=col).fill = GREEN if comparison["plate_ok"] else YELLOW
        for col in (9, 10, 11):
            ws.cell(row=row_num, column=col).fill = GREEN if comparison["mileage_ok"] else YELLOW

    status_fill = GREEN if status == STATUS_OK else (RED if status == STATUS_MISSING else YELLOW)
    ws.cell(row=row_num, column=len(_HEADERS)).fill = status_fill

    for col in range(1, len(_HEADERS) + 1):
        ws.cell(row=row_num, column=col).border = BORDER
        ws.cell(row=row_num, column=col).alignment = Alignment(horizontal="center")


def _write_summary_sheet(wb, summary):
    ws = wb.create_sheet("Resumen")
    ws.append(["RESULTADO", "CANTIDAD"])
    ws.append(["OK (todo coincide)", summary[STATUS_OK]])
    ws.append(["DISCREPANCIA (fecha/placa/km no coincide)", summary[STATUS_MISMATCH]])
    ws.append(["SIN TICKET (no encontrado en el proveedor)", summary[STATUS_MISSING]])
    ws.append(["TOTAL TICKETS", sum(summary.values())])
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=1, max_col=2):
        for cell in row:
            cell.border = BORDER
            cell.alignment = Alignment(horizontal="center")
    ws["A1"].font = BOLD_FONT
    ws["B1"].font = BOLD_FONT


def generate_verification_report(detail_rows, vendor_tickets, output_path):
    """Build the verification workbook and save it to output_path.

    Returns a summary dict with counts per status.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Verificacion"
    _write_header(ws)

    summary = {STATUS_OK: 0, STATUS_MISMATCH: 0, STATUS_MISSING: 0}

    for detail_row in detail_rows:
        vendor_ticket = vendor_tickets.get(detail_row["ticket"])
        comparison = _compare_row(detail_row, vendor_ticket)
        status = _row_status(vendor_ticket, comparison)
        summary[status] += 1
        _append_row(ws, detail_row, comparison, status)

    _write_summary_sheet(wb, summary)

    for i, width in enumerate(_COLUMN_WIDTHS, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width

    wb.save(output_path)
    return summary
