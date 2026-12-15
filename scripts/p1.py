"""P1 Travel (affiliate via Partnerize): haalt de productfeeds op en koppelt hun voetbalwedstrijden aan onze thuiswedstrijden.

Uitkomst: p1.json in de hoofdmap, per feed ('nl' en 'com') een lijst met  "<club>|<datum>" -> {"dest": ..., "camref": ...}.
bouw_site.py zet daarmee op de wedstrijdpagina een blok 'Tickets via P1 Travel'. Een wedstrijd die niet in de feed staat, krijgt geen blok
(volgens de voorwaarden van P1 mogen uitgesloten wedstrijden niet worden gepromoot).

Instellingen (GitHub-secrets, in de workflow als omgevingsvariabelen):
  P1_FEED_NL   adres van de NL-feed (Partnerize > Content > Feed > Location)
  P1_FEED_COM  adres van de COM-feed (voor de Engelse site)
Zonder zo'n adres wordt die feed overgeslagen en blijft het oude p1.json staan."""
import csv
import datetime
import gzip
import io
import json
import os
import re
import sys
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

BASIS = Path(__file__).resolve().parent.parent
UIT = BASIS / "p1.json"
FEEDS = {"nl": "P1_FEED_NL", "com": "P1_FEED_COM"}
UA = "FootballTicketScout-update/1.0 (+https://footballticketscout.com)"

# Woorden die in de ene schrijfwijze wel en in de andere niet voorkomen ("Aston Villa FC" / "Aston Villa")
RUIS = {"fc", "cf", "ac", "as", "ssc", "rcd", "afc", "kaa", "rsc", "ogc", "sc", "us", "ss", "sl", "krc", "club", "de", "calcio", "tsg", "vfb", "vfl",
        "1", "04", "05", "1907", "1913", "1909", "osc", "cp"}
ALIAS = {"inter milan": "inter", "internazionale": "inter", "lazio roma": "lazio", "paris saint germain": "psg", "paris saint-germain": "psg",
         "olympique lyon": "lyon", "olympique lyonnais": "lyon", "olympique marseille": "marseille", "bayern munchen": "bayern",
         "borussia monchengladbach": "gladbach", "bayer 04 leverkusen": "leverkusen", "bayer leverkusen": "leverkusen",
         "borussia dortmund": "dortmund", "eintracht frankfurt": "frankfurt", "real madrid cf": "real madrid", "atletico madrid": "atletico",
         "manchester city": "man city", "manchester united": "man united", "tottenham hotspur": "tottenham", "brighton & hove albion": "brighton",
         "newcastle united": "newcastle", "nottingham forest": "forest", "west ham united": "west ham", "leeds united": "leeds",
         "afc bournemouth": "bournemouth", "bournemouth fc": "bournemouth", "lille osc": "lille", "venezia fc": "venezia", "torino fc": "torino",
         "acf fiorentina": "fiorentina", "rc deportivo": "deportivo", "athletic bilbao": "athletic", "athletic club": "athletic",
         "sporting cp": "sporting", "sl benfica": "benfica", "fc porto": "porto", "real sociedad": "sociedad", "real betis": "betis",
         "fc kopenhagen": "copenhagen", "fc copenhagen": "copenhagen", "psv eindhoven": "psv", "afc ajax": "ajax", "az alkmaar": "az"}


def schoon(naam):
    n = "".join(c for c in unicodedata.normalize("NFD", naam or "") if unicodedata.category(c) != "Mn").lower().replace(".", "").strip()
    n = re.sub(r"\s+", " ", n)
    if n in ALIAS:
        return ALIAS[n]
    delen = [d for d in re.split(r"[\s\-']+", n) if d and d not in RUIS]
    return " ".join(delen) or n


def zelfde(a, b):
    a, b = schoon(a), schoon(b)
    if not a or not b:
        return False
    return a == b or (len(a) >= 5 and len(b) >= 5 and (a in b or b in a))


def haal_bytes(adres):
    req = urllib.request.Request(adres, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    elif data[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(data))
        data = z.read(z.namelist()[0])
    return data


def lees_feed(data):
    """Lijst met producten (dicts met de kolomnamen van P1), uit XML of CSV."""
    kop = data[:200].lstrip()
    if kop.startswith(b"<"):
        wortel = ET.fromstring(data)
        return [{x.tag: (x.text or "") for x in i} for i in wortel]
    tekst = data.decode("utf-8-sig", errors="replace")
    scheiding = max([",", ";", "\t", "|"], key=lambda s: tekst[:2000].count(s))
    return list(csv.DictReader(io.StringIO(tekst), delimiter=scheiding))


def voetbal(producten):
    """Alleen voetbalwedstrijden met twee namen en een datum."""
    uit = []
    for p in producten:
        pad = (p.get("categoryPath", "") + " " + p.get("subcategories", "")).lower()
        if "football" not in pad or not p.get("home_team_name") or not p.get("away_team_name") or not p.get("date_start"):
            continue
        m = re.search(r"camref:([A-Za-z0-9]+)(?:/[^/]*)*?/destination:(\S+)$", p.get("productURL", ""))
        if not m:
            continue
        uit.append({"thuis": p["home_team_name"], "uit": p["away_team_name"], "datum": p["date_start"][:10], "camref": m.group(1), "dest": m.group(2)})
    return uit


def dagen_verschil(a, b):
    return abs((datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days)


def koppel(wedstrijden, clubs, items):
    """'<club>|<datum>' -> {'dest','camref'} voor onze komende thuiswedstrijden die P1 verkoopt."""
    vandaag = datetime.date.today().isoformat()
    uit = {}
    for w in wedstrijden:
        datum = w["aftrap"][:10]
        club = clubs.get(w["club"])
        if not club or datum < vandaag:
            continue
        for it in items:
            if dagen_verschil(it["datum"], datum) <= 1 and zelfde(it["thuis"], club["naam"]) and zelfde(it["uit"], w["tegen"]):
                uit[f"{w['club']}|{datum}"] = {"dest": it["dest"], "camref": it["camref"]}
                break
    return uit


def main():
    data = json.loads((BASIS / "data.json").read_text(encoding="utf-8"))
    try:
        oud = json.loads(UIT.read_text(encoding="utf-8")) if UIT.exists() else {}
    except (OSError, ValueError):
        oud = {}
    nieuw = dict(oud)
    for sleutel, env in FEEDS.items():
        adres = os.environ.get(env, "").strip().strip('"').strip("'")
        if not adres:
            print(f"[p1] {sleutel}: geen adres ingesteld ({env}); overgeslagen")
            continue
        try:
            items = voetbal(lees_feed(haal_bytes(adres)))
            res = koppel(data["WEDSTRIJDEN"], data["CLUBS"], items)
            if not items:
                raise ValueError("geen voetbalwedstrijden in de feed")
            nieuw[sleutel] = res
            print(f"[p1] {sleutel}: {len(items)} voetbalproducten in de feed, {len(res)} van onze thuiswedstrijden gekoppeld")
        except Exception as fout:  # noqa: BLE001
            print(f"[p1] WAARSCHUWING {sleutel}: feed ophalen mislukt ({str(fout).splitlines()[0][:150]}); oude koppeling blijft staan")
    if nieuw != oud:
        UIT.write_text(json.dumps(nieuw, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
        print("[p1] p1.json bijgewerkt")


if __name__ == "__main__":
    main()
