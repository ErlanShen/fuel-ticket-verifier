"""Tkinter desktop GUI. All user-facing strings stay in Spanish for the
tool's end users; identifiers and comments are in English."""
import os
import platform
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, ttk

import pdfplumber

from .cli import output_path_for
from .excel_report import STATUS_OK, STATUS_MISMATCH, STATUS_MISSING, generate_verification_report
from .pdf_extraction import extract_detail_table, extract_vendor_tickets

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    _DRAG_AND_DROP_AVAILABLE = True
except ImportError:
    _DRAG_AND_DROP_AVAILABLE = False

BLUE = "#1F4E79"
GREEN = "#1E8449"
LIGHT_GRAY = "#F2F3F4"
WHITE = "#FFFFFF"


class VerifierApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Verificador de Tickets de Combustible")
        self.root.geometry("640x550")
        self.root.resizable(False, False)
        self.root.configure(bg=LIGHT_GRAY)

        self.pdf_path_var = tk.StringVar()
        self.excel_path = None

        self._build_ui()
        self._register_drop_target()

    # -- UI construction --------------------------------------------------

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BLUE, pady=14)
        header.pack(fill="x")
        tk.Label(header,
                 text="VERIFICADOR DE TICKETS DE COMBUSTIBLE",
                 bg=BLUE, fg=WHITE,
                 font=("Arial", 13, "bold")).pack()
        tk.Label(header,
                 text="Compara la tabla de detalle del informe con los tickets adjuntos al PDF",
                 bg=BLUE, fg="#AED6F1",
                 font=("Arial", 9)).pack()

        file_frame = tk.LabelFrame(self.root,
                                    text="  Paso 1 — Selecciona o arrastra el informe PDF  ",
                                    padx=10, pady=10,
                                    bg=LIGHT_GRAY, font=("Arial", 9, "bold"))
        file_frame.pack(fill="x", padx=20, pady=(16, 4))

        self.pdf_entry = tk.Entry(file_frame, textvariable=self.pdf_path_var,
                                   width=62, state="readonly",
                                   font=("Arial", 9), relief="solid", bd=1)
        self.pdf_entry.pack(side="left", fill="x", expand=True)

        tk.Button(file_frame, text="Buscar...",
                  command=self._choose_pdf,
                  width=10, cursor="hand2").pack(side="left", padx=(8, 0))

        drop_hint = "Arrastra aqui el PDF" if _DRAG_AND_DROP_AVAILABLE else ""
        self.drop_label = tk.Label(
            self.root, text=drop_hint,
            bg="#D6EAF8", fg="#1F4E79",
            font=("Arial", 9, "italic"),
            relief="groove", bd=2, pady=8
        )
        if _DRAG_AND_DROP_AVAILABLE:
            self.drop_label.pack(fill="x", padx=20, pady=(0, 4))

        button_frame = tk.Frame(self.root, bg=LIGHT_GRAY)
        button_frame.pack(pady=4)

        tk.Label(button_frame,
                 text="Paso 2 — Presiona el boton para iniciar la verificacion",
                 bg=LIGHT_GRAY, fg="#555555",
                 font=("Arial", 9)).pack()

        self.verify_button = tk.Button(
            button_frame,
            text="   VERIFICAR   ",
            font=("Arial", 12, "bold"),
            bg=BLUE, fg=WHITE,
            relief="flat", padx=20, pady=9,
            command=self._start_verification,
            state="disabled",
            cursor="hand2"
        )
        self.verify_button.pack(pady=8)

        self.progress = ttk.Progressbar(self.root, mode="indeterminate", length=600)
        self.progress.pack(padx=20)

        results_frame = tk.LabelFrame(self.root,
                                       text="  Paso 3 — Resultados  ",
                                       padx=8, pady=8,
                                       bg=LIGHT_GRAY, font=("Arial", 9, "bold"))
        results_frame.pack(fill="both", expand=True, padx=20, pady=8)

        self.log_text = tk.Text(results_frame, height=10,
                                 state="disabled",
                                 font=("Courier New", 9),
                                 bg=WHITE, relief="flat",
                                 wrap="word")
        scrollbar = tk.Scrollbar(results_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.log_text.pack(fill="both", expand=True)

        self.open_excel_button = tk.Button(
            self.root,
            text="  Abrir Excel de Verificacion  ",
            font=("Arial", 10, "bold"),
            bg=GREEN, fg=WHITE,
            relief="flat", padx=12, pady=7,
            command=self._open_excel,
            state="disabled",
            cursor="hand2"
        )
        self.open_excel_button.pack(pady=(0, 14))

    # -- Drag and drop ------------------------------------------------------

    def _register_drop_target(self):
        if not _DRAG_AND_DROP_AVAILABLE:
            return
        for widget in (self.root, self.drop_label, self.pdf_entry):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._on_drop)
            widget.dnd_bind("<<DragEnter>>", self._on_drag_enter)
            widget.dnd_bind("<<DragLeave>>", self._on_drag_leave)

    def _on_drop(self, event):
        self.drop_label.config(bg="#D6EAF8")
        raw = event.data.strip()
        # tkinterdnd2 wraps paths containing spaces in braces: {C:/my folder/file.pdf}
        if raw.startswith("{") and raw.endswith("}"):
            path = raw[1:-1]
        else:
            path = raw.split()[0]
        path = path.replace("/", os.sep)
        if path.lower().endswith(".pdf") and os.path.isfile(path):
            self.pdf_path_var.set(path)
            self.verify_button.config(state="normal")
            self._clear_log()
            self._log("Archivo listo. Presiona VERIFICAR para comenzar.\n")
        else:
            self._log("Solo se aceptan archivos PDF.\n")

    def _on_drag_enter(self, event):
        self.drop_label.config(bg="#AED6F1")

    def _on_drag_leave(self, event):
        self.drop_label.config(bg="#D6EAF8")

    # -- Actions --------------------------------------------------------

    def _choose_pdf(self):
        path = filedialog.askopenfilename(
            title="Seleccionar informe PDF",
            filetypes=[("Archivos PDF", "*.pdf"), ("Todos los archivos", "*.*")]
        )
        if path:
            self.pdf_path_var.set(path)
            self.verify_button.config(state="normal")
            self._clear_log()
            self._log("Archivo listo. Presiona VERIFICAR para comenzar.\n")

    def _log(self, text):
        self.log_text.config(state="normal")
        self.log_text.insert("end", text + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _clear_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")

    def _start_verification(self):
        self.verify_button.config(state="disabled")
        self.open_excel_button.config(state="disabled")
        self.excel_path = None
        self._clear_log()
        self.progress.start(10)
        threading.Thread(target=self._run_verification, daemon=True).start()

    def _run_verification(self):
        def log(msg):
            self.root.after(0, self._log, msg)

        try:
            pdf_path = self.pdf_path_var.get()

            log("Leyendo PDF ...")
            with pdfplumber.open(pdf_path) as pdf:
                log("  Buscando tabla de detalle ...")
                detail_rows = extract_detail_table(pdf)
                if not detail_rows:
                    raise ValueError(
                        "No se encontro la tabla de detalle en el PDF.\n"
                        "Verifica que el documento tenga una tabla con columnas\n"
                        "FECHA / TICKETS / PLACA / KILOMETRAJE."
                    )
                log(f"  {len(detail_rows)} filas encontradas")

                log("  Buscando tickets del proveedor ...")
                vendor_tickets = extract_vendor_tickets(pdf)
                log(f"  {len(vendor_tickets)} tickets encontrados")

            excel_path = output_path_for(pdf_path)

            log("\nGenerando Excel ...")
            summary = generate_verification_report(detail_rows, vendor_tickets, excel_path)
            self.excel_path = excel_path

            self.root.after(0, self._show_result, summary, len(detail_rows))

        except PermissionError:
            log("\nERROR: El Excel esta abierto en otro programa.")
            log("Cierra el archivo Excel y vuelve a intentarlo.")
            self.root.after(0, self.verify_button.config, {"state": "normal"})

        except Exception as exc:
            log(f"\nERROR: {exc}")
            self.root.after(0, self.verify_button.config, {"state": "normal"})

        finally:
            self.root.after(0, self.progress.stop)

    def _show_result(self, summary, total):
        separator = "-" * 44
        self._log(separator)
        self._log(f"  RESULTADO FINAL  ({total} tickets en la tabla de detalle)")
        self._log(separator)
        self._log(f"  OK  (fecha + placa + km coinciden):  {summary[STATUS_OK]:>4}")
        self._log(f"  DISCREPANCIA  (ver celdas amarillas):{summary[STATUS_MISMATCH]:>4}")
        self._log(f"  SIN TICKET en el proveedor (celdas rojas):{summary[STATUS_MISSING]:>4}")
        self._log(separator)
        if summary[STATUS_MISMATCH] == 0 and summary[STATUS_MISSING] == 0:
            self._log("\n  Todo correcto. No hay discrepancias.")
        else:
            self._log("\n  Revisa las celdas amarillas y rojas en el Excel.")
        self._log("\n  Archivo guardado en la misma carpeta del PDF.")

        self.verify_button.config(state="normal")
        self.open_excel_button.config(state="normal")

    def _open_excel(self):
        if self.excel_path and os.path.exists(self.excel_path):
            system = platform.system()
            if system == "Windows":
                os.startfile(self.excel_path)
            elif system == "Darwin":
                subprocess.run(["open", self.excel_path])
            else:
                subprocess.run(["xdg-open", self.excel_path])
        else:
            import tkinter.messagebox as messagebox
            messagebox.showwarning("Archivo no encontrado",
                                    "El archivo Excel no fue encontrado.\n"
                                    "Vuelve a ejecutar la verificacion.")


def run():
    if _DRAG_AND_DROP_AVAILABLE:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    VerifierApp(root)
    root.mainloop()


if __name__ == "__main__":
    run()
