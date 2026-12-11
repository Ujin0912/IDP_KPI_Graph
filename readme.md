# KPI Node-Link Graph

## Motivation
Nachhaltigkeit gewinnt für produzierende Unternehmen zunehmend an Bedeutung sowohl für die Einhaltung gesetzlicher Vorgaben, als auch für eine jährliche Steigerung der langfristigen Wettbewerbsfähigkeit. Dabei wird Nachhaltigkeit meist in drei Dimensionen unterteilt: **Ökologie** (Environmental), **Ökonomie** (Economic) und **Soziales** (Social). Um Fortschritte in diesen Bereichen zu steuern – etwa den Ausstoß von Treibhausgasen zu senken oder die Ressourceneffizienz bei gleichzeitigem Umsatzwachstum zu steigern –, müssen Unternehmen Produktionsdaten systematisch erfassen und anhand geeigneter Kennzahlen bewerten.

In der Praxis stoßen klassische Berichte und Dashboards jedoch schnell an ihre Grenzen: Sie stellen Messwerte und Kennzahlen meist isoliert dar. Bei einer großen Menge an Produktionsdaten lässt sich dadurch kaum erkennen, wie einzelne Prozesse miteinander zusammenhängen, wo Zielkonflikte oder Synergien zwischen den Nachhaltigkeitsdimensionen entstehen und welche Stellschrauben den größten Hebel bieten. Um genau diese Abhängigkeiten transparent und übertragbar abzubilden, wurde dieses Programm entwickelt.

Grundlegend unterscheidet das System zwischen **Messgrößen** (*Measures*) und **Leistungskennzahlen** (*KPIs*):

- **Messgrößen** sind direkt erfasste, quantitative Rohdaten einzelner Prozesse oder Maschinen (z. B. Strom-, Gas- oder Kraftstoffverbrauch sowie Produktionsmengen).
- **KPIs** sind daraus berechnete, kontextualisierte Kennzahlen (z. B. Gesamtenergieverbrauch oder Anteil erneuerbaren Stroms) [TODO: Referenz zum KPI-Katalog ergänzen].

Die zugrunde liegenden Kataloge sind bewusst flexibel gestaltet: Neben vordefinierten Kennzahlen können über eine grafische Benutzeroberfläche (GUI) jederzeit eigene Messgrößen, Formeln und Zielwerte ohne Programmierkenntnisse ergänzt oder angepasst werden. Zudem lassen sich die Daten auf eine beliebige Unternehmensstruktur über fünf Hierarchieebenen hinweg (**Process → Work Cell → Line → Factory → Company**) abbilden und automatisch aggregieren. Dadurch ist das Werkzeug universell auf verschiedene Fabriken, Produktionslinien und Datensätze übertragbar.

Um die berechneten Zusammenhänge intuitiv erfassbar zu machen, überführt das Programm alle Daten in einen interaktiven **Node-Link-Graphen** im Browser (*[Insert Graph]*). Dieser macht zentrale Informationen auf einen Blick sichtbar:

- **Knotenfarbe & -größe** zeigen die jeweilige Nachhaltigkeitsdimension sowie die Anzahl der einfließenden Messwerte.
- **Rahmenfarbe** signalisiert direkt, ob ein definierter Zielwert erreicht oder verfehlt wurde.
- **Gerichtete Kanten (Pfeile)** verdeutlichen die Wirkungsrichtung, während ihre Linienstärke die Einflussstärke widerspiegelt (unwesentliche Einflüsse lassen sich über einen Relevanzfaktor ausblenden).
- **Detailansicht (Click)** liefert zu jedem Knoten den konkreten Wert, die Berechnungsformel und die zugehörige Produktionsebene.

So unterstützt die Visualisierung dabei, komplexe Wirkungsketten in der Produktion schnell zu durchdringen, Engpässe zu lokalisieren und datenbasierte Entscheidungen gezielt auf die wirkungsvollsten Prozesse auszurichten.

Im folgenden Abschnitt beschreibt die Dokumentation die Einrichtung sowie die schrittweise Nutzung des Programms.

## Dokumentation
Dieses Projekt zeigt, wie Nachhaltigkeits-Kennzahlen (KPIs) in einer Produktion zusammenhängen.
Werden zum Beispiel Messwerte wie der Stromverbrauch eines Prozesses eingegeben, berechnet das
Programm daraus alle KPIs aus dem Katalog und erstellt einen Graphen im Browser.

Lesart des Graphen:

- **Knotenfarbe** = Dimension (Environmental grün, Economic orange, Social violett).
- **Rahmenfarbe** = Zielwert erreicht (grün), verfehlt (rot) oder kein Ziel (grau).
- **Knotengröße** = Anzahl der Messwerte, die in den Knoten einfließen.
- **Pfeile** = Einflussrichtung, **Dicke** = Einflussstärke.
- **Maus über einem Knoten** zeigt Wert, Formel und Ort.

---

## Einrichtung (einmalig)

### 1. Python installieren

Im Terminal prüfen, ob Python 3 installiert ist:

```
python3 --version
```

Unterstützt werden Versionen ab 3.11 (z. B. `Python 3.14.0`). Andernfalls Python installieren:

- **macOS:** Installer von [python.org/downloads](https://www.python.org/downloads/) herunterladen und ausführen.
- **Linux (Ubuntu/Debian):** `sudo apt install python3 python3-venv python3-tk`

### 2. Terminal im Projektordner öffnen

Im Finder den geklonten Ordner `IDP` mit der rechten Maustaste anklicken und
**Dienste → Neues Terminal beim Ordner** wählen. Unter Linux/MacOS heißt der Eintrag meist
**Im Terminal öffnen**. Fehlt der Eintrag: Terminal öffnen, `cd ` (mit Leerzeichen) eingeben,
den Ordner ins Fenster ziehen und Enter drücken.

### 3. Virtuelle Umgebung (venv) erstellen

Eine venv ist ein eigener Ordner (`.venv`), in dem die Pakete nur für dieses Projekt installiert
werden. Nacheinander im Terminal eingeben und dazwischen die Enter-Taste drücken:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Bei aktiver venv steht `(.venv)` vorne in der Terminal-Zeile.

> **Wichtig:** Die venv muss in jedem neuen Terminal erneut aktiviert werden, bevor das
> Programm benutzt wird: `source .venv/bin/activate` (verlassen mit `deactivate`).

---

## Anleitung

Zusammengefasst: **Kataloge anlegen → Struktur anlegen → Messwerte eintragen → Graph bauen →
Kataloge in der GUI anpassen.**
Alle Dateien liegen im Ordner `Resources/`. Die CSV-Dateien verwenden das Semikolon (`;`) als
Trennzeichen. Alle Befehle werden im Ordner `IDP` mit aktiver venv ausgeführt.

### Schritt 1: Kennzahlen- und Messgrößenkatalog

Das Programm arbeitet mit zwei Katalogen im Ordner `Resources/`:

- `kpi_catalogue.csv`: die Kennzahlen (KPIs) -> Alles, was berechnet wird
- `measure_catalogue.csv`: die Messgrößen -> die Rohdaten, die gemessen werden

Die Kataloge können direkt als CSV-Datei angelegt oder als Excel-Datei hinterlegt und
umgewandelt werden (siehe [Kataloge als Excel-Datei hinterlegen](#kataloge-als-excel-datei-hinterlegen)).

**Regeln für beide Tabellen**

- In der ersten Zeile stehen die Spaltennamen, **genau so geschrieben** wie unten (klein, mit
  Unterstrich). Die Reihenfolge der Spalten ist egal. Bei Excel-Dateien kann die Zeile mit den
  Spaltennamen auch weiter unten stehen (siehe unten).
- `dimension` darf nur **Environmental**, **Economic** oder **Social** sein.
- Jede ID darf nur einmal vorkommen, auch nicht in beiden Tabellen zusammen. Sie darf keine
  Leerzeichen, Semikolons oder geschweiften Klammern enthalten. Üblich sind IDs wie `13-001`.
- Kommazahlen mit Punkt schreiben: `0.4`, nicht `0,4`.
- `author` darf leer bleiben. Leere Felder werden automatisch mit „Standard“ aufgefüllt.

#### KPI-Katalog (`kpi_catalogue.csv`)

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
| `author` | Ersteller des Eintrags (leer → „Standard“) |
| `comment` | freier Kommentar |

**Zu `levels`:** Auf der untersten genannten Ebene wird mit der Formel gerechnet. Darüber wird
addiert, eine Line ist dann die Summe ihrer Work Cells usw. Anteile und Quotienten (%, pro Stück)
werden deshalb nur auf **einer** Ebene eingetragen, z. B. nur `Company`. Sonst würden Prozente
addiert (Stand jetzt).

#### Messgrößenkatalog (`measure_catalogue.csv`)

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

- IDs stehen in geschweiften Klammern, z. B. `{13-101}`. Erlaubt sind Messgrößen **und** andere
  KPIs, sie müssen aber im Katalog existieren.
- Erlaubt sind `+  -  *  /`, Klammern `( )` und Zahlen (mit Punkt: `0.4`).
- Für ein Quadrat den Wert mit sich selbst multiplizieren: `{13-002}*{13-002}`. `^` und `**`
  funktionieren nicht.

| Was soll berechnet werden? | Eintrag in `formula` |
|---|---|
| Stromverbrauch = erneuerbar + fossil | `{13-101}+{13-102}` |
| Anteil erneuerbarer Strom in % = erneuerbar / Gesamtenergie × 100 | `{13-101}/{13-001}*100` |
| CO2 aus Energie (neue ID `13-004`) = 0,4 × fossiler Strom + 0,2 × Erdgas + 0,27 × Kraftstoff | `0.4*{13-102}+0.2*{13-103}+0.27*{13-105}` |
| Energie pro Auto (neue ID `13-005`) = Gesamtenergie / produzierte Autos | `{13-001}/{44-101}` |
| Beispielkennzahl (`13-006`) = 2 × erneuerbar − (3 + 5 × fossil)² | `2*{13-101}-(3+5*{13-102})*(3+5*{13-102})` |

#### Kataloge als Excel-Datei hinterlegen

Statt die CSV-Dateien von Hand anzulegen, können die Kataloge auch als Excel-Dateien in
`Resources/` abgelegt werden:

- `kpi_catalogue.xlsx` für den KPI-Katalog
- `measure_catalogue.xlsx` für den Messgrößenkatalog

Die Excel-Tabellen müssen nicht genauso aufgebaut sein wie die Beispiele oben. Es müssen nur die
**Spaltennamen der Exceldatei übereinstimmen mit denen der .csv Datei aus dem Beispiel**:

- Alle Spalten aus den Tabellen oben müssen vorhanden sein, genau so geschrieben. Ausnahme:
  `target` und `target_direction` im KPI-Katalog dürfen fehlen, sie bleiben dann leer.
- Die Reihenfolge der Spalten ist egal. Weitere Spalten (z. B. Quellen aus einem größeren
  Katalog) dürfen vorhanden sein, werden aber nicht in die CSV übernommen.
- Fehlt eine Spalte, bricht die Umwandlung mit einer Meldung ab, welche Spalte fehlt. Es wird
  dann keine CSV-Datei überschrieben.

> **Wichtig:** Vor dem Umwandeln oben in `Tools/excel_to_csv.py` für jede Datei eintragen, in
> welcher Zeile die Spaltennamen stehen und in welcher Zeile die Daten beginnen. Gezählt wird
> wie in Excel, ab 1:
>
> ```python
> KPI_HEADER_ROW = 1            # Zeile mit den Spaltennamen in kpi_catalogue.xlsx
> KPI_DATA_START_ROW = 2        # erste Zeile mit Daten in kpi_catalogue.xlsx
> MEASURE_HEADER_ROW = 1        # dasselbe für measure_catalogue.xlsx
> MEASURE_DATA_START_ROW = 2
> ```
>
> Stimmen die Zahlen nicht, wird eine falsche Zeile als Spaltennamen gelesen, und die
> Umwandlung meldet fehlende Spalten.

Umgewandelt wird mit:

```
python Tools/excel_to_csv.py
```

Dabei entstehen `kpi_catalogue.csv` und `measure_catalogue.csv` in `Resources/`. **Achtung:**
Vorhandene CSV-Dateien werden dabei überschrieben, einschließlich Änderungen, die zuvor in der
GUI vorgenommen wurden (siehe Schritt 5).

> Tipp: Wandelt Excel eine ID in ein Datum um, die ID-Spalte als „Text“ formatieren.

Später lassen sich die Kataloge auch ohne Excel direkt in der GUI ändern (siehe Schritt 5).

### Schritt 2: Struktur (`Resources/structure.csv`)

Hier muss eine neue Datei `structure.csv` im `Resources` Ordner erstellt werden, in der der Aufbau der Produktion beschrieben werden soll.
Es gibt fünf Ebenen, jede mit einem festen Buchstaben:

**C**ompany → **F**actory → **L**ine → **W**ork Cell → **P**rocess

Die `node_id` ist der vollständige Pfad von links nach rechts. Jede Ebene besteht aus ihrem
Buchstaben plus einer Nummer, verbunden mit Bindestrichen. `C1-F1-L2-W1-P2` bedeutet:
Prozess 2 in Zelle 1 der Linie 2 in Fabrik 1 der Firma 1. Die Nummerierung beginnt je
übergeordnetem Knoten bei 1.

| Spalte | Inhalt |
|---|---|
| `node_id` | Pfad-ID wie oben. Der übergeordnete Knoten muss ebenfalls in der Datei stehen. |
| `label` | Name, z. B. `Lackierzelle` |
| `level` | genau eines von `Company`, `Factory`, `Line`, `Work Cell`, `Process` |

Beispiel mit zwei Firmen:

![Beispielstruktur](img/structure_example.png)

Dementsprechend würde `structure.csv` wie folgt aussehen:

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
In diesem Schritt müssen die Messwerte in einem bestimmten Format im `Resources` Ordner 
als Input-Datei `measure_data.csv` vorliegen.
Jede Zeile dieser Datei enthält einen Messwert: welche Messgröße an welchem Ort welchen Wert hat.

| Spalte | Inhalt |
|---|---|
| `measure_id` | ID aus dem Messgrößenkatalog |
| `location_id` | `node_id` aus `structure.csv` |
| `value` | Zahl (mit Punkt) |

Eine Beispieldatei sieht wie folgt aus:
```
measure_id;location_id;value
13-101;C1-F1-L1-W1-P1;850
13-102;C1-F1-L1-W1-P1;420
13-103;C1-F1-L1-W1-P1;0
13-104;C1-F1-L1-W1-P1;120
13-105;C1-F1-L1-W1-P1;15.5
13-101;C1-F1-L1-W1-P2;610
[...]
44-101;C1-F1-L2-W1-P2;52000
```

- Messwerte werden normalerweise an den **Prozessen** eingetragen. Für die höheren Ebenen werden
  sie automatisch addiert.
- Werte, die nicht addiert werden dürfen (Durchschnitte, Preise) oder zu höheren Ebenen gehören, einmal direkt am höheren
  Knoten eintragen, z. B. an `C1`.
- Ein KPI wird nur berechnet, wenn **alle** seine Eingänge vorhanden sind. Fehlt an einem
  Prozess ein Wert, ist der KPI dort und auf allen Ebenen darüber „nicht berechenbar“.
  Verbraucht ein Prozess etwas nicht, deshalb `0` eintragen, statt die Zeile wegzulassen.

### Schritt 4: Graph bauen
Das Programm kann dann im Projektordner aus dem Terminal mit folgendem Befehl augeführt werden:
```
python build_kpi_graph.py
```

Später geht das auch direkt aus der GUI (siehe Schritt 5). Die Ergebnisse landen in `Output/`:

- `kpi_model.html` ist der Graph. Er öffnet sich automatisch im Browser.
- `log.txt` listet je Ort jeden KPI mit seinem Wert und dem Zielstatus auf: `[reached]`,
  `[missed]` oder `[no target]`. Bei fehlenden Eingängen steht dort „nicht berechenbar“.

Die folgenden **Einstellungen** stehen oben in `build_kpi_graph.py`. 

| Variable | Standard | Bedeutung |
|---|---|---|
| `MEASURE_MIN_LEVEL` | `"Work Cell"` | Messgrößen erst ab dieser Ebene aufwärts anzeigen (`"Process"` = alle) |
| `KPI_MIN_LEVEL` | `"Work Cell"` | KPIs erst ab dieser Ebene aufwärts anzeigen |
| `RELEVANCE_FACTOR` | `0.9` | Einflüsse unter 10 % ausblenden (`1.0` = alle anzeigen) |
| `OPEN_IN_BROWSER` | `True` | Graph nach dem Bauen automatisch öffnen |

Ausgeblendete Ebenen werden trotzdem mitberechnet.

### Schritt 5: Kataloge in der GUI anpassen

Wenn die Kataloge, die Struktur und die Messwerte definiert wurden, gibt die GUI eine
Übersicht über alle KPIs und Messgrößen. Hier lassen sich die Kataloge anpassen, ohne die
CSV-Dateien von Hand zu bearbeiten oder eine Excel-Datei neu umzuwandeln.

Dazu den folgenden Befehl im Terminal vom Projektordner ausführen:
```
python Tools/kpi_catalogue_gui.py
```


Daraufhin öffnet sich das folgende Fenster:

![GUI](img/gui.png)

Es gibt zwei Tabs: **KPIs** und **Measures**. Jede Zeile ist ein Eintrag aus dem jeweiligen
Katalog, mit denselben Spalten wie in Schritt 1 und vorne zusätzlich der Spalte **Use**.

**Einträge ändern, hinzufügen und löschen**

- Zellen werden per **Doppelklick** bearbeitet. Enter übernimmt, Esc bricht ab.
- **Add KPI… / Add Measure…** legt einen neuen Eintrag an.
- **Delete selected** löscht die markierten Zeilen endgültig aus der CSV.
- **Undo** macht den letzten Schritt rückgängig.
- Änderungen werden sofort in den CSV-Dateien gespeichert. Die GUI prüft dabei die Eingaben,
  z. B. ob alle IDs einer Formel existieren.

**KPIs und Messgrößen ausblenden (Spalte `Use`)**

- Ein Klick auf das Kästchen in der Spalte **Use** schaltet einen Eintrag an oder aus. Ohne
  Haken erscheint die Zeile grau und wird beim nächsten Bauen des Graphen nicht benutzt.
- In der CSV wird die Zeile dabei nur mit `#` auskommentiert, nicht gelöscht. Ein erneuter
  Haken holt sie zurück.
- Anders als die Einstellungen aus Schritt 4, die nur die Anzeige betreffen, wird ein Eintrag
  ohne Haken auch **nicht mitberechnet**. Braucht ein anderer KPI ihn in seiner Formel, kann
  dieser KPI ebenfalls nicht mehr berechnet werden.

Mit **Build graph** wird der Graph anschließend direkt aus der GUI neu gebaut, um die Änderungen
zu sehen.

**Berechtigungen** werden oben in `Tools/kpi_catalogue_gui.py` über `AUTHOR = "..."` festgelegt:
`"Admin"` darf alles, `"User"` darf nur lesen und kommentieren. Mit einem eigenen Namen
(z. B. `"Alina"`) lassen sich eigene Einträge anlegen, bearbeiten, löschen und ausblenden.

### Schritt 6: Visualisierung

Nach dem Bauen öffnet sich der Graph `Output/kpi_model.html` im Browser:

![img_2.png](img_2.png)

**Was man sieht**

- Jeder **Knoten** ist eine Messgröße oder ein KPI an einem bestimmten Ort. Die Beschriftung
  zeigt den Namen und die Position in der Struktur, z. B. `Electricity consumption` an `C1-F1`.
- Der Graph wird von links nach rechts gelesen: Links stehen die Messwerte (wenn nicht ausgeblendet), rechts die daraus
  berechneten KPIs. Höhere Ebenen (Line, Factory, Company) liegen weiter rechts.
- Die **Knotenfarbe** zeigt die Dimension (siehe Legende). Je heller die Farbe, desto niedriger
  die Ebene: Ein Prozess ist heller als die Company.
- Die **Rahmenfarbe** zeigt den Zielstatus: grün = Ziel erreicht, rot = verfehlt,
  grau = kein Ziel.
- Die **Knotengröße** zeigt, wie viele Messwerte in den Knoten einfließen.
- Die **Pfeile** zeigen, welcher Knoten in welchen einfließt. Je **dicker** eine Kante, desto
  größer der Einfluss: Ist ein Kindknoten z. B. doppelt so groß wie ein anderer und ergeben
  beide zusammen den Elternknoten, ist seine Kante doppelt so dick.

**Was man machen kann**

- Fährt man mit der Maus über einen Knoten oder klickt ihn an, erscheinen weitere Details:
  Wert, Formel bzw. Summe, Ebene und gegebenenfalls das Ziel. Über einer
  Kante steht ihr Anteil am Elternknoten.
- Knoten lassen sich mit der Maus **verschieben**, falls sich Beschriftungen überlappen.
- Mit dem Mausrad wird **gezoomt**. Zieht man den Hintergrund, verschiebt sich die ganze
  Ansicht.

Verschobene Knoten werden nicht gespeichert. Beim nächsten Bauen steht alles wieder an seinem
Platz.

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
