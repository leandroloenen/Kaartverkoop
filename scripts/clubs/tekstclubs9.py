"""Leesprogramma's voor Inter, Cagliari en AC Monza (Serie A). Italiaanse tijd = Nederlandse tijd.
- Inter: lijst met thuiswedstrijden, overal een koopknop (geen startmoment).
- Cagliari: Milan 'verkoop volgt binnenkort'; de rest 'tickets not available'.
- Monza: alleen de wedstrijdlijst (de clubpagina toont geen verkoopstatus)."""
import os
import re
from datetime import datetime, timedelta
from types import SimpleNamespace

from . import tekst as t
from .tekstclubs import wedstrijd
from .tekstclubs6 import MAANDEN_IT, maand_en, toekomst
from .tekstclubs7 import NOOT_OPEN, SERIE_A, naam

NOOT_BINNENKORT = "Verkoop start binnenkort; datum nog niet bekend."
NOOT_NIET_BESCHIKBAAR = "Kaartverkoop nog niet gestart."
NOOT_MONZA = "Verkoopstatus niet getoond op de clubpagina."

# ---------------------------------------------------------------- Inter
IN_RIJ = re.compile(r"INTER\s*\n\s*VS\s*\n\s*([^\n]+?)\s*\n(?:[^\n]*\n){0,8}?\s*\w+day, (\d{1,2}) ([A-Za-z]+) (\d{4}) - (\d{1,2}):(\d{2})([^\n]*\n[^\n]*\n[^\n]*)")


def parse_inter(tekst, club="inter", bron=""):
    uit, gezien = [], {}
    for m in IN_RIJ.finditer(tekst):
        mnd = maand_en(m.group(3))
        if not mnd:
            continue
        datum = f"{m.group(4)}-{mnd:02d}-{int(m.group(2)):02d}"
        onzeker = "not confirmed" in m.group(7).lower()
        aftrap = datum if onzeker else f"{datum}T{int(m.group(5)):02d}:{m.group(6)}"
        tegen = naam(m.group(1))
        if not toekomst(aftrap):
            continue
        if tegen in SERIE_A:
            eerder = gezien.get(tegen)
            if eerder and abs((datetime.fromisoformat(datum) - eerder).days) <= 30:
                comp = "Coppa Italia"
            else:
                comp = "Serie A"
            gezien[tegen] = datetime.fromisoformat(datum)
        elif tegen.upper() == "AC MILAN":
            comp = "Serie A"
        else:
            comp = "Champions League"
        uit.append(wedstrijd(club, tegen, comp, aftrap, nu=True, noot=NOOT_OPEN, bron=bron))
    return uit


def haal_inter(pagina, test, sleutel="inter"):
    return parse_inter(t.haal_tekst(pagina, test), sleutel, pagina)


# ---------------------------------------------------------------- Cagliari
CA_MILAN = re.compile(r"\n(\d{1,2})\s*\n\s*([A-Za-z]{3})\s*\n\s*Cagliari\s*\n\s*vs\s*\n\s*([^\n]+?)\s*\n\s*(Serie A|Coppa Italia)[^\n]*\n(?:[^\n]*\n){0,6}?\s*(\d{1,2}):(\d{2})\s*\n", re.I)
CA_MAAND3 = {"jan": 1, "gen": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "mag": 5, "jun": 6, "giu": 6, "jul": 7, "lug": 7, "aug": 8, "ago": 8,
             "sep": 9, "set": 9, "oct": 10, "ott": 10, "nov": 11, "dec": 12, "dic": 12}
CA_RIJ = re.compile(r"(\d{1,2}) ([A-Za-z]+) \(\w{3}\)\s*\n\s*[^\n]+\n\s*(\d{1,2}):(\d{2})\s*\n\s*(Serie A|Coppa Italia)[^\n]*\n(?:[^\n]*\n){0,8}?\s*Cagliari\s*\n\s*([^\n]+?)\s*\n\s*(Tickets not available|Info|Buy[^\n]*)", re.I)


def parse_cagliari(tekst, club="cagliari", bron=""):
    uit = []
    m = CA_MILAN.search(tekst)
    if m and CA_MAAND3.get(m.group(2).lower()):
        d = t.jaar_voor_dag(int(m.group(1)), CA_MAAND3[m.group(2).lower()], int(m.group(5)), int(m.group(6)), t.NL, terug=20)
        if d:
            open_nu = "buy ticket" in tekst[m.end(): m.end() + 300].lower()  # de eerstvolgende wedstrijd heeft een koopknop: de verkoop is open
            uit.append(wedstrijd(club, naam(m.group(3)), m.group(4).title(), t.tekst_fmt(d), nu=open_nu, info=not open_nu,
                                 noot="Kaartverkoop is open (startmoment niet vermeld)." if open_nu else NOOT_BINNENKORT, bron=bron))
    for m in CA_RIJ.finditer(tekst):
        mnd = maand_en(m.group(2))
        if not mnd:
            continue
        d = t.jaar_voor_dag(int(m.group(1)), mnd, int(m.group(3)), int(m.group(4)), t.NL, terug=20)
        if not d:
            continue
        uit.append(wedstrijd(club, naam(m.group(6)), m.group(5).title(), t.tekst_fmt(d), nu=False, info=True, noot=NOOT_NIET_BESCHIKBAAR, bron=bron))
    return uit


# Cagliari: een bericht per thuiswedstrijd ("cagliari-venezia-tickets-two-sales-phases") met de verkoopfases
CA_AFTRAP = re.compile(r"scheduled for\s+\w+day\s+(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+at\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)
CA_FASE1 = re.compile(r"From\s+(\d{1,2})(?:[.:](\d{2}))?\s*(AM|PM)\s+on\s+\w+day,?\s+([A-Za-z]+)\s+(\d{1,2}).{0,160}?Islanders", re.I | re.S)
CA_FASE2 = re.compile(r"General sale (?:begins|starts|opens)\s+(?:at\s+)?(\d{1,2})(?:[.:](\d{2}))?\s*(AM|PM)\s+on\s+(?:\w+day,?\s+)?([A-Za-z]+)\s+(\d{1,2})", re.I)
CA_SLUG = re.compile(r"/news/cagliari-([a-z0-9-]+?)-tickets", re.I)


def parse_cagliari_artikel(tekst, adres=""):
    """(tegenstander, aftrap-datum 'JJJJ-MM-DD', fases) of None. Tijden zijn Italiaanse tijd = Nederlandse tijd."""
    tekst = tekst.replace("\xa0", " ")
    sl, af = CA_SLUG.search(adres or ""), CA_AFTRAP.search(tekst)
    f1, f2 = CA_FASE1.search(tekst), CA_FASE2.search(tekst)
    if not sl or not af or not (f1 or f2):
        return None
    ma = maand_en(af.group(2))
    if not ma:
        return None
    uur_a = int(af.group(3)) % 12 + (12 if af.group(5).lower() == "pm" else 0)
    d = t.jaar_voor_dag(int(af.group(1)), ma, uur_a, int(af.group(4) or 0), t.NL, terug=20)
    if not d:
        return None
    fases = []
    for m, groep, label in ((f1, "lid", "Islanders-leden (voorrang)"), (f2, "vrij", "Vrije verkoop")):
        if not m:
            continue
        mm = maand_en(m.group(4))
        if not mm:
            continue
        u = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
        v = t.jaar_voor(int(m.group(5)), mm, u, int(m.group(2) or 0), d, t.NL)
        if v:
            fases.append([groep, t.tekst_fmt(v), label])
    if not fases:
        return None
    return naam(sl.group(1).replace("-", " ").title()), t.tekst_fmt(d), fases


CA_IT_KOP = re.compile(r"Cagliari\s*[–-]\s*([^|:\n]+?)\s*(?:\||:)\s*(?:Le info sui biglietti|i biglietti)", re.I)
CA_IT_AFTRAP = re.compile(r"in programma\s+\w+\s+(\d{1,2})\s+([a-zà]+)\s+alle ore\s+(\d{1,2})(?:[.:](\d{2}))?", re.I)
CA_IT_PRE = re.compile(r"dalle ore\s+(\d{1,2})(?:[.:](\d{2}))?\s+di\s+\w+\s+(\d{1,2})\s+([a-zà]+)\s+in prelazione", re.I)
CA_IT_VRIJ = re.compile(r"vendita libera inizier[àa] dalle ore\s+(\d{1,2})(?:[.:](\d{2}))?\s+di\s+\w+\s+(\d{1,2})\s+([a-zà]+)", re.I)


def parse_cagliari_info(tekst):
    """(tegenstander, aftrap-datum, fases) uit het bericht 'Cagliari – X | Le info sui biglietti' op de ticketpagina, of None."""
    tekst = tekst.replace("\xa0", " ")
    k, af = CA_IT_KOP.search(tekst), CA_IT_AFTRAP.search(tekst)
    mnd = MAANDEN_IT.get(af.group(2).lower()) if af else None
    if not k or not af or not mnd:
        return None
    d = t.jaar_voor_dag(int(af.group(1)), mnd, int(af.group(3)), int(af.group(4) or 0), t.NL, terug=20)
    if not d:
        return None
    fases = []
    for rx, groep, label in ((CA_IT_PRE, "lid", "Islanders-leden (voorrang)"), (CA_IT_VRIJ, "vrij", "Vrije verkoop")):
        m = rx.search(tekst)
        mm = MAANDEN_IT.get(m.group(4).lower()) if m else None
        if m and mm:
            v = t.jaar_voor(int(m.group(3)), mm, int(m.group(1)), int(m.group(2) or 0), d, t.NL)
            if v:
                fases.append([groep, t.tekst_fmt(v), label])
    if not fases:
        return None
    return naam(k.group(1).strip().title()), t.tekst_fmt(d), fases


CA_EXTRA = []  # het Milan-bericht ging over een gespeelde wedstrijd; zet hier alleen een adres als een bericht van de nieuwspagina is verdwenen


def haal_cagliari(pagina, test, sleutel="cagliari"):
    ticketpagina = t.haal_tekst(pagina, test)
    uit = parse_cagliari(ticketpagina, sleutel, pagina)
    info = parse_cagliari_info(ticketpagina)
    if info:
        for w in uit:
            if str(w["aftrap"])[:10] == info[1][:10]:
                w["fases"], w["info"], w["noot"], w["bron"] = info[2], False, "", pagina
    testmap = os.environ.get("CAGLIARI_DETAIL_MAP", "")
    if test and not testmap:
        return uit
    try:
        paginas = t.haal_paginas("https://cagliaricalcio.com/en/news/", r"/en/news/cagliari-[a-z0-9-]*-tickets[a-z0-9-]*/?$", 10, testmap)
    except Exception as e:  # noqa: BLE001
        print(f"    let op (cagliari): artikelen overgeslagen: {str(e).splitlines()[0][:120]}")
        return uit
    if not testmap:  # bekende berichten die niet meer op de nieuwspagina staan (Italiaanse versie: 'cagliari-milan-i-biglietti-due-fasi-di-vendita-2')
        for adres in CA_EXTRA:
            try:
                tekst_i = t.haal_tekst(adres)
            except Exception as e:  # noqa: BLE001
                print(f"    let op (cagliari): bericht niet gelezen ({adres}): {str(e).splitlines()[0][:100]}")
                continue
            res = parse_cagliari_info(tekst_i)
            if not res:
                print("    let op (cagliari): bericht gelezen, geen verkoopfases herkend (zie scripts/diagnose/cagliari-bericht.txt)")
                t.bewaar_detail("cagliari-bericht", f"ADRES: {adres}\n\n{tekst_i}")
                continue
            for w in uit:
                if str(w["aftrap"])[:10] == res[1][:10]:
                    w["fases"], w["info"], w["noot"], w["bron"] = res[2], False, "", adres
    if not paginas:
        print("    let op (cagliari): geen berichten gevonden op de nieuwspagina (zie scripts/diagnose/cagliari-overzicht.txt)")
        t.bewaar_overzicht("cagliari")
    for adres, tekst in paginas:
        res = parse_cagliari_artikel(tekst, adres)
        if not res:
            continue
        tegen, aftrap, fases = res
        for w in uit:
            if str(w["aftrap"])[:10] == aftrap[:10]:
                w["fases"], w["info"], w["noot"], w["bron"] = fases, False, "", adres
    return uit


# ---------------------------------------------------------------- Monza
MO_RIJ = re.compile(r"^([^\n]+)\n(\d{1,2}):(\d{2})\n(\d{1,2}) ([A-Z]+) (\d{4})\n\n([^\n]+)\n([^\n]+)$", re.M)


def parse_monza(tekst, club="monza", bron=""):
    uit, gezien = [], set()
    for m in MO_RIJ.finditer(tekst):
        if m.group(1).strip().upper() != "AC MONZA":
            continue
        mnd = MAANDEN_IT.get(m.group(5).lower())
        if not mnd:
            continue
        datum = f"{m.group(6)}-{mnd:02d}-{int(m.group(4)):02d}"
        onzeker = "DA DEFINIRE" in m.group(7).upper()
        aftrap = datum if onzeker else f"{datum}T{int(m.group(2)):02d}:{m.group(3)}"
        tegen = naam(m.group(8))
        if (tegen, aftrap) in gezien or not toekomst(aftrap):
            continue
        gezien.add((tegen, aftrap))
        uit.append(wedstrijd(club, tegen, "Serie A", aftrap, nu=False, info=True, noot=NOOT_MONZA, bron=bron))
    return uit


# Monza: een bericht per thuiswedstrijd ("monza-como-2627-tickets") zegt dat de verkoop open is
MO_AFTRAP = re.compile(r"played on\s+\w+day\s+(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+at\s+(\d{1,2})(?:[.:](\d{2}))?\s*(AM|PM)", re.I)
MO_SLUG = re.compile(r"/monza-([a-z0-9-]+?)-\d{4}-tickets", re.I)
MO_OPEN = re.compile(r"now possible to purchase", re.I)


def parse_monza_artikel(tekst, adres=""):
    sl = MO_SLUG.search(adres or "")
    af = MO_AFTRAP.search(tekst)
    if not sl or not af or not MO_OPEN.search(tekst):
        return None
    mnd = maand_en(af.group(2))
    if not mnd:
        return None
    uur = int(af.group(3)) % 12 + (12 if af.group(5).lower() == "pm" else 0)
    d = t.jaar_voor_dag(int(af.group(1)), mnd, uur, int(af.group(4) or 0), t.NL, terug=20)
    if not d:
        return None
    return naam(sl.group(1).replace("-", " ").title()), t.tekst_fmt(d), "sold out" in tekst.lower()


MO_IT_AFTRAP = re.compile(r"(?:si giocher[àa]|giocata)[^.]{0,120}?\b(\d{1,2})\s+([a-zà]+)\s+alle\s+ore\s+(\d{1,2})[:.](\d{2})", re.I)
MO_IT_TITEL = re.compile(r"^\s*MONZA\s*[-–]\s*([^:\n]+?)\s*:\s*INFO BIGLIETTI", re.I | re.M)
MO_IT_CARD = re.compile(r"VENDITA RISERVATA AI TITOLARI DI AC MONZA CARD:\s*dalle ore\s+(\d{1,2})[:.](\d{2})\s+di\s+\w+\s+(\d{1,2})/(\d{1,2})", re.I)
MO_IT_VRIJ = re.compile(r"VENDITA NON TITOLARI AC MONZA CARD:\s*dalle ore\s+(\d{1,2})[:.](\d{2})\s+di\s+\w+\s+(\d{1,2})/(\d{1,2})", re.I)


def parse_monza_it_artikel(tekst, adres=""):
    """(tegenstander, aftrap-datum, fases, vrije verkoop nog onbekend) uit 'MONZA - X: INFO BIGLIETTI', of None. Italiaanse tijd = Nederlandse tijd."""
    tekst = tekst.replace("\xa0", " ")
    ti, af = MO_IT_TITEL.search(tekst), MO_IT_AFTRAP.search(tekst)
    if not ti or not af:
        return None
    mnd = MAANDEN_IT.get(af.group(2).lower())
    if not mnd:
        return None
    d = t.jaar_voor_dag(int(af.group(1)), mnd, int(af.group(3)), int(af.group(4)), t.NL, terug=20)
    if not d:
        return None
    fases = []
    for rx, groep, label in ((MO_IT_CARD, "clubkaart", "Houders AC Monza Card"), (MO_IT_VRIJ, "vrij", "Vrije verkoop")):
        m = rx.search(tekst)
        if m:
            v = t.jaar_voor(int(m.group(3)), int(m.group(4)), int(m.group(1)), int(m.group(2)), d, t.NL)
            if v:
                fases.append([groep, t.tekst_fmt(v), label])
    if not fases:
        return None
    return naam(ti.group(1).title()), t.tekst_fmt(d), fases, not any(f[0] == "vrij" for f in fases)


def haal_monza(pagina, test, sleutel="monza"):
    uit = parse_monza(t.haal_tekst(pagina, test), sleutel, pagina)
    testmap = os.environ.get("MONZA_DETAIL_MAP", "")
    if test and not testmap:
        return uit
    paginas, eerste = [], None
    for start, patroon in (("https://www.acmonza.com/it/notizie/", r"/it/(?:news|notizie)/monza-[a-z0-9-]+-\d{4}-biglietti/?$"),
                           ("https://www.acmonza.com/it/ticketing/", r"/it/(?:news|notizie)/monza-[a-z0-9-]+-\d{4}-biglietti/?$")):
        try:
            paginas += t.haal_paginas(start, patroon, 10, testmap)
        except Exception:  # noqa: BLE001
            pass
        eerste = eerste or t.LAATSTE.get("links")
        if paginas:
            break
    if eerste:
        t.LAATSTE["links"] = eerste  # in het diagnosebestand de eerste (belangrijkste) overzichtspagina bewaren
    if not paginas:
        print("    let op (monza): geen berichten gevonden op de nieuwspagina (zie scripts/diagnose/monza-overzicht.txt)")
        t.bewaar_overzicht("monza")
    for adres, tekst in paginas:
        it = parse_monza_it_artikel(tekst, adres)
        if it:
            tegen, aftrap, fases, vrij_onbekend = it
            for w in uit:
                if str(w["aftrap"])[:10] == aftrap[:10]:
                    w["fases"], w["info"], w["bron"] = fases, False, adres
                    w["noot"] = "Vrije verkoop volgt zodra de autoriteiten het vrijgeven." if vrij_onbekend else ""
            continue
        res = parse_monza_artikel(tekst, adres)
        if not res:
            continue
        tegen, aftrap, deel_uitverkocht = res
        for w in uit:
            if w["tegen"].lower() == tegen.lower() and str(w["aftrap"])[:10] == aftrap[:10]:
                w["aftrap"], w["nu"], w["info"], w["bron"] = aftrap, True, False, adres
                w["noot"] = "Kaartverkoop is open (startmoment niet vermeld)." + (" Een vak is uitverkocht." if deel_uitverkocht else "")
    return uit


CLUBS = [
    ("inter", "Inter", "IT", "Inter (tickets)", "https://www.inter.it/en/tickets", haal_inter),
    ("cagliari", "Cagliari Calcio", "IT", "Cagliari (tickets)", "https://cagliaricalcio.com/en/tickets/", haal_cagliari),
    ("monza", "AC Monza", "IT", "Monza (biglietti)", "https://www.acmonza.com/it/ticketing/", haal_monza),
]


def _maak(sleutel, naam_, land, lijstnaam, standaard, haal):
    test = os.environ.get(f"{sleutel.upper()}_TEKST_BESTAND", "")
    pagina = t.adres_uit_lijst(lijstnaam, standaard)
    return SimpleNamespace(CLUB=sleutel, NAAM=naam_, PAGINA=pagina, LAND=land, haal_op=lambda: haal(pagina, test, sleutel))


ALLE = [_maak(*c) for c in CLUBS]
