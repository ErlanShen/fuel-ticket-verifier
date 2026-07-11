"""CLI launcher: python verify_fuel_tickets.py path/to/report.pdf"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from fuel_ticket_verifier.cli import main

if __name__ == "__main__":
    main()
