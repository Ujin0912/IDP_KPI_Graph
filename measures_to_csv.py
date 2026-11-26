"""
measures_to_csv.py

Liest eine CSV-Datei (ursprünglich aus Excel exportiert) und schreibt
eine output_measure.csv mit festen Spalten für den KPI-Katalog.

Die Eingabespalten werden über ihre Excel-Buchstaben angesprochen
(A = erste Spalte, B = zweite Spalte, ..., Z, AA, AB, ...).

Ablauf:
    1. Einstellungen festlegen (Dateipfade, Kopfzeilen, Dimensionsspalten)
    2. Hilfsfunktionen: Spaltenbuchstabe -> Index, Zelle sicher lesen
    3. Eingabe-CSV einlesen
    4. Jede Zeile in eine Ausgabezeile umwandeln
    5. Ausgabe-CSV schreiben
"""

from pathlib import Path

import pandas as pd


# =====================================================================
# 1. EINSTELLUNGEN
# =====================================================================

# Pfade relativ zum Projektordner
INPUT_FILE = Path("Resources/import_measures.csv")
OUTPUT_FILE = Path("Output/output_measure.csv")

# Anzahl der Kopfzeilen im Input, die übersprungen werden.
# Excel-Exporte haben oft mehr als eine Kopfzeile -> hier anpassen.
HEADER_ROWS = 3

# Spalten E-G: In der Spalte der zutreffenden Dimension steht ein Eintrag (z. B. "x").
DIMENSION_COLUMNS = {
    "E": "Economic",
    "F": "Environmental",
    "G": "Social",
}

# Reihenfolge und Namen der Ausgabespalten
OUTPUT_COLUMNS = [
    "ID",
    "Category",
    "Subcategory",
    "Name",
    "node_type",
    "hierarchical_level",
    "dimension",
    "subdimension",
    "unit",
    "formula",
    "target",
    "target_direction",
    "author",
    "comment",
]


# =====================================================================
# 2. HILFSFUNKTIONEN
# =====================================================================

def column_index(letter):
    """
    Wandelt einen Excel-Spaltenbuchstaben in einen Index um (beginnend bei 0).
    Beispiele: "A" -> 0, "B" -> 1, "Z" -> 25, "AA" -> 26
    """
    index = 0
    for char in letter.upper():
        index = index * 26 + (ord(char) - ord("A") + 1)
    return index - 1


def cell(row, letter):
    """
    Liest den Wert aus der Spalte `letter` einer Zeile.
    - Gibt "" zurück, wenn die Spalte nicht existiert.
    - Entfernt Leerzeichen am Rand.
    - Ersetzt Zeilenumbrüche innerhalb der Zelle (aus Excel) durch Leerzeichen.
    """
    i = column_index(letter)
    if i >= len(row):
        return ""
    value = str(row.iloc[i])
    value = value.replace("\r", " ").replace("\n", " ")
    return " ".join(value.split())  # doppelte Leerzeichen entfernen


def dimension_from_row(row):
    """
    Prüft die Spalten E-G und gibt die Dimension(en) zurück, deren Zelle gefüllt ist.
    Sind mehrere gefüllt, werden sie mit "; " verbunden.
    """
    found = []
    for letter, name in DIMENSION_COLUMNS.items():
        if cell(row, letter) != "":
            found.append(name)
    return "; ".join(found)


def convert_row(row):
    """Wandelt eine Eingabezeile in eine Ausgabezeile (dict) um."""
    return {
        "ID": cell(row, "A"),
        "Category": cell(row, "B"),
        "Subcategory": cell(row, "C"),
        "Name": cell(row, "M"),
        "node_type": "Measure",          # fester Wert
        "hierarchical_level": "",        # leer lassen
        "dimension": dimension_from_row(row),
        "subdimension": cell(row, "H"),
        "unit": cell(row, "P"),
        "formula": "",                   # leer lassen
        "target": "",                    # leer lassen
        "target_direction": "",          # leer lassen
        "author": "Standard",            # fester Wert
        "comment": cell(row, "U"),
    }


# =====================================================================
# 3. EINGABE EINLESEN
# =====================================================================

def read_input(path):
    """
    Liest die CSV ohne Kopfzeile ein, damit die Spalten nur über ihre
    Position (A, B, C, ...) angesprochen werden.
    - sep=None: Trennzeichen (, oder ;) wird automatisch erkannt
    - dtype=str: alles als Text lesen (IDs wie "11-015" bleiben unverändert)
    - keep_default_na=False: leere Zellen werden "" statt NaN
    - encoding="utf-8-sig": entfernt das unsichtbare BOM-Zeichen aus Excel
    """
    df = pd.read_csv(
        path,
        header=None,
        sep=None,
        engine="python",
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )
    # Kopfzeilen überspringen
    return df.iloc[HEADER_ROWS:]


# =====================================================================
# 4. + 5. UMWANDELN UND SPEICHERN
# =====================================================================

def main():
    df = read_input(INPUT_FILE)

    output_rows = []
    skipped = 0
    for _, row in df.iterrows():
        # Zeilen ohne ID (z. B. Leerzeilen) überspringen
        if cell(row, "A") == "":
            skipped += 1
            continue
        output_rows.append(convert_row(row))

    result = pd.DataFrame(output_rows, columns=OUTPUT_COLUMNS)

    # Ausgabeordner anlegen, falls er noch nicht existiert
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

    print(f"{len(result)} Measures geschrieben nach {OUTPUT_FILE}")
    print(f"{skipped} Zeilen ohne ID übersprungen")


if __name__ == "__main__":
    main()