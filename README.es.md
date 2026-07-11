# Verificador de Tickets de Combustible

[English](README.md)

Herramienta de escritorio para auditar informes de gastos de combustible.
Compara la tabla de detalle de un informe contra los tickets del proveedor
de combustible adjuntos al mismo PDF, y genera un Excel con el resultado
coloreado.

> **Nota sobre el ejemplo:** todos los nombres, tickets, placas y cifras de
> este documento son ficticios. El proyecto se construyó para un flujo real
> de auditoría interna, pero este repositorio no contiene ningún informe
> real, nombre real de proveedor ni dato personal — ver
> [Privacidad](#privacidad) más abajo.

---

## El problema que resuelve

Imagina una empresa que reembolsa combustible a sus conductores. Cada mes,
un informe interno lista cada carga (fecha, placa, kilometraje, número de
ticket). El mismo PDF contiene además los tickets impresos/escaneados que
emitió el proveedor de combustible ("**PETROLINK S.A.**" en este ejemplo)
para esas mismas cargas. Alguien debe verificar manualmente que cada carga
reportada corresponda a un ticket real del proveedor — misma fecha, misma
placa, mismo kilometraje — lo cual es lento y propenso a errores cuando el
informe tiene cientos de filas repartidas en decenas de páginas.

Esta herramienta automatiza esa comparación.

## ¿Qué hace?

1. Lee un PDF de informe de gastos de combustible.
2. Extrae la **tabla de detalle** (columnas: número de fila, fecha, ticket,
   placa, kilometraje — funciona con cualquier tabla que tenga columnas
   equivalentes, sin importar su título o numeración).
3. Extrae todos los **tickets del proveedor** dispersos en el PDF (en
   celdas de tabla o en texto libre).
4. Compara, ticket por ticket: fecha · placa · kilometraje.
5. Genera un **Excel de verificación** con celdas coloreadas:
   - 🟢 Verde — el campo coincide
   - 🟡 Amarillo — discrepancia
   - 🔴 Rojo — ticket no encontrado entre los tickets del proveedor
6. Opcionalmente corre un **reporte de calidad** (`check_quality.py`) con
   controles adicionales: matemática financiera (total = cantidad × precio
   unitario, porcentaje de IVA), rango de fechas, progresión de kilometraje
   por vehículo, tickets duplicados y consistencia de estado.

---

## Estructura del proyecto

```
fuel-ticket-verifier/
├── src/fuel_ticket_verifier/
│   ├── config.py            # nombre del proveedor y config. de columnas
│   ├── pdf_extraction.py    # extraccion de tabla de detalle y tickets
│   ├── normalization.py     # helpers de comparacion de fecha/km
│   ├── excel_report.py      # generacion del Excel de verificacion
│   ├── quality_report.py    # controles de calidad adicionales
│   ├── pdf_inspector.py     # utilidad de diagnostico para PDFs inusuales
│   ├── cli.py                # punto de entrada por linea de comandos
│   └── gui.py                # interfaz grafica (Tkinter)
├── tests/                    # suite de pytest (unitarios, PDFs simulados)
├── VERIFICADOR.pyw           # lanzador de la GUI (doble clic)
├── verify_fuel_tickets.py    # lanzador de linea de comandos
├── inspect_pdf.py            # lanzador de diagnostico
├── check_quality.py          # lanzador del reporte de calidad
├── EJECUTAR.bat / .command   # lanzadores de un clic (Windows / macOS)
├── .env.example               # plantilla de configuracion local del proveedor
└── requirements.txt
```

---

## Requisitos

- Python 3.8+
- `pdfplumber`, `openpyxl`
- Opcional: `tkinterdnd2` (arrastrar y soltar en la GUI)

```bash
pip install -r requirements.txt
```

---

## Configurar tu proveedor

El nombre del proveedor **no** está escrito en el código: se lee de la
variable de entorno `FUEL_VENDOR_NAME`, con un valor ficticio por defecto
(`PETROLINK S.A.`) para que el proyecto funcione tal cual se clona. Para
usar tu proveedor real:

```bash
cp .env.example .env
# edita .env y coloca el nombre real de tu proveedor en FUEL_VENDOR_NAME
```

`.env` está en `.gitignore`: el nombre real de tu proveedor nunca se sube
al repositorio.

---

## Probar con datos de ejemplo

`samples/sample_report.pdf` es un informe ficticio (nombres, placas y
tickets al azar) contra el cual puedes correr la herramienta de inmediato,
sin necesitar ningún documento real:

```bash
python verify_fuel_tickets.py samples/sample_report.pdf
```

Se generó con `tools/generate_sample_pdf.py` (requiere
`pip install reportlab`), que también permite regenerarlo con otra semilla
aleatoria o cantidad de filas:

```bash
python tools/generate_sample_pdf.py --rows 20
```

---

## Uso

### Interfaz gráfica (recomendado para usuarios no técnicos)

- **Windows**: doble clic en `EJECUTAR.bat`.
- **macOS**: doble clic en `EJECUTAR.command` (la primera vez puede pedir
  permiso en *Preferencias del Sistema → Seguridad y Privacidad*).
- **Cualquier plataforma**: `python VERIFICADOR.pyw`.

Pasos en la app: selecciona o arrastra el PDF del informe → presiona
**VERIFICAR** → presiona **Abrir Excel** para ver el resultado. El Excel se
guarda junto al PDF con el nombre `Verificacion_<nombre_del_informe>.xlsx`.

### Línea de comandos

```bash
python verify_fuel_tickets.py ruta/al/informe.pdf
python check_quality.py ruta/al/Verificacion_informe.xlsx
python inspect_pdf.py ruta/al/informe.pdf   # volcado de diagnostico
```

---

## Formato del Excel generado

### Hoja "Verificacion"

| NRO | TICKET | FECHA F5 | FECHA PROVEEDOR | FECHA OK | PLACA F5 | PLACA PROVEEDOR | PLACA OK | KM F5 | KM PROVEEDOR | KM OK | CONDUCTOR | DPTO | CANTIDAD | PRECIO | SUBTOTAL | IVA | TOTAL | ESTADO |
|-----|--------|----------|------------------|----------|----------|------------------|----------|-------|---------------|-------|-----------|------|----------|--------|----------|-----|-------|--------|

- `OK` — fecha, placa y kilometraje coinciden.
- `DISCREPANCIA` — al menos un campo no coincide (celdas amarillas).
- `SIN TICKET` — el ticket no aparece entre los tickets del proveedor (fila
  completa en rojo).

### Hoja "Resumen"

Conteo de OK / DISCREPANCIA / SIN TICKET sobre el total.

### Hoja "QA" (solo con `check_quality.py`)

Cada problema detectado por los controles de calidad, con fila, código,
severidad y descripción.

---

## Compatibilidad de formatos

La tabla de detalle se ubica **por el contenido de sus columnas**, no por
un nombre fijo — cualquier formato con al menos estas columnas (en
cualquier orden) funciona:

| Campo | Encabezados aceptados |
|-------|------------------------|
| Número de fila | NRO, N°, NUM, NUMERO, # |
| Fecha | FECHA |
| Ticket | TICKET, TICKETS, N° TICKET, NRO TICKET, NOTA, DESPACHO |
| Placa | PLACA |
| Kilometraje | KILOMETRAJE, KM, KILOMETROS, ODOMETRO |

Columnas opcionales: CONDUCTOR, DEPARTAMENTO, CANTIDAD, PRECIO, SUBTOTAL,
IVA, TOTAL.

El parser de tickets del proveedor acepta:
- Kilometraje con separadores de miles (`445.418`, `445,418` o `445418`).
- Fechas en formato `dd/mm/yyyy`.
- Placas alfanuméricas.
- Tickets en celdas de tabla o en páginas de solo texto (fallback
  automático).

---

## Tests

```bash
pip install -r requirements.txt pytest
python -m pytest tests/ -v
```

Todos los tests corren contra PDFs simulados y datos de ejemplo ficticios:
no se requiere ni se incluye ningún documento real en este repositorio.

---

## Privacidad

Este repositorio contiene **solo código**. Los PDFs de origen y los Excel
generados están excluidos vía `.gitignore` — contienen datos personales e
institucionales reales y nunca deben subirse. El nombre real del proveedor
tampoco queda en el código (ver [Configurar tu proveedor](#configurar-tu-proveedor)).
