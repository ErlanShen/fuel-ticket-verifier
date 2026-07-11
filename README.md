# Fuel Ticket Verifier

[Español](README.es.md)

Desktop tool that audits fuel expense reports. It cross-checks a report's
detail table against the fuel vendor tickets attached to the same PDF, and
produces a color-coded Excel workbook highlighting any mismatch.

> **Note on the example below:** all names, tickets, plates and figures in
> this document are fictitious. This project was built for a real internal
> audit workflow, but no real report, vendor name or personal data is
> included in this repository — see [Privacy](#privacy) below.

---

## The problem it solves

Picture a company that reimburses drivers for fuel. Each month, an internal
report lists every fill-up (date, plate, mileage, ticket number). The same
PDF also contains scanned/printed tickets issued by the fuel vendor
("**PETROLINK S.A.**" in this example) for those same fill-ups. Someone has
to manually check that every reported fill-up actually matches a real
vendor ticket — same date, same plate, same mileage — which is slow and
error-prone at scale (reports can have hundreds of rows across dozens of
pages).

This tool automates that comparison.

## What it does

1. Reads a fuel expense report PDF.
2. Extracts the **detail table** (columns: row number, date, ticket,
   plate, mileage — works with any table that has equivalent columns,
   regardless of its title or numbering).
3. Extracts every **vendor ticket** embedded anywhere in the PDF (inside
   table cells or free-form text).
4. Compares, ticket by ticket: date · plate · mileage.
5. Generates a **verification workbook** with color-coded cells:
   - 🟢 Green — field matches
   - 🟡 Yellow — mismatch
   - 🔴 Red — ticket not found among the vendor tickets
6. Optionally runs a **quality report** (`check_quality.py`) with extra
   sanity checks: financial math (total = quantity × unit price, tax
   percentage), date range, mileage progression per vehicle, duplicate
   tickets, and status consistency.

---

## Project structure

```
fuel-ticket-verifier/
├── src/fuel_ticket_verifier/
│   ├── config.py            # vendor name & column-header configuration
│   ├── pdf_extraction.py    # detail table + vendor ticket extraction
│   ├── normalization.py     # date/mileage comparison helpers
│   ├── excel_report.py      # verification workbook generation
│   ├── quality_report.py    # extra sanity checks on the workbook
│   ├── pdf_inspector.py     # diagnostic tool for unusual PDF layouts
│   ├── cli.py                # command-line entry point
│   └── gui.py                # Tkinter desktop GUI
├── tests/                    # pytest suite (unit tests, mocked PDFs)
├── VERIFICADOR.pyw           # GUI launcher (double click)
├── verify_fuel_tickets.py    # CLI launcher
├── inspect_pdf.py            # diagnostic launcher
├── check_quality.py          # quality-report launcher
├── EJECUTAR.bat / .command   # one-click launchers (Windows / macOS)
├── .env.example               # template for local vendor configuration
└── requirements.txt
```

---

## Requirements

- Python 3.8+
- `pdfplumber`, `openpyxl`
- Optional: `tkinterdnd2` (drag & drop in the GUI)

```bash
pip install -r requirements.txt
```

---

## Configuring your vendor

The vendor name is **not** hardcoded — it is read from the
`FUEL_VENDOR_NAME` environment variable, with a fictitious default
(`PETROLINK S.A.`) so the project runs out of the box. To point it at your
real vendor:

```bash
cp .env.example .env
# edit .env and set FUEL_VENDOR_NAME to your real vendor's name
```

`.env` is gitignored — your real vendor name never gets committed.

---

## Try it with sample data

`samples/sample_report.pdf` is a fictitious report (random names, plates
and tickets) you can run the tool against right away — no real document
needed:

```bash
python verify_fuel_tickets.py samples/sample_report.pdf
```

It was built with `tools/generate_sample_pdf.py` (requires
`pip install reportlab`), which also regenerates it with a different
random seed or row count:

```bash
python tools/generate_sample_pdf.py --rows 20
```

---

## Usage

### GUI (recommended for non-technical users)

- **Windows**: double click `EJECUTAR.bat`.
- **macOS**: double click `EJECUTAR.command` (first run may require
  allowing it in *System Preferences → Security & Privacy*).
- **Any platform**: `python VERIFICADOR.pyw`.

Steps in the app: pick or drag the report PDF → press **VERIFICAR** → press
**Abrir Excel** to view the result. The workbook is saved next to the PDF
as `Verificacion_<report name>.xlsx`.

### Command line

```bash
python verify_fuel_tickets.py path/to/report.pdf
python check_quality.py path/to/Verificacion_report.xlsx
python inspect_pdf.py path/to/report.pdf   # diagnostic dump
```

---

## Verification workbook format

### "Verificacion" sheet

| NRO | TICKET | FECHA F5 | FECHA PROVEEDOR | FECHA OK | PLACA F5 | PLACA PROVEEDOR | PLACA OK | KM F5 | KM PROVEEDOR | KM OK | CONDUCTOR | DPTO | CANTIDAD | PRECIO | SUBTOTAL | IVA | TOTAL | ESTADO |
|-----|--------|----------|------------------|----------|----------|------------------|----------|-------|---------------|-------|-----------|------|----------|--------|----------|-----|-------|--------|

- `OK` — date, plate and mileage all match.
- `DISCREPANCIA` — at least one field doesn't match (yellow cells).
- `SIN TICKET` — ticket not found among the vendor tickets (whole row red).

### "Resumen" sheet

Counts of OK / DISCREPANCIA / SIN TICKET over the total.

### "QA" sheet (only with `check_quality.py`)

Every issue found by the quality checks, with row, code, severity and
description.

---

## Format compatibility

The detail table is located **by its column contents**, not by a fixed
name — any layout with at least these columns (in any order) works:

| Field | Accepted headers |
|-------|-------------------|
| Row number | NRO, N°, NUM, NUMERO, # |
| Date | FECHA |
| Ticket | TICKET, TICKETS, N° TICKET, NRO TICKET, NOTA, DESPACHO |
| Plate | PLACA |
| Mileage | KILOMETRAJE, KM, KILOMETROS, ODOMETRO |

Optional columns: CONDUCTOR, DEPARTAMENTO, CANTIDAD, PRECIO, SUBTOTAL,
IVA, TOTAL.

The vendor ticket parser accepts:
- Mileage with thousand separators (`445.418`, `445,418` or `445418`).
- Dates in `dd/mm/yyyy`.
- Alphanumeric plates.
- Tickets in table cells or free-text pages (automatic fallback).

---

## Tests

```bash
pip install -r requirements.txt pytest
python -m pytest tests/ -v
```

All tests run against mocked PDFs and fictitious sample data — no real
document is required or included in this repository.

---

## Privacy

This repository contains **only code**. Source PDFs and generated Excel
reports are excluded via `.gitignore` — they hold real personal and
institutional data and must never be committed. The real vendor name is
kept out of the code too (see [Configuring your vendor](#configuring-your-vendor)).
