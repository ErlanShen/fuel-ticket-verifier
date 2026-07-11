import os

import openpyxl
import pytest

from fuel_ticket_verifier.excel_report import (
    STATUS_MISMATCH,
    STATUS_MISSING,
    STATUS_OK,
    generate_verification_report,
)


@pytest.fixture
def output_path(tmp_path):
    return str(tmp_path / "verification.xlsx")


def test_creates_excel_file(detail_row, vendor_ticket, output_path):
    generate_verification_report([detail_row], {detail_row["ticket"]: vendor_ticket}, output_path)
    assert os.path.exists(output_path)


def test_contains_both_sheets(detail_row, vendor_ticket, output_path):
    generate_verification_report([detail_row], {detail_row["ticket"]: vendor_ticket}, output_path)
    wb = openpyxl.load_workbook(output_path)
    assert "Verificacion" in wb.sheetnames
    assert "Resumen" in wb.sheetnames


def test_summary_ok_when_everything_matches(detail_row, vendor_ticket, output_path):
    summary = generate_verification_report([detail_row], {detail_row["ticket"]: vendor_ticket}, output_path)
    assert summary[STATUS_OK] == 1
    assert summary[STATUS_MISMATCH] == 0
    assert summary[STATUS_MISSING] == 0


def test_summary_missing_when_no_vendor_ticket(detail_row, output_path):
    summary = generate_verification_report([detail_row], {}, output_path)
    assert summary[STATUS_MISSING] == 1
    assert summary[STATUS_OK] == 0


@pytest.mark.parametrize("field, value", [
    ("vendor_date", "2026/01/02"),
    ("vendor_plate", "ZZZ9999"),
    ("vendor_mileage", "999999"),
])
def test_summary_mismatch_on_field_difference(detail_row, vendor_ticket, output_path, field, value):
    mismatched = {**vendor_ticket, field: value}
    summary = generate_verification_report([detail_row], {detail_row["ticket"]: mismatched}, output_path)
    assert summary[STATUS_MISMATCH] == 1


def test_status_cell_value(detail_row, vendor_ticket, output_path):
    generate_verification_report([detail_row], {detail_row["ticket"]: vendor_ticket}, output_path)
    ws = openpyxl.load_workbook(output_path)["Verificacion"]
    assert ws.cell(row=2, column=19).value == STATUS_OK


def test_row_is_red_when_ticket_missing(detail_row, output_path):
    generate_verification_report([detail_row], {}, output_path)
    ws = openpyxl.load_workbook(output_path)["Verificacion"]
    fill = ws.cell(row=2, column=19).fill
    assert "FFC7CE" in fill.fgColor.rgb


def test_cell_is_green_when_date_matches(detail_row, vendor_ticket, output_path):
    generate_verification_report([detail_row], {detail_row["ticket"]: vendor_ticket}, output_path)
    ws = openpyxl.load_workbook(output_path)["Verificacion"]
    fill = ws.cell(row=2, column=3).fill  # FECHA F5
    assert "C6EFCE" in fill.fgColor.rgb


def test_cell_is_yellow_when_mileage_differs(detail_row, vendor_ticket, output_path):
    mismatched = {**vendor_ticket, "vendor_mileage": "999999"}
    generate_verification_report([detail_row], {detail_row["ticket"]: mismatched}, output_path)
    ws = openpyxl.load_workbook(output_path)["Verificacion"]
    fill = ws.cell(row=2, column=9).fill  # KM F5
    assert "FFFF00" in fill.fgColor.rgb


def test_headers(output_path):
    generate_verification_report([], {}, output_path)
    ws = openpyxl.load_workbook(output_path)["Verificacion"]
    expected = ["NRO", "TICKET", "FECHA F5", "FECHA PROVEEDOR", "FECHA OK",
                "PLACA F5", "PLACA PROVEEDOR", "PLACA OK",
                "KM F5", "KM PROVEEDOR", "KM OK",
                "CONDUCTOR", "DPTO", "CANTIDAD", "PRECIO",
                "SUBTOTAL", "IVA", "TOTAL", "ESTADO"]
    actual = [ws.cell(row=1, column=c).value for c in range(1, 20)]
    assert actual == expected
