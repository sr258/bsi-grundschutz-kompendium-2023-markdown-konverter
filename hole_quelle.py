#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# Copyright (c) 2026 Sebastian Rettig
# Der Konverter ist im Rahmen der dienstlichen Tätigkeit des Autors am
# Staatsinstitut für Schulqualität und Bildungsforschung (Bayern) entstanden.
# Die Veröffentlichung erfolgt privat und nicht im Namen des Staatsinstituts;
# das Werk ist kein Angebot der Behörde.
#
# Lizenziert unter der EUPL
#
# SPDX-License-Identifier: EUPL-1.2
#
"""
Lädt die offizielle DocBook-XML-Fassung des IT-Grundschutz-Kompendiums beim BSI
herunter. Dieses Repository enthält bewusst keine BSI-Inhalte; die Quelldatei
beziehen Sie damit unmittelbar von der Stelle, die sie herausgibt.

Aufruf:  python3 hole_quelle.py [zieldatei]
"""

import os
import sys
import urllib.request

URL = ("https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Grundschutz/"
       "IT-GS-Kompendium/XML_Kompendium_2023.xml?__blob=publicationFile&v=4")
STANDARDZIEL = "XML_Kompendium_2023.xml"
ERWARTETE_WURZEL = b"docbook.org/ns/docbook"


def main():
    ziel = sys.argv[1] if len(sys.argv) > 1 else STANDARDZIEL

    if os.path.exists(ziel):
        print(f"'{ziel}' ist bereits vorhanden. Zum erneuten Laden bitte löschen.")
        return 0

    print(f"Lade {URL}")
    anfrage = urllib.request.Request(
        URL, headers={"User-Agent": "it-grundschutz-markdown-konverter"})
    try:
        with urllib.request.urlopen(anfrage, timeout=120) as antwort:
            daten = antwort.read()
    except Exception as fehler:
        print(f"Download fehlgeschlagen: {fehler}", file=sys.stderr)
        print("Bitte laden Sie die Datei von Hand über die Downloadseite des BSI.",
              file=sys.stderr)
        return 1

    if ERWARTETE_WURZEL not in daten[:4000]:
        print("Die geladene Datei sieht nicht nach der erwarteten DocBook-XML aus. "
              "Bitte prüfen Sie die Downloadseite des BSI – die URL kann sich "
              "geändert haben.", file=sys.stderr)
        return 1

    with open(ziel, "wb") as datei:
        datei.write(daten)

    print(f"Gespeichert unter '{ziel}' ({len(daten):,} Bytes)".replace(",", "."))
    print()
    print("Hinweis: Der Inhalt dieser Datei ist urheberrechtlich geschützt.")
    print("Es gelten die Nutzungsbedingungen des BSI.")
    print("Weiter mit:  python3 konvertiere_kompendium.py " + ziel + " ausgabe/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
