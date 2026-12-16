"""Championship-clubs: de verkoopmomenten uit de ticketberichten en ticketpagina's van de clubsites.

Eerste ronde: West Ham, Birmingham, Sheffield United, Millwall, Middlesbrough, Southampton, Norwich, Portsmouth,
Swansea, Wolves, Watford, Preston, QPR, West Brom en Blackburn. De overige clubs (Wrexham, Cardiff, Charlton, Bristol City,
Derby, Bolton, Stoke, Burnley) hebben nog geen eigen lezer: die slaan alleen de pagina's op (diagnosebestanden), zodat we zien hoe hun berichten eruitzien.
Alle tijden zijn Engelse tijd; wij rekenen ze om naar Nederlandse tijd.
"""
import os
import re
from types import SimpleNamespace

from . import tekst as t
from .tekstclubs import wedstrijd
from .tekstclubs5 import DAGEN, ORD, maand, moment, mooi, regels_van, toekomst

MND = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
DATUM = re.compile(r"(?:" + DAGEN + r")\.?,?\s+(?:(\d{1,2})" + ORD + r"\s+(?:of\s+)?(" + MND + r")|(" + MND + r")\s+(\d{1,2})" + ORD + r")(?!\d)", re.I)
TIJD = re.compile(r"(?<![\d.:])(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\b|(?<![\d.:])(\d{1,2}):(\d{2})(?!\d)|(?<![\d.:])(12)\s*noon\b", re.I)
STOP_ZIN = re.compile(r"\b(close|closes|closing|deadline|until|ends?|downloads?|forwarding|upgrades?|exchange|hospitality|parking|coach|kick-?off|ko)\b", re.I)
WIDGET = re.compile(r"\b(?:MON|TUE|WED|THU|FRI|SAT|SUN)\s+(\d{1,2})\s+([A-Z]{3})\s*\n\s*(\d{1,2}):(\d{2})\s*\n\s*([A-Z][A-Z .&'’-]+?)\s*\n\s*(HOME|AWAY)\b")
COMPS = (("FA CUP", "FA Cup"), ("CARABAO", "EFL Cup"), ("EFL CUP", "EFL Cup"), ("LEAGUE CUP", "EFL Cup"), ("PAPA JOHNS", "EFL Trophy"))


NAMEN = {"qpr": "Queens Park Rangers", "wolves": "Wolverhampton Wanderers", "west brom": "West Bromwich Albion", "sheffield utd": "Sheffield United"}


def moment_jaar(dag, mnd, jaar, h, mi):
    """Engelse tijd met jaar uit de tekst -> Nederlandse tijd 'JJJJ-MM-DDTHH:MM'."""
    from datetime import datetime
    m = maand(mnd)
    if not m:
        return None
    return t.tekst_fmt(datetime(int(jaar), m, int(dag), h, mi, tzinfo=t.LONDEN).astimezone(t.NL))


def datum_in(s):
    m = DATUM.search(s)
    if not m:
        return None
    dag, mnd = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
    return (int(dag), mnd) if maand(mnd) else None


def tijd_in(s):
    m = TIJD.search(s)
    if not m:
        return None
    if m.group(3):
        h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
        return h, int(m.group(2) or 0)
    if m.group(4):
        return int(m.group(4)), int(m.group(5))
    return 12, 0


def groep_van(z):
    z = z.lower()
    if "general sale" in z or "general admission" in z or "general public" in z:
        return "vrij"
    if "season ticket" in z or "season card" in z or re.search(r"\bsth\b", z) or "half season" in z:
        return "seizoen"
    if any(w in z for w in ("member", "bondholder", "jack army", "po4", "wallwide", "ballot", "loyalty", "priority", "home group", "match pick")):
        return "lid"
    return None


def label_van(groep, aud):
    z = aud.lower()
    basis = {"seizoen": "Seizoenkaarthouders", "lid": "Leden", "vrij": "Vrije verkoop"}[groep]
    hg = re.search(r"home group ([a-z])\b", z) or re.search(r"\bin home groups? (\d)", z)
    if hg:
        basis = "Leden – Home Group " + hg.group(1).upper()
    if "bondholder" in z:
        basis = "Bondholders (seizoenstickets)" + (" – eigen stoelen" if "own" in z else " – gastenstoelen" if "guest" in z else "")
    elif "ballot" in z:
        basis += " (loting)"
    elif "additional" in z:
        basis += " (extra tickets)"
    return basis


def fases_uit_tekst(tekst, volgorde="voor"):
    """Zoek de verkoopmomenten. volgorde = 'voor': de doelgroep staat boven de datum; 'na': eronder (alleen nodig als ze niet op dezelfde regel staan)."""
    regels = regels_van(tekst)
    uit, gezien = [], set()
    ontbrekend = []

    def voeg(groep, d, tijd, aud):
        if not tijd:
            return
        mom = moment(d[0], d[1], tijd[0], tijd[1])
        if mom and (groep, mom) not in gezien:
            gezien.add((groep, mom))
            uit.append([groep or "vrij", mom, label_van(groep, aud) if groep else "Start verkoop (doelgroep niet vermeld)"])

    for i, r in enumerate(regels):
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", r):
            if re.search(r"\b(hospitality|parking|car park|coach|exchange)\b", s, re.I):
                continue
            zin = re.search(r"(?:from|at)\s+(\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm))\s+on\s+(?:" + DAGEN + r",?\s+)?(\d{1,2})" + ORD + r"\s+(" + MND + r")", s, re.I)
            if zin and re.search(r"on sale|sale", s, re.I) and maand(zin.group(3)):
                if re.search(r"\b(until|close|closes|closing|deadline)\b", s, re.I) and not re.search(r"go on sale|on sale from|sale from", s, re.I):
                    continue
                g = groep_van(s)
                if g or not any(f[1] == moment(int(zin.group(2)), zin.group(3), *tijd_in(zin.group(1))) for f in uit):
                    voeg(g, (int(zin.group(2)), zin.group(3)), tijd_in(zin.group(1)), s)
                continue
            d = datum_in(s)
            if not d or STOP_ZIN.search(s) or len(s) > 220:
                continue
            rest = DATUM.sub(" ", s)
            rest = TIJD.sub(" ", rest)
            g = groep_van(rest)
            aud = rest
            tijd = tijd_in(s)
            buren = [regels[i - 1]] if volgorde == "voor" and i else []
            buren += [regels[i + 1]] if i + 1 < len(regels) else []
            if volgorde == "na":
                buren = buren[::-1]
            if not g:
                for b in (regels[i - 1:i] if i else []) if volgorde == "voor" else (regels[i + 1:i + 2]):
                    if not datum_in(b) or not groep_van(DATUM.sub(" ", b)):
                        if groep_van(b) and not datum_in(b):
                            g, aud = groep_van(b), b
                            if not tijd:
                                tijd = tijd_in(b)
                            break
            if not g and tijd is None:
                continue
            if g:
                voeg(g, d, tijd, aud)
    return sorted(uit, key=lambda f: f[1])


def _comp(tekst, tegen=""):
    """Beker alleen als een zin over deze wedstrijd (tegenstander of 'tie') de beker noemt; het menu en gerelateerd nieuws negeren we."""
    hoofd = re.split(r"\bRELATED\b", tekst, flags=re.I)[0]
    sl = tegen.lower().split()[0] if tegen else "\0"
    for z in re.split(r"(?<=[.!?])\s+|\n", hoofd):
        zl = z.lower()
        if len(z) > 400 or "women" in zl:
            continue
        for sleutel, naam in COMPS:
            if sleutel.lower() in zl and (sl in zl or re.search(r"\btie\b|\bround\b|clash", zl)):
                return naam
    return "Championship"


def _aftrap_zin(tekst):
    """Datum en tijd van de wedstrijd uit een zin met 'kick-off' / 'KO'."""
    for s in re.split(r"(?<=[.!?])\s+|\n", tekst):
        if re.search(r"kick-?\s?off|\bko\b|kicking off|kick off", s, re.I):
            d = datum_in(s)
            tm = tijd_in(s)
            if d and tm:
                a = moment(d[0], d[1], tm[0], tm[1], terug=45)
                if a:
                    return a
    return None


def _bouw(club, tegen, aftrap, fases, tekst, bron, nu=False):
    if not aftrap or not toekomst(aftrap):
        return None
    tegen = NAMEN.get(tegen.strip().lower(), tegen.strip())
    return wedstrijd(club, mooi(tegen), _comp(tekst, tegen), aftrap, fases=fases, nu=nu, info=not fases and not nu, bron=bron)


def _nu(tekst):
    return bool(re.search(r"now on (?:general )?sale|are now on sale|now on general sale", tekst, re.I))


# ---------------------------------------------------------------- West Ham (een pagina per thuiswedstrijd)
WH_KOP = re.compile(r"^(.+?)\s*\(H\)\s*$", re.M)
WH_REGEL = re.compile(r"(?:Sky Bet Championship|Emirates FA Cup|Carabao Cup|EFL Cup)[^|\n]*\|\s*(" + DAGEN + r")\s+(\d{1,2})\s+(" + MND + r")(?:\s+(\d{4}))?,?\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)
WH_FASE = re.compile(r"^(.+?)\s+(\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm)),\s*(" + DAGEN + r")\s+(\d{1,2})\s+(" + MND + r")(?:\s*-\s*.+)?$", re.I)


def parse_west_ham(tekst, club="west-ham", bron=""):
    regels = regels_van(tekst)
    kop = None
    for i, r in enumerate(regels):
        if WH_KOP.match(r) and i + 1 < len(regels) and "|" in regels[i + 1]:
            kop = WH_KOP.match(r)
            break
    m = WH_REGEL.search(tekst)
    if not kop or not m:
        return None
    h = int(m.group(5)) % 12 + (12 if m.group(7).lower() == "pm" else 0)
    aftrap = moment(m.group(2), m.group(3), h, int(m.group(6) or 0), terug=45)
    fases, gezien = [], set()
    binnen = False
    for r in regels:
        if r.upper().startswith("SALES DATES"):
            binnen = True
            continue
        if binnen and r.lower().startswith(("all sales dates", "any further")):
            break
        if not binnen:
            continue
        f = WH_FASE.match(r)
        if not f:
            continue
        g = groep_van(f.group(1))
        tm = tijd_in(f.group(2))
        mom = moment(f.group(4), f.group(5), tm[0], tm[1]) if g and tm else None
        if mom and (g, mom) not in gezien:
            gezien.add((g, mom))
            fases.append([g, mom, label_van(g, f.group(1))])
    return _bouw(club, kop.group(1), aftrap, sorted(fases, key=lambda f: f[1]), tekst, bron)


def haal_west_ham(pagina, test, sleutel="west-ham"):
    return _lees(sleutel, pagina, r"/en/tickets/home-matches/[a-z0-9-]+-h$", parse_west_ham, "WEST_HAM")


# ---------------------------------------------------------------- 'X v Y'-berichten met een kickoffzin en een datumlijst (Birmingham, Blackburn, QPR, West Brom)
def _tegen_v(tekst, eigen):
    """Titel 'A v B' of 'A vs B' met onze club links (= thuis). Geeft de tegenstander of None."""
    for r in regels_van(tekst)[:120]:
        m = re.match(r"^(?:[A-Za-z ]{0,20}(?:details|news|information|info|tickets)?\s*[:|]\s*)?(.+?)\s+(?:v|vs\.?)\s+(.+)$", r, re.I)
        if m and len(r) < 90 and any(e in m.group(1).lower() for e in eigen):
            return m.group(2).strip(" .")
    return None


def _vrouwen(tekst, tegen):
    """Het bericht gaat over het vrouwenelftal: 'Women' of WSL in de titel of de eerste regels na de titel."""
    regels = regels_van(tekst)
    for i, r in enumerate(regels[:160]):
        if len(r) < 90 and re.search(r"\s(?:v|vs\.?)\s", r, re.I) and tegen.split()[0].lower() in r.lower():
            kop = " ".join(regels[i:i + 12])
            return bool(re.search(r"\bwomen|\bwsl\b|\bwfc\b|super league|lionesses", kop, re.I))
    return False


def parse_birmingham(tekst, club="birmingham", bron=""):
    tegen = _tegen_v(tekst, ("birmingham",))
    if not tegen or "women" in tegen.lower() or _vrouwen(tekst, tegen):
        return None
    return _bouw(club, tegen, _aftrap_zin(tekst), fases_uit_tekst(tekst, "voor"), tekst, bron)


def haal_birmingham(pagina, test, sleutel="birmingham"):
    return _lees(sleutel, pagina, r"/pages/en/media-article/ticket-details-[a-z0-9-]+", parse_birmingham, "BIRMINGHAM")


def parse_blackburn(tekst, club="blackburn", bron=""):
    tegen = _tegen_v(tekst, ("rovers", "blackburn"))
    if not tegen:
        return None
    return _bouw(club, tegen, _aftrap_zin(tekst), fases_uit_tekst(tekst, "voor"), tekst, bron, nu=_nu(tekst))


def haal_blackburn(pagina, test, sleutel="blackburn"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/ticket-news--rovers-v-[a-z0-9-]+/", parse_blackburn, "BLACKBURN")


QPR_WIDGET = re.compile(r"\b(?:MON|TUE|WED|THU|FRI|SAT|SUN)\s+(\d{1,2})\s+([A-Z]{3})\s*\n\s*(\d{1,2}):(\d{2})\s*\n\s*HOME\b")


def parse_qpr(tekst, club="qpr", bron=""):
    tegen = _tegen_v(tekst, ("qpr", "queens park"))
    if not tegen:
        return None
    w = QPR_WIDGET.search(tekst)
    aftrap = moment(w.group(1), w.group(2), int(w.group(3)), int(w.group(4)), terug=45) if w else _aftrap_zin(tekst)
    return _bouw(club, tegen, aftrap, fases_uit_tekst(tekst, "voor"), tekst, bron, nu=_nu(tekst))


def haal_qpr(pagina, test, sleutel="qpr"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/tickets-[a-z0-9-]+/", parse_qpr, "QPR")


WB_TITEL = re.compile(r"^HOME TICKET DETAILS\s*\|\s*(.+)$", re.I | re.M)
WB_AFTRAP = re.compile(r"visit .+? on (" + DAGEN + r"),?\s+(" + MND + r")\s+(\d{1,2})\s*\(ko\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\)", re.I)


def parse_west_brom(tekst, club="west-brom", bron=""):
    k = WB_TITEL.search(tekst)
    a = WB_AFTRAP.search(tekst)
    if not k or not a:
        return None
    h = int(a.group(4)) % 12 + (12 if a.group(6).lower() == "pm" else 0)
    aftrap = moment(a.group(3), a.group(2), h, int(a.group(5) or 0), terug=45)
    return _bouw(club, k.group(1), aftrap, [], tekst, bron, nu=_nu(tekst))


def haal_west_brom(pagina, test, sleutel="west-brom"):
    return _lees(sleutel, pagina, r"/news/home-ticket-details-[a-z0-9-]+", parse_west_brom, "WEST_BROM")


# ---------------------------------------------------------------- Berichten met een kaartje 'SAT 16 JAN / 15:00 / TEGENSTANDER / HOME' (Sheffield United, Millwall, Middlesbrough)
def parse_widget_artikel(tekst, club, bron, volgorde):
    uit = []
    fases = fases_uit_tekst(tekst, volgorde)
    if not fases:
        return uit
    for w in WIDGET.finditer(tekst):
        if w.group(6) != "HOME":
            continue
        a = moment(w.group(1), w.group(2), int(w.group(3)), int(w.group(4)), terug=45)
        x = _bouw(club, w.group(5), a, fases, tekst, bron)
        if x:
            uit.append(x)
    return uit


def haal_sheffield(pagina, test, sleutel="sheffield-united"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/[a-z0-9-]*-home-tickets/", lambda x, c, b: parse_widget_artikel(x, c, b, "na"), "SHEFFIELD")


def haal_millwall(pagina, test, sleutel="millwall"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/tickets---[a-z0-9-]+/", lambda x, c, b: parse_widget_artikel(x, c, b, "voor"), "MILLWALL")


def haal_middlesbrough(pagina, test, sleutel="middlesbrough"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/[a-z0-9-]*(?:on-sale|tickets)[a-z0-9-]*/", lambda x, c, b: parse_widget_artikel(x, c, b, "voor"), "MIDDLESBROUGH")


# ---------------------------------------------------------------- Southampton (bericht per wedstrijd; ook FA Cup)
SO_AFTRAP = re.compile(r"(?:face|host|welcome)s?\s+(.+?)\s+on\s+(?:" + DAGEN + r",?\s+)?(\d{1,2})" + ORD + r"\s+(" + MND + r")(?:\s+\d{4})?\s+at\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)


def parse_southampton(tekst, club="southampton", bron=""):
    m = SO_AFTRAP.search(tekst)
    if not m:
        return None
    h = int(m.group(4)) % 12 + (12 if m.group(6).lower() == "pm" else 0)
    aftrap = moment(m.group(2), m.group(3), h, int(m.group(5) or 0), terug=45)
    fases = fases_uit_tekst(tekst, "voor")
    tegen = re.split(r"\s+(?:in|at|for|to|on)\s+the\b|\s+in\s+the\b", m.group(1))[0].strip()
    return _bouw(club, tegen, aftrap, fases, tekst, bron)


def haal_southampton(pagina, test, sleutel="southampton"):
    return _lees(sleutel, pagina, r"/en/news/article/[a-z0-9-]*(?:ticket|sale|window)[a-z0-9-]*", lambda x, c, b: [parse_southampton(x, c, b)], "SOUTHAMPTON")


# ---------------------------------------------------------------- Norwich (bericht met meerdere thuiswedstrijden)
NO_WEDSTRIJD = re.compile(r"(?:host|facing|to face|face)\s+([A-Z][A-Za-z.&' ]+?)(?:\s+at\s+[A-Z][A-Za-z ]+?)?\s+on\s+(?:" + DAGEN + r",?\s+)?(" + MND + r")\s+(\d{1,2})(?:,)?[^.]{0,40}?(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)
NO_WEDSTRIJD2 = re.compile(r"(?:host|facing|to face|face)\s+([A-Z][A-Za-z.&' ]+?)(?:\s+at\s+[A-Z][A-Za-z ]+?)?\s+on\s+(?:" + DAGEN + r"),?\s+(" + MND + r")\s+(\d{1,2})[^.]{0,40}?(?:KO\s+)?(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)


def parse_norwich(tekst, club="norwich", bron=""):
    if "(H)" not in tekst[:3000]:
        return []
    fases = fases_uit_tekst(tekst, "voor")
    uit, gezien = [], set()
    kandidaten = []
    for s in re.split(r"(?<=[.!?])\s+", tekst):
        for m in re.finditer(r"([A-Z][A-Za-z.&' ]+?)(?:\s+at\s+Carrow Road)?\s+on\s+(?:" + DAGEN + r"),?\s+(" + MND + r")\s+(\d{1,2})[^.()]{0,25}?(?:\(KO\s+)?(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", s):
            kandidaten.append(m)
    for m in kandidaten:
        naam = re.sub(r"^.*\b(?:host|facing|face|to face|before facing)\s+", "", m.group(1)).strip()
        naam = re.sub(r"^(?:The Canaries|Canaries)\s+host\s+", "", naam)
        if not naam or len(naam) > 40 or naam in gezien:
            continue
        gezien.add(naam)
        h = int(m.group(4)) % 12 + (12 if m.group(6).lower() == "pm" else 0)
        a = moment(m.group(3), m.group(2), h, int(m.group(5) or 0), terug=45)
        x = _bouw(club, naam, a, fases, tekst, bron)
        if x:
            uit.append(x)
    return uit


def haal_norwich(pagina, test, sleutel="norwich"):
    return _lees(sleutel, pagina, r"/news/ticket-information-[a-z0-9-]+", parse_norwich, "NORWICH")


# ---------------------------------------------------------------- Portsmouth (tabel met een reeks thuiswedstrijden + tabel met verkoopmomenten)
PO_RIJ = re.compile(r"^(" + DAGEN + r"),?\s+(" + MND + r")\s+(\d{1,2})\s*\t+\s*([A-Za-z.&' ]+?)\s*\t+\s*(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\s*$", re.I)
PO_FASE = re.compile(r"^(.+?)\s*\t+\s*(" + DAGEN + r"),?\s+(" + MND + r")\s+(\d{1,2})\s*\((\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\)", re.I)


def parse_portsmouth(tekst, club="portsmouth", bron=""):
    fases, gezien, uit = [], set(), []
    for r in tekst.splitlines():
        r = r.strip()
        f = PO_FASE.match(r)
        if f:
            g = groep_van(f.group(1))
            h = int(f.group(5)) % 12 + (12 if f.group(7).lower() == "pm" else 0)
            mom = moment(f.group(4), f.group(3), h, int(f.group(6) or 0)) if g else None
            if mom and (g, mom) not in gezien:
                gezien.add((g, mom))
                fases.append([g, mom, label_van(g, f.group(1))])
    for r in tekst.splitlines():
        m = PO_RIJ.match(r.strip())
        if m:
            h = int(m.group(5)) % 12 + (12 if m.group(7).lower() == "pm" else 0)
            a = moment(m.group(3), m.group(2), h, int(m.group(6) or 0), terug=45)
            x = _bouw(club, m.group(4), a, sorted(fases, key=lambda f: f[1]), tekst, bron) if fases else None
            if x:
                uit.append(x)
    return uit


def haal_portsmouth(pagina, test, sleutel="portsmouth"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/ticket-information[a-z0-9-]*/", parse_portsmouth, "PORTSMOUTH")


# ---------------------------------------------------------------- Swansea (een pagina met het hele seizoen)
SW_WEDSTRIJD = re.compile(r"^Swansea City v (.+?)\*?\s*\n(" + DAGEN + r")\s+(\d{1,2})\s+(" + MND + r")\s+(\d{4})\s+\((\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\)\s*\n(?:[A-C-]\s*\n)?(" + DAGEN + r")\s+(\d{1,2})\s+(" + MND + r")\s*\n(" + DAGEN + r")\s+(\d{1,2})\s+(" + MND + r")\s*\n(" + DAGEN + r")\s+(\d{1,2})\s+(" + MND + r")", re.M | re.I)


def parse_swansea(tekst, club="swansea", bron=""):
    uit = []
    for m in SW_WEDSTRIJD.finditer(tekst):
        h = int(m.group(6)) % 12 + (12 if m.group(8).lower() == "pm" else 0)
        a = moment_jaar(m.group(3), m.group(4), m.group(5), h, int(m.group(7) or 0))
        if not a:
            continue
        fases = []
        for g, dag, mnd, naam in (("lid", m.group(10), m.group(11), "Leden (Jack Army+, Jack Army en International)"),
                                  ("seizoen", m.group(13), m.group(14), "Seizoenkaarthouders (extra tickets)"),
                                  ("vrij", m.group(16), m.group(17), "Vrije verkoop")):
            jr = int(m.group(5)) + (1 if maand(mnd) < maand(m.group(4)) and maand(mnd) < 6 <= maand(m.group(4)) else 0)
            mom = moment_jaar(dag, mnd, jr if maand(mnd) <= maand(m.group(4)) else int(m.group(5)), 10, 0)
            if mom:
                fases.append([g, mom, naam])
        x = _bouw(club, m.group(1), a, fases, "", bron)
        if x:
            uit.append(x)
    return uit


def haal_swansea(pagina, test, sleutel="swansea"):
    tekst = t.haal_tekst(pagina)
    uit = parse_swansea(tekst, sleutel, pagina)
    if not uit:
        t.LAATSTE["tekst"] = "ADRES: " + pagina + "\n\n" + tekst
    return uit


# ---------------------------------------------------------------- Wolves (een pagina met alle wedstrijden en hun status)
WO_BLOK = re.compile(r"^Wolves\nV\n(.+?)\n(" + DAGEN[:-3] + r"[a-z]*day) (\d{1,2}) (" + MND + r") (\d{1,2}):(\d{2}) UTC\nMolineux\n(.+?)\n(.*?)(?=^(?:[A-Za-z .'&]+)\nV\n|\nBack to top|\Z)", re.M | re.S)
WO_LID = re.compile(r"Members available from (\d{2})/(\d{2})/(\d{4}) (\d{1,2}):(\d{2})")


def parse_wolves(tekst, club="wolves", bron=""):
    uit = []
    for m in WO_BLOK.finditer(tekst):
        a = moment(m.group(3), m.group(4), int(m.group(5)), int(m.group(6)), terug=45)
        blok = m.group(8)
        fases = []
        lid = WO_LID.search(blok)
        if lid:
            fases.append(["lid", f"{lid.group(3)}-{lid.group(2)}-{lid.group(1)}T{int(lid.group(4)):02d}:{lid.group(5)}", "Leden"])
            # tijd is Engelse tijd; omrekenen naar Nederlandse tijd
            fases[0][1] = moment(int(lid.group(1)), _MND_NAMEN[int(lid.group(2))], int(lid.group(4)), int(lid.group(5)))
        nu = bool(re.search(r"GENERAL SALE BUY NOW|TICKETS NOW ON SALE", blok))
        x = _bouw(club, m.group(1), a, [f for f in fases if f[1]], blok, bron, nu=nu)
        if x:
            uit.append(x)
    return uit


_MND_NAMEN = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun", 7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}


def haal_wolves(pagina, test, sleutel="wolves"):
    tekst = t.haal_tekst(pagina)
    uit = parse_wolves(tekst, sleutel, pagina)
    if not uit:
        t.LAATSTE["tekst"] = "ADRES: " + pagina + "\n\n" + tekst
    return uit


# ---------------------------------------------------------------- Watford (bericht met twee thuiswedstrijden)
WA_WEDSTRIJD = re.compile(r"(?:on|then)\s+([A-Z][A-Za-z.&' ]+?)\s+\((" + DAGEN + r")\s+(" + MND + r")\s+(\d{1,2}),\s*(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\s+KO\)", re.I)


def parse_watford(tekst, club="watford", bron=""):
    fases = fases_uit_tekst(tekst, "voor")
    uit = []
    for m in WA_WEDSTRIJD.finditer(tekst):
        h = int(m.group(5)) % 12 + (12 if m.group(7).lower() == "pm" else 0)
        a = moment(m.group(4), m.group(3), h, int(m.group(6) or 0), terug=45)
        x = _bouw(club, m.group(1), a, fases, tekst, bron)
        if x:
            uit.append(x)
    return uit


def haal_watford(pagina, test, sleutel="watford"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/home-tickets-[a-z0-9-]+/", parse_watford, "WATFORD")


# ---------------------------------------------------------------- Preston (bericht per wedstrijd, o.a. FA Cup)
PR_AFTRAP = re.compile(r"(?:face|host|welcome)s?\s+(?:The\s+)?(.+?)\s+on\s+(?:" + DAGEN + r",?\s+)?(\d{1,2})" + ORD + r"\s+(" + MND + r")[^.]{0,40}?(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)
PR_TEGEN = re.compile(r"(?:Tickets?\s*[-|:]+\s*)(.+?)\s*\(", re.I)


def parse_preston(tekst, club="preston", bron=""):
    titel = next((PR_TEGEN.match(r) for r in regels_van(tekst)[:80] if PR_TEGEN.match(r)), None)
    tegen = None
    m = re.search(r"against\s+(.+?)\s+(?:will|are|is|go)", tekst)
    if titel:
        tegen = titel.group(1)
    elif m:
        tegen = m.group(1)
    a = PR_AFTRAP.search(tekst)
    if not tegen or not a:
        return None
    h = int(a.group(4)) % 12 + (12 if a.group(6).lower() == "pm" else 0)
    aftrap = moment(a.group(2), a.group(3), h, int(a.group(5) or 0), terug=45)
    fases = fases_uit_tekst(tekst, "voor")
    if "season card holder seats will be on reserve" in tekst.lower() and fases and fases[0][2].startswith("Start verkoop"):
        fases[0][0], fases[0][2] = "seizoen", "Seizoenkaarthouders (plekken gereserveerd)"
    return _bouw(club, tegen, aftrap, fases, tekst, bron)


def haal_preston(pagina, test, sleutel="preston"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/tickets---[a-z0-9-]+/", lambda x, c, b: [parse_preston(x, c, b)], "PRESTON")


# ---------------------------------------------------------------- Cardiff (bericht met een lijst 'Tegenstander – Zaterdag, 26th December - 3pm KO')
CA_REGEL = re.compile(r"^(.+?)\s+[–-]\s+(?:" + DAGEN + r"),?\s+(\d{1,2})" + ORD + r"\s+(" + MND + r")\s+[–-]\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\s+KO", re.I | re.M)


def parse_cardiff(tekst, club="cardiff", bron=""):
    if not re.search(r"now on sale", tekst, re.I):
        return []
    uit = []
    for m in CA_REGEL.finditer(tekst):
        h = int(m.group(4)) % 12 + (12 if m.group(6).lower() == "pm" else 0)
        a = moment(m.group(2), m.group(3), h, int(m.group(5) or 0), terug=45)
        x = _bouw(club, m.group(1), a, [], tekst, bron, nu=True)
        if x:
            uit.append(x)
    return uit


def haal_cardiff(pagina, test, sleutel="cardiff"):
    return _lees(sleutel, pagina, r"/news/ticket-news-[a-z0-9-]+", parse_cardiff, "CARDIFF")


# ---------------------------------------------------------------- Bolton (bericht met 'Tickets for the X fixture at 3pm on Saturday 21st November ...')
BO_REGEL = re.compile(r"Tickets for the (.+?) fixture at (\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)? on (?:" + DAGEN + r",?\s+)?(\d{1,2})" + ORD + r"\s+(" + MND + r")", re.I)


def parse_bolton(tekst, club="bolton", bron=""):
    uit = []
    for m in BO_REGEL.finditer(tekst):
        h = int(m.group(2)) % 12 + (12 if (m.group(4) or "pm").lower() == "pm" else 0)
        a = moment(m.group(5), m.group(6), h, int(m.group(3) or 0), terug=45)
        x = _bouw(club, m.group(1), a, [], tekst, bron, nu=True)
        if x:
            uit.append(x)
    return uit


def haal_bolton(pagina, test, sleutel="bolton"):
    return _lees(sleutel, pagina, r"/news/[a-z0-9-]*(?:home-games|home-tickets|tickets)[a-z0-9-]*", parse_bolton, "BOLTON")


# ---------------------------------------------------------------- hulpfunctie: pagina's lezen
def _lees(sleutel, pagina, patroon, parser, testnaam):
    testmap = os.environ.get(f"{testnaam}_DETAIL_MAP", "")
    uit = []
    for adres, tekst in t.haal_paginas(pagina, patroon, 12, testmap):
        res = parser(tekst, sleutel, adres)
        for w in (res if isinstance(res, list) else [res]):
            if w and not any(x["tegen"] == w["tegen"] and x["aftrap"] == w["aftrap"] for x in uit):
                uit.append(w)
    return uit


def _verken(sleutel, pagina, patroon):
    """Clubs zonder eigen lezer: pagina's lezen en bewaren voor het diagnosebestand; geen wedstrijden terug."""
    t.haal_paginas(pagina, patroon, 4, "")
    return []


def _verken_club(patroon):
    return lambda pagina, test, sleutel: _verken(sleutel, pagina, patroon)


# (sleutel, naam, land, lijstnaam, standaardadres, functie, behoud)
CLUBS = [
    ("cardiff", "Cardiff City", "EN", "Cardiff (nieuws)", "https://www.cardiffcityfc.co.uk/news", haal_cardiff, True),
    ("bolton", "Bolton Wanderers", "EN", "Bolton (nieuws)", "https://www.bwfc.co.uk/news?category=ticketing", haal_bolton, True),
    ("wrexham", "Wrexham", "EN", "Wrexham (nieuws)", "https://www.wrexhamafc.co.uk/news", _verken_club(r"/news/\d{4}/[a-z]+/\d+/[a-z0-9-]*(?:ticket|ballot)[a-z0-9-]*/"), True),
    ("charlton", "Charlton Athletic", "EN", "Charlton (nieuws)", "https://www.cafc.co.uk/news", _verken_club(r"/news/ticket[a-z0-9-]*"), True),
    ("bristol-city", "Bristol City", "EN", "Bristol City (nieuws)", "https://www.bcfc.co.uk/news/", _verken_club(r"/news/[a-z0-9-]*ticket[a-z0-9-]*/"), True),
    ("derby", "Derby County", "EN", "Derby (nieuws)", "https://www.dcfc.co.uk/news", _verken_club(r"/news/\d{4}/\d+/[a-z0-9-]*ticket[a-z0-9-]*"), True),
    ("west-ham", "West Ham United", "EN", "West Ham (tickets)", "https://www.whufc.com/en/tickets/home-matches", haal_west_ham, True),
    ("birmingham", "Birmingham City", "EN", "Birmingham (nieuws)", "https://www.bcfc.com/pages/en/ticket-news", haal_birmingham, True),
    ("sheffield-united", "Sheffield United", "EN", "Sheffield United (nieuws)", "https://www.sufc.co.uk/news", haal_sheffield, True),
    ("millwall", "Millwall", "EN", "Millwall (nieuws)", "https://www.millwallfc.co.uk/news", haal_millwall, True),
    ("middlesbrough", "Middlesbrough", "EN", "Middlesbrough (nieuws)", "https://www.mfc.co.uk/news", haal_middlesbrough, True),
    ("southampton", "Southampton", "EN", "Southampton (nieuws)", "https://www.southamptonfc.com/en/news/category/ticketing", haal_southampton, True),
    ("norwich", "Norwich City", "EN", "Norwich (nieuws)", "https://www.canaries.co.uk/news", haal_norwich, True),
    ("portsmouth", "Portsmouth", "EN", "Portsmouth (nieuws)", "https://www.portsmouthfc.co.uk/news", haal_portsmouth, True),
    ("swansea", "Swansea City", "EN", "Swansea (verkoopdata)", "https://www.swanseacity.com/ticketing-information/ticket-sale-dates", haal_swansea, False),
    ("wolves", "Wolverhampton Wanderers", "EN", "Wolves (tickets)", "https://www.wolves.co.uk/tickets-hospitality/", haal_wolves, False),
    ("watford", "Watford", "EN", "Watford (nieuws)", "https://www.watfordfc.com/news", haal_watford, True),
    ("preston", "Preston North End", "EN", "Preston (nieuws)", "https://www.pnefc.net/news", haal_preston, True),
    ("qpr", "Queens Park Rangers", "EN", "QPR (nieuws)", "https://www.qpr.co.uk/news", haal_qpr, True),
    ("west-brom", "West Bromwich Albion", "EN", "West Brom (nieuws)", "https://www.wba.co.uk/news", haal_west_brom, True),
    ("blackburn", "Blackburn Rovers", "EN", "Blackburn (nieuws)", "https://www.rovers.co.uk/news", haal_blackburn, True),
]


def _maak(sleutel, naam, land, lijstnaam, standaard, haal, behoud):
    test = os.environ.get(f"{sleutel.upper().replace('-', '_')}_TEKST_BESTAND", "")
    pagina = t.adres_uit_lijst(lijstnaam, standaard)
    return SimpleNamespace(CLUB=sleutel, NAAM=naam, PAGINA=pagina, LAND=land, BEHOUD=behoud, haal_op=lambda: haal(pagina, test, sleutel))


ALLE = [_maak(*c) for c in CLUBS]
