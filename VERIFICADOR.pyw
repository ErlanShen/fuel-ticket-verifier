"""GUI launcher — double click this file (or use EJECUTAR.bat / EJECUTAR.command)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

try:
    from fuel_ticket_verifier.gui import run
except ImportError as e:
    import tkinter as tk
    import tkinter.messagebox as messagebox
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Error de dependencias",
                          f"Falta instalar una libreria:\n\n{e}\n\n"
                          "Abre una terminal y ejecuta:\n"
                          "  pip install -r requirements.txt")
    sys.exit(1)

if __name__ == "__main__":
    run()
