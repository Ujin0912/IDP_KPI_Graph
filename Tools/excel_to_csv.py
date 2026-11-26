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

Ausführen:  python excel_to_csv.py
"""

from pathlib import Path
import pandas as pd


# ============================================================
# EINSTELLUNGEN - nur hier etwas ändern
# ============================================================

# KPI-Katalog (kpi_catalogue.xlsx)
KPI_HEADER_ROW = 1        # Excel-Zeile mit den Spaltennamen ("ID", "Label", ...)
KPI_DATA_START_ROW = 2    # Excel-Zeile, in der die Daten beginnen

# Measure-Katalog (measure_catalogue.xlsx)
MEASURE_HEADER_ROW = 1        # Excel-Zeile mit den Spaltennamen
MEASURE_DATA_START_ROW = 2    # Excel-Zeile, in der die Daten beginnen

# ============================================================


# Ordner, in dem dieses Skript liegt: IDP/Tools
TOOLS_FOLDER = Path(__file__).parent

# Ordner mit den Excel-Dateien: IDP/Resources
RESOURCES_FOLDER = TOOLS_FOLDER.parent / "Resources"

# Die beiden Excel-Dateien
KPI_EXCEL = RESOURCES_FOLDER / "kpi_catalogue.xlsx"
MEASURE_EXCEL = RESOURCES_FOLDER / "measure_catalogue.xlsx"


def excel_to_csv(excel_path, header_row, data_start_row):
    """Liest eine Excel-Datei und speichert sie als CSV mit gleichem Namen."""

    # Excel ohne Header einlesen.
    # Dann entspricht Index 0 der Excel-Zeile 1, Index 1 der Zeile 2 usw.
    table = pd.read_excel(excel_path, header=None)

    # Spaltennamen aus der Header-Zeile holen (-1, weil Python ab 0 zählt)
    column_names = table.iloc[header_row - 1]

    # Nur die Zeilen ab dem Datenbeginn behalten
    data = table.iloc[data_start_row - 1:]
    data.columns = column_names

    # Komplett leere Zeilen entfernen
    data = data.dropna(how="all")

    # CSV neben der Excel-Datei speichern (gleicher Name, Endung .csv).
    # Trennzeichen Semikolon - so erwarten es build_kpi_graph.py und die GUI.
    csv_path = Path(excel_path).with_suffix(".csv")
    data.to_csv(csv_path, index=False, sep=";")

    print(f"Fertig: {csv_path.name} ({len(data)} Zeilen)")
    return csv_path


def convert_all():
    """Wandelt beide Kataloge um. Kann auch aus einem anderen Programm aufgerufen werden."""
    # Jede Datei mit ihrer eigenen Header- und Datenzeile
    catalogues = [
        (KPI_EXCEL, KPI_HEADER_ROW, KPI_DATA_START_ROW),
        (MEASURE_EXCEL, MEASURE_HEADER_ROW, MEASURE_DATA_START_ROW),
    ]

    for excel_file, header_row, data_start_row in catalogues:
        if excel_file.exists():
            excel_to_csv(excel_file, header_row, data_start_row)
        else:
            print(f"Nicht gefunden: {excel_file}")


# Wird nur ausgeführt, wenn man diese Datei direkt startet
if __name__ == "__main__":
    convert_all()