"""Italiaanse kaartverkoopberichten (Milan, Monza, Fiorentina, Roma, Atalanta, Cagliari).

Deze clubs zetten de verkoopfases in een nieuwsbericht in het Italiaans. Het bericht wordt gelezen en de
verkoopfases komen bij de juiste wedstrijd in de lijst (zonder fases of 'Verkoopinfo volgt'), op tegenstander
(en op datum, als het bericht die noemt)."""
import datetime
import os
import re
import unicodedata

from . import tekst as t

MAANDEN = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8,
           "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12}
MND = "|".join(MAANDEN)
DAG = r"(?:luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)"

# per club: naam in de titel ('Milan-Juventus'), nieuwsoverzicht + patroon voor berichtadressen, en bekende berichten
CLUBS = {
    "milan": {"thuis": "Milan", "start": "https://www.acmilan.com/it/news/articoli/ticketing",
              "patroon": r"/it/news/articoli/ticketing/\d{4}-\d{2}-\d{2}/[a-z0-9-]+$",
              "extra": ["https://www.acmilan.com/it/news/articoli/ticketing/2026-12-08/milan-juventus-una-sfida-infinita"]},
    "monza": {"thuis": "Monza", "start": "https://www.acmonza.com/it/news/",
              "patroon": r"/it/news/[a-z0-9-]*(?:biglietti|vendita)[a-z0-9-]*/?$",
              "extra": ["https://www.acmonza.com/it/news/monza-milan-2627-biglietti/"]},
    "acf-fiorentina": {"thuis": "Fiorentina", "start": "https://www.acffiorentina.com/news",
                       "patroon": r"/news/[a-z0-9-]*(?:biglietti|vendita)[a-z0-9-]*$",
                       "extra": ["https://www.acffiorentina.com/news/vendita-libera-biglietti-fiorentina-vs-lazio-231226"]},
    "roma": {"thuis": "Roma", "start": "https://www.asroma.com/it/notizie",
             "patroon": r"/it/notizie/\d+/[a-z0-9-]*(?:biglietti|vendita)[a-z0-9-]*$",
             "extra": ["https://www.asroma.com/it/notizie/76356/roma-lille-dal-10-dicembre-in-vendita-i-biglietti-per-la-sfida-dellolimpico"]},
    "atalanta": {"thuis": "Atalanta", "start": "https://www.atalanta.it/news",
                 "patroon": r"/news/[a-z0-9-]*biglietti[a-z0-9-]*$",
                 "extra": ["https://www.atalanta.it/news/atalanta-como-info-biglietti-serie-a-enilive-2026-27-md18"]},
    "cagliari": {"thuis": "Cagliari", "start": "https://cagliaricalcio.com/news/",
                 "patroon": r"/news/[a-z0-9-]*bigliett[a-z0-9-]*/?$",
                 "extra": ["https://cagliaricalcio.com/news/cagliari-genoa-i-biglietti-due-fasi-di-vendita/"]},
}

# regels/zinnen die niet over de gewone verkoop gaan
NEGEER = re.compile(r"ospiti|disabil|parcheggi|cambio\s+(?:nominativo|utilizzatore|supporto)|rivendita|accredit|ticket service|"
                    r"ticketing point|orari di apertura|biglietteria ovest|match\s*day|matchday|\btour\b|lounge|fast track|abbonament[oi] .{0,30}prelazione", re.I)
TIJD = re.compile(r"(?:\bore|\balle|\bdalle)\s+(?:ore\s+)?(\d{1,2})(?:[.:](\d{2}))?\b", re.I)
DATUM_TXT = re.compile(r"(?:" + DAG + r"\s+)?(\d{1,2})(?:º|°)?\s+(" + MND + r")(?:\s+(\d{4}))?", re.I)
DATUM_NUM = re.compile(r"(?:" + DAG + r"\s+)?(\d{1,2})/(\d{1,2})(?:/(\d{4}))?")


def zonder_accenten(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def _schoon(tekst):
    tekst = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", tekst)          # [tekst](adres) -> tekst
    tekst = re.sub(r"[ \t\xa0]+", " ", tekst)
    for stop in ("Articoli correlati", "Notizie correlate", "Più notizie", "Ultime notizie", "Related"):
        if stop in tekst:
            tekst = tekst.split(stop)[0]
    return tekst


def _jaar(dag, maand, nu=None):
    """Het jaar waarbij de datum het dichtst bij vandaag ligt (verkoopmomenten zijn hooguit een paar maanden oud of nieuw)."""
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


def _datums(eenheid):
    uit = []
    for m in DATUM_TXT.finditer(eenheid):
        uit.append((m.start(), int(m.group(1)), MAANDEN[m.group(2).lower()], m.group(3)))
    for m in DATUM_NUM.finditer(eenheid):
        if 1 <= int(m.group(2)) <= 12 and int(m.group(1)) <= 31:
            uit.append((m.start(), int(m.group(1)), int(m.group(2)), m.group(3)))
    return sorted(uit)


def _eerste_moment(eenheid):
    """Begin van een fase: de eerste datum in de eenheid met de tijd die er het dichtst bij staat."""
    datums = _datums(eenheid)
    tijden = [(m.start(), int(m.group(1)), int(m.group(2) or 0)) for m in TIJD.finditer(eenheid)]
    if not datums or not tijden:
        return None
    pos, d, mnd, jr = datums[0]
    tp, h, mi = min(tijden, key=lambda x: abs(x[0] - pos))
    if jr:
        dat = datetime.date(int(jr), mnd, d)
    else:
        dat = _jaar(d, mnd)
    if not dat or h > 23 or mi > 59:
        return None
    return f"{dat.year:04d}-{dat.month:02d}-{dat.day:02d}T{h:02d}:{mi:02d}"


def _groep(z):
    """(groep, label) voor een eenheid met een verkoopmoment, of None."""
    s = zonder_accenten(z)
    if "anticipata" in s:
        if "euro pack" in s:
            return "lid", "Vroege vrije verkoop (Euro Pack-houders)"
        if "intestatari di un biglietto" in s or "biglietto di" in s:
            return "lid", "Vroege vrije verkoop (kopers van een eerdere wedstrijd)"
        return "lid", "Vroege vrije verkoop"
    if re.search(r"vendita (?:libera|generale|aperta)", s):
        return "vrij", "Vrije verkoop"
    if "inviola premium card" in s:
        return "clubkaart", "InViola Premium Card-houders"
    if "milan club" in s:
        return "lid", "Milan Club-leden"
    if "islanders" in s:
        return "lid", "Islanders-leden"
    if "abbonat" in s:
        return "seizoen", "Seizoenkaarthouders"
    return None


def _eenheden(tekst):
    for regel in tekst.split("\n"):
        regel = regel.strip()
        if not regel:
            continue
        for zin in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])", regel):
            if zin.strip():
                yield zin.strip()


def _tegenstander(tekst, thuis):
    kop = tekst[:4000]
    m = re.search(r"(?im)\b" + re.escape(thuis) + r"\s*(?:[-–]|vs\.?|v)\s*([A-Za-zÀ-ÿ'’. ]{3,30}?)\s*(?::|,|\||\s[-–]\s|\s+(?:info|i biglietti|dal|biglietti|al via|una)\b|$)", kop)
    if not m:
        return None
    naam = m.group(1).strip(" .")
    return naam.title() if naam.isupper() else naam


def _aftrap(tekst):
    """Datum (en tijd) van de wedstrijd als het bericht die noemt; anders None."""
    kop = tekst[:3500]
    for zin in re.split(r"(?<=[.!?])\s+|\n", kop):
        if not re.search(r"giocher|in programma|si disputer|valida per|big match", zin, re.I):
            continue
        if re.search(r"vendita|bigliett", zin, re.I) and not re.search(r"giocher|si disputer", zin, re.I):
            continue
        datums = _datums(zin)
        if not datums:
            continue
        _, d, mnd, jr = datums[0]
        tm = TIJD.search(zin) or re.search(r"(?:in programma|inizio della partita|calcio d.inizio)[^.]{0,40}?\balle\s+(?:ore\s+)?(\d{1,2})(?:[.:](\d{2}))?", kop, re.I)
        dat = datetime.date(int(jr), mnd, d) if jr else _jaar(d, mnd)
        if not dat:
            continue
        if tm:
            return f"{dat.isoformat()}T{int(tm.group(1)):02d}:{int(tm.group(2) or 0):02d}"
        return dat.isoformat()
    m = re.search(r"in programma il\s+(\d{1,2})\s+(" + MND + r")(?:\s+(\d{4}))?\s+alle\s+(?:ore\s+)?(\d{1,2})[.:](\d{2})", kop, re.I)
    if m:
        dat = datetime.date(int(m.group(3)), MAANDEN[m.group(2).lower()], int(m.group(1))) if m.group(3) else _jaar(int(m.group(1)), MAANDEN[m.group(2).lower()])
        return f"{dat.isoformat()}T{int(m.group(4)):02d}:{m.group(5)}"
    return None


def parse_it_artikel(tekst, sleutel, bron=""):
    """Geeft {'tegen', 'aftrap' (of None), 'fases', 'nu', 'noot', 'bron'} of None."""
    cfg = CLUBS[sleutel]
    tekst = _schoon(tekst)
    tegen = _tegenstander(tekst, cfg["thuis"])
    if not tegen:
        return None
    fases, algemeen, gezien = [], [], set()
    for z in _eenheden(tekst):
        if NEGEER.search(z):
            continue
        mom = _eerste_moment(z)
        if not mom:
            continue
        g = _groep(z)
        if g:
            if (g[0], mom) not in gezien:
                gezien.add((g[0], mom))
                fases.append([g[0], mom, g[1]])
        elif re.search(r"\bvendita\b|\bin vendita\b|aprir[àa]|parte\b|prenderà il via", z, re.I):
            algemeen.append(mom)
    if not fases and algemeen:
        fases = [["vrij", min(algemeen), "Vrije verkoop"]]
    nu = False
    noot = ""
    if not fases and re.search(r"sono disponibili i biglietti|al via la vendita libera|[èe] aperta la vendita|in vendita", tekst[:3000], re.I):
        nu, noot = True, "Kaarten zijn te koop (startmoment niet vermeld)."
    if not fases and not nu:
        return None
    return {"tegen": tegen, "aftrap": _aftrap(tekst), "fases": sorted(fases, key=lambda f: f[1]), "nu": nu, "noot": noot, "bron": bron}


def _tokens(naam):
    return set(re.findall(r"[a-z0-9]+", zonder_accenten(naam))) - {"fc", "ac", "as", "ss", "us", "afc", "cfc", "calcio", "1907", "1913", "1926", "osc", "losc"}


def _zelfde(tegen_artikel, tegen_rij):
    a, b = _tokens(tegen_artikel), _tokens(tegen_rij)
    return bool(a) and (a <= b or b <= a)


def _dagen(a, b):
    return abs((datetime.date.fromisoformat(a[:10]) - datetime.date.fromisoformat(b[:10])).days)


def lees_artikelen(sleutel):
    """Berichten van de club: het nieuwsoverzicht en de bekende berichten. Fouten worden gemeld, niet opgegooid."""
    cfg = CLUBS[sleutel]
    uit, gezien = [], set()
    testmap = os.environ.get("ITALIE_TEST_MAP", "")
    if testmap:
        return [(b, tk) for b, tk in t.haal_paginas("", "", 0, os.path.join(testmap, sleutel))]
    try:
        for adres, tk in t.haal_paginas(cfg["start"], cfg["patroon"], 6, ""):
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


def verrijk_italie(wedstrijden, artikelen_per_club=None):
    """Rijen zonder fases krijgen de fases uit het Italiaanse bericht dat hun tegenstander noemt. Geeft het aantal verrijkte rijen."""
    nu = datetime.datetime.now(t.NL).date().isoformat()
    aantal = 0
    for sleutel in CLUBS:
        rijen = [w for w in wedstrijden if w["club"] == sleutel and not w.get("fases") and w["aftrap"][:10] >= nu]
        if not rijen:
            continue
        artikelen = artikelen_per_club[sleutel] if artikelen_per_club is not None else lees_artikelen(sleutel)
        gelezen = 0
        for adres, tekst in artikelen:
            res = parse_it_artikel(tekst, sleutel, adres)
            if not res:
                continue
            gelezen += 1
            kand = [w for w in rijen if not w.get("fases") and _zelfde(res["tegen"], w["tegen"])]
            if res["aftrap"]:
                kand = [w for w in kand if _dagen(w["aftrap"], res["aftrap"]) <= 1]
            kand = sorted(kand, key=lambda w: w["aftrap"])
            if not kand:
                continue
            w = kand[0]
            w["fases"], w["nu"], w["info"], w["noot"], w["bron"] = res["fases"], res["nu"], False, res["noot"], adres
            aantal += 1
            print(f"[{sleutel}] verkoopinfo uit nieuwsbericht: {w['tegen']} {w['aftrap'][:10]}")
        print(f"    info ({sleutel}): {len(artikelen)} bericht(en) gelezen, {gelezen} met verkoopinfo")
    return aantal
