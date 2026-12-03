# Converts Excel files to csv format (as needed for the visualization)
# Source: https://www.geeksforgeeks.org/python/convert-excel-to-csv-in-python/


"""
Wandelt die Excel-Kataloge in CSV-Dateien um.

Ablage der Excel-Dateien:
    IDP/Resources/kpi_catalogue.xlsx
    IDP/Resources/measure_catalogue.xlsx

Die CSV-Dateien werden im selben Ordner gespeichert:
    IDP/Resources/kpi_catalogue.csv
    IDP/Resources/measure_catalogue.csv

Die Spaltennamen werden mit den Muster-Kopfzeilen (KPI_COLUMNS, MEASURE_COLUMNS) verglichen:
  - Fehlt eine Spalte, wird abgebrochen und nichts ueberschrieben.
  - Ausnahme KPI-Katalog: target und target_direction duerfen fehlen, sie bleiben dann leer.
  - Die Reihenfolge in Excel ist egal; weitere Spalten werden nicht uebernommen.
  - Zeilenumbrueche in Zellen werden zu Leerzeichen; comment steht immer in Anfuehrungszeichen.

Ausführen:  python excel_to_csv.py
"""

import re
import sys
from pathlib import Path
import pandas as pd


# ============================================================
# EINSTELLUNGEN - nur hier etwas ändern
# ============================================================

# KPI-Katalog (kpi_catalogue.xlsx)
KPI_HEADER_ROW = 1        # Excel-Zeile mit den Spaltennamen ("kpi_id", "label", ...)
KPI_DATA_START_ROW = 2    # Excel-Zeile, in der die Daten beginnen

# Measure-Katalog (measure_catalogue.xlsx)
MEASURE_HEADER_ROW = 1        # Excel-Zeile mit den Spaltennamen
MEASURE_DATA_START_ROW = 2    # Excel-Zeile, in der die Daten beginnen

# ============================================================
# MUSTER-KOPFZEILEN - so muessen die Spalten in Excel heissen
# (gleiche Spalten wie in Tools/kpi_catalogue_gui.py; in dieser Reihenfolge wird die CSV geschrieben)
# ============================================================

KPI_COLUMNS = ["kpi_id", "label", "node_type", "dimension", "subdimension", "unit",
               "formula", "target", "target_direction", "levels", "author", "comment"]
KPI_OPTIONAL = ["formula", "target", "target_direction", "author", "comment" ]      # duerfen fehlen -> bleiben leer

MEASURE_COLUMNS = ["measure_id", "label", "dimension", "subdimension", "unit",
                   "author", "comment"]
MEASURE_OPTIONAL = ["author", "comment"]

# Diese Spalten werden in der CSV immer in Anfuehrungszeichen geschrieben
QUOTED_COLUMNS = ["comment"]

# ============================================================


# Ordner, in dem dieses Skript liegt: IDP/Tools
TOOLS_FOLDER = Path(__file__).parent

# Ordner mit den Excel-Dateien: IDP/Resources
RESOURCES_FOLDER = TOOLS_FOLDER.parent / "Resources"

# Die beiden Excel-Dateien
KPI_EXCEL = RESOURCES_FOLDER / "kpi_catalogue.xlsx"
MEASURE_EXCEL = RESOURCES_FOLDER / "measure_catalogue.xlsx"


def read_excel_table(excel_path, header_row, data_start_row):
    """Liest eine Excel-Datei: Spaltennamen aus header_row, Daten ab data_start_row."""

    # Excel ohne Header einlesen.
    # Dann entspricht Index 0 der Excel-Zeile 1, Index 1 der Zeile 2 usw.
    table = pd.read_excel(excel_path, header=None)

    # Spaltennamen aus der Header-Zeile holen (-1, weil Python ab 0 zählt).
    # Leere Zellen werden zu "", Leerzeichen am Rand werden entfernt.
    column_names = ["" if pd.isna(name) else str(name).strip()
                    for name in table.iloc[header_row - 1]]

    # Nur die Zeilen ab dem Datenbeginn behalten
    data = table.iloc[data_start_row - 1:].copy()
    data.columns = column_names

    # Komplett leere Zeilen entfernen
    return data.dropna(how="all")


def check_columns(data, columns, optional, excel_path, header_row, setting):
    """Vergleicht die Spalten mit der Muster-Kopfzeile.
    Fehlt eine Pflichtspalte -> Fehler. Fehlende optionale Spalten werden leer ergaenzt.
    Rueckgabe: Tabelle mit genau den Muster-Spalten in Muster-Reihenfolge."""
    name = Path(excel_path).name
    found = list(data.columns)

    # 1) Pflichtspalten vorhanden?
    missing = [col for col in columns if col not in found and col not in optional]
    if missing:
        lines = [f"{name}: Spalte(n) fehlen: {', '.join(missing)}"]
        for col in missing:                    # Tipp bei anderer Schreibweise, z.B. 'Formula'
            similar = [f for f in found if f.lower() == col.lower()]
            if similar:
                lines.append(f"  statt '{col}' steht dort '{similar[0]}' (Gross-/Kleinschreibung?)")
        lines.append(f"Erwartet: {';'.join(columns)}")
        lines.append(f"Gelesen aus Excel-Zeile {header_row} ({setting} oben in excel_to_csv.py)")
        raise ValueError("\n".join(lines))

    # 2) Keine Spalte doppelt
    doubled = [col for col in columns if found.count(col) > 1]
    if doubled:
        raise ValueError(f"{name}: Spalte(n) doppelt vorhanden: {', '.join(doubled)}")

    # 3) Fehlende optionale Spalten leer ergaenzen (z.B. target, target_direction)
    for col in optional:
        if col not in found:
            data[col] = ""
            print(f"Hinweis: {name}: Spalte '{col}' fehlt - bleibt leer.")

    # 4) Weitere Spalten werden nicht uebernommen
    ignored = [f for f in found if f and f not in columns]
    if ignored:
        print(f"Hinweis: {name}: nicht uebernommen: {', '.join(ignored)}")

    return data[columns]


def to_text(value):
    """Zellwert als Text: leere Zelle -> "", Zeilenumbrueche (Alt+Enter) -> Leerzeichen."""
    if pd.isna(value):
        return ""
    return re.sub(r"\s*[\r\n]+\s*", " ", str(value)).strip()


def save_csv(data, excel_path):
    """Speichert die Tabelle als CSV neben der Excel-Datei (gleicher Name, Endung .csv).
    Trennzeichen Semikolon - so erwarten es build_kpi_graph.py und die GUI.
    Spalten aus QUOTED_COLUMNS stehen immer in Anfuehrungszeichen, andere Felder nur,
    wenn sie ein ; oder " enthalten (ein " im Text wird dabei zu "")."""
    csv_path = Path(excel_path).with_suffix(".csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        f.write(";".join(data.columns) + "\n")                  # Kopfzeile
        for _, row in data.iterrows():
            fields = []
            for col in data.columns:
                text = to_text(row[col])
                if col in QUOTED_COLUMNS or ";" in text or '"' in text:
                    text = '"' + text.replace('"', '""') + '"'
                fields.append(text)
            f.write(";".join(fields) + "\n")
    print(f"Fertig: {csv_path.name} ({len(data)} Zeilen)")
    return csv_path


def convert_all():
    """Wandelt beide Kataloge um. Kann auch aus einem anderen Programm aufgerufen werden."""
    # Jede Datei mit ihrer eigenen Header- und Datenzeile und ihrer Muster-Kopfzeile
    catalogues = [
        (KPI_EXCEL, KPI_HEADER_ROW, KPI_DATA_START_ROW,
         KPI_COLUMNS, KPI_OPTIONAL, "KPI_HEADER_ROW"),
        (MEASURE_EXCEL, MEASURE_HEADER_ROW, MEASURE_DATA_START_ROW,
         MEASURE_COLUMNS, MEASURE_OPTIONAL, "MEASURE_HEADER_ROW"),
    ]

    # 1) Erst alle Dateien lesen und pruefen - bei einem Fehler wird nichts ueberschrieben
    checked = []
    for excel_file, header_row, data_start_row, columns, optional, setting in catalogues:
        if not excel_file.exists():
            print(f"Nicht gefunden: {excel_file}")
            continue
        data = read_excel_table(excel_file, header_row, data_start_row)
        data = check_columns(data, columns, optional, excel_file, header_row, setting)
        checked.append((excel_file, data))

    # 2) Dann speichern
    for excel_file, data in checked:
        save_csv(data, excel_file)


# Wird nur ausgeführt, wenn man diese Datei direkt startet
if __name__ == "__main__":
    try:
        convert_all()
    except ValueError as err:
        print(f"Fehler - nichts umgewandelt:\n{err}")
        sys.exit(1)
