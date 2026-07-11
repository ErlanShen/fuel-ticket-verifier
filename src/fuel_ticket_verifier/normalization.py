"""Normalization helpers used to compare values extracted from different sources."""
from datetime import datetime

_DATE_FORMATS = ("%Y/%m/%d", "%d/%m/%Y", "%Y-%m-%d")


def normalize_mileage(value):
    """Strip thousand separators and leading zeros for comparison."""
    try:
        return str(int(value.replace(".", "").replace(",", "").strip()))
    except (AttributeError, ValueError):
        return value.strip()


def normalize_date(value):
    """Accept yyyy/mm/dd, dd/mm/yyyy or yyyy-mm-dd; return yyyy-mm-dd."""
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return value.strip()
