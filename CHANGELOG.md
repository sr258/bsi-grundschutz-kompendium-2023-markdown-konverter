# Änderungsverlauf

Das Format orientiert sich an [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
die Versionierung an [Semantic Versioning](https://semver.org/lang/de/).

## [1.0.0] – 2026-08-27

### Hinzugefügt

- Konverter von der DocBook-XML des IT-Grundschutz-Kompendiums nach Markdown
  mit YAML-Frontmatter.
- Vollständige Abbildung der Dokumenthierarchie: eine H1 je Datei, nummerierte
  Kapitel und Unterkapitel, Anforderungen durchgängig als H4 mit ihrer ID.
- Frontmatter je Baustein mit ID, Schicht, Zuständigkeiten und nach Stufe
  getrennter Anforderungsliste.
- Frontmatter je Rahmenkapitel, bei Bedarf mit `rollen`, `gefaehrdungen`
  oder `anzahl_eintraege`.
- Erzeugung eines Index mit nach Schichten gruppierter Baustein-Übersicht.
- Umsetzung von Auszeichnungen, Verweisen, Listen und Tabellen aus DocBook.
- Auswertung des Glossar- und des Rollenkapitels, deren Einträge in der Quelle
  nur als Absatzpaare vorliegen.
- Optionales Einbetten des Schichtenmodell-Diagramms aus einer Bildquelle.
- `hole_quelle.py` zum Beziehen der Quelldatei beim BSI.

### Behoben

- Fehlerhafte Anforderungs-ID `OPS.2.3A22` aus der BSI-XML wird zu
  `OPS.2.3.A22` korrigiert und die Korrektur beim Lauf protokolliert.
