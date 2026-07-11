"""Diagnostic CLI: dumps every table and vendor-ticket text block pdfplumber
extracts from a PDF, useful for debugging reports with an unusual layout."""
import sys

import pdfplumber

from . import config


def inspect(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        print(f"Total paginas: {len(pdf.pages)}")
        for i, page in enumerate(pdf.pages):
            tables = page.extract_tables() or []
            for j, table in enumerate(tables):
                if not table:
                    continue
                print(f"\n=== Pag {i + 1}, Tabla {j + 1} ({len(table)} filas) ===")
                for k, row in enumerate(table[:8]):
                    cleaned = [str(c or "").replace("\n", " ")[:25] for c in row]
                    print(f"  Fila {k}: {cleaned}")

            text = page.extract_text() or ""
            if config.VENDOR_NAME.upper() in text.upper() and config.DISPATCH_NOTE_LABEL in text:
                markers = (config.DISPATCH_NOTE_LABEL, "Fecha:", "Placa:", "Kilometraje:")
                lines = [l for l in text.splitlines() if any(m in l for m in markers)]
                print(f"\n  [Texto libre pag {i + 1}]: {lines[:6]}")


def main():
    if len(sys.argv) < 2:
        print("Uso: python inspect_pdf.py ruta/al/informe.pdf")
        sys.exit(1)
    inspect(sys.argv[1])


if __name__ == "__main__":
    main()
