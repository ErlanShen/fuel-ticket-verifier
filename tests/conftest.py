import os
import sys

_SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

import pytest

from fuel_ticket_verifier import config


@pytest.fixture
def vendor_ticket_text():
    """A well-formed vendor ticket. Uses config.VENDOR_NAME / DISPATCH_NOTE_LABEL
    so it stays valid even if a developer overrides them via a local .env."""
    return (
        f"{config.VENDOR_NAME}\n"
        "E/S CENTRO\n"
        "RUC: 0999999999001\n"
        "MATRIZ: AV SIEMPREVIVA 123 CIUDAD FICTICIA\n"
        "*********COPIA CERTIFICADA*********\n"
        f"{config.DISPATCH_NOTE_LABEL}: 12-0000000000001\n"
        "Fecha: 01/01/2026 12:25:00\n"
        "Cliente: DEPARTAMENTO DE FLOTA\n"
        "Chofer: JUAN PEREZ\n"
        "Placa: ABC1234 Kilometraje: 100000\n"
        "PROD CANT PRECIO V.TOTAL\n"
        "GAS EXTRA 10.000 2.5000 25\n"
        "TOTAL A PAGAR US$ : 25\n"
        "CHOFER: JUAN PEREZ\n"
        "CEDULA:\n"
        "FIRMA:"
    )


@pytest.fixture
def detail_row():
    return {
        "number": "1", "report_date": "2026/01/01",
        "ticket": "12-0000000000001", "plate": "ABC1234",
        "department": "FLOTA-CENTRO", "driver": "JUAN PEREZ",
        "mileage": "100000", "quantity": "10,000", "unit_price": "2,500",
        "subtotal": "21,74", "tax": "3,26", "total": "25,00",
    }


@pytest.fixture
def vendor_ticket():
    return {
        "ticket": "12-0000000000001",
        "vendor_date": "2026/01/01",
        "vendor_plate": "ABC1234",
        "vendor_mileage": "100000",
    }
