"""Leesprogramma's voor Venezia en Parma (Serie A).

- Venezia: een overzichtspagina met alle thuiswedstrijden en per wedstrijd een nieuwsbericht met drie verkoopfases.
- Parma: de ticketpagina toont per wedstrijd de verkoopfases met datum en tijd.
Italiaanse tijd is gelijk aan Nederlandse tijd.
"""
import os
import re
from datetime import datetime
from types import SimpleNamespace

from . import tekst as t
from .tekstclubs import wedstrijd

MAANDEN_IT = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8,
              "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12}
MAANDEN_EN_LANG = {"january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "august": 8,
                   "september": 9, "october": 10, "november": 11, "december": 12}
MAAND_ENGELS = {**t.MAANDEN_EN, **MAANDEN_EN_LANG}
NOOT_INFO = "Verkoopmomenten nog niet bekendgemaakt."


def toekomst(aftrap):
    return datetime.fromisoformat(aftrap).date() >= datetime.now(t.NL).date()


def maand_en(woord):
    w = woord.strip().lower()
    return MAANDEN_EN_LANG.get(w) or t.MAANDEN_EN.get(w[:3])


def uur24(u, m, ap=None):
    h = int(u)
    if ap:
        h = h % 12 + (12 if ap.lower() == "pm" else 0)
    return h, int(m or 0)


def fase_moment(dag, mnd, h, mi, aftrap_dt):
    """Verkoopmoment (Nederlandse tijd) in het jaar waarin het voor de aftrap valt."""
    d = t.jaar_voor(int(dag), mnd, h, mi, aftrap_dt, t.NL)
    return t.tekst_fmt(d) if d else None


def aftrap_dt(aftrap):
    if len(aftrap) > 10:
        return datetime.fromisoformat(aftrap).replace(tzinfo=t.NL)
    return datetime.fromisoformat(aftrap + "T23:59").replace(tzinfo=t.NL)


# ---------------------------------------------------------------- Venezia
VE_RIJ = re.compile(r"VENEZIA\s*\n\s*([A-Z][A-Z .'’-]+?)\s*\n\s*(SERIE A|COPPA ITALIA)\s*\n\s*\w{3},\s*(\d{1,2})\s+([A-Za-z]+)\s*\|\s*(?:(\d{1,2}):(\d{2})|TBD)")
VE_TITEL = re.compile(r"TICKET SALES FOR VENEZIA\s*[-–]\s*([A-Z][A-Z .'’-]+?)\s*\n", re.I)
VE_FASE = re.compile(r"PHASE\s*(\d)\s*[–-][^\n]*\n(.*?)(?=PHASE\s*\d\s*[–-]|HOSPITALITY|AWAY SECTION|$)", re.S | re.I)
VE_TIJD = re.compile(r"(\d{1,2}):(\d{2})\s+on\s+\w+,\s+([A-Za-z]+)\s+(\d{1,2})")
VE_LABELS = {"1": ("seizoen", "Seizoenkaarthouders (voorrang)"), "2": ("clubkaart", "Supporter Card-houders (met korting)"),
             "3": ("vrij", "Vrije verkoop")}


VE_KAL = re.compile(r"MATCHDAY \d+\s*\n\s*\w{3},\s*(\d{1,2})\s+([A-Za-z]+)\.?\s*\n\s*(?:(\d{1,2}):(\d{2})|TBD)\s*\n\s*Home team: Venezia\.\s*Away team: ([^.\n]+)\.\s*Upcoming match")


def parse_venezia_kalender(tekst, club="venezia", bron=""):
    """Nieuwe opmaak van de pagina: een kalender met 'Home team: Venezia. Away team: X. Upcoming match.'"""
    uit, gezien = [], set()
    for m in VE_KAL.finditer(tekst):
        mnd = t.MAANDEN_EN.get(m.group(2).lower()[:3])
        if not mnd:
            continue
        h, mi = (int(m.group(3)), int(m.group(4))) if m.group(3) else (0, 0)
        d = t.jaar_voor_dag(int(m.group(1)), mnd, h, mi, t.NL, terug=20)
        if not d:
            continue
        aftrap = t.tekst_fmt(d) if m.group(3) else t.tekst_fmt(d, alleen_datum=True)
        tegen = t.mooie_naam(m.group(5))
        if (tegen, aftrap) in gezien or not toekomst(aftrap):
            continue
        gezien.add((tegen, aftrap))
        uit.append(wedstrijd(club, tegen, "Serie A", aftrap, nu=False, info=True, noot=NOOT_INFO, bron=bron))
    return uit


def comp_it(naam):
    return "Coppa Italia" if "COPPA" in naam.upper() else "Serie A"


def parse_venezia_lijst(tekst, club="venezia", bron=""):
    uit, gezien = [], set()
    for m in VE_RIJ.finditer(tekst):
        mnd = MAANDEN_IT.get(m.group(4).lower())
        if not mnd:
            continue
        h, mi = (int(m.group(5)), int(m.group(6))) if m.group(5) else (0, 0)
        d = t.jaar_voor_dag(int(m.group(3)), mnd, h, mi, t.NL, terug=20)
        if not d:
            continue
        aftrap = t.tekst_fmt(d) if m.group(5) else t.tekst_fmt(d, alleen_datum=True)
        tegen = t.mooie_naam(m.group(1))
        if (tegen, aftrap) in gezien or not toekomst(aftrap):
            continue
        gezien.add((tegen, aftrap))
        uit.append(wedstrijd(club, tegen, comp_it(m.group(2)), aftrap, nu=False, info=True, noot=NOOT_INFO, bron=bron))
    return uit


def parse_venezia_artikel(tekst):
    """Geeft (tegenstander, fases) of None."""
    kop = VE_TITEL.search(tekst)
    if not kop:
        return None
    tegen = t.mooie_naam(kop.group(1))
    kick = re.search(r"scheduled for\s+\w+,\s+([A-Za-z]+)\s+(\d{1,2})\s+at\s+(\d{1,2}):(\d{2})", tekst)
    if not kick:
        return None
    mk = maand_en(kick.group(1))
    d = t.jaar_voor_dag(int(kick.group(2)), mk, int(kick.group(3)), int(kick.group(4)), t.NL, terug=20)
    if not d:
        return None
    adt = d
    fases = []
    for f in VE_FASE.finditer(tekst):
        groep_label = VE_LABELS.get(f.group(1))
        tm = VE_TIJD.search(f.group(2))
        if not groep_label or not tm:
            continue
        mnd = maand_en(tm.group(3))
        moment = fase_moment(tm.group(4), mnd, int(tm.group(1)), int(tm.group(2)), adt) if mnd else None
        if moment:
            fases.append([groep_label[0], moment, groep_label[1]])
    return tegen, t.tekst_fmt(adt, alleen_datum=True), fases


def haal_venezia(pagina, test, sleutel="venezia"):
    testmap = os.environ.get("VENEZIA_DETAIL_MAP", "")
    tekst_pagina = t.haal_tekst(pagina, test)
    uit = parse_venezia_lijst(tekst_pagina, sleutel, pagina) or parse_venezia_kalender(tekst_pagina, sleutel, pagina)
    try:
        paginas = t.haal_paginas("https://en.veneziafc.it/", r"/news/serie-a-enilive-[a-z0-9-]*ticket-sales-for-venezia-", 8, testmap)
    except Exception:  # noqa: BLE001
        paginas = []
    for adres, tekst in paginas:
        res = parse_venezia_artikel(tekst)
        if not res or not res[2]:
            continue
        tegen, datum, fases = res
        for w in uit:
            if w["tegen"].lower() == tegen.lower() and str(w["aftrap"])[:10] == datum:
                w["fases"] = fases
                w["info"] = False
                w["noot"] = "Kaarten uit de voorverkoop zijn inclusief de waterbus naar Sant'Elena."
                w["bron"] = adres
    return uit


# ---------------------------------------------------------------- Parma
PA_KOP = re.compile(r"^\s*(SERIE A|COPPA ITALIA[^\n]*)\s*\n+\s*PARMA\s*[-–]\s*([^\n]+?)\s*\n\s*[A-Z]{3}\s+(\d{1,2})\s+([A-Z]{3})\s*[-–]\s*AT\s+(\d{1,2}):(\d{2})", re.M)
PA_FASE = re.compile(r"PHASE\s*(\d)\s*\|\s*[“\"]?([^\n]*?)\s+From\s+(\d{1,2}):(\d{2})\s*(AM|PM)\s+on\s+\w+,\s+(\d{1,2})\s+([A-Za-z]+)", re.I)


def parse_parma(tekst, club="parma", bron=""):
    koppen = list(PA_KOP.finditer(tekst))
    uit = []
    for i, m in enumerate(koppen):
        mnd = t.MAANDEN_EN.get(m.group(4).lower())
        if not mnd:
            continue
        d = t.jaar_voor_dag(int(m.group(3)), mnd, int(m.group(5)), int(m.group(6)), t.NL, terug=20)
        if not d:
            continue
        aftrap = t.tekst_fmt(d)
        if not toekomst(aftrap):
            continue
        blok = tekst[m.end(): koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)]
        fases = []
        for f in PA_FASE.finditer(blok):
            naam = f.group(2).upper()
            if "GENERAL" in naam:
                groep, label = "vrij", "Vrije verkoop"
            elif "TARDINI CARD" in naam:
                groep, label = "clubkaart", "Tardini Card-houders (geen seizoenkaart)"
            else:
                continue
            h, mi = uur24(f.group(3), f.group(4), f.group(5))
            mm = maand_en(f.group(7))
            moment = fase_moment(f.group(6), mm, h, mi, d) if mm else None
            if moment:
                fases.append([groep, moment, label])
        tegen = t.mooie_naam(m.group(2))
        uit.append(wedstrijd(club, tegen, comp_it(m.group(1)), aftrap, fases=fases, nu=False, info=not fases,
                             noot="" if fases else NOOT_INFO, bron=bron))
    return uit


# Parma: een bericht per thuiswedstrijd ("serie-a-enilive-parma-torino-info-prevendita-biglietti") met de start van de verkoop
PA_ART_WED = re.compile(r"partita Parma\s*[-–]\s*([A-Za-zÀ-ÿ .'’]+?),[^()]*\(\w+\s+(\d{1,2})\s+([a-zà]+),\s*ore\s+(\d{1,2}):(\d{2})\)", re.I)
PA_ART_DATUM = re.compile(r"^Parma,\s+\d{1,2}\s+[a-zà]+\s+(\d{4})", re.I | re.M)
PA_ART_START = re.compile(r"\bDa\s+(?:\w+\s+)?(\d{1,2})\s+([a-zà]+)(?:,?\s+(?:a partire\s+)?(?:dalle\s+|alle\s+)?ore\s+(\d{1,2})[:.](\d{2}))?,?\s+la vendita dei biglietti", re.I)
PA_ART_START2 = re.compile(r"vendita dei biglietti[^.]{0,200}?(?:è cominciata|è iniziata|parte|partirà)\s+(?:\w+\s+)?(\d{1,2})\s+([a-zà]+)(?:\s+(?:alle\s+)?ore\s+(\d{1,2})[:.](\d{2}))?", re.I)
PA_ART_FASE = re.compile(r"FASE\s*(\d)\s*\|\s*[“\"]?([^\n”\"]+?)[”\"]?\s*\n+\s*Dalle ore (\d{1,2})[:.](\d{2})(?:\s+alle ore \d{1,2}[:.]\d{2})?\s+di\s+\w+\s+(\d{1,2})\s+([a-zà]+)", re.I)
PA_ART_ORA = re.compile(r"(?:dalle|alle)\s+ore\s+(\d{1,2})[:.](\d{2})", re.I)


def parse_parma_artikel(tekst):
    """(tegenstander, aftrap-datum, fases) uit een Italiaans bericht van Parma, of None. Italiaanse tijd = Nederlandse tijd."""
    tekst = tekst.replace("\xa0", " ")
    w, jr = PA_ART_WED.search(tekst), PA_ART_DATUM.search(tekst)
    st = PA_ART_START.search(tekst) or PA_ART_START2.search(tekst)
    if not w or not st:
        return None
    mw, ms = MAANDEN_IT.get(w.group(3).lower()), MAANDEN_IT.get(st.group(2).lower())
    if not mw or not ms:
        return None
    jaar = int(jr.group(1)) if jr else datetime.now(t.NL).year
    aftrap = datetime(jaar if mw >= ms else jaar + 1, mw, int(w.group(2)), int(w.group(4)), int(w.group(5)), tzinfo=t.NL)
    jaar_s = aftrap.year if ms <= mw else aftrap.year - 1
    uur, mi = (int(st.group(3)), int(st.group(4))) if st.group(3) else (None, None)
    if uur is None:  # "Da lunedì 21 settembre": zonder tijd, dan alleen de datum
        start = f"{jaar_s:04d}-{ms:02d}-{int(st.group(1)):02d}"
    else:
        start = f"{jaar_s:04d}-{ms:02d}-{int(st.group(1)):02d}T{uur:02d}:{mi:02d}"
    fases = []
    for f in PA_ART_FASE.finditer(tekst):  # bericht met meerdere fases (abbonati, Tardini Card, bankklanten, vrije verkoop)
        mf = MAANDEN_IT.get(f.group(6).lower())
        if not mf:
            continue
        jf = aftrap.year if mf <= mw else aftrap.year - 1
        mom = f"{jf:04d}-{mf:02d}-{int(f.group(5)):02d}T{int(f.group(3)):02d}:{f.group(4)}"
        naam = f.group(2).upper()
        if "LIBERA" in naam:
            fases.append(["vrij", mom, "Vrije verkoop (Vivaticket)"])
        elif "ABBONATI" in naam:
            fases.append(["seizoen", mom, "Seizoenkaarthouders (abbonati)"])
        elif "TARDINI" in naam:
            fases.append(["clubkaart", mom, "Tardini Card-houders (geen seizoenkaart)"])
        elif "CR" in naam and "AGRICOLE" in naam:
            fases.append(["lid", mom, "Klanten van Crédit Agricole (via de bank-app)"])
    if fases:
        return t.mooie_naam(w.group(1).strip()), aftrap.strftime("%Y-%m-%d"), fases
    return t.mooie_naam(w.group(1).strip()), aftrap.strftime("%Y-%m-%d"), [["vrij", start, "Vrije verkoop (Vivaticket)"]]


def haal_parma(pagina, test, sleutel="parma"):
    uit = parse_parma(t.haal_tekst(pagina, test), sleutel, pagina)
    testmap = os.environ.get("PARMA_DETAIL_MAP", "")
    if test and not testmap:
        return uit
    try:
        paginas = t.haal_paginas("https://www.parmacalcio1913.com/news/", r"/news/serie-a-enilive-parma-[a-z0-9-]*info-prevendita[a-z0-9-]*/?$", 12, testmap)
    except Exception as e:  # noqa: BLE001
        print(f"    let op (parma): berichten overgeslagen: {str(e).splitlines()[0][:120]}")
        return uit
    gelezen = 0
    for adres, tekst in paginas:
        res = parse_parma_artikel(tekst)
        if not res:
            continue
        _tegen, datum, fases = res
        for w in uit:
            if str(w["aftrap"])[:10] == datum and not w["fases"]:
                w["fases"], w["info"], w["noot"], w["bron"] = fases, False, "", adres
                gelezen += 1
    if not paginas:
        print("    let op (parma): geen berichten gevonden op de nieuwspagina (zie scripts/diagnose/parma-overzicht.txt)")
        t.bewaar_overzicht("parma")
    elif not gelezen:
        print(f"    let op (parma): {len(paginas)} bericht(en) gelezen, geen verkoopstart bij een wedstrijd gezet (zie scripts/diagnose/parma-bericht.txt)")
        t.bewaar_detail("parma-bericht", "\n\n=====\n\n".join(f"ADRES: {a}\n\n{x}" for a, x in paginas[:3]) + "\n\nWEDSTRIJDEN: " + ", ".join(f"{w['tegen']} {str(w['aftrap'])[:10]}" for w in uit[:12]))
    return uit


# ---------------------------------------------------------------- aansluiting
CLUBS = [
    ("venezia", "Venezia FC", "IT", "Venezia (tickets)", "https://en.veneziafc.it/tickets/biglietteria", haal_venezia),
    ("parma", "Parma Calcio 1913", "IT", "Parma (tickets)", "https://www.parmacalcio1913.com/en/tickets/", haal_parma),
]


def _maak(sleutel, naam, land, lijstnaam, standaard, haal):
    test = os.environ.get(f"{sleutel.upper()}_TEKST_BESTAND", "")
    pagina = t.adres_uit_lijst(lijstnaam, standaard)
    return SimpleNamespace(CLUB=sleutel, NAAM=naam, PAGINA=pagina, LAND=land, haal_op=lambda: haal(pagina, test, sleutel))


ALLE = [_maak(*c) for c in CLUBS]
