"""Franse clubs: nieuwsberichten over de kaartverkoop (Lille, Monaco).

Zelfde opzet als italie.py en duits.py: een bericht vult bestaande wedstrijden aan. Bekerwedstrijden (Coupe de France) staan niet in de
wedstrijdlijst; daarvoor maakt het bericht de wedstrijd zelf aan."""
import datetime
import os
import re
import unicodedata

from . import tekst as t
from .tekstclubs import wedstrijd

MAANDEN = {"janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7, "août": 8, "aout": 8,
           "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12}
MND = "|".join(MAANDEN)
DAG = r"(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)"

CLUBS = {
    "lille": {"start": "https://www.losc.fr/actualites",
              "patroon": r"/actualites/\d{4}-\d{2}-\d{2}/[a-z0-9-]*(?:billetterie|ouverture|priorite|vente|abonnes)[a-z0-9-]*",
              "extra": ["https://www.losc.fr/actualites/2026-12-22/losc-estac-ouverture-de-la-billetterie-et-priorite-dachat-pour-les-abonnes"]},
    "monaco": {"start": "https://www.asmonaco.com/fr/news",
               "patroon": r"/fr/news/[a-z0-9-]*(?:billetterie|vente)[a-z0-9-]*",
               "extra": ["https://www.asmonaco.com/fr/news/vente-zones-reservees-acces-les-infos-billetterie-pour-le-derby-face-a-nice"]},
}
BREED = r"^https?://[^#?]*(?:billetterie|ticket|vente|abonn|priorit)[^#?]*$"
MAX_BERICHTEN = 12
# korte namen in de berichten -> naam zoals in onze lijst
ALIAS = {"estac": "Troyes", "ogc nice": "Nice", "ogcn": "Nice"}


def _kaal(naam):
    n = "".join(c for c in unicodedata.normalize("NFD", naam or "") if unicodedata.category(c) != "Mn").lower()
    return n


def _tokens(naam):
    return set(re.findall(r"[a-z0-9]+", _kaal(naam))) - {"fc", "ac", "as", "sc", "ogc", "rc", "es", "ac", "afc", "olympique", "losc", "sco", "us"}


def _zelfde(a, b):
    ta, tb = _tokens(ALIAS.get(_kaal(a).strip(), a)), _tokens(ALIAS.get(_kaal(b).strip(), b))
    return bool(ta) and bool(tb) and (ta <= tb or tb <= ta)


def _jaar_dichtbij(dag, maand, nu=None):
    nu = nu or datetime.datetime.now(t.NL).date()
    beste = None
    for j in (nu.year - 1, nu.year, nu.year + 1):
        try:
            d = datetime.date(j, maand, dag)
        except ValueError:
            continue
        if beste is None or abs((d - nu).days) < abs((beste - nu).days):
            beste = d
    return beste


def _schoon(tekst):
    tekst = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", tekst)
    return re.sub(r"[ \t\xa0\u202f]+", " ", tekst)


def _moment(d, uur, minuut):
    return f"{d.isoformat()}T{int(uur):02d}:{int(minuut or 0):02d}"


# ------------------------------------------------------------------ Lille (ticketberichten over Coupe de France en competitie)
LI_TITEL = re.compile(r"LOSC\s*[-–]\s*([A-Za-zÀ-ÿ' .]+?)\s*[:\n]", re.I)
LI_WEDSTRIJD = re.compile(r"programm[ée]e? le (?:" + DAG + r") (\d{1,2}) (" + MND + r") (\d{4}) [àa] (\d{1,2})h(\d{2})?", re.I)
LI_FASE = re.compile(r"^(?:" + DAG + r") (\d{1,2}) (" + MND + r") [àa] (\d{1,2})h(\d{2})? ?: ?(.+)$", re.I | re.M)


def parse_lille(tekst, bron=""):
    tekst = _schoon(tekst)
    w = LI_WEDSTRIJD.search(tekst)
    k = LI_TITEL.search(tekst)
    if not w or not k:
        return None
    tegen = ALIAS.get(_kaal(k.group(1)).strip(), k.group(1).strip().title())
    aftrap = f"{int(w.group(3)):04d}-{MAANDEN[w.group(2).lower()]:02d}-{int(w.group(1)):02d}T{int(w.group(4)):02d}:{int(w.group(5) or 0):02d}"
    fases = []
    for m in LI_FASE.finditer(tekst):
        d = _jaar_dichtbij(int(m.group(1)), MAANDEN[m.group(2).lower()], datetime.date.fromisoformat(aftrap[:10]) - datetime.timedelta(days=15))
        z = _kaal(m.group(5))
        if "abonnes" in z:
            f = ["seizoen", _moment(d, m.group(3), m.group(4)), "Seizoenkaarthouders"]
        elif "grand public" in z:
            f = ["vrij", _moment(d, m.group(3), m.group(4)), "Vrije verkoop"]
        else:
            continue
        if f not in fases:
            fases.append(f)
    if not fases:
        return None
    noot = ""
    if re.search(r"exclusivement en niveau 0", tekst, re.I):
        noot = "In de eerste verkoopfase zijn alleen plaatsen in niveau 0 beschikbaar."
    comp = "Coupe de France" if re.search(r"Coupe de France", tekst, re.I) else "Ligue 1"
    return {"tegen": tegen, "aftrap": aftrap, "comp": comp, "fases": sorted(fases, key=lambda f: f[1]), "noot": noot, "bron": bron}


# ------------------------------------------------------------------ Monaco (geen fases in het bericht, wel voorwaarden)
MO_REGEL = "Max. 4 tickets per bestelling. In de tribunes Honneurs, Secondes A, B, E en Pesages alleen voor abonnees en eerdere kopers."


def parse_monaco(tekst, bron=""):
    tekst = _schoon(tekst)
    k = re.search(r"AS Monaco (?:re[çc]oit(?: en effet)?|recevra) l[’']([A-Z][A-Za-z.]+(?: [A-Z][A-Za-z]+)?)", tekst)
    d = re.search(r"(?:sam\.|dim\.|ven\.|jeu\.|mer\.|mar\.|lun\.)\s*(\d{1,2}) (" + MND + r") (\d{4})", tekst, re.I)
    if not k or not d:
        return None
    if not (re.search(r"4 places maximum par commande", tekst, re.I) and re.search(r"uniquement pour les abonn", tekst, re.I)):
        return None
    aftrap = f"{int(d.group(3)):04d}-{MAANDEN[d.group(2).lower()]:02d}-{int(d.group(1)):02d}"
    tegen = ALIAS.get(_kaal(k.group(1)).strip(), k.group(1).strip())
    return {"tegen": tegen, "aftrap": aftrap, "comp": "Ligue 1", "fases": [], "noot": MO_REGEL, "bron": bron}


PARSERS = {"lille": parse_lille, "monaco": parse_monaco}


def lees_artikelen(sleutel):
    cfg = CLUBS[sleutel]
    testmap = os.environ.get("FRANKRIJK_TEST_MAP", "")
    if testmap:
        return t.haal_paginas("", "", 0, os.path.join(testmap, sleutel))
    uit, gezien = [], set()
    try:
        for adres, tk in t.haal_paginas(cfg["start"], "(?:" + cfg["patroon"] + ")|(?:" + BREED + ")", MAX_BERICHTEN, ""):
            uit.append((adres, tk))
            gezien.add(adres.rstrip("/"))
    except Exception as fout:  # noqa: BLE001
        print(f"    let op ({sleutel}): nieuwsoverzicht niet gelezen ({str(fout).splitlines()[0][:100]})")
    for adres in cfg["extra"]:
        if adres.rstrip("/") in gezien:
            continue
        try:
            uit.append((adres, t.haal_tekst(adres)))
        except Exception as fout:  # noqa: BLE001
            print(f"    let op ({sleutel}): bericht niet gelezen ({adres}): {str(fout).splitlines()[0][:100]}")
    return uit


def verrijk_frankrijk(wedstrijden, artikelen_per_club=None):
    nu = datetime.datetime.now(t.NL).date().isoformat()
    aantal = 0
    for sleutel in CLUBS:
        artikelen = artikelen_per_club[sleutel] if artikelen_per_club is not None else lees_artikelen(sleutel)
        gelezen = 0
        for adres, tekst in artikelen:
            res = PARSERS[sleutel](tekst, adres)
            if not res or res["aftrap"][:10] < nu:
                continue
            gelezen += 1
            rijen = [w for w in wedstrijden if w["club"] == sleutel and _zelfde(res["tegen"], w["tegen"])
                     and abs((datetime.date.fromisoformat(w["aftrap"][:10]) - datetime.date.fromisoformat(res["aftrap"][:10])).days) <= 1]
            if not rijen:
                if sleutel == "lille" and res["comp"] != "Ligue 1":   # bekerwedstrijd: staat niet in de lijst, dus maken we hem aan
                    w = wedstrijd(sleutel, res["tegen"], res["comp"], res["aftrap"], fases=res["fases"], noot=res["noot"], bron=adres)
                    w["fx"] = False
                    wedstrijden.append(w)
                    aantal += 1
                    print(f"[{sleutel}] wedstrijd uit nieuwsbericht toegevoegd: {res['tegen']} {res['aftrap'][:10]} ({res['comp']})")
                continue
            w = rijen[0]
            if res["fases"]:
                if w.get("fases"):
                    continue
                w["fases"], w["nu"], w["info"], w["noot"], w["bron"] = res["fases"], False, False, res["noot"], adres
            elif sleutel == "monaco" and w.get("nu") and not w.get("fases"):
                w["noot"] = res["noot"]
            else:
                continue
            aantal += 1
            print(f"[{sleutel}] verkoopinfo uit nieuwsbericht: {w['tegen']} {w['aftrap'][:10]}")
        print(f"    info ({sleutel}): {len(artikelen)} bericht(en) gelezen, {gelezen} met verkoopinfo")
    return aantal
