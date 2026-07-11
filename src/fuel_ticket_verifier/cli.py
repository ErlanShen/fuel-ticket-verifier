"""Command-line entry point: verify a single report PDF and write its Excel report."""
import os
import sys

import pdfplumber

from .excel_report import STATUS_OK, STATUS_MISMATCH, STATUS_MISSING, generate_verification_report
from .pdf_extraction import extract_detail_table, extract_vendor_tickets


def output_path_for(pdf_path):
    folder = os.path.dirname(os.path.abspath(pdf_path))
    name = os.path.splitext(os.path.basename(pdf_path))[0]
    return os.path.join(folder, f"Verificacion_{name}.xlsx")


def verify(pdf_path, output_path=None):
    print("Leyendo PDF...")
    with pdfplumber.open(pdf_path) as pdf:
        print("  Extrayendo tabla de detalle...")
        detail_rows = extract_detail_table(pdf)
        print(f"  {len(detail_rows)} filas encontradas")
        print("  Extrayendo tickets del proveedor...")
        vendor_tickets = extract_vendor_tickets(pdf)
        print(f"  {len(vendor_tickets)} tickets encontrados")

    output_path = output_path or output_path_for(pdf_path)
    print("Generando Excel...")
    summary = generate_verification_report(detail_rows, vendor_tickets, output_path)

    print("\n=== RESULTADO ===")
    print(f"  OK (todo coincide):          {summary[STATUS_OK]}")
    print(f"  DISCREPANCIA:                {summary[STATUS_MISMATCH]}")
    print(f"  SIN TICKET (no encontrado):  {summary[STATUS_MISSING]}")
    print(f"\nArchivo guardado en:\n  {output_path}")
    return output_path, summary


def main():
    if len(sys.argv) <= 1:
        print("Uso: python verify_fuel_tickets.py ruta/al/informe.pdf")
        sys.exit(1)
    verify(sys.argv[1])


if __name__ == "__main__":
    main()
