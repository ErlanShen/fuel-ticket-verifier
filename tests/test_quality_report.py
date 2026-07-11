from fuel_ticket_verifier.quality_report import QualityCheckSettings, run_quality_checks

_SETTINGS = QualityCheckSettings(
    date_min="2026-01-01", date_max="2026-01-31",
    price_change_date="2026-01-15", price_before="2.500", price_after="2.700",
    valid_prices={"2.500", "2.700"},
)


def _row(**overrides):
    base = {
        "_row": 2, "NRO": "1", "TICKET": "12-0000000000001",
        "FECHA F5": "2026-01-01", "FECHA PROVEEDOR": "2026-01-01", "FECHA OK": "SI",
        "PLACA F5": "ABC1234", "PLACA PROVEEDOR": "ABC1234", "PLACA OK": "SI",
        "KM F5": 100000, "KM PROVEEDOR": 100000, "KM OK": "SI",
        # PRECIO uses a literal dot, unlike the other numeric fields, because
        # the D1/D2 checks match it as a raw string against valid_prices.
        "CANTIDAD": "10,000", "PRECIO": "2.500", "SUBTOTAL": "21,74", "IVA": "3,26",
        "TOTAL": "25,00", "ESTADO": "OK",
    }
    base.update(overrides)
    return base


def _codes(issues):
    return {i["code"] for i in issues}


def test_clean_row_has_no_issues():
    issues = run_quality_checks([_row()], _SETTINGS)
    assert issues == []


def test_invalid_ticket_format_flagged():
    issues = run_quality_checks([_row(TICKET="not-a-ticket")], _SETTINGS)
    assert "A1" in _codes(issues)


def test_total_mismatch_flagged():
    issues = run_quality_checks([_row(TOTAL="99,00")], _SETTINGS)
    assert "B1" in _codes(issues)


def test_subtotal_plus_tax_mismatch_flagged():
    issues = run_quality_checks([_row(IVA="0,00")], _SETTINGS)
    assert "B2" in _codes(issues)


def test_date_outside_period_flagged():
    issues = run_quality_checks([_row(**{"FECHA F5": "2026-02-15"})], _SETTINGS)
    assert "C1" in _codes(issues)


def test_unexpected_price_flagged():
    issues = run_quality_checks([_row(PRECIO="9,99")], _SETTINGS)
    assert "D1" in _codes(issues)


def test_decreasing_mileage_for_same_plate_flagged():
    first = _row(**{"_row": 2, "NRO": "1", "TICKET": "12-0000000000001", "FECHA F5": "2026-01-01", "KM F5": 100000})
    second = _row(**{"_row": 3, "NRO": "2", "TICKET": "12-0000000000002", "FECHA F5": "2026-01-02", "KM F5": 99000})
    issues = run_quality_checks([first, second], _SETTINGS)
    assert "E1" in _codes(issues)


def test_duplicate_ticket_flagged():
    rows = [
        _row(_row=2, NRO="1"),
        _row(_row=3, NRO="2"),
    ]
    issues = run_quality_checks(rows, _SETTINGS)
    assert "G1" in _codes(issues)


def test_missing_ticket_status_is_a_warning_not_an_error():
    issues = run_quality_checks([_row(ESTADO="SIN TICKET")], _SETTINGS)
    matching = [i for i in issues if i["code"] == "H1"]
    assert len(matching) == 1
    assert matching[0]["severity"] == "AVISO"
