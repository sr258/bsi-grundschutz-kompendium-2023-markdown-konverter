# IT-Grundschutz-Kompendium 2023 → Markdown

Konverter, der das **IT-Grundschutz-Kompendium des BSI, Edition 2023** aus der offiziellen
DocBook-XML-Fassung in einen Satz sauberer Markdown-Dateien mit YAML-Frontmatter überführt.

Gedacht für alle, die das Kompendium durchsuchbar, versionierbar oder maschinell auswertbar
brauchen — in einem Wiki, in Obsidian, in einem statischen Site-Generator oder als Wissensbasis
für ein LLM beziehungsweise einen Agenten.

> **Dieses Repository enthält keine BSI-Inhalte.** Es enthält ausschließlich den Konverter.
> Die Quelldatei laden Sie selbst beim BSI herunter. Warum das so ist, steht unter
> [Rechtliches](#rechtliches).

---

## Was dabei herauskommt

Aus einer XML-Datei von rund 3 MB entstehen 119 Markdown-Dateien:

| Ausgabe | Anzahl |
| --- | --- |
| Rahmenkapitel (Vorwort, Neues, Basis, Schichtenmodell, Rollen, Glossar, Elementare Gefährdungen) | 7 |
| Bausteine | 111 |
| Index (`README.md`) | 1 |

Enthalten sind damit sämtliche 2.125 Anforderungen, 47 elementare Gefährdungen, 29 Rollen und
71 Glossareinträge.

Die Dateien liegen **flach in einem Verzeichnis**, damit Volltextsuche und Agenten-Werkzeuge
ohne Rekursion auskommen:

```
ausgabe/
├── README.md                                  Index, Bausteine nach Schicht gruppiert
├── 00_Vorwort.md
├── 01_Neues-im-IT-Grundschutz-Kompendium.md
├── 02_IT-Grundschutz-Basis-fuer-Informationssicherheit.md
├── 03_Schichtenmodell-und-Modellierung.md
├── 04_Rollen.md
├── 05_Glossar.md
├── 06_Elementare-Gefaehrdungen.md
├── ISMS.1_Sicherheitsmanagement.md
├── ORP.1_Organisation.md
├── …                                          insgesamt 111 Bausteine
└── _ressourcen/
    └── 03_Schichtenmodell-und-Modellierung/
        └── schichtenmodell.png                nur bei Angabe einer Bildquelle
```

### Überschriftenhierarchie

Anders als eine PDF-Konvertierung bildet der Konverter die Dokumentstruktur echt ab. Pro Datei
gibt es genau eine H1; Anforderungen sind durchgängig H4 und über ihre ID auffindbar:

```
#    XXX.1 Titel des Bausteins
##   3. Anforderungen
###  3.1 Basis-Anforderungen
#### XXX.1.A1 Titel der Anforderung (B) [Rollenbezeichnung]
```

Der Buchstabe in Klammern ist die Stufe — B für Basis, S für Standard, H für erhöhten
Schutzbedarf; in eckigen Klammern steht gegebenenfalls die vorrangig zuständige Rolle.
Ein `grep '^#### XXX\.1\.A'` liefert damit zuverlässig alle Anforderungen eines Bausteins.

### Frontmatter

Jeder Baustein trägt seine Metadaten maschinenlesbar im Kopf. Beispielhaft der Aufbau
(Werte hier schematisch):

```yaml
---
id: XXX.1
titel: Titel des Bausteins
typ: baustein
schicht: XXX
schicht_titel: Bezeichnung der Schicht
edition: "2023"
quelle: IT-Grundschutz-Kompendium, Edition 2023, Bundesamt für Sicherheit in der Informationstechnik
grundsaetzlich_zustaendig: Rollenbezeichnung
weitere_zustaendigkeiten:
  - Rollenbezeichnung
  - Rollenbezeichnung
anzahl_anforderungen: 17
anforderungen:
  basis: [XXX.1.A1, XXX.1.A2]
  standard: [XXX.1.A3]
  erhoehter_schutzbedarf: [XXX.1.A4]
---
```

Damit lassen sich Fragen wie „welche Bausteine liegen in der Verantwortung der Haustechnik"
beantworten, ohne einen einzigen Fließtext zu lesen.

Die Rahmenkapitel tragen je nach Inhalt zusätzlich `rollen`, `gefaehrdungen` oder
`anzahl_eintraege`.

---

## Verwendung

Voraussetzung ist Python 3.8 oder neuer. Abhängigkeiten gibt es keine, es wird ausschließlich
die Standardbibliothek verwendet.

**1. Quelldatei beim BSI holen**

```bash
python3 hole_quelle.py
```

Das Skript lädt die offizielle XML-Fassung von bsi.bund.de nach `XML_Kompendium_2023.xml`.
Alternativ laden Sie die Datei von Hand über die
[Downloadseite des BSI](https://www.bsi.bund.de/DE/Themen/Unternehmen-und-Organisationen/Standards-und-Zertifizierung/IT-Grundschutz/IT-Grundschutz-Kompendium/it-grundschutz-kompendium_node.html).

**2. Konvertieren**

```bash
python3 konvertiere_kompendium.py XML_Kompendium_2023.xml ausgabe/
```

**3. Optional: Abbildung einbetten**

Die XML enthält keine Bilder. Wer das Schichtenmodell-Diagramm im Kapitel
„Schichtenmodell und Modellierung" haben möchte, übergibt als drittes Argument ein Verzeichnis,
das die aus dem BSI-PDF extrahierten PNG-Dateien enthält:

```bash
python3 konvertiere_kompendium.py XML_Kompendium_2023.xml ausgabe/ pfad/zu/pdf-bildern/
```

Erwartet wird dort die Datei `IT_Grundschutz_Kompendium_Edition2023.pdf-0025-08.png`. Ohne
dieses Argument entsteht die Ausgabe rein textlich.

Der Lauf gibt eine Zusammenfassung aus und meldet Auffälligkeiten der Quelle:

```
Rahmenkapitel: 7
Bausteine:     111
Anforderungen: 2125
```

---

## Bekannter Fehler in der Quelle

Die XML-Ausgabe des BSI schreibt eine Anforderungs-ID falsch: `OPS.2.3A22` statt
`OPS.2.3.A22`. Im gedruckten Kompendium ist sie korrekt. Der Konverter zieht solche Fälle
gerade und protokolliert das beim Lauf. Wer die XML naiv auszählt, kommt deshalb auf 2.124
statt 2.125 Anforderungen.

---

## Neue Edition

Der Konverter wertet die Dokumentstruktur aus und ist nicht auf die Edition 2023 festgenagelt.
Für eine neue Edition genügt in der Regel ein erneuter Lauf mit der neuen XML. Prüfen Sie danach
die ausgegebenen Kennzahlen gegen das Original.

Hinweis: Das BSI entwickelt den IT-Grundschutz unter dem Namen **Grundschutz++** weiter und
veröffentlicht Inhalte inzwischen auch maschinenlesbar als OSCAL in der
[Stand-der-Technik-Bibliothek](https://github.com/BSI-Bund/Stand-der-Technik-Bibliothek).
Für neue Vorhaben lohnt ein Blick dorthin.

---

## Rechtliches

### Warum hier keine konvertierten Inhalte liegen

Das IT-Grundschutz-Kompendium ist urheberrechtlich geschützt. Nach den
[Nutzungsbedingungen des BSI](https://www.bsi.bund.de/DE/Service/Nutzungsbedingungen/Nutzungsbedingungen_node.html)
ist die nicht kommerzielle Nutzung zwar frei, eine „weitergehende, insbesondere kommerzielle
oder publizistische Verwendung" bedarf jedoch der vorherigen Zustimmung des BSI; das Verändern
von IT-Grundschutz-Inhalten ist ausdrücklich auf die „Umsetzung interner Sicherheitsmaßnahmen"
beschränkt, und eine Spiegelung von BSI-Inhalten erfordert schriftliche Zustimmung.

Ein Repository mit dem konvertierten Volltext wäre davon erfasst. Deshalb enthält dieses
Repository nur den Konverter — Sie erzeugen die Markdown-Fassung selbst aus der Originalquelle
und bleiben damit im Rahmen der gestatteten Nutzung.

Ob Sie die von Ihnen erzeugte Ausgabe Ihrerseits weitergeben dürfen, müssen Sie selbst prüfen.

### Verhältnis zum BSI

Dieses Projekt ist **kein Angebot des BSI** und steht in keiner Verbindung zum Bundesamt für
Sicherheit in der Informationstechnik. Es wird vom BSI weder unterstützt noch geprüft noch
freigegeben. Das BSI-Logo wird nicht verwendet.

**Maßgeblich ist immer das Original des BSI.** Die konvertierte Fassung ist ein Arbeitsmittel.
Verwenden Sie sie nicht als Nachweisgrundlage in Audits, Zertifizierungen oder
Compliance-Verfahren, ohne gegen das Original abzugleichen.

### Verhältnis zum Dienstherrn

Der Konverter ist im Rahmen der dienstlichen Tätigkeit des Autors am Staatsinstitut für
Schulqualität und Bildungsforschung (Bayern) entstanden. Die Nennung dient allein der Angabe
dieses Entstehungszusammenhangs.

**Die Veröffentlichung erfolgt privat und nicht im Namen des Staatsinstituts.** Das Werk ist
kein Angebot der Behörde. Sie tritt weder als Herausgeberin noch als Lizenzgeberin auf, hat
den Konverter nicht geprüft oder freigegeben und leistet dafür weder Pflege noch
Unterstützung. Richten Sie Anfragen zu diesem Projekt daher bitte nicht an das
Staatsinstitut, sondern nutzen Sie die Issues dieses Repositorys.

### Lizenz des Konverters

Der Konverter steht unter der **European Union Public Licence v. 1.2 (EUPL-1.2)**.

- Englische Fassung: [`LICENSE`](LICENSE)
- Deutsche Fassung: [`LIZENZ-DE.txt`](LIZENZ-DE.txt)

Alle von der Europäischen Kommission anerkannten Sprachfassungen sind gleichwertig; Sie können
sich auf die Sprachfassung Ihrer Wahl berufen. Die EUPL ist eine Copyleft-Lizenz: Wer den
Konverter oder eine Bearbeitung davon weitergibt, muss dies unter der EUPL oder einer
kompatiblen Lizenz tun und den Quellcode zugänglich machen.

Die Lizenz erstreckt sich ausschließlich auf den Konverter, nicht auf die damit verarbeiteten
BSI-Inhalte.

SPDX-Kennung: `EUPL-1.2`

### Gewährleistung und Haftung

Das Werk wird gemäß Artikel 7 der EUPL **„so, wie es ist"** und ohne jegliche Gewährleistung
zur Verfügung gestellt — insbesondere ohne Gewähr für Marktreife, Verwendbarkeit für einen
bestimmten Zweck, Mängelfreiheit, Richtigkeit oder Vollständigkeit der erzeugten Ausgabe.

Nach Artikel 8 der EUPL haftet der Lizenzgeber, außer in Fällen von Vorsatz oder der
Verursachung von Personenschäden, nicht für direkte oder indirekte, materielle oder
immaterielle Schäden irgendwelcher Art, die aus der Lizenz oder der Benutzung des Werks folgen,
namentlich nicht für Produktionsausfall, Computerfehler, Datenverlust oder wirtschaftliche
Schäden. Die Haftung nach dem Produkthaftungsgesetz bleibt unberührt.

Ergänzend gilt: Eine weitergehende Haftungsfreizeichnung ist nach deutschem Recht nicht
möglich. Die Haftung für Vorsatz (§ 276 Abs. 3 BGB) sowie für die Verletzung von Leben, Körper
und Gesundheit lässt sich nicht ausschließen.

---

## Beiträge

Fehlerberichte und Verbesserungen sind willkommen. Bitte reichen Sie **keine BSI-Inhalte** ein
— weder Ausschnitte des Kompendiums noch erzeugte Ausgabedateien. Mit einem Beitrag erklären
Sie sich einverstanden, dass dieser unter der EUPL-1.2 veröffentlicht wird.

---

## Urheberschaft

Copyright (c) 2026 Sebastian Rettig

Entstanden im Rahmen der dienstlichen Tätigkeit des Autors am Staatsinstitut für
Schulqualität und Bildungsforschung (Bayern); privat veröffentlicht und kein Angebot der
Behörde — siehe [Verhältnis zum Dienstherrn](#verhältnis-zum-dienstherrn).

Lizenziert unter der EUPL
