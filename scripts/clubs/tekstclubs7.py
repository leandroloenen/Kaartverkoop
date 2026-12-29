"""Leesprogramma's voor Atalanta, Torino, AS Roma en Como (Serie A).

- Atalanta: een lijst met thuiswedstrijden en per wedstrijd een artikel 'ticket info' met het startmoment van de verkoop.
- Torino en Como: een lijst met thuiswedstrijden; de club toont voor alle wedstrijden een koopknop (geen startmoment).
- AS Roma: een lijst met per wedstrijd de status (koopknop, 'notify availability' of alleen hospitality).
Italiaanse tijd is gelijk aan Nederlandse tijd.
"""
import os
import re
from datetime import datetime
from types import SimpleNamespace

from . import tekst as t
from .tekstclubs import wedstrijd
from .tekstclubs6 import MAANDEN_IT, maand_en, toekomst

HOOFD = {"US", "SSC", "SS", "BC", "CFC", "ACF", "AC", "FC", "AS", "AFC", "PSV", "RB", "SC", "FK", "AEK"}
SERIE_A = {"Atalanta", "Bologna", "Cagliari", "Como", "Fiorentina", "Frosinone", "Genoa", "Inter", "Juventus", "Lazio", "Lecce",
           "Milan", "Roma", "AS Roma", "Monza", "Napoli", "Parma", "Sassuolo", "Torino", "Udinese", "Venezia", "Cremonese", "Verona", "Pisa"}
NOOT_OPEN = "Verkoop is open (startmoment niet getoond)."
NOOT_NU = "Nu in de verkoop; startmoment onbekend."
NOOT_AANMELDEN = "Nog niet in de verkoop; je kunt je aanmelden voor een bericht."


def naam(tekst):
    uit = []
    for w in tekst.strip().split():
        if w.upper() in HOOFD:
            uit.append(w.upper())
        elif "." in w and len(w) <= 5:
            uit.append(w.upper())
        elif "-" in w:
            uit.append("-".join(t.mooie_naam(x) for x in w.split("-")))
        elif w.isupper() or w.islower():
            uit.append(t.mooie_naam(w))
        else:
            uit.append(w)
    return " ".join(uit)


def comp_naam(tekst):
    laag = tekst.lower()
    if "champions" in laag:
        return "Champions League"
    if "conference" in laag:
        return "Conference League"
    if "europa league" in laag:
        return "Europa League"
    if "coppa" in laag:
        return "Coppa Italia"
    return "Serie A"


def regels_van(tekst):
    return [r.strip() for r in tekst.splitlines() if r.strip()]


# ---------------------------------------------------------------- Atalanta
AT_BLOK = re.compile(r"^(.+)\n(.+)\n((?:SERIE A|UEFA|COPPA)[^\n]*)\n\w+day (\d{1,2}), ([A-Za-z]+)\n(TICKET INFO|COMING SOON)\s*$", re.M)
AT_TITEL = re.compile(r"ATALANTA V\s+([A-Z][A-Z .'’-]+?):\s*TICKET INFO", re.I)
AT_AFTRAP = re.compile(r"scheduled for\s+\w+day\s+(\d{1,2})\s+([A-Za-z]+)\s+at\s+(\d{1,2}):(\d{2})", re.I)
AT_KICKOFF = re.compile(r"[Kk]ick-?off is\s+(\d{1,2}):(\d{2})\s*CET\s+on\s+\w+day\s+(\d{1,2})\s+([A-Za-z]+)")
AT_SLUG = re.compile(r"atalanta-v-([a-z0-9-]+?)-ticket-info", re.I)
AT_VERKOOP = re.compile(r"go on sale at\s+(\d{1,2}):(\d{2})\s*CET\s+on\s+\w+day\s+(\d{1,2})\s+([A-Za-z]+)", re.I)


def parse_atalanta_lijst(tekst, club="atalanta", bron=""):
    uit, gezien = [], set()
    for m in AT_BLOK.finditer(tekst):
        if m.group(1).strip().upper() != "ATALANTA":
            continue
        mnd = maand_en(m.group(5))
        if not mnd:
            continue
        d = t.jaar_voor_dag(int(m.group(4)), mnd, 12, 0, t.NL, terug=20)
        if not d:
            continue
        aftrap = t.tekst_fmt(d, alleen_datum=True)
        tegen = naam(m.group(2))
        if (tegen, aftrap) in gezien or not toekomst(aftrap):
            continue
        gezien.add((tegen, aftrap))
        uit.append(wedstrijd(club, tegen, comp_naam(m.group(3)), aftrap, nu=False, info=True,
                             noot="Verkoopmomenten nog niet bekendgemaakt.", bron=bron))
    return uit


def parse_atalanta_artikel(tekst, adres=""):
    kop, af, vk = AT_TITEL.search(tekst), AT_AFTRAP.search(tekst), AT_VERKOOP.search(tekst)
    if af:
        dag_a, mnd_a, uur_a, min_a = af.group(1), af.group(2), af.group(3), af.group(4)
    else:  # nieuwere opbouw: "Kickoff is 18:30 CET on Monday 14 December"
        ko = AT_KICKOFF.search(tekst)
        if not ko:
            return None
        dag_a, mnd_a, uur_a, min_a = ko.group(3), ko.group(4), ko.group(1), ko.group(2)
    tegen_ruw = kop.group(1) if kop else None
    if not tegen_ruw:  # titel niet gevonden: de tegenstander staat ook in het adres
        sl = AT_SLUG.search(adres or "")
        tegen_ruw = sl.group(1).replace("-", " ").upper() if sl else None
    if not (tegen_ruw and vk):
        return None
    ma, mv = maand_en(mnd_a), maand_en(vk.group(4))
    if not ma or not mv:
        return None
    d = t.jaar_voor_dag(int(dag_a), ma, int(uur_a), int(min_a), t.NL, terug=20)
    if not d:
        return None
    verkoop = t.jaar_voor(int(vk.group(3)), mv, int(vk.group(1)), int(vk.group(2)), d, t.NL)
    if not verkoop:
        return None
    return naam(tegen_ruw), t.tekst_fmt(d), t.tekst_fmt(d, alleen_datum=True), [["vrij", t.tekst_fmt(verkoop), "Vrije verkoop"]]


def haal_atalanta(pagina, test, sleutel="atalanta"):
    testmap = os.environ.get("ATALANTA_DETAIL_MAP", "")
    uit = parse_atalanta_lijst(t.haal_tekst(pagina, test), sleutel, pagina)
    try:
        paginas = t.haal_paginas(pagina, r"/news/atalanta-[a-z0-9-]*ticket-info", 10, testmap)
    except Exception:  # noqa: BLE001
        paginas = []
    for adres, tekst in paginas:
        res = parse_atalanta_artikel(tekst, adres)
        if not res:
            continue
        tegen, aftrap, datum, fases = res
        for w in uit:
            if w["tegen"].lower() == tegen.lower() and str(w["aftrap"])[:10] == datum:
                w["aftrap"], w["fases"], w["info"], w["noot"], w["bron"] = aftrap, fases, False, "Voor de Curva-vakken is een Dea Card (clubkaart) nodig.", adres
    return uit


# ---------------------------------------------------------------- Torino
TO_RIJ = re.compile(r"TORINO\s*\nvs\s*\n([^\n]+)\n(DATA E ORA DA CONFERMARE\s+)?(\d{2})/(\d{2})/(\d{2})\s*-\s*(\d{2}):(\d{2})")


def parse_torino(tekst, club="torino", bron=""):
    uit, gezien = [], set()
    for m in TO_RIJ.finditer(tekst):
        datum = f"20{m.group(5)}-{m.group(4)}-{m.group(3)}"
        aftrap = datum if m.group(2) else f"{datum}T{m.group(6)}:{m.group(7)}"
        tegen = naam(m.group(1))
        if (tegen, aftrap) in gezien or not toekomst(aftrap):
            continue
        gezien.add((tegen, aftrap))
        uit.append(wedstrijd(club, tegen, "Serie A", aftrap, nu=True, noot=NOOT_OPEN, bron=bron))
    return uit


def haal_torino(pagina, test, sleutel="torino"):
    return parse_torino(t.haal_tekst(pagina, test), sleutel, pagina)


# ---------------------------------------------------------------- AS Roma
RO_KOP = re.compile(r"^MEN\s*\n\w+,\s*([A-Z]{3})[A-Z]*\s+(\d{1,2})\s*\n(?:(\d{1,2}):(\d{2})\s*CET|DATE AND TIME TBC)\s*\n[^\n]+\n(.+)\nVS\n(.+)$", re.M)


def parse_roma(tekst, club="roma", bron=""):
    koppen = list(RO_KOP.finditer(tekst))
    uit = []
    for i, m in enumerate(koppen):
        if m.group(5).strip().upper() != "ROMA":
            continue
        mnd = {**t.MAANDEN_EN, "gen": 1, "mag": 5, "giu": 6, "lug": 7, "ago": 8, "set": 9, "ott": 10, "dic": 12}.get(m.group(1).lower())   # de site mengt Engelse en Italiaanse afkortingen (GEN, MAG)
        if not mnd:
            continue
        mu = (int(m.group(3)), int(m.group(4))) if m.group(3) else (0, 0)
        d = t.jaar_voor_dag(int(m.group(2)), mnd, mu[0], mu[1], t.NL, terug=20)
        if not d:
            continue
        aftrap = t.tekst_fmt(d) if m.group(3) else t.tekst_fmt(d, alleen_datum=True)
        if not toekomst(aftrap):
            continue
        eind = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = re.split(r"\n(?:[A-Z]+ 20\d\d)\n", tekst[m.end():eind])[0]
        regels = regels_van(blok)
        tegen = naam(m.group(6))
        comp = "Serie A" if tegen in SERIE_A else "UEFA"
        if "NOTIFY AVAILABILITY" in blok:
            uit.append(wedstrijd(club, tegen, comp, aftrap, nu=False, info=True, noot=NOOT_AANMELDEN, bron=bron))
        elif len(regels) > 1 and regels[0] == "MATCH DETAILS" and regels[1] == "BUY TICKETS":
            uit.append(wedstrijd(club, tegen, comp, aftrap, nu=True, noot=NOOT_NU, bron=bron))
        elif "SOLD OUT" in blok.upper() and "BUY TICKETS" not in blok.upper():
            uit.append(wedstrijd(club, tegen, comp, aftrap, nu=False, info=False, noot="Uitverkocht.", bron=bron))
        else:
            uit.append(wedstrijd(club, tegen, comp, aftrap, nu=False, info=True, noot="Kaarten zijn niet vrij beschikbaar (alleen hospitality).", bron=bron))
    return uit


# Roma: de knop 'Match details' toont de verkoopvoorwaarden met het startmoment van de verkoop
RO_START = re.compile(r"starting at\s+(\d{1,2})(?:[.:](\d{2}))?\s*(a\.?m\.?|p\.?m\.?)\s+on\s+([A-Za-z]+)\s+(\d{1,2})", re.I)
RO_WEDSTRIJD = re.compile(r"match\s+(.+?)\s+vs\.?\s+(.+?)\s+[–-]\s+.+?scheduled for\s+([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})\s+at\s+(\d{1,2})(?:[.:](\d{2}))?\s*(a\.?m\.?|p\.?m\.?)", re.I | re.S)


def parse_roma_voorwaarden(tekst):
    """(tegenstander, aftrap 'JJJJ-MM-DDTUU:MM', startmoment) uit de verkoopvoorwaarden van een wedstrijd, of None."""
    tekst = tekst.replace("\xa0", " ")
    st, w = RO_START.search(tekst), RO_WEDSTRIJD.search(tekst)
    if not st or not w:
        return None
    ms, mw = maand_en(st.group(4)), maand_en(w.group(3))
    if not ms or not mw:
        return None
    thuis, tegen = w.group(1).strip(), w.group(2).strip()
    if thuis.upper() != "ROMA":
        return None
    def uur(h, ap):
        return int(h) % 12 + (12 if ap.lower().startswith("p") else 0)
    aftrap = f"{int(w.group(5)):04d}-{mw:02d}-{int(w.group(4)):02d}T{uur(w.group(6), w.group(8)):02d}:{int(w.group(7) or 0):02d}"
    d = t.jaar_voor(int(st.group(5)), ms, uur(st.group(1), st.group(3)), int(st.group(2) or 0), datetime.fromisoformat(aftrap).replace(tzinfo=t.NL), t.NL)
    if not d:
        return None
    return naam(tegen), aftrap, t.tekst_fmt(d)


def _roma_details(pagina):
    """Klik op elke 'MATCH DETAILS'-knop en geef de tekst die dan zichtbaar is (nieuwe pagina of venster)."""
    from playwright.sync_api import sync_playwright

    teksten = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(locale="en-GB")
            page.goto(pagina, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:  # noqa: BLE001
                pass
            for _ in range(3):
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1200)
            n = min(page.get_by_text("MATCH DETAILS", exact=True).count(), 14)
            for i in range(n):
                try:
                    voor = page.url
                    page.get_by_text("MATCH DETAILS", exact=True).nth(i).click(timeout=8000)
                    page.wait_for_timeout(1500)
                    teksten.append(page.inner_text("body"))
                    if page.url != voor:
                        page.go_back(wait_until="domcontentloaded")
                        page.wait_for_timeout(1500)
                        for _ in range(3):
                            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                            page.wait_for_timeout(600)
                    else:
                        page.keyboard.press("Escape")
                        page.wait_for_timeout(500)
                except Exception:  # noqa: BLE001
                    continue
        finally:
            browser.close()
    return teksten


def haal_roma(pagina, test, sleutel="roma"):
    uit = parse_roma(t.haal_tekst(pagina, test), sleutel, pagina)
    if test and not os.environ.get("ROMA_DETAIL_MAP"):
        return uit
    try:
        map_ = os.environ.get("ROMA_DETAIL_MAP", "")
        if map_:
            import glob
            teksten = [open(b, encoding="utf-8").read() for b in sorted(glob.glob(os.path.join(map_, "*.txt")))]
        else:
            teksten = _roma_details(pagina)
    except Exception as e:  # noqa: BLE001
        print(f"    let op (roma): match details overgeslagen: {str(e).splitlines()[0][:120]}")
        return uit
    gevonden = 0
    for tekst in teksten:
        res = parse_roma_voorwaarden(tekst)
        if not res:
            continue
        tegen, aftrap, start = res
        for w in uit:
            if str(w["aftrap"])[:10] == aftrap[:10] and not w["noot"].startswith("Uitverkocht"):
                w["fases"], w["info"], w["noot"] = [["vrij", start, "Vrije verkoop"]], False, "Uitgebreide verkoopvoorwaarden staan op de clubsite."
                gevonden += 1
    if teksten and not gevonden:
        print("    let op (roma): match details gelezen, maar geen verkoopmoment gevonden")
    return uit


# ---------------------------------------------------------------- Como
CO_MAAND = re.compile(r"^(GENNAIO|FEBBRAIO|MARZO|APRILE|MAGGIO|GIUGNO|LUGLIO|AGOSTO|SETTEMBRE|OTTOBRE|NOVEMBRE|DICEMBRE)\s+(\d{4})$")
CO_DAG = re.compile(r"^(LUN|MAR|MER|GIO|VEN|SAB|DOM)$")


def parse_como(tekst, club="como", bron=""):
    regels = regels_van(tekst)
    uit, gezien = [], set()
    jaar = mnd = None
    i = 0
    while i < len(regels):
        m = CO_MAAND.match(regels[i])
        if m:
            mnd, jaar = MAANDEN_IT[m.group(1).lower()], int(m.group(2))
            i += 1
            continue
        if CO_DAG.match(regels[i]) and mnd and i + 2 < len(regels) and regels[i + 1].isdigit():
            dag = int(regels[i + 1])
            tm = re.match(r"(\d{1,2}):(\d{2})\s*CET", regels[i + 2])
            j = i + 3
            blok = []
            while j < len(regels) and regels[j] != "ACQUISTA ORA" and len(blok) < 8:
                blok.append(regels[j])
                j += 1
            if j < len(regels) and "COMO 1907" in blok:
                tegen = naam(blok[blok.index("COMO 1907") + 1]) if blok.index("COMO 1907") + 1 < len(blok) else None
                comp = next((comp_naam(b) for b in blok if b.upper().startswith(("UEFA", "COPPA"))), "Serie A")
                try:
                    datum = datetime(jaar, mnd, dag)
                except ValueError:
                    datum = None
                if tegen and datum:
                    aftrap = f"{jaar}-{mnd:02d}-{dag:02d}" + (f"T{int(tm.group(1)):02d}:{tm.group(2)}" if tm else "")
                    if toekomst(aftrap) and (tegen, aftrap) not in gezien:
                        gezien.add((tegen, aftrap))
                        uit.append(wedstrijd(club, tegen, comp, aftrap, nu=True, noot=NOOT_OPEN, bron=bron))
            i = j
        i += 1
    return uit


COMO_SLUG = re.compile(r"/match-detail/como-vs-[a-z0-9-]+?-([a-z]{3})-(\d{1,2})-(\d{4})/?$", re.I)


def como_losse_status(tekst):
    """'open' (Book now), 'dicht' (Notify me) of None voor het blok 'Single Tickets' op een wedstrijdpagina."""
    regels = regels_van(tekst)
    start = [i for i, r in enumerate(regels) if r.lower() == "single tickets"]
    if not start:
        return None
    blok = []
    for r in regels[start[-1] + 1:start[-1] + 20]:
        if r.lower() == "group tickets":
            break
        blok.append(r.lower())
    knop = " ".join(blok)
    if "notify me" in knop:
        return "dicht"
    if "book now" in knop or "buy" in knop:
        return "open"
    return None


def _como_komend():
    """Patroon met alleen de komende acht maanden ('dec-\\d{1,2}-2026|jan-\\d{1,2}-2027|...'), zodat de 404-pagina's van vorige seizoenen niet gelezen worden."""
    nu = datetime.now()
    namen = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
    delen = []
    for i in range(8):
        m0 = nu.month - 1 + i
        delen.append(f"{namen[m0 % 12]}-\\d{{1,2}}-{nu.year + m0 // 12}")
    return "(?:" + "|".join(delen) + ")"


def haal_como(pagina, test, sleutel="como"):
    uit = parse_como(t.haal_tekst(pagina, test), sleutel, pagina)
    testmap = os.environ.get("COMO_DETAIL_MAP", "")
    if (test and not testmap) or not uit:
        return uit
    try:
        paginas = t.haal_paginas("https://comofootball.com/en/fixtures-and-results/", r"/match-detail/como-vs-[a-z0-9-]+?-" + _como_komend() + r"/?$", 14, testmap,
                                 tekst_patroon=r"como-vs-[a-z0-9-]+?-" + _como_komend(), tekst_basis="https://comofootball.com/match-detail/")  # de lijst komt uit een achtergrondverzoek (api/fixtures)
    except Exception as e:  # noqa: BLE001
        print(f"    let op (como): wedstrijdpagina's overgeslagen: {str(e).splitlines()[0][:120]}")
        return uit
    gelezen = 0
    for adres, tekst in paginas:
        sl = COMO_SLUG.search(adres)
        status = como_losse_status(tekst)
        mnd = maand_en(sl.group(1)) if sl else None
        if not sl or not mnd or status is None:
            continue
        datum = f"{int(sl.group(3)):04d}-{mnd:02d}-{int(sl.group(2)):02d}"
        for w in uit:
            if abs((datetime.strptime(str(w["aftrap"])[:10], "%Y-%m-%d") - datetime.strptime(datum, "%Y-%m-%d")).days) <= 1:  # het adres noemt soms een dag later
                gelezen += 1
                w["bron"] = adres
                if status == "dicht":
                    w["nu"], w["info"] = False, True
                    w["noot"] = "Alleen premium en hospitality zijn te koop; losse tickets nog niet (aanmelden kan)."
                else:
                    w["nu"], w["info"], w["noot"] = True, False, "Losse tickets zijn te koop (startmoment niet getoond)."
    if not paginas:
        print("    let op (como): geen wedstrijdpagina's gevonden op de kalender (zie scripts/diagnose/como-overzicht.txt)")
        t.bewaar_overzicht("como")
    elif not gelezen:
        print("    let op (como): wedstrijdpagina's gelezen, maar geen status voor losse tickets gevonden (zie scripts/diagnose/como-detail.txt)")
        t.bewaar_detail("como-detail", "\n\n=====\n\n".join(f"ADRES: {a}\n\n{x}" for a, x in paginas[:3]))
    return uit


# ---------------------------------------------------------------- aansluiting
CLUBS = [
    ("atalanta", "Atalanta", "IT", "Atalanta (tickets)", "https://en.atalanta.it/ticket", haal_atalanta),
    ("torino", "Torino FC", "IT", "Torino (biglietteria)", "https://www.torinofc.it/biglietteria", haal_torino),
    ("roma", "AS Roma", "IT", "AS Roma (tickets)", "https://www.asroma.com/en/tickets/men", haal_roma),
    ("como", "Como 1907", "IT", "Como (tickets)", "https://tickets.comofootball.com/", haal_como),
]


def _maak(sleutel, naam_, land, lijstnaam, standaard, haal):
    test = os.environ.get(f"{sleutel.upper()}_TEKST_BESTAND", "")
    pagina = t.adres_uit_lijst(lijstnaam, standaard)
    return SimpleNamespace(CLUB=sleutel, NAAM=naam_, PAGINA=pagina, LAND=land, haal_op=lambda: haal(pagina, test, sleutel))


ALLE = [_maak(*c) for c in CLUBS]
