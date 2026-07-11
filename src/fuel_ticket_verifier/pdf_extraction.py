"""Extraction of the detail table and vendor tickets from a report PDF."""
import re
from datetime import datetime

from . import config


def _cell_upper(cell):
    return str(cell or "").upper().replace("\n", " ").strip()


def _map_columns(header_row):
    """Map {field_name: column_index} from a header row, or None if the
    row does not contain the minimum required fields."""
    column_map = {}
    for idx, cell in enumerate(header_row):
        value = _cell_upper(cell)
        if not value:
            continue
        value_compact = value.replace(" ", "")  # handles headers wrapped across lines
        for field, variants in config.COLUMN_HEADER_VARIANTS.items():
            if field not in column_map and (
                any(v in value for v in variants) or
                any(v in value_compact for v in variants)
            ):
                column_map[field] = idx
                break

    if not all(f in column_map for f in config.REQUIRED_COLUMN_FIELDS):
        return None
    return column_map


def _is_header_row(row):
    values = [_cell_upper(c) for c in row]
    if any(config.VENDOR_NAME.upper() in v or config.DISPATCH_NOTE_LABEL in v for v in values):
        return False
    has_date = any("FECHA" in v for v in values)
    has_plate = any(v == "PLACA" or v.startswith("PLACA") for v in values)
    has_ticket = any(any(t in v for t in ["TICKET", "DESPACHO", "NOTA"]) for v in values)
    return has_date and has_plate and has_ticket


def _get_field(row, column_map, field, default=""):
    idx = column_map.get(field)
    if idx is None or idx >= len(row):
        return default
    return (row[idx] or "").strip()


def _extract_rows(table, column_map):
    rows = []
    has_number_column = "number" in column_map
    sequence = 0
    for row in table:
        if not row:
            continue
        if _is_header_row(row):
            continue

        if has_number_column:
            # The row number must be a plain integer, not a stray value.
            raw_number = _get_field(row, column_map, "number") or (row[0] or "").strip()
            digits = re.sub(r"\D", "", raw_number)
            if not digits or len(digits) > 5:
                continue
            number = digits
        else:
            # No "number" header available: reuse row[0] if it looks like a
            # row number (<=4 digits), otherwise number sequentially. This
            # preserves the original number on continuation tables while
            # avoiding dates (8 digits) being mistaken for it.
            raw_first_cell = (row[0] or "").strip()
            digits = re.sub(r"\D", "", raw_first_cell)
            if digits and len(digits) <= 4:
                number = digits
            else:
                sequence += 1
                number = str(sequence)

        ticket = _get_field(row, column_map, "ticket")
        if not ticket:
            continue
        ticket_upper = ticket.upper()
        if config.VENDOR_NAME.upper() in ticket_upper or config.DISPATCH_NOTE_LABEL in ticket_upper:
            continue
        # A valid dispatch ticket number is short and contains at least one digit.
        if len(ticket) > 30 or not re.search(r"\d", ticket):
            continue

        mileage = _get_field(row, column_map, "mileage").replace(".", "").replace(",", "")

        rows.append({
            "number":     number,
            "report_date": _get_field(row, column_map, "date"),
            "ticket":     ticket,
            "plate":      _get_field(row, column_map, "plate"),
            "department": _get_field(row, column_map, "department"),
            "driver":     _get_field(row, column_map, "driver"),
            "mileage":    mileage,
            "quantity":   _get_field(row, column_map, "quantity"),
            "unit_price": _get_field(row, column_map, "unit_price"),
            "subtotal":   _get_field(row, column_map, "subtotal"),
            "tax":        _get_field(row, column_map, "tax"),
            "total":      _get_field(row, column_map, "total"),
        })
    return rows


def extract_detail_table(pdf):
    """Extract the report's detail table across every page.

    Tables split across pages (continuation tables without a repeated
    header) are supported: once a header is found, its column map is
    reused for subsequent tables with the same column count.
    """
    all_rows = []
    last_column_map = None
    last_column_count = 0

    for page in pdf.pages:
        try:
            tables = page.extract_tables()
        except Exception:
            continue
        for table in (tables or []):
            if not table:
                continue

            found_map = None
            for row in table:
                if not row:
                    continue
                column_map = _map_columns(row)
                if column_map:
                    found_map = column_map
                    break

            if found_map:
                last_column_map = found_map
                last_column_count = max(len(row) for row in table if row)
                all_rows.extend(_extract_rows(table, last_column_map))
            elif last_column_map is not None:
                column_count = max((len(row) for row in table if row), default=0)
                if column_count == last_column_count:
                    all_rows.extend(_extract_rows(table, last_column_map))

    return all_rows


def _to_iso_date(value):
    try:
        return datetime.strptime(value, "%d/%m/%Y").strftime("%Y/%m/%d")
    except ValueError:
        return value


def parse_vendor_ticket(text):
    """Parse a single vendor ticket block of text into its fields."""
    if not text or config.VENDOR_NAME.upper() not in text.upper():
        return None

    dispatch = re.search(rf"{config.DISPATCH_NOTE_LABEL}:\s*([\d\-]+)", text)
    date     = re.search(r"Fecha:\s*(\d{2}/\d{2}/\d{4})", text)
    plate    = re.search(r"Placa:\s*([A-Z0-9\-]+)", text)
    mileage  = re.search(r"Kilometraje:\s*([\d.,]+)", text)

    if not (dispatch and date and plate and mileage):
        return None

    return {
        "ticket":         dispatch.group(1).strip(),
        "vendor_date":    _to_iso_date(date.group(1)),
        "vendor_plate":   plate.group(1).strip(),
        "vendor_mileage": mileage.group(1).replace(".", "").replace(",", "").strip(),
    }


def _extract_tickets_from_text(text):
    """Extract every ticket from a text block, including multi-column
    layouts where several tickets appear on the same line."""
    if config.DISPATCH_NOTE_LABEL not in text:
        return {}

    numbers      = re.findall(rf"{config.DISPATCH_NOTE_LABEL}:\s*([\d\-]+)", text)
    dates        = re.findall(r"Fecha:\s*(\d{2}/\d{2}/\d{4})", text)
    plate_mileage = re.findall(r"Placa:\s*([A-Z0-9\-]+)\s+Kilometraje:\s*([\d.,]+)", text)

    result = {}
    count = min(len(numbers), len(dates), len(plate_mileage))
    for i in range(count):
        number = numbers[i].strip()
        plate, raw_mileage = plate_mileage[i]
        result[number] = {
            "ticket":         number,
            "vendor_date":    _to_iso_date(dates[i]),
            "vendor_plate":   plate.strip(),
            "vendor_mileage": raw_mileage.replace(".", "").replace(",", "").strip(),
        }
    return result


def extract_vendor_tickets(pdf):
    """Extract every vendor ticket found anywhere in the PDF."""
    tickets = {}
    for page in pdf.pages:
        try:
            tables = page.extract_tables()
        except Exception:
            tables = []
        for table in (tables or []):
            for row in table:
                for cell in row:
                    if cell and config.VENDOR_NAME.upper() in str(cell).upper():
                        ticket = parse_vendor_ticket(cell)
                        if ticket:
                            tickets[ticket["ticket"]] = ticket

        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        if isinstance(text, str) and config.DISPATCH_NOTE_LABEL in text:
            for number, ticket in _extract_tickets_from_text(text).items():
                if number not in tickets:
                    tickets[number] = ticket

    return tickets
