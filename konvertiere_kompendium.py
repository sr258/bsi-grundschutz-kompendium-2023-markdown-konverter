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
# Dieses Programm verarbeitet Inhalte des Bundesamts für Sicherheit in der
# Informationstechnik. Es ist kein Angebot des BSI und steht in keiner
# Verbindung zu ihm. Maßgeblich ist stets das Original des BSI.
#
"""
Konvertiert das IT-Grundschutz-Kompendium (DocBook-XML des BSI) in eine flache
Sammlung sauberer Markdown-Dateien mit YAML-Frontmatter.

Ergebnisstruktur:
    <ziel>/
        README.md                       Index aller Dateien
        00_Vorwort.md ... 06_*.md       Rahmenkapitel
        ISMS.1_Sicherheitsmanagement.md
        ORP.1_Organisation.md           ... 111 Bausteine
        _ressourcen/<dokument>/*.png    Abbildungen

Aufruf:  python3 konvertiere_kompendium.py <xml-datei> <zielordner> [<bildquelle>]
"""

import os
import re
import sys
import shutil
import unicodedata
import xml.etree.ElementTree as ET

NS = "http://docbook.org/ns/docbook"
XLINK = "{http://www.w3.org/1999/xlink}href"
D = "{%s}" % NS

EDITION = "2023"
QUELLE = "IT-Grundschutz-Kompendium, Edition 2023, Bundesamt für Sicherheit in der Informationstechnik"

BAUSTEIN_ID = re.compile(r"^((?:ISMS|ORP|CON|OPS|DER|APP|SYS|IND|NET|INF)(?:\.\d+)+)\s+(.*)$")
ANFORDERUNG = re.compile(r"^([A-Z][A-Z.\d]*\.A\d+)\s+(.*?)\s*\(([BSH])\)\s*(?:\[(.*)\])?\s*$")
SCHICHT_KAPITEL = re.compile(r"^(ISMS|ORP|CON|OPS|DER|APP|SYS|IND|NET|INF)\s+(.*)$")

STUFE_NAME = {"B": "Basis", "S": "Standard", "H": "erhöhter Schutzbedarf"}
GRUPPE_KEY = {
    "Basis-Anforderungen": "basis",
    "Basis-Anforderung": "basis",
    "Standard-Anforderungen": "standard",
    "Anforderungen bei erhöhtem Schutzbedarf": "erhoehter_schutzbedarf",
}


# --------------------------------------------------------------------------
# Hilfsfunktionen
# --------------------------------------------------------------------------

def tag(el):
    return el.tag.replace(D, "") if isinstance(el.tag, str) else ""


# Die XML-Ausgabe des BSI enthaelt eine fehlerhafte Anforderungs-ID:
# "OPS.2.3A22" statt "OPS.2.3.A22" (im gedruckten Kompendium korrekt).
# Solche Faelle werden beim Einlesen stillschweigend geradegezogen und protokolliert.
ID_LUECKE = re.compile(r"\b((?:ISMS|ORP|CON|OPS|DER|APP|SYS|IND|NET|INF)(?:\.\d+)+)(A\d+)\b")
KORREKTUREN = []


def titel_von(el):
    t = el.find(D + "title")
    if t is None:
        return ""
    roh = norm(inline(t))
    fix = ID_LUECKE.sub(r"\1.\2", roh)
    if fix != roh:
        KORREKTUREN.append((roh, fix))
    return fix


def norm(s):
    """Whitespace vereinheitlichen, aber Markdown-Marker nicht beschaedigen."""
    s = s.replace(" ", " ").replace("​", "")
    s = re.sub(r"[ \t\r\f\v\n]+", " ", s)
    return s.strip()


def escape_md(s):
    """Zeichen entschaerfen, die Markdown unbeabsichtigt interpretiert."""
    return s.replace("|", "\\|")


def slug(s):
    """Dateinamenfreundlicher Bezeichner, Umlaute ausgeschrieben."""
    ers = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}
    for a, b in ers.items():
        s = s.replace(a, b)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")
    return s


def yaml_str(s):
    """Skalaren Wert sicher als YAML ausgeben – nur quoten, wenn noetig."""
    s = str(s)
    braucht_quotes = (
        s == ""
        or s.strip() != s
        or s[0] in "-?:,[]{}#&*!|>'\"%@`"
        or ": " in s
        or " #" in s
        or s.lower() in ("true", "false", "null", "yes", "no", "on", "off", "~")
        or re.fullmatch(r"[-+]?\d+(\.\d+)?([eE][-+]?\d+)?", s) is not None
    )
    if braucht_quotes:
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


# --------------------------------------------------------------------------
# Inline-Ebene
# --------------------------------------------------------------------------

def inline(el):
    """Inhalt eines Elements als Markdown-Inline-Text."""
    out = [el.text or ""]
    for kind in el:
        t = tag(kind)
        inner = inline(kind)
        if t == "emphasis":
            role = (kind.get("role") or "").lower()
            stripped = inner.strip()
            if not stripped:
                out.append(inner)
            elif role == "italics":
                pre = inner[: len(inner) - len(inner.lstrip())]
                post = inner[len(inner.rstrip()):]
                out.append(pre + "*" + stripped + "*" + post)
            elif role == "strong":
                pre = inner[: len(inner) - len(inner.lstrip())]
                post = inner[len(inner.rstrip()):]
                out.append(pre + "**" + stripped + "**" + post)
            else:
                # role="color:#000000" u. a. ist reine Druckformatierung
                out.append(inner)
        elif t == "link":
            href = kind.get(XLINK) or ""
            text = inner.strip()
            if not href:
                out.append(inner)
            elif not text or text == href:
                out.append("<" + href + ">")
            else:
                out.append("[" + text + "](" + href + ")")
        elif t == "email":
            addr = inner.strip()
            out.append("[" + addr + "](mailto:" + addr + ")")
        elif t == "title":
            continue  # separat behandelt
        else:
            out.append(inner)
        out.append(kind.tail or "")
    return "".join(out)


# --------------------------------------------------------------------------
# Block-Ebene
# --------------------------------------------------------------------------

def liste(el, geordnet, tiefe=0):
    zeilen = []
    einzug = "  " * tiefe
    for i, li in enumerate(el.findall(D + "listitem"), 1):
        marker = f"{i}. " if geordnet else "- "
        erst = True
        for kind in li:
            t = tag(kind)
            if t in ("para", "simpara"):
                txt = norm(inline(kind))
                if not txt:
                    continue
                if erst:
                    zeilen.append(einzug + marker + txt)
                    erst = False
                else:
                    zeilen.append(einzug + "  " + txt)
            elif t in ("itemizedlist", "orderedlist"):
                zeilen.extend(liste(kind, t == "orderedlist", tiefe + 1))
        if erst:
            zeilen.append(einzug + marker.rstrip())
    return zeilen


def zelle(td):
    teile = []
    for kind in td:
        if tag(kind) in ("para", "simpara"):
            txt = norm(inline(kind))
            if txt:
                teile.append(txt)
        elif tag(kind) in ("itemizedlist", "orderedlist"):
            teile.extend(norm(inline(li)) for li in kind.findall(D + "listitem"))
    if not teile:
        teile = [norm(inline(td))]
    return escape_md(" <br> ".join(t for t in teile if t))


def tabelle(el):
    kopf, koerper = [], []
    thead = el.find(D + "thead")
    if thead is not None:
        for tr in thead.findall(D + "tr"):
            kopf = [zelle(td) for td in tr.findall(D + "td")]
            break
    tbody = el.find(D + "tbody")
    quelle = tbody if tbody is not None else el
    for tr in quelle.findall(D + "tr"):
        koerper.append([zelle(td) for td in tr.findall(D + "td")])
    if not kopf and koerper:
        kopf, koerper = koerper[0], koerper[1:]
    if not kopf:
        return []
    breite = max([len(kopf)] + [len(r) for r in koerper])
    kopf += [""] * (breite - len(kopf))
    zeilen = ["| " + " | ".join(kopf) + " |",
              "|" + "|".join([" --- "] * breite) + "|"]
    for r in koerper:
        r = r + [""] * (breite - len(r))
        zeilen.append("| " + " | ".join(r) + " |")
    return zeilen


def bloecke(el, ueberspringe_titel=True):
    """Direkte Kindelemente (ohne section) als Markdown-Bloecke."""
    aus = []
    for kind in el:
        t = tag(kind)
        if t == "title" and ueberspringe_titel:
            continue
        if t in ("para", "simpara"):
            txt = norm(inline(kind))
            if txt:
                aus.append(txt)
        elif t == "itemizedlist":
            aus.append("\n".join(liste(kind, False)))
        elif t == "orderedlist":
            aus.append("\n".join(liste(kind, True)))
        elif t == "informaltable":
            tab = tabelle(kind)
            if tab:
                aus.append("\n".join(tab))
        elif t == "section":
            continue
        else:
            txt = norm(inline(kind))
            if txt:
                aus.append(txt)
    return [b for b in aus if b.strip()]


# --------------------------------------------------------------------------
# Glossar- und Rollenkapitel: para-Paare in Definitionen umsetzen
# --------------------------------------------------------------------------

def ist_begriff(p):
    """<para><emphasis role='strong'>Begriff</emphasis></para> ohne weiteren Text."""
    if tag(p) != "para":
        return False
    kinder = list(p)
    if len(kinder) != 1 or tag(kinder[0]) != "emphasis":
        return False
    if (kinder[0].get("role") or "").lower() != "strong":
        return False
    if (p.text or "").strip() or (kinder[0].tail or "").strip():
        return False
    return bool(norm(inline(kinder[0])))


def definitionskapitel(ch, ebene=2):
    aus, begriffe = [], []
    for kind in ch:
        t = tag(kind)
        if t == "title":
            continue
        if ist_begriff(kind):
            # Inhalt der Auszeichnung ohne die Fettschrift-Marker uebernehmen
            begriff = norm(inline(list(kind)[0]))
            begriffe.append(begriff)
            aus.append("#" * ebene + " " + begriff)
        elif t in ("para", "simpara"):
            txt = norm(inline(kind))
            if txt:
                aus.append(txt)
        elif t == "itemizedlist":
            aus.append("\n".join(liste(kind, False)))
        elif t == "orderedlist":
            aus.append("\n".join(liste(kind, True)))
        elif t == "informaltable":
            tab = tabelle(kind)
            if tab:
                aus.append("\n".join(tab))
    return aus, begriffe


# --------------------------------------------------------------------------
# Bausteine
# --------------------------------------------------------------------------

def zustaendigkeiten(anf_sec):
    """Rollentabelle eines Bausteins auslesen."""
    haupt, weitere = "", []
    for t in anf_sec.iter(D + "informaltable"):
        for tr in t.iter(D + "tr"):
            tds = tr.findall(D + "td")
            if len(tds) < 2:
                continue
            links = norm(inline(tds[0])).rstrip(":")
            rechts = norm(inline(tds[1]))
            if links.lower().startswith("grundsätzlich zuständig"):
                haupt = rechts
            elif links.lower().startswith("weitere zuständigkeiten"):
                weitere = [x.strip() for x in rechts.split(",") if x.strip()]
        break
    return haupt, weitere


def baustein_markdown(sec, bid, btitel, schicht, schicht_titel):
    anforderungen = {"basis": [], "standard": [], "erhoehter_schutzbedarf": []}
    haupt, weitere = "", []
    koerper = []

    for i, kap in enumerate(sec.findall(D + "section"), 1):
        ktitel = titel_von(kap)
        # Quelle enthaelt vereinzelt schon eine Nummer ("2 Weiterführende Informationen")
        ktitel = re.sub(r"^\d+[.)]?\s+", "", ktitel)
        koerper.append(f"## {i}. {ktitel}")
        koerper.extend(bloecke(kap))

        if ktitel.startswith("Anforderungen"):
            haupt, weitere = zustaendigkeiten(kap)

        for j, unter in enumerate(kap.findall(D + "section"), 1):
            utitel = titel_von(unter)
            m = ANFORDERUNG.match(utitel)
            if m:
                aid, atext, stufe, rollen = m.group(1), m.group(2), m.group(3), m.group(4)
                gruppe = GRUPPE_KEY.get(re.sub(r"^\d+[.)]?\s+", "", titel_von(kap)), None)
                schluessel = {"B": "basis", "S": "standard", "H": "erhoehter_schutzbedarf"}[stufe]
                anforderungen[schluessel].append(aid)
                kopf = f"#### {aid} {atext} ({stufe})"
                if rollen:
                    kopf += f" [{rollen}]"
                koerper.append(kopf)
                koerper.extend(bloecke(unter))
            else:
                koerper.append(f"### {i}.{j} {utitel}")
                koerper.extend(bloecke(unter))
                for k, tief in enumerate(unter.findall(D + "section"), 1):
                    ttitel = titel_von(tief)
                    mt = ANFORDERUNG.match(ttitel)
                    if mt:
                        aid, atext, stufe, rollen = mt.group(1), mt.group(2), mt.group(3), mt.group(4)
                        schluessel = {"B": "basis", "S": "standard", "H": "erhoehter_schutzbedarf"}[stufe]
                        anforderungen[schluessel].append(aid)
                        kopf = f"#### {aid} {atext} ({stufe})"
                        if rollen:
                            kopf += f" [{rollen}]"
                        koerper.append(kopf)
                    else:
                        koerper.append(f"#### {i}.{j}.{k} {ttitel}")
                    koerper.extend(bloecke(tief))

    anzahl = sum(len(v) for v in anforderungen.values())
    fm = ["---",
          f"id: {yaml_str(bid)}",
          f"titel: {yaml_str(btitel)}",
          "typ: baustein",
          f"schicht: {yaml_str(schicht)}",
          f"schicht_titel: {yaml_str(schicht_titel)}",
          f"edition: {yaml_str(EDITION)}",
          f"quelle: {yaml_str(QUELLE)}"]
    fm.append(f"grundsaetzlich_zustaendig: {yaml_str(haupt)}" if haupt
              else "grundsaetzlich_zustaendig: null")
    if weitere:
        fm.append("weitere_zustaendigkeiten:")
        fm.extend(f"  - {yaml_str(w)}" for w in weitere)
    else:
        fm.append("weitere_zustaendigkeiten: []")
    fm.append(f"anzahl_anforderungen: {anzahl}")
    fm.append("anforderungen:")
    for k in ("basis", "standard", "erhoehter_schutzbedarf"):
        if anforderungen[k]:
            fm.append(f"  {k}: [" + ", ".join(anforderungen[k]) + "]")
        else:
            fm.append(f"  {k}: []")
    fm.append("---")

    text = "\n".join(fm) + "\n\n" + f"# {bid} {btitel}\n\n" + "\n\n".join(koerper) + "\n"
    return text, anforderungen, anzahl, haupt, weitere


# --------------------------------------------------------------------------
# Hauptlauf
# --------------------------------------------------------------------------

def main():
    xml_pfad = sys.argv[1]
    ziel = sys.argv[2]
    bildquelle = sys.argv[3] if len(sys.argv) > 3 else None

    roh = open(xml_pfad, encoding="utf-8").read()
    # <?linebreak?> ist ein Zeilenumbruch, kein Wortbestandteil
    roh = roh.replace("<?linebreak?>", "\n")
    wurzel = ET.fromstring(roh)

    os.makedirs(ziel, exist_ok=True)
    res = os.path.join(ziel, "_ressourcen")
    os.makedirs(res, exist_ok=True)

    rahmen, bausteine = [], []
    kapitel = wurzel.findall(D + "chapter")

    rahmen_nr = 0
    for ch in kapitel:
        ktitel = titel_von(ch)
        ms = SCHICHT_KAPITEL.match(ktitel)
        hat_bausteine = any(BAUSTEIN_ID.match(titel_von(s)) for s in ch.findall(D + "section"))

        # ---------------- Baustein-Kapitel ----------------
        if ms and hat_bausteine:
            schicht, schicht_titel = ms.group(1), ms.group(2)
            for sec in ch.findall(D + "section"):
                mb = BAUSTEIN_ID.match(titel_von(sec))
                if not mb:
                    continue
                bid, btitel = mb.group(1), mb.group(2)
                text, anf, anzahl, haupt, weitere = baustein_markdown(
                    sec, bid, btitel, schicht, schicht_titel)
                name = f"{bid}_{slug(btitel)}.md"
                open(os.path.join(ziel, name), "w", encoding="utf-8").write(text)
                bausteine.append(dict(id=bid, titel=btitel, schicht=schicht,
                                      schicht_titel=schicht_titel, datei=name,
                                      anzahl=anzahl, zustaendig=haupt))
            continue

        # ---------------- Rahmenkapitel ----------------
        dateiname = f"{rahmen_nr:02d}_{slug(ktitel)}.md"
        extra_fm, koerper, eintraege = [], [], []

        if ktitel in ("Glossar", "Rollen"):
            koerper, begriffe = definitionskapitel(ch, ebene=2)
            eintraege = begriffe
            extra_fm.append(f"anzahl_eintraege: {len(begriffe)}")
            if ktitel == "Rollen":
                extra_fm.append("rollen:")
                extra_fm.extend(f"  - {yaml_str(b)}" for b in begriffe)
        else:
            koerper.extend(bloecke(ch))
            gefaehrdungen = []
            for i, sec in enumerate(ch.findall(D + "section"), 1):
                stitel = titel_von(sec)
                mg = re.match(r"^(G\s*0\.\d+)\s+(.*)$", stitel)
                if mg:
                    gid = mg.group(1).replace("G ", "G ").strip()
                    gefaehrdungen.append(gid)
                    koerper.append(f"## {stitel}")
                else:
                    koerper.append(f"## {i}. {stitel}")
                koerper.extend(bloecke(sec))
                for j, unter in enumerate(sec.findall(D + "section"), 1):
                    koerper.append(f"### {i}.{j} {titel_von(unter)}")
                    koerper.extend(bloecke(unter))
            if gefaehrdungen:
                extra_fm.append(f"anzahl_gefaehrdungen: {len(gefaehrdungen)}")
                extra_fm.append("gefaehrdungen: [" + ", ".join(
                    '"%s"' % g for g in gefaehrdungen) + "]")

        # Schichtenmodell-Abbildung einbetten
        if ktitel.startswith("Schichtenmodell") and bildquelle:
            unterordner = os.path.join(res, dateiname[:-3])
            os.makedirs(unterordner, exist_ok=True)
            quelle_png = os.path.join(
                bildquelle, "IT_Grundschutz_Kompendium_Edition2023.pdf-0025-08.png")
            if os.path.exists(quelle_png):
                shutil.copy(quelle_png, os.path.join(unterordner, "schichtenmodell.png"))
                bildmd = (f"![Schichtenmodell des IT-Grundschutz-Kompendiums]"
                          f"(_ressourcen/{dateiname[:-3]}/schichtenmodell.png)\n\n"
                          f"*Abbildung: Schichtenmodell des IT-Grundschutz-Kompendiums.*")
                # nach dem einleitenden Text, vor der ersten H2 einfuegen
                pos = next((i for i, b in enumerate(koerper) if b.startswith("## ")), len(koerper))
                koerper.insert(pos, bildmd)

        fm = ["---",
              f"titel: {yaml_str(ktitel)}",
              "typ: rahmenkapitel",
              f"kapitel: {rahmen_nr}",
              f"edition: {yaml_str(EDITION)}",
              f"quelle: {yaml_str(QUELLE)}"] + extra_fm + ["---"]
        text = "\n".join(fm) + "\n\n" + f"# {ktitel}\n\n" + "\n\n".join(koerper) + "\n"
        open(os.path.join(ziel, dateiname), "w", encoding="utf-8").write(text)
        rahmen.append(dict(titel=ktitel, datei=dateiname, nr=rahmen_nr))
        rahmen_nr += 1

    # ---------------- Index ----------------
    z = ["---", "titel: IT-Grundschutz-Kompendium Edition 2023 – Index",
         "typ: index", f"edition: {yaml_str(EDITION)}",
         f"quelle: {yaml_str(QUELLE)}",
         f"anzahl_bausteine: {len(bausteine)}", "---", "",
         "# IT-Grundschutz-Kompendium Edition 2023", "",
         "Vollständige Markdown-Fassung, erzeugt aus dem DocBook-XML des BSI. "
         "Alle Dokumente liegen flach in diesem Ordner; Abbildungen unter `_ressourcen/`.",
         "", "## Rahmenkapitel", ""]
    for r in rahmen:
        z.append(f"- [{r['titel']}]({r['datei']})")
    z += ["", "## Bausteine", ""]
    reihenfolge, gesehen = [], set()
    for b in bausteine:
        if b["schicht"] not in gesehen:
            gesehen.add(b["schicht"])
            reihenfolge.append((b["schicht"], b["schicht_titel"]))
    for schicht, stitel in reihenfolge:
        z += [f"### {schicht} – {stitel}", "",
              "| Baustein | Titel | Anforderungen | Grundsätzlich zuständig |",
              "| --- | --- | --- | --- |"]
        for b in bausteine:
            if b["schicht"] != schicht:
                continue
            z.append(f"| [{b['id']}]({b['datei']}) | {b['titel']} | "
                     f"{b['anzahl']} | {b['zustaendig'] or '–'} |")
        z.append("")
    open(os.path.join(ziel, "README.md"), "w", encoding="utf-8").write("\n".join(z) + "\n")

    print(f"Rahmenkapitel: {len(rahmen)}")
    print(f"Bausteine:     {len(bausteine)}")
    print(f"Anforderungen: {sum(b['anzahl'] for b in bausteine)}")
    if KORREKTUREN:
        print(f"Korrigierte IDs aus der Quelle ({len(KORREKTUREN)}):")
        for alt, neu in sorted(set(KORREKTUREN)):
            print(f"  {alt[:60]}  ->  {neu[:60]}")


if __name__ == "__main__":
    main()
