"""Runtime configuration.

The fuel vendor's name is intentionally kept out of version control: it is
read from the FUEL_VENDOR_NAME environment variable, optionally set through
a local ".env" file (see .env.example at the project root). Without an
override, a fictitious placeholder is used so the project still runs.
"""
import os

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_ENV_FILE = os.path.join(_PROJECT_ROOT, ".env")


def _load_dotenv(path):
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


_load_dotenv(_ENV_FILE)

# Name printed on the vendor's fuel tickets, used to identify them inside the PDF.
VENDOR_NAME = os.environ.get("FUEL_VENDOR_NAME", "PETROLINK S.A.")

# Label preceding the dispatch/ticket number on the vendor's ticket layout.
DISPATCH_NOTE_LABEL = "NOTA DE DESPACHO"

# Accepted header spellings (uppercase, accent-free) for each detail-table
# field, keyed by the internal field name. The detail table is located by
# matching these headers, not by a fixed table name, so any report layout
# that contains equivalent columns is supported.
COLUMN_HEADER_VARIANTS = {
    "number":      ["NRO", "N°", "NUM", "NUMERO", "#", "NO."],
    "date":        ["FECHA"],
    "ticket":      ["TICKET", "TICKETS", "N° TICKET", "NRO TICKET", "NOTA", "DESPACHO"],
    "plate":       ["PLACA"],
    "mileage":     ["KILOMETRAJE", "KM", "KILOMETROS", "ODOMETRO"],
    "driver":      ["CONDUCTOR", "CHOFER", "PILOTO"],
    "department":  ["DEPARTAMENTO", "DPTO", "UNIDAD", "DEPENDENCIA"],
    "quantity":    ["CANTIDAD", "CANT", "GALONES", "GAL"],
    "unit_price":  ["PRECIO", "P.U.", "PRECIO UNIT"],
    "subtotal":    ["SUBTOTAL", "SUB TOTAL", "BASE"],
    "tax":         ["IVA"],
    "total":       ["TOTAL"],
}

# Fields that must be present in a header row for it to be recognized as
# the detail table's header.
REQUIRED_COLUMN_FIELDS = ("date", "ticket", "plate")
