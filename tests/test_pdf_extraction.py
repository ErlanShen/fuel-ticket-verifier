from unittest.mock import MagicMock

from fuel_ticket_verifier import config
from fuel_ticket_verifier.pdf_extraction import (
    extract_detail_table,
    extract_vendor_tickets,
    parse_vendor_ticket,
)

_DETAIL_HEADER = [
    "NRO.\nDE\nTICKETS", "FECHA", "TICKETS", "PLACA", "PLACA\nABASTECIDA",
    "DEPARTAMENTO", "CONDUCTOR", "TIPO\nCOMBUSTIBLE", "KILOMETRAJE",
    "CANTIDAD", "PRECIO", "SUBTOTAL", "IVA", "TOTAL",
]


def _detail_data_row(number="1", date="2026/01/01", ticket="12-0000000000001",
                      plate="ABC1234", mileage="100000"):
    return [number, date, ticket, plate, plate, "FLOTA-CENTRO", "JUAN PEREZ",
            "GASOLINA", mileage, "10,000", "2,500", "21,74", "3,26", "25,00"]


def _mock_pdf(pages):
    pdf = MagicMock()
    pdf.pages = pages
    return pdf


def _mock_page(tables=None, text=""):
    page = MagicMock()
    page.extract_tables.return_value = tables or []
    page.extract_text.return_value = text
    return page


# -- parse_vendor_ticket --------------------------------------------------

class TestParseVendorTicket:

    def test_valid_ticket_returns_dict(self, vendor_ticket_text):
        result = parse_vendor_ticket(vendor_ticket_text)
        assert result is not None
        assert result["ticket"] == "12-0000000000001"
        assert result["vendor_plate"] == "ABC1234"
        assert result["vendor_mileage"] == "100000"

    def test_date_converted_to_iso(self, vendor_ticket_text):
        result = parse_vendor_ticket(vendor_ticket_text)
        assert result["vendor_date"] == "2026/01/01"

    def test_none_returns_none(self):
        assert parse_vendor_ticket(None) is None

    def test_empty_string_returns_none(self):
        assert parse_vendor_ticket("") is None

    def test_missing_vendor_name_returns_none(self):
        text = f"{config.DISPATCH_NOTE_LABEL}: 12-0001\nFecha: 01/01/2026\nPlaca: ABC123 Kilometraje: 1000"
        assert parse_vendor_ticket(text) is None

    def test_missing_dispatch_note_returns_none(self, vendor_ticket_text):
        text = vendor_ticket_text.replace(f"{config.DISPATCH_NOTE_LABEL}: 12-0000000000001", "")
        assert parse_vendor_ticket(text) is None

    def test_missing_date_returns_none(self, vendor_ticket_text):
        text = vendor_ticket_text.replace("Fecha: 01/01/2026 12:25:00", "")
        assert parse_vendor_ticket(text) is None

    def test_missing_plate_returns_none(self, vendor_ticket_text):
        text = vendor_ticket_text.replace("Placa: ABC1234 Kilometraje: 100000", "Kilometraje: 100000")
        assert parse_vendor_ticket(text) is None

    def test_missing_mileage_returns_none(self, vendor_ticket_text):
        text = vendor_ticket_text.replace("Placa: ABC1234 Kilometraje: 100000", "Placa: ABC1234")
        assert parse_vendor_ticket(text) is None

    def test_alphanumeric_plates(self, vendor_ticket_text):
        for plate in ["EA068D", "XEA1836", "PEA3178", "YEA1233", "ECU-1234"]:
            text = vendor_ticket_text.replace("Placa: ABC1234", f"Placa: {plate}")
            result = parse_vendor_ticket(text)
            assert result is not None, f"failed for plate {plate}"
            assert result["vendor_plate"] == plate

    def test_ticket_from_free_text_page(self):
        text = (
            f"{config.VENDOR_NAME}\nE/S CENTRO\n"
            f"{config.DISPATCH_NOTE_LABEL}: 12-0000000000002\n"
            "Fecha: 02/01/2026 17:03:00\n"
            "Cliente: DEPARTAMENTO DE FLOTA\n"
            "Chofer: MARIA GONZALEZ\n"
            "Placa: ABC1235 Kilometraje: 100500\n"
            "GAS EXTRA 9.342 2.5000 23\n"
        )
        result = parse_vendor_ticket(text)
        assert result["ticket"] == "12-0000000000002"
        assert result["vendor_plate"] == "ABC1235"
        assert result["vendor_mileage"] == "100500"
        assert result["vendor_date"] == "2026/01/02"


# -- extract_detail_table ---------------------------------------------------

class TestExtractDetailTable:

    def test_extracts_valid_row(self):
        table = [_DETAIL_HEADER, _detail_data_row()]
        pdf = _mock_pdf([_mock_page(tables=[table])])
        rows = extract_detail_table(pdf)
        assert len(rows) == 1
        assert rows[0]["ticket"] == "12-0000000000001"
        assert rows[0]["plate"] == "ABC1234"
        assert rows[0]["number"] == "1"

    def test_skips_title_rows_above_header(self):
        table = [
            ["ENTIDAD FICTICIA", None, None, None, None, None, None, None, None, None, None, None, None, None],
            _DETAIL_HEADER,
            _detail_data_row(),
        ]
        pdf = _mock_pdf([_mock_page(tables=[table])])
        rows = extract_detail_table(pdf)
        assert len(rows) == 1

    def test_skips_rows_without_numeric_id(self):
        table = [_DETAIL_HEADER, _detail_data_row(), ["", "", "", "", "", "", "", "", "", "", "", "", "", ""]]
        pdf = _mock_pdf([_mock_page(tables=[table])])
        rows = extract_detail_table(pdf)
        assert len(rows) == 1

    def test_multiple_rows(self):
        table = [
            _DETAIL_HEADER,
            _detail_data_row(number="1", ticket="12-0000000000001", plate="AAA111"),
            _detail_data_row(number="2", ticket="12-0000000000002", plate="AAA112"),
            _detail_data_row(number="3", ticket="12-0000000000003", plate="AAA113"),
        ]
        pdf = _mock_pdf([_mock_page(tables=[table])])
        rows = extract_detail_table(pdf)
        assert len(rows) == 3
        assert rows[2]["plate"] == "AAA113"

    def test_continuation_table_without_header_is_appended(self):
        first_page_table = [_DETAIL_HEADER, _detail_data_row(number="1", ticket="12-0000000000001")]
        continuation_table = [_detail_data_row(number="2", ticket="12-0000000000002")]
        pdf = _mock_pdf([
            _mock_page(tables=[first_page_table]),
            _mock_page(tables=[continuation_table]),
        ])
        rows = extract_detail_table(pdf)
        assert len(rows) == 2


# -- extract_vendor_tickets ---------------------------------------------------

class TestExtractVendorTickets:

    def test_extracts_ticket_from_table_cell(self, vendor_ticket_text):
        page = _mock_page(tables=[[[vendor_ticket_text]]])
        pdf = _mock_pdf([page])
        tickets = extract_vendor_tickets(pdf)
        assert "12-0000000000001" in tickets
        assert tickets["12-0000000000001"]["vendor_plate"] == "ABC1234"

    def test_extracts_ticket_from_free_text(self):
        text = (
            f"{config.VENDOR_NAME}\nE/S CENTRO\n"
            f"{config.DISPATCH_NOTE_LABEL}: 12-0000000000002\n"
            "Fecha: 02/01/2026 17:03:00\n"
            "Placa: ABC1235 Kilometraje: 100500\n"
        )
        page = _mock_page(text=text)
        pdf = _mock_pdf([page])
        tickets = extract_vendor_tickets(pdf)
        assert "12-0000000000002" in tickets
        assert tickets["12-0000000000002"]["vendor_mileage"] == "100500"

    def test_table_ticket_takes_priority_over_text(self, vendor_ticket_text):
        page = _mock_page(tables=[[[vendor_ticket_text]]], text=vendor_ticket_text)
        pdf = _mock_pdf([page])
        tickets = extract_vendor_tickets(pdf)
        assert len(tickets) == 1

    def test_none_cell_does_not_raise(self, vendor_ticket_text):
        page = _mock_page(tables=[[[None, vendor_ticket_text, None]]])
        pdf = _mock_pdf([page])
        tickets = extract_vendor_tickets(pdf)
        assert "12-0000000000001" in tickets

    def test_multiple_tickets_on_same_page(self, vendor_ticket_text):
        second_ticket = (vendor_ticket_text
                          .replace("12-0000000000001", "12-9999999999999")
                          .replace("ABC1234", "ABC1235")
                          .replace("100000", "200000"))
        page = _mock_page(tables=[[[vendor_ticket_text], [second_ticket]]])
        pdf = _mock_pdf([page])
        tickets = extract_vendor_tickets(pdf)
        assert len(tickets) == 2
        assert "12-0000000000001" in tickets
        assert "12-9999999999999" in tickets

    def test_page_without_vendor_ticket_is_ignored(self):
        page = _mock_page(tables=[[["irrelevant text"]]])
        pdf = _mock_pdf([page])
        tickets = extract_vendor_tickets(pdf)
        assert len(tickets) == 0
