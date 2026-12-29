#!/usr/bin/env python3
"""Baut die deutsche humanizer-Fassung aus einem Klon von blader/humanizer.

Aufruf: python3 scripts/aktualisiere.py <pfad-zum-upstream-klon>

Uebernimmt SKILL.md und LICENSE aus dem Original und legt diese
Aenderungen darueber:
  1. Kopfzeile: deutsche description (mit deutschen Triggern), Version mit -de
  2. Nichts erfinden: Zusatz im Intro, Regel in Schritt 2 (ersetzt "add a
     specific detail"), unbelegte Zusaetze gelten in Schritt 3 als Fehler
Sonst bleibt der Text wortgleich. Nur Standardbibliothek, kein Netz.
"""
import json
import pathlib
import hashlib
import re
import subprocess
import sys

BESCHREIBUNG = (
    "Schreibt KI-klingenden ENGLISCHEN Text so um, dass er menschlich und nach dem Autor klingt, "
    "ohne den Inhalt zu verändern. Nutzen beim Überarbeiten oder Prüfen von Prosa auf "
    "AI-Tells: not-X-but-Y-Kontraste, dramatische Schluss-Sätze, erzwungene Dreier, "
    "Dashes überall, aufgeblähte Claims, Verkaufssprache, Standard-AI-Wörter, Deko-Fett, "
    "Chatbot-Reste. Trigger: 'humanizer', 'menschlicher machen', 'Text entschwurbeln', "
    "'klingt nach KI', 'klingt nach ChatGPT', 'AI-Tells entfernen', 'humanize', 'de-AI'. "
    "Deutsche Texte macht der Skill humanizer-de."
)
ZUSATZ = "Do not make anything up."
# Philly 29.12.2026: deutsche Texte gehen an humanizer-de (liegt in skill-spiegel, Paket philly-skills).
VERWEIS = ("**German text:** stop here and use the skill `humanizer-de` (`philly-skills:humanizer-de`) instead, if it is "
           "available. Everything below is for English prose.")
ANKER = "Keep what it says."
REGEL2 = ("Do not add a fact, name, number, date, quote, or citation unless it comes "
          "from the source or the user.")
ANKER2 = "If a sentence needs a detail you do not have"
MEINUNG = ("An opinion or reaction is allowed when the voice calls for one; a factual claim "
           "is not. Fiction is exempt because invented detail is the task.")
ALT3 = "Treat a lost or changed claim as an error"
NEU3 = "Treat an unsupported addition as an error, and a lost or changed claim as an error"

ROOT = pathlib.Path(__file__).resolve().parent.parent
ZIEL_SKILL = ROOT / "plugin" / "skills" / "humanizer" / "SKILL.md"
ZIEL_LIZENZ = ROOT / "plugin" / "LICENSE"
PLUGIN_JSON = ROOT / "plugin" / ".claude-plugin" / "plugin.json"
MARKETPLACE_JSON = ROOT / ".claude-plugin" / "marketplace.json"
UPSTREAM_TXT = ROOT / "UPSTREAM.txt"


def git(upstream: pathlib.Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(upstream), *args], text=True).strip()


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    upstream = pathlib.Path(sys.argv[1])
    quelle = (upstream / "SKILL.md").read_text(encoding="utf-8")
    sha = git(upstream, "rev-parse", "HEAD")
    datum = git(upstream, "log", "-1", "--format=%cs")

    m = re.match(r"^---\n(.*?)\n---\n(.*)$", quelle, re.S)
    if not m:
        sys.exit("FEHLER: SKILL.md im Original hat keinen Kopfbereich (--- ... ---).")
    kopf, rumpf = m.group(1), m.group(2)

    v = re.search(r'^\s*version:\s*"?([^"\n]+)"?\s*$', kopf, re.M)
    version = v.group(1).strip() if v else "0.0.0"

    hinweise = []

    # 1. Intro
    if ZUSATZ not in rumpf.split("\n## ", 1)[0]:
        if ANKER in rumpf:
            rumpf = rumpf.replace(ANKER, f"{ANKER} {ZUSATZ}", 1)
        else:
            # Intro umformuliert: Zusatz als eigenen Satz unter die erste Ueberschrift.
            rumpf = re.sub(r"^(# [^\n]*\n)", r"\1\n" + ZUSATZ + "\n", rumpf, count=1, flags=re.M)
            hinweise.append("Intro-Anker fehlt, Zusatz unter die Überschrift gesetzt.")

    rumpf, nv = re.subn(r"^(# [^\n]*\n)", lambda m: m.group(1) + "\n" + VERWEIS + "\n", rumpf, count=1, flags=re.M)
    if not nv:
        hinweise.append("Überschrift fehlt, Verweis auf humanizer-de nicht gesetzt.")

    # 2. Schritt "Draft the rewrite": nichts hinzuerfinden
    def schritt2(m: re.Match) -> str:
        zeile = m.group(0)
        saetze = re.split(r"(?<=\.) ", zeile)
        saetze = [s for s in saetze if not re.search(r"add (a|any) (specific )?detail", s, re.I)]
        zeile = " ".join(saetze)
        if REGEL2 not in zeile:
            if ANKER2 in zeile:
                zeile = zeile.replace(ANKER2, f"{REGEL2} {ANKER2}", 1)
            else:
                zeile = f"{zeile} {REGEL2}"
        if MEINUNG not in zeile:
            zeile = f"{zeile} {MEINUNG}"
        return zeile

    rumpf, n2 = re.subn(r"^2\. \*\*Draft the rewrite\.\*\*[^\n]*", schritt2, rumpf, count=1, flags=re.M)

    # 3. Schritt "Check the draft": Hinzugedichtetes ist ein Fehler
    def schritt3(m: re.Match) -> str:
        zeile = m.group(0)
        if "unsupported addition" in zeile:
            return zeile
        if ALT3 in zeile:
            return zeile.replace(ALT3, NEU3, 1)
        return f"{zeile} Treat an unsupported addition as an error."

    rumpf, n3 = re.subn(r"^3\. \*\*Check the draft\.\*\*[^\n]*", schritt3, rumpf, count=1, flags=re.M)

    if not (n2 and n3):
        # Schritte umbenannt: Regel als eigener Absatz hinter das Intro.
        rumpf = rumpf.replace("\n## ", f"\n{REGEL2} {MEINUNG}\n\n## ", 1)
        hinweise.append("Schritt 2/3 nicht gefunden, Nichts-erfinden-Regel hinter das Intro gesetzt.")
    for h in hinweise:
        print("HINWEIS:", h)

    if len(BESCHREIBUNG) > 1024 or "<" in BESCHREIBUNG or ">" in BESCHREIBUNG:
        sys.exit("FEHLER: description verletzt die Konto-Regeln (max. 1024 Zeichen, keine spitzen Klammern).")

    neuer_kopf = "\n".join([
        "---",
        "name: humanizer",
        "description: " + json.dumps(BESCHREIBUNG, ensure_ascii=False),
        "license: MIT",
        "metadata:",
        f'  version: "{version}-de"',
        f'  quelle: "blader/humanizer {sha[:7]} ({datum}); deutsche description; Zusatz \'Do not make anything up.\' im Intro"',
        "---",
        "",
    ])

    ZIEL_SKILL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL_SKILL.write_text(neuer_kopf + rumpf, encoding="utf-8")
    ZIEL_LIZENZ.write_text((upstream / "LICENSE").read_text(encoding="utf-8"), encoding="utf-8")

    plugin = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))
    # Kürzel der eigenen Zusätze: Ohne es zöge das Konto eine Änderung an ihnen nicht nach.
    eigen = hashlib.sha1((BESCHREIBUNG + VERWEIS + ZUSATZ).encode()).hexdigest()[:5]
    plugin["version"] = f"{version}-de.{sha[:7]}.e{eigen}"
    PLUGIN_JSON.write_text(json.dumps(plugin, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Das claude.ai-Konto liest neue Fassungen nur ein, wenn die Version auch im
    # Marketplace-Eintrag steht (wie bei impeccable und last30days). Ohne sie blieb
    # das Konto ab 28.11.2026 auf der ersten Fassung stehen.
    markt = json.loads(MARKETPLACE_JSON.read_text(encoding="utf-8"))
    for eintrag in markt.get("plugins", []):
        if eintrag.get("name") == "humanizer":
            eintrag["version"] = plugin["version"]
    MARKETPLACE_JSON.write_text(json.dumps(markt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    UPSTREAM_TXT.write_text(
        f"{sha}\n{datum}\n{version}\n" + "".join(f"HINWEIS: {h}\n" for h in hinweise),
        encoding="utf-8",
    )
    print(f"OK: humanizer {plugin['version']} gebaut.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
