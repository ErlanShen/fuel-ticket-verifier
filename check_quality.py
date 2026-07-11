"""Quality-check launcher: python check_quality.py path/to/Verificacion_xxxx.xlsx

Runs extra sanity checks (financial math, date ranges, mileage progression,
duplicate tickets) on a workbook already produced by verify_fuel_tickets.py,
and writes an annotated "_QA.xlsx" copy.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from fuel_ticket_verifier.quality_report import main

if __name__ == "__main__":
    main()
