"""Leesprogramma's voor Newcastle United, Brighton & Hove Albion en Ajax.
- Newcastle: pagina 'on sale dates' met per wedstrijd het loting- en verkoopmoment voor Mags Members (Londense tijd).
- Brighton: wedstrijdlijst (thuiswedstrijden); de verkoopinformatie staat in nieuwsberichten en is (nog) niet gelezen.
- Ajax: de Eredivisie- en Conference League-pagina met de status per thuiswedstrijd (meestal uitverkocht)."""
import os
import re
from types import SimpleNamespace

from . import tekst as t
from .tekstclubs import wedstrijd
from .tekstclubs6 import MAANDEN_EN_LANG, aftrap_dt, toekomst

# ---------------------------------------------------------------- Newcastle
NC_KOP = re.compile(r"^Newcastle United vs ([^\n]+)\n([^/\n]+?)\s*/\s*[^\n]+\n\n\w+ (\d{1,2}) ([A-Za-z]+),\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)\s*KO\s*\n(.*?)(?=^Newcastle United vs |\nOFFICIAL CLUB PARTNERS|\Z)", re.M | re.S)
NC_MOMENT = re.compile(r"^(Mags Member ballot open|Mags Member Sale open):\s*\w+ (\d{1,2})(?:st|nd|rd|th)? ([A-Za-z]+),\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm|noon)", re.M)
NC_LABELS = {"mags member ballot open": "Mags Member-loting (inschrijving opent)", "mags member sale open": "Mags Member-verkoop"}
NOOT_MAGS = "Alleen voor Mags Members; seizoenkaarthouders kunnen kaarten doorsturen of wederverkopen."


def klok_en(u, m, ap):
    h = int(u)
    if ap == "noon":
        return 12, 0
    h = h % 12 + (12 if ap == "pm" else 0) if h <= 12 else h
    return h, int(m or 0)


def parse_newcastle(tekst, club="newcastle", bron=""):
    uit = []
    for k in NC_KOP.finditer(tekst):
        mnd = MAANDEN_EN_LANG.get(k.group(4).lower())
        if not mnd:
            continue
        h, mi = klok_en(k.group(5), k.group(6), k.group(7))
        d = t.jaar_voor_dag(int(k.group(3)), mnd, h, mi, t.LONDEN, terug=20)
        if not d:
            continue
        aftrap = t.tekst_fmt(d)
        if not toekomst(aftrap):
            continue
        fases = []
        for m in NC_MOMENT.finditer(k.group(8)):
            mm = MAANDEN_EN_LANG.get(m.group(3).lower())
            if not mm:
                continue
            hh, mi2 = klok_en(m.group(4), m.group(5), m.group(6))
            v = t.jaar_voor(int(m.group(2)), mm, hh, mi2, d, t.LONDEN)
            if v:
                fases.append(["lid", t.tekst_fmt(v), NC_LABELS[m.group(1).lower()]])
        fases.sort(key=lambda f: f[1])
        uit.append(wedstrijd(club, k.group(1).strip(), k.group(2).strip(), aftrap, fases=fases, nu=False, info=not fases,
                             noot=NOOT_MAGS, bron=bron))
    return uit


def haal_newcastle(pagina, test, sleutel="newcastle"):
    return parse_newcastle(t.haal_tekst(pagina, test), sleutel, pagina)


# ---------------------------------------------------------------- Brighton
BR_MAAND = re.compile(r"^(January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})$", re.M)
BR_RIJ = re.compile(r"^\w+ (\d{1,2}) ([A-Za-z]{3})\n(\d{1,2}):(\d{2})\n(am|pm)\n(?:GMT(?:[+-]\d+)?|BST)\n[^\n]+\n(?:Watch On\n)?([^\n]+)\n([^\n]+)\nMATCH CENTRE", re.M)
BR_EUROPA = {"universitatea craiova", "monaco", "panathinaikos"}
NOOT_BRIGHTON = "Verkoopmomenten staan in een nieuwsbericht per wedstrijd en worden hier (nog) niet getoond."
BR_NAMEN = {"Spurs": "Tottenham Hotspur", "Forest": "Nottingham Forest", "Man Utd": "Manchester United", "Man City": "Manchester City",
            "Villa": "Aston Villa", "Palace": "Crystal Palace", "Newcastle": "Newcastle United"}


def parse_brighton(tekst, club="brighton", bron=""):
    uit, gezien = [], set()
    for m in BR_RIJ.finditer(tekst):
        if m.group(6).strip().lower() != "albion":
            continue
        mnd = t.MAANDEN_EN.get(m.group(2).lower())
        if not mnd:
            continue
        h, mi = klok_en(m.group(3), m.group(4), m.group(5))
        d = t.jaar_voor_dag(int(m.group(1)), mnd, h, mi, t.LONDEN, terug=20)
        if not d:
            continue
        aftrap = t.tekst_fmt(d)
        tegen = BR_NAMEN.get(m.group(7).strip(), m.group(7).strip())
        if (tegen, aftrap) in gezien or not toekomst(aftrap):
            continue
        gezien.add((tegen, aftrap))
        comp = "UEFA" if tegen.lower() in BR_EUROPA else "Premier League"
        uit.append(wedstrijd(club, tegen, comp, aftrap, nu=False, info=True, noot=NOOT_BRIGHTON, bron=bron))
    return uit


def haal_brighton(pagina, test, sleutel="brighton"):
    return parse_brighton(t.haal_tekst(pagina, test, locale="en-GB"), sleutel, pagina)


# ---------------------------------------------------------------- Ajax
AJ_RIJ = re.compile(r"^Ajax - ([^\n]+)\n\n\w+ (\d{1,2}) ([a-z]+), (\d{1,2}):(\d{2}) uur\n\n(.*?)(?=^Ajax - |^Ticketshop\nMobile|^Nieuw: |^Mobile tickets\n\n|\Z)", re.M | re.S)
AJ_LOS = re.compile(r"(?:Losse kaartverkoop|Reguliere kaarten)\s*\t?\s*(🔴|🟢|🟠|🟡)?\s*([^\n]+)")
NOOT_UITVERKOCHT = "Losse kaarten zijn uitverkocht; via Resale komen soms kaarten vrij."
NOOT_CLUBCARD = " Voor deze wedstrijd is een Club Card verplicht."


def parse_ajax(tekst, club="ajax", comp="Eredivisie", bron=""):
    uit = []
    for k in AJ_RIJ.finditer(tekst):
        mnd = t.MAANDEN_NL_LANG.get(k.group(3).lower())
        if not mnd:
            continue
        d = t.jaar_voor_dag(int(k.group(2)), mnd, int(k.group(4)), int(k.group(5)), t.NL, terug=20)
        if not d:
            continue
        aftrap = t.tekst_fmt(d)
        if not toekomst(aftrap):
            continue
        blok = k.group(6)
        los = AJ_LOS.search(blok)
        status = los.group(2).strip().lower() if los else ""
        club_card = "club card-verplichting" in blok.lower()
        if "uitverkocht" in status:
            noot, nu, info = NOOT_UITVERKOCHT, False, False
        elif status.startswith(("open", "beschikbaar")):
            noot, nu, info = "Losse kaarten zijn nu te koop.", True, False
        else:
            noot, nu, info = "Verkoopmomenten niet getoond.", False, True
        if club_card:
            noot += NOOT_CLUBCARD
        uit.append(wedstrijd(club, k.group(1).strip(), comp, aftrap, nu=nu, info=info, noot=noot, bron=bron))
    return uit


# ---- Ajax: verkoopberichten in de nieuwsarchief (lopende tekst, per bericht anders opgebouwd)
AJ_DAG = re.compile(r"(?:(?:maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag)\s+)?(\d{1,2})\s+(januari|februari|maart|april|mei|juni|juli|augustus|september|oktober|november|december)\b", re.I)
AJ_TIJD = re.compile(r"(?<![\d.:])(\d{1,2})[:.](\d{2})(?![\d])")  # 10:00 en 10.00
AJ_GROEPEN = [("seizoenkaarthouders", "seizoen", "Seizoenkaarthouders"), ("supportersvereniging", "lid", "Leden Supportersvereniging"),
              ("club card", "clubkaart", "Club Card-houders"), ("geverifieerd account", "vrij", "Vrije verkoop (geverifieerd account)")]
AJ_STOP = re.compile(r"^(F-Side|Mindervalid\w*|Mobile tickets|Kaartverkoop uitwedstrijd|Gerelateerde artikelen)\s*$", re.M)
AJ_ZIN = re.compile(r"(?<=[.!?])\s+|\n+")
AJ_KLEIN = {"fc", "sc", "afc", "sv", "vfb", "ac", "as", "us", "ssc", "bk", "fk", "de", "den", "van"}


def ajax_fases_uit_artikel(tekst, aftrap_nl):
    """Geeft (fases, reden). fases is None als het bericht niet betrouwbaar te lezen is."""
    kop = AJ_STOP.search(tekst)
    start = tekst.find("Kaarten vanaf")
    if start < 0:
        start = tekst.find("Verkoopschema")
    if start < 0:
        return None, "geen verkoopschema in tekst"
    deel = tekst[start:kop.start() if kop and kop.start() > start else len(tekst)]
    huidige_dag = None
    fases = []
    for zin in AJ_ZIN.split(deel):
        laag = zin.lower()
        groepen = [g for g in AJ_GROEPEN if g[0] in laag]
        if "mindervalid" in laag:
            continue
        dag = AJ_DAG.search(zin)
        if dag:
            mnd = t.MAANDEN_NL_LANG.get(dag.group(2).lower())
            huidige_dag = (int(dag.group(1)), mnd) if mnd else huidige_dag
        tijden = AJ_TIJD.findall(zin)
        if groepen and dag and not tijden and len(groepen) == 1 and huidige_dag:  # 'Een dag later, op donderdag 26 november, krijgen ook Club Card-houders ...': alleen de dag, geen uur
            moment = t.jaar_voor(huidige_dag[0], huidige_dag[1], 0, 0, aftrap_nl, t.NL)
            if moment:
                fases.append([groepen[0][1], t.tekst_fmt(moment)[:10], groepen[0][2]])
            continue
        if not groepen or not tijden:
            continue
        if len(groepen) > 1 or len(tijden) > 1:
            return None, "meerdere groepen of tijden in een zin"
        if not huidige_dag:
            return None, "tijd zonder datum"
        h, mi = int(tijden[0][0]), int(tijden[0][1])
        moment = t.jaar_voor(huidige_dag[0], huidige_dag[1], h, mi, aftrap_nl, t.NL)
        if not moment:
            return None, "verkoopmoment valt na de aftrap"
        fases.append([groepen[0][1], t.tekst_fmt(moment), groepen[0][2]])
    if len(fases) < 2 or not any(f[0] == "vrij" for f in fases):
        return None, "verkoopschema onvolledig (geen vrije verkoop gevonden)"
    if [f[1] for f in fases] != sorted(f[1] for f in fases):
        return None, "volgorde van verkoopmomenten klopt niet"
    return fases, ""


def ajax_wedstrijden_bij(tekst, wedstrijden):
    """De toekomstige thuiswedstrijden waarvan de tegenstander in de aanhef van het bericht staat (een bericht kan twee wedstrijden met hetzelfde verkoopschema noemen)."""
    aanhef = tekst[:1200].lower()
    gevonden = []
    for w in wedstrijden:
        woorden = [x for x in re.split(r"[^\w]+", w["tegen"].lower()) if x and x not in AJ_KLEIN]
        if woorden and all(x in aanhef for x in woorden):
            gevonden.append(w)
    return gevonden if 1 <= len(gevonden) <= 3 else []


AJAX_EXTRA = ["https://www.ajax.nl/artikelen/informatie-kaartverkoop-thuisduels-ajax-in-eredivisie-in-januari/"]
# Bericht met alle resterende thuiswedstrijden van het seizoen en een gedeeld verkoopschema (zonder jaartallen: het jaar volgt uit 'Datum: dd.mm.jjjj')
AJAX_SCHEMA = ["https://www.ajax.nl/artikelen/kaartverkoop-vriendenloterij-eredivisie-wedstrijden-2027/"]
AJ_THUIS = re.compile(r"^Ajax\s*[\u2013\u2014-]\s*([^,\n]+?),\s*(?:maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag)\s+(\d{1,2})\s+(" + "|".join(t.MAANDEN_NL_LANG) + r")\s*,?\s*(\d{1,2})[:.](\d{2})\s*uur", re.M | re.I)
AJ_NAAM = {"sparta": "Sparta Rotterdam"}
NOOT_GEEN_VRIJ = "Geen vrije verkoop voor deze wedstrijd."


def _aj_jaar(dag, mnd, anker):
    """Jaar van een datum zonder jaartal: het eerstvolgende voorkomen op of na de publicatiedatum van het bericht."""
    return anker.year + (1 if (mnd, dag) < (anker.month, anker.day) else 0)


def parse_ajax_schema(tekst, club="ajax", bron=""):
    """Wedstrijden met verkoopschema uit het bericht 'Kaartverkoop ... wedstrijden'. Geeft (rijen, reden); rijen is leeg als het schema niet betrouwbaar te lezen is."""
    import datetime
    dm = re.search(r"Datum:\s*(\d{1,2})\.(\d{1,2})\.(\d{4})", tekst)
    if not dm:
        return [], "geen publicatiedatum in het bericht"
    anker = datetime.date(int(dm.group(3)), int(dm.group(2)), int(dm.group(1)))
    wedstrijden = []
    for k in AJ_THUIS.finditer(tekst):
        mnd = t.MAANDEN_NL_LANG[k.group(3).lower()]
        wedstrijden.append((AJ_NAAM.get(k.group(1).strip().lower(), k.group(1).strip()), int(k.group(2)), mnd, int(k.group(4)), int(k.group(5))))
    if not wedstrijden:
        return [], "geen thuiswedstrijden in het bericht"
    start = tekst.find("Verkoopschema")
    einde = min([i for i in (tekst.find("Mobile tickets", start), tekst.find("Familievak", start)) if i > 0] or [len(tekst)])
    deel = tekst[start:einde] if start >= 0 else ""
    if not deel:
        return [], "geen verkoopschema in het bericht"
    # per groep: (alleen_klassieker, geldt_niet_voor_klassieker, dag, mnd, uur, minuut)
    momenten = {}
    laatste = None
    for zin in AJ_ZIN.split(deel):
        laag = zin.lower()
        if "mindervalid" in laag or "visuele beperking" in laag:
            continue
        groep = next((g for g in AJ_GROEPEN if g[0] in laag), None)
        if groep is None and "een dag later" in laag and laatste:
            groep = laatste
        d, u = AJ_DAG.search(zin), AJ_TIJD.search(zin)
        if groep is None or not d or not u:
            continue
        laatste = groep
        soort = "klassieker" if ("klassieker" in laag or "feyenoord" in laag) else ("overige" if "overige" in laag else "alle")
        momenten.setdefault(groep[1], {})[soort] = (int(d.group(1)), t.MAANDEN_NL_LANG[d.group(2).lower()], int(u.group(1)), int(u.group(2)), groep[2])
    geen_vrij_feyenoord = bool(re.search(r"Feyenoord\s+is\s+er\s+geen\s+vrije\s+verkoop", tekst, re.I))
    uit = []
    for naam, dag, mnd, uur, minuut in wedstrijden:
        aftrap = datetime.datetime(_aj_jaar(dag, mnd, anker), mnd, dag, uur, minuut)
        if not toekomst(t.tekst_fmt(aftrap)):
            continue   # al gespeeld
        klassieker = naam.lower().startswith("feyenoord")
        fases = []
        for groep in ("seizoen", "lid", "clubkaart", "vrij"):
            opties = momenten.get(groep, {})
            if groep == "vrij" and klassieker and geen_vrij_feyenoord:
                continue
            kies = opties.get("klassieker") if klassieker and "klassieker" in opties else opties.get("overige") if not klassieker and "overige" in opties else opties.get("alle") or opties.get("overige" if klassieker else "klassieker")
            if klassieker and "klassieker" not in opties and "alle" not in opties:
                kies = None
            if not kies:
                return [], f"verkoopmoment voor '{groep}' niet gevonden ({naam})"
            m = datetime.datetime(_aj_jaar(kies[0], kies[1], anker), kies[1], kies[0], kies[2], kies[3])
            if m > aftrap:
                return [], f"verkoopmoment ({groep}) valt na de aftrap ({naam})"
            fases.append([groep, t.tekst_fmt(m), kies[4]])
        if [f[1] for f in fases] != sorted(f[1] for f in fases):
            return [], f"volgorde van de verkoopmomenten klopt niet ({naam})"
        uit.append(wedstrijd(club, naam, "Eredivisie", aftrap, fases=fases, noot=NOOT_GEEN_VRIJ if klassieker and geen_vrij_feyenoord else "", bron=bron))
    return uit, ""


def _zelfde_wedstrijd(a, b):
    import datetime
    da, db = datetime.date.fromisoformat(a["aftrap"][:10]), datetime.date.fromisoformat(b["aftrap"][:10])
    wa = {x for x in re.split(r"[^\w]+", a["tegen"].lower()) if x and x not in AJ_KLEIN}
    wb = {x for x in re.split(r"[^\w]+", b["tegen"].lower()) if x and x not in AJ_KLEIN}
    return abs((da - db).days) <= 1 and bool(wa & wb or wa <= wb or wb <= wa)


def verwerk_ajax_schema(rijen, nieuw):
    """Voeg de wedstrijden uit het schemabericht toe aan de gelezen rijen; een rij met verkoopinfo of status van de kaartpagina blijft staan."""
    for w in nieuw:
        bestaand = [x for x in rijen if _zelfde_wedstrijd(x, w)]
        if not bestaand:
            rijen.append(w)
            continue
        for x in bestaand:
            if not x.get("fases") and not x.get("nu") and "uitverkocht" not in x.get("noot", "").lower():
                x["fases"], x["info"], x["bron"] = w["fases"], False, w["bron"]
                x["noot"] = w["noot"] or ("" if x.get("noot", "").startswith("Verkoopmomenten niet getoond") else x.get("noot", ""))


def haal_ajax(pagina, test, sleutel="ajax"):
    uit = parse_ajax(t.haal_tekst(pagina, test), sleutel, "Eredivisie", pagina)
    eur = t.adres_uit_lijst("Ajax (Conference League)", "https://www.ajax.nl/fans/conference-league/")
    try:
        tekst = t.haal_tekst(eur, os.environ.get("AJAX_EUROPA_TEKST_BESTAND", ""))
        uit += parse_ajax(tekst, sleutel, "Conference League", eur)
    except Exception:  # noqa: BLE001
        pass
    # verkoopberichten: de archiefpagina toont de nieuwste berichten; eerdere fases blijven door update.py bewaard
    testmap = os.environ.get("AJAX_ARTIKEL_MAP", "")
    try:
        artikelen = t.haal_paginas("https://www.ajax.nl/artikelen", r"/artikelen/informatie-(over-)?(losse-)?kaartverkoop", 6, testmap)
    except Exception:  # noqa: BLE001
        artikelen = []
    if not testmap:  # bekende berichten die niet meer in het archief staan maar nog lopen
        for adres in AJAX_EXTRA:
            if not any(a == adres for a, _ in artikelen):
                try:
                    artikelen.append((adres, t.haal_tekst(adres)))
                except Exception as fout:  # noqa: BLE001
                    print(f"    let op (ajax): bericht niet gelezen ({adres}): {str(fout).splitlines()[0][:100]}")
    if not testmap:   # bericht met het verkoopschema van alle resterende thuiswedstrijden
        for adres in AJAX_SCHEMA:
            try:
                nieuw, reden = parse_ajax_schema(t.haal_tekst(adres), sleutel, adres)
            except Exception as fout:  # noqa: BLE001
                print(f"    let op (ajax): bericht niet gelezen ({adres}): {str(fout).splitlines()[0][:100]}")
                continue
            if not nieuw:
                print(f"    let op (ajax): verkoopschema niet betrouwbaar gelezen ({reden}): {adres}")
                continue
            verwerk_ajax_schema(uit, nieuw)
            print(f"    info (ajax): verkoopschema gelezen: {len(nieuw)} thuiswedstrijden ({nieuw[0]['aftrap'][:10]} t/m {nieuw[-1]['aftrap'][:10]})")
    for adres, tekst in artikelen:
        ws = ajax_wedstrijden_bij(tekst, uit)
        if not ws:
            print(f"    let op (ajax): kaartverkoopbericht niet aan een wedstrijd te koppelen, overgeslagen: {adres}")
            continue
        for w in ws:
            fases, reden = ajax_fases_uit_artikel(tekst, aftrap_dt(w["aftrap"]))
            if not fases:
                print(f"    let op (ajax): kaartverkoopbericht niet betrouwbaar gelezen ({reden}): {adres}")
                continue
            w["fases"] = fases
            w["info"] = False
            w["bron"] = adres
    return uit


def verrijk_ajax(wedstrijden, artikelen=None):
    """Rijen uit de wedstrijdlijst ('Verkoopinfo volgt') krijgen de fases uit het kaartverkoopbericht als dat bericht hun tegenstander noemt."""
    if not wedstrijden:
        return
    if artikelen is None:
        artikelen = []
        for adres in AJAX_EXTRA:
            try:
                artikelen.append((adres, t.haal_tekst(adres)))
            except Exception as fout:  # noqa: BLE001
                print(f"    let op (ajax): bericht niet gelezen ({adres}): {str(fout).splitlines()[0][:100]}")
    for adres, tekst in artikelen:
        for w in ajax_wedstrijden_bij(tekst, [x for x in wedstrijden if x.get("info", True) and not x.get("fases")]):
            fases, reden = ajax_fases_uit_artikel(tekst, aftrap_dt(w["aftrap"]))
            if fases:
                w["fases"], w["info"], w["noot"], w["bron"] = fases, False, "", adres


CLUBS = [
    ("newcastle", "Newcastle United", "EN", "Newcastle (verkoopdata)", "https://www.newcastleunited.com/en/tickets/ticket-information/on-sale-dates", haal_newcastle),
    ("brighton", "Brighton & Hove Albion", "EN", "Brighton (wedstrijden)", "https://www.brightonandhovealbion.com/fixtures-first-team-men", haal_brighton),
    ("ajax", "AFC Ajax", "NL", "Ajax (Eredivisie)", "https://www.ajax.nl/fans/kaartverkoop-eredivisie/", haal_ajax),
]


def _maak(sleutel, naam_, land, lijstnaam, standaard, haal):
    test = os.environ.get(f"{sleutel.upper()}_TEKST_BESTAND", "")
    pagina = t.adres_uit_lijst(lijstnaam, standaard)
    return SimpleNamespace(CLUB=sleutel, NAAM=naam_, PAGINA=pagina, LAND=land, haal_op=lambda: haal(pagina, test, sleutel))


ALLE = [_maak(*c) for c in CLUBS]
