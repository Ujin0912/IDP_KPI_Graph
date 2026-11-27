# KPI Node-Link Graph

Dieses Projekt zeigt, wie Nachhaltigkeits-Kennzahlen (KPIs) in einer Produktion zusammenhängen.
Geben Sie die Messwerte ein, zum Beispiel den Stromverbrauch eines Prozesses. Das Programm berechnet
daraus alle KPIs aus dem Katalog und zeichnet sie als interaktiven Graphen im Browser.

So liest man den Graphen:

- **Knotenfarbe** = Dimension (Environmental grün, Economic orange, Social violett). Je tiefer die Ebene, desto heller.
- **Rahmenfarbe** = Zielwert erreicht (grün), verfehlt (rot) oder kein Ziel (grau).
- **Knotengröße** = Anzahl der Messwerte, die in den Knoten einfließen.
- **Pfeile** = Einflussrichtung, **Dicke** = Einflussstärke.
- **Maus über einem Knoten** zeigt Wert, Formel und Ort.

---

## Einrichtung (einmalig)

### 1. Python installieren

Öffne ein Terminal und prüfe, ob Python 3 installiert ist:

```
python3 --version
```

Erscheint eine Versionsnummer ab 3.11 (z. B. `Python 3.14.0`), können Sie weitermachen. Sonst:

- **macOS:** Installer von [python.org/downloads](https://www.python.org/downloads/) herunterladen und ausführen.
- **Linux (Ubuntu/Debian):** `sudo apt install python3 python3-venv python3-tk`

### 2. Terminal im Projektordner öffnen

Geh im Finder zum geklonten Ordner `IDP`, klick ihn mit der rechten Maustaste an und wähle
**Dienste → Neues Terminal beim Ordner**. Unter Linux heißt es meist **Im Terminal öffnen**.
Fehlt der Eintrag, öffne das Terminal, tipp `cd ` (mit Leerzeichen), zieh den Ordner ins
Fenster und drück Enter.

### 3. Virtuelle Umgebung (venv) erstellen

Eine venv ist ein eigener Ordner (`.venv`), in dem die Pakete nur für dieses Projekt installiert
werden. Gib nacheinander ein:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Wenn die venv aktiv ist, steht `(.venv)` vorne in der Terminal-Zeile.

> **Wichtig:** Die venv muss in jedem neuen Terminal wieder aktiviert werden, bevor du das
> Programm benutzt: `source .venv/bin/activate` (verlassen mit `deactivate`).

---

## Anleitung

Kurz gesagt: **Kataloge anlegen → Struktur anlegen → Messwerte eintragen → Graph bauen.**
Alle Dateien liegen im Ordner `Resources/`. Die CSV-Dateien benutzen das Semikolon (`;`) als
Trennzeichen. Alle Befehle werden im Ordner `IDP` mit aktiver venv ausgeführt.

### Schritt 1: Kennzahlen- und Messgrößenkatalog

Lege zwei Excel-Dateien in den Ordner `Resources/`:

- `kpi_catalogue.xlsx`: die Kennzahlen (KPIs), also alles, was berechnet wird
- `measure_catalogue.xlsx`: die Messgrößen, also die Rohdaten, die gemessen werden

Dann wandeln Sie sie in CSV-Dateien um:

```
python Tools/excel_to_csv.py
```

Das erzeugt `kpi_catalogue.csv` und `measure_catalogue.csv` in `Resources/`. Mit diesen Dateien
arbeitet das Programm. **Achtung:** Vorhandene CSV-Dateien werden dabei überschrieben, auch
Änderungen, die Sie vorher in der GUI gemacht haben.

**Regeln für beide Tabellen**

- In der ersten Zeile stehen die Spaltennamen, **genau so geschrieben** wie unten (klein, mit
  Unterstrich). Die Reihenfolge der Spalten ist egal.
- `dimension` darf nur **Environmental**, **Economic** oder **Social** sein.
- Jede ID darf nur einmal vorkommen, auch nicht in beiden Tabellen zusammen. Sie darf keine
  Leerzeichen, Semikolons oder geschweiften Klammern enthalten. Üblich sind IDs wie `13-001`.
- Kommazahlen mit Punkt: `0.4`, nicht `0,4` schreiben.
- `author` darf leer bleiben. Leere Felder werden automatisch mit „Standard“ aufgefüllt.

> Tipp: Macht Excel aus einer ID ein Datum, formatier die ID-Spalte als „Text“.

#### KPI-Katalog (`kpi_catalogue.xlsx`)

| kpi_id | label | node_type | dimension | subdimension | unit | formula | target | target_direction | levels | author | comment |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13-001 | Total energy consumption | KPI | Environmental | Climate Change | MWh | `{13-002}+{13-103}+{13-104}+{13-105}` | | | Process,Work Cell,Line,Factory,Company | | |
| 13-002 | Electricity consumption | KPI | Environmental | Climate Change | MWh | `{13-101}+{13-102}` | | | Process,Work Cell,Line,Factory,Company | | erneuerbar + fossil |
| 13-003 | Share of renewable electricity | KPI | Environmental | Climate Change | % | `{13-101}/{13-001}*100` | 50 | max | Company | Alina | |

| Spalte | Inhalt |
|---|---|
| `kpi_id` | eindeutige ID, z. B. `13-001` |
| `label` | Name des KPI |
| `node_type` | `KPI` (oder `Sub-KPI` für Zwischenergebnisse) |
| `dimension` | `Environmental`, `Economic` oder `Social` |
| `subdimension` | freier Text zum Gruppieren, z. B. `Climate Change` |
| `unit` | Einheit, z. B. `MWh` |
| `formula` | Rechenvorschrift, siehe unten (Pflicht) |
| `target` | Zielwert als Zahl, oder leer |
| `target_direction` | `min` (kleiner ist besser) oder `max` (größer ist besser), nur wenn `target` gesetzt ist |
| `levels` | Ebenen, auf denen der KPI berechnet wird, mit Komma getrennt: `Company`, `Factory`, `Line`, `Work Cell`, `Process` |
| `author` | wer den Eintrag angelegt hat (leer → „Standard“) |
| `comment` | freier Kommentar |

**Zu `levels`:** Auf der untersten genannten Ebene wird mit der Formel gerechnet. Darüber wird
addiert, eine Line ist also die Summe ihrer Work Cells usw. Anteile und Quotienten (%, pro Stück)
trägt man deshalb nur auf **einer** Ebene ein, z. B. nur `Company`. Sonst würden Prozente addiert (Stand jetzt).

#### Messgrößenkatalog (`measure_catalogue.xlsx`)

| measure_id | label | dimension | subdimension | unit | author | comment |
|---|---|---|---|---|---|---|
| 13-101 | Electricity consumption from renewable sources | Environmental | Climate Change | MWh | Standard | z.B. Ökostrom-PPA, PV |
| 13-102 | Electricity consumption from non-renewable sources | Environmental | Climate Change | MWh | Standard | Netzstrom fossil |
| 13-103 | Natural gas consumption | Environmental | Climate Change | MWh | Standard | v.a. Lacktrockner |
| 13-104 | Purchased heat consumption | Environmental | Climate Change | MWh | Standard | Fernwärme, Hallenheizung |
| 13-105 | Fuel consumption | Environmental | Climate Change | MWh | Standard | Diesel/LPG, z.B. Stapler |
| 44-101 | Produced cars | Economic | Output | cars | | am Bandende gemeldet |

Die Spalten bedeuten dasselbe wie im KPI-Katalog. Messgrößen haben keine Formel.

#### Rechenvorschrift (Spalte `formula`)

- IDs stehen in geschweiften Klammern, z. B. `{13-101}`. Erlaubt sind Messgrößen **und** andere KPIs,
  sie müssen aber im Katalog existieren.
- Erlaubt sind `+  -  *  /`, Klammern `( )` und Zahlen (mit Punkt: `0.4`).
- Für ein Quadrat den Wert mit sich selbst multiplizieren: `{13-002}*{13-002}`. `^` und `**`
  funktionieren nicht.

| Was soll berechnet werden? | Eintrag in `formula` |
|---|---|
| Stromverbrauch = erneuerbar + fossil | `{13-101}+{13-102}` |
| Anteil erneuerbarer Strom in % = erneuerbar / Gesamtenergie × 100 | `{13-101}/{13-001}*100` |
| CO2 aus Energie (neue ID `13-004`) = 0,4 × fossiler Strom + 0,2 × Erdgas + 0,27 × Kraftstoff | `0.4*{13-102}+0.2*{13-103}+0.27*{13-105}` |
| Energie pro Auto (neue ID `13-005`) = Gesamtenergie / produzierte Autos | `{13-001}/{44-101}` |
| Ausgedachtes Beispiel (`13-006`) = 2 × erneuerbar − (3 + 5 × fossil)² | `2*{13-101}-(3+5*{13-102})*(3+5*{13-102})` |

#### Kataloge später ändern: die GUI

Starte die GUI mit

```
python Tools/kpi_catalogue_gui.py
```

![GUI](img/gui.png)

- Es gibt zwei Tabs: **KPIs** und **Measures**.
- Mit einem **Doppelklick** auf eine Zelle bearbeiten. Enter übernimmt, Esc bricht ab.
- **Add KPI… / Add Measure…** legt einen neuen Eintrag an, **Delete selected** löscht die
  markierten Zeilen und **Undo** macht den letzten Schritt rückgängig.
- **Use**: Wenn man den Haken entfernt, wird die Zeile im Graphen nicht benutzt. In der CSV
  wird sie nur mit `#` auskommentiert, nicht gelöscht.
- **Build graph** baut den Graphen direkt aus der GUI.
- Änderungen werden sofort in den CSV-Dateien gespeichert. Die GUI prüft dabei deine Eingaben,
  z. B. ob alle IDs einer Formel existieren.

Wer was darf, stellt man oben in `Tools/kpi_catalogue_gui.py` mit `AUTHOR = "..."` ein:
`"Admin"` darf alles, `"User"` darf nur lesen und kommentieren. Mit einem eigenen Namen
(z. B. `"Alina"`) kannst man eigene Einträge anlegen, bearbeiten und löschen.

### Schritt 2: Struktur (`Resources/structure.csv`)

Die Struktur beschreibt, wie die Produktion aufgebaut ist. Es gibt fünf Ebenen, jede mit einem
festen Buchstaben:

**C**ompany → **F**actory → **L**ine → **W**ork Cell → **P**rocess

Die `node_id` ist der ganze Pfad von links nach rechts. Jede Ebene besteht aus ihrem Buchstaben
plus einer Nummer, verbunden mit Bindestrichen. `C1-F1-L2-W1-P2` heißt also: Prozess 2 in
Zelle 1 der Linie 2 in Fabrik 1 der Firma 1. Die Nummern zählt man je übergeordnetem Knoten ab 1.

| Spalte | Inhalt |
|---|---|
| `node_id` | Pfad-ID wie oben. Der übergeordnete Knoten muss ebenfalls in der Datei stehen. |
| `label` | Name, z. B. `Lackierzelle` |
| `level` | genau eines von `Company`, `Factory`, `Line`, `Work Cell`, `Process` |

Beispiel mit zwei Firmen:

![Beispielstruktur](img/structure_example.png)

```
node_id;label;level
C1;BMW;Company
C1-F1;Werk Dingolfing;Factory
C1-F1-L1;Karosseriebau-Linie;Line
C1-F1-L1-W1;Schweisszelle;Work Cell
C1-F1-L1-W1-P1;Punktschweissen;Process
C1-F1-L1-W1-P2;Laserloeten;Process
C1-F1-L2;Lackier-Linie;Line
C1-F1-L2-W1;Lackierzelle;Work Cell
C1-F1-L2-W1-P1;Grundierung;Process
C1-F1-L2-W1-P2;Decklack;Process
C2;VW;Company
C2-F1;Werk Wolfsburg;Factory
C2-F1-L1;Montagelinie Golf;Line
C2-F1-L1-W1;Cockpitzelle;Work Cell
C2-F1-L1-W1-P1;Cockpitmontage;Process
C2-F1-L1-W2;Sitzzelle;Work Cell
C2-F1-L1-W2-P1;Sitzmontage;Process
C2-F2;Werk Zwickau;Factory
C2-F2-L1;Montagelinie Polo;Line
C2-F2-L1-W1;Batteriezelle;Work Cell
C2-F2-L1-W1-P1;Batteriemontage;Process
C2-F2-L1-W2;Hochzeitszelle;Work Cell
C2-F2-L1-W2-P1;Hochzeit;Process
```

### Schritt 3: Messwerte (`Resources/measure_data.csv`)

In dieser Datei steht pro Zeile ein Messwert: welche Messgröße an welchem Ort welchen Wert hat.

| Spalte | Inhalt |
|---|---|
| `measure_id` | ID aus dem Messgrößenkatalog |
| `location_id` | `node_id` aus `structure.csv` |
| `value` | Zahl (mit Punkt) |

Auszug:

```
measure_id;location_id;value
13-101;C1-F1-L1-W1-P1;850
13-102;C1-F1-L1-W1-P1;420
13-103;C1-F1-L1-W1-P1;0
13-104;C1-F1-L1-W1-P1;120
13-105;C1-F1-L1-W1-P1;15.5
13-101;C1-F1-L1-W1-P2;610
...
44-101;C1-F1-L2-W1-P2;52000
```

- Normalerweise trägt man Messwerte an den **Prozessen** ein. Für die höheren Ebenen werden sie
  automatisch addiert.
- Werte, die man nicht addieren darf (Durchschnitte, Preise), einmal direkt am höheren
  Knoten eintragen, z. B. an `C1`.
- Ein KPI wird nur berechnet, wenn **alle** seine Eingänge vorhanden sind. Fehlt an einem
  Prozess ein Wert, ist der KPI dort und auf allen Ebenen darüber „nicht berechenbar“.
  Verbraucht ein Prozess etwas nicht, trag also `0` ein statt die Zeile wegzulassen.

### Schritt 4: Graph bauen

```
python build_kpi_graph.py
```

Man kann dafür auch in der GUI auf **Build graph** klicken. Die Ergebnisse landen in `Output/`:

- `kpi_model.html` ist der Graph. Er öffnet sich automatisch im Browser.
- `log.txt` listet je Ort jeden KPI mit seinem Wert und dem Zielstatus auf: `[reached]`, `[missed]`
  oder `[no target]`. Bei fehlenden Eingängen steht dort „nicht berechenbar“.

**Einstellungen** stehen oben in `build_kpi_graph.py`. Ausgeblendetes wird trotzdem mitberechnet.

| Variable | Standard | Bedeutung |
|---|---|---|
| `MEASURE_MIN_LEVEL` | `"Work Cell"` | Messgrößen erst ab dieser Ebene aufwärts anzeigen (`"Process"` = alle) |
| `KPI_MIN_LEVEL` | `"Process"` | KPIs erst ab dieser Ebene aufwärts anzeigen |
| `RELEVANCE_FACTOR` | `0.9` | Einflüsse unter 10 % ausblenden (`1.0` = alle anzeigen) |
| `OPEN_IN_BROWSER` | `True` | Graph nach dem Bauen automatisch öffnen |

---

## Ordnerstruktur

```
IDP/
├── build_kpi_graph.py
├── requirements.txt
├── readme.md
├── Tools/
│   ├── kpi_catalogue_gui.py
│   └── excel_to_csv.py
├── Resources/
│   ├── kpi_catalogue.csv
│   ├── measure_catalogue.csv
│   ├── structure.csv
│   └── measure_data.csv
└── Output/            (wird automatisch erzeugt)
    ├── kpi_model.html
    └── log.txt
```
