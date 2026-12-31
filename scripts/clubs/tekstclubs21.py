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
TIJD = re.compile(r"(?<![\d.:])(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\b|(?<![\d.:])(\d{1,2}):(\d{2})(?!\d)|(?<![\d.:])(12)\s*noon\b|\bmid-?day\b", re.I)
STOP_ZIN = re.compile(r"\b(close|closes|closing|deadline|until|ends?|downloads?|forwarding|upgrades?|exchange|hospitality|parking|coach|kick-?off|ko)\b", re.I)
WIDGET = re.compile(r"\b(?:MON|TUE|WED|THU|FRI|SAT|SUN)\s+(\d{1,2})\s+([A-Z]{3})\s*\n\s*(\d{1,2}):(\d{2})\s*\n\s*([A-Z][A-Z .&'’-]+?)\s*\n\s*(HOME|AWAY)\b", re.I)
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
    st = re.search(r"\bat (\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm)) on the following", tekst, re.I)
    standaard = tijd_in(st.group(1)) if st else None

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
            begint = bool(re.match(r"\s*" + DAGEN, s, re.I))
            if not d or (STOP_ZIN.search(s) and not begint) or len(s) > 220:
                continue
            rest = DATUM.sub(" ", s)
            rest = TIJD.sub(" ", rest)
            g = groep_van(rest)
            aud = rest
            tijd = tijd_in(re.split(r"\b(?:until|held)\b", s)[0] if begint else s) or (standaard if begint else None)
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


# Bijnamen die in clubberichten de plaats van de clubnaam innemen ('The Rams' = Derby County)
BIJNAMEN = {"the rams": "Derby County", "rams": "Derby County", "the robins": "Bristol City", "robins": "Bristol City",
            "the owls": "Sheffield Wednesday", "the blades": "Sheffield United", "the potters": "Stoke City", "the baggies": "West Bromwich Albion",
            "the hornets": "Watford", "the lions": "Millwall", "the swans": "Swansea City", "the foxes": "Leicester City",
            "the tykes": "Barnsley", "the cobblers": "Northampton Town", "the posh": "Peterborough United"}
KLEIN_TOEGESTAAN = {"and", "of", "de", "la", "del", "van", "der", "den", "&", "on", "upon", "the"}


def _echte_naam(tegen):
    """'The Rams' -> 'Derby County'; 'Robins travel to Norfolk later that week' -> 'Bristol City'; een 'naam' met gewone woorden erin is geen club (None)."""
    k = tegen.strip().lower()
    if k in BIJNAMEN:
        return BIJNAMEN[k]
    for bijnaam, naam in BIJNAMEN.items():
        if k.startswith(bijnaam + " "):
            return naam
    if any(w.islower() and w not in KLEIN_TOEGESTAAN for w in re.findall(r"[A-Za-z]+", tegen)):
        return None
    return tegen.strip()


def _bouw(club, tegen, aftrap, fases, tekst, bron, nu=False):
    if not aftrap or not toekomst(aftrap):
        return None
    tegen = NAMEN.get(tegen.strip().lower(), tegen.strip())
    oorspronkelijk = tegen
    tegen = _echte_naam(tegen)
    if not tegen:
        print(f"    let op ({club}): tegenstander '{oorspronkelijk}' lijkt geen clubnaam; wedstrijd overgeslagen")
        return None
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


BI_TABEL = re.compile(r"^[ \t]*([^\n]*?(?:\bsth\b|season|general sale|member)[^\n]*?)\s*[–-]\s*(\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm))\s+(?:" + DAGEN + r",?\s+)?(\d{1,2})" + ORD + r"\s+(" + MND + r")\b", re.I | re.M)


def fases_uit_tabel(tekst):
    """Tabel 'On Sale to | On Sale From': links 'Online – General Sale – 2pm', rechts 'Wednesday 16 December'.
    Online-only krijgt het achtervoegsel 'online'; alle kanalen samen (of alleen telefoon/loket) krijgen een eigen label."""
    uit, gezien = [], set()
    for m in BI_TABEL.finditer(tekst):
        aud = m.group(1)
        g = groep_van(aud)
        tm = tijd_in(m.group(2))
        mom = moment(m.group(3), m.group(4), tm[0], tm[1]) if g and tm else None
        if not mom or (g, mom) in gezien:
            continue
        gezien.add((g, mom))
        online = bool(re.search(r"\bonline\b", aud, re.I))
        loket = bool(re.search(r"phone|counter|office", aud, re.I))
        lab = label_van(g, aud)
        if online and not loket:
            lab += " – online"
        elif loket and not online:
            lab += " – telefoon/loket"
        uit.append([g, mom, lab])
    return sorted(uit, key=lambda f: f[1])


def parse_birmingham(tekst, club="birmingham", bron=""):
    kop = re.search(r"Ticket Details:\s*Birmingham City\s+v\s+([^\n]+)", tekst, re.I)  # alleen echte kaartberichten; geen video's ('... Live On Blues+') of ander nieuws
    tegen = kop.group(1).strip(" .") if kop else None
    if tegen and tegen.isupper():   # de site toont de titel in hoofdletters
        tegen = tegen.title()
    if not tegen or "women" in tegen.lower() or re.search(r"blues\+|live on|highlights|reaction", tegen, re.I) or _vrouwen(tekst, tegen):
        return None
    return _bouw(club, tegen, _aftrap_zin(tekst), fases_uit_tabel(tekst) or fases_uit_tekst(tekst, "voor"), tekst, bron)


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


def parse_qpr_lijst(tekst, club, bron):
    """Bericht 'Jan & Feb home games on sale': een kaartje per thuiswedstrijd; nu te koop voor leden en seizoenkaarthouders, vrije verkoop vier weken voor de wedstrijd."""
    if not re.search(r"now on sale to", tekst, re.I):
        return []
    noot = "Nu te koop voor Hoops Members en seizoenkaarthouders. De vrije verkoop start vier weken voor de wedstrijd (tijd niet bekend gemaakt)."
    uit = []
    for w in QPR_KAART.finditer(tekst):
        a = moment(w.group(1), w.group(2), int(w.group(3)), int(w.group(4)), terug=45)
        x = _bouw(club, w.group(5), a, [], tekst, bron, nu=True)
        if x:
            x["noot"] = noot
            x["info"] = False
            uit.append(x)
    return uit


QPR_KAART = re.compile(r"\b(?:MON|TUE|WED|THU|FRI|SAT|SUN)\s+(\d{1,2})\s+([A-Z]{3})\s*\n\s*(\d{1,2}):(\d{2})\s*\n\s*([A-Z][A-Z .&'’-]+?)\s*\n\s*HOME\b")


def parse_qpr(tekst, club="qpr", bron=""):
    tegen = _tegen_v(tekst, ("qpr", "queens park"))
    if not tegen:
        return parse_qpr_lijst(tekst, club, bron)
    w = QPR_WIDGET.search(tekst)
    aftrap = moment(w.group(1), w.group(2), int(w.group(3)), int(w.group(4)), terug=45) if w else _aftrap_zin(tekst)
    return _bouw(club, tegen, aftrap, fases_uit_tekst(tekst, "voor"), tekst, bron, nu=_nu(tekst))


def haal_qpr(pagina, test, sleutel="qpr"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/[a-z0-9-]*(?:ticket|on-sale)[a-z0-9-]*/", parse_qpr, "QPR", EXTRA["qpr"])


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
        if w.group(6).upper() != "HOME":
            continue
        a = moment(w.group(1), w.group(2), int(w.group(3)), int(w.group(4)), terug=45)
        x = _bouw(club, w.group(5), a, fases, tekst, bron)
        if x:
            uit.append(x)
    return uit


def haal_sheffield(pagina, test, sleutel="sheffield-united"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/[a-z0-9-]*home-ticket[a-z0-9-]*/", lambda x, c, b: parse_widget_artikel(x, c, b, "na"), "SHEFFIELD", EXTRA["sheffield-united"])


def haal_millwall(pagina, test, sleutel="millwall"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/tickets---[a-z0-9-]+/", lambda x, c, b: parse_widget_artikel(x, c, b, "voor"), "MILLWALL")


def haal_middlesbrough(pagina, test, sleutel="middlesbrough"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/[a-z0-9-]*(?:on-sale|ticket)[a-z0-9-]*/", lambda x, c, b: parse_widget_artikel(x, c, b, "voor"), "MIDDLESBROUGH", EXTRA["middlesbrough"])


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
        for m in re.finditer(r"([A-Z][A-Za-z.&' ]+?)(?:\s+at\s+Carrow Road)?\s+on\s+(?:" + DAGEN + r"),?\s+(" + MND + r")\s+(\d{1,2})[^.()]{0,45}?(?:\(KO\s+)?(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", s):
            kandidaten.append(m)
    kop = re.search(r"Ticket Information \|\s*(.+?)\s*\(H\)", tekst)
    enkel = kop.group(1) if kop and not re.search(r",|\band\b|&", kop.group(1)) else None
    for m in kandidaten:
        naam = re.sub(r"^.*\b(?:host|facing|face|to face|before facing)\s+", "", m.group(1)).strip()
        naam = re.sub(r"^(?:The Canaries|Canaries)\s+host\s+", "", naam)
        if enkel and enkel.lower().startswith(naam.lower()):
            naam = enkel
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
    return _lees(sleutel, pagina, r"/news/ticket-information-[a-z0-9-]+", parse_norwich, "NORWICH", EXTRA["norwich"])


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
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/[a-z0-9-]*ticket[a-z0-9-]*/", parse_portsmouth, "PORTSMOUTH", EXTRA["portsmouth"])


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


# ---------------------------------------------------------------- Wolves (een pagina met alle wedstrijden en hun status; datums in het Nederlands, tijden in UTC)
NL_MND = {"jan": 1, "feb": 2, "mrt": 3, "apr": 4, "mei": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "okt": 10, "nov": 11, "dec": 12}
WO_BLOK = re.compile(r"^Wolves\nV\n(.+?)\n[a-z]+ (\d{1,2}) ([a-z]{3}) (\d{1,2}):(\d{2}) UTC\nMolineux\n(.*?)(?=^[^\n]+\nV\n|\nBack to top|\Z)", re.M | re.S)
WO_LID = re.compile(r"Members available from (\d{2})/(\d{2})/(\d{4}) (\d{1,2}):(\d{2})")


def parse_wolves(tekst, club="wolves", bron=""):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    uit = []
    for m in WO_BLOK.finditer(tekst):
        mnd = NL_MND.get(m.group(3))
        if not mnd:
            continue
        d = t.jaar_voor_dag(int(m.group(2)), mnd, int(m.group(4)), int(m.group(5)), ZoneInfo("UTC"), terug=45)
        a = t.tekst_fmt(d) if d else None
        blok = m.group(6)
        fases = []
        lid = WO_LID.search(blok)
        if lid:
            dt = datetime(int(lid.group(3)), int(lid.group(2)), int(lid.group(1)), int(lid.group(4)), int(lid.group(5)), tzinfo=t.LONDEN).astimezone(t.NL)
            fases.append(["lid", t.tekst_fmt(dt), "Leden"])
        nu = bool(re.search(r"GENERAL SALE BUY NOW|TICKETS NOW ON SALE", blok))
        x = _bouw(club, m.group(1), a, fases, blok, bron, nu=nu)
        if x:
            uit.append(x)
    return uit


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
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/(?!away)[a-z0-9-]*tickets[a-z0-9-]*/", parse_watford, "WATFORD", EXTRA["watford"])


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
    return _lees(sleutel, pagina, r"/news/ticket-news-[a-z0-9-]+", parse_cardiff, "CARDIFF", EXTRA["cardiff"])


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
    return _lees(sleutel, pagina, r"/news/[a-z0-9-]*(?:home-games|home-tickets|ticket|on-sale|now-sale)[a-z0-9-]*", parse_bolton, "BOLTON")


# ---------------------------------------------------------------- Wrexham ('Wrexham AFC vs X (FA Cup ...)' met lijst 'Members – From ...')
WR_TITEL = re.compile(r"^Wrexham AFC vs (.+?) \(([^)]*)\)", re.M)


def parse_wrexham(tekst, club="wrexham", bron=""):
    k = WR_TITEL.search(tekst)
    if not k:
        return None
    d = datum_in(next((z for z in re.split(r"(?<=[.!?])\s+|\n", tekst) if "Racecourse" in z and datum_in(z)), ""))
    tm = tijd_in(next((z for z in re.split(r"(?<=[.!?])\s+|\n", tekst) if re.search(r"kicks? off", z, re.I)), ""))
    if not d or not tm:
        return None
    a = moment(d[0], d[1], tm[0], tm[1], terug=45)
    return _bouw(club, k.group(1), a, fases_uit_tekst(tekst, "voor"), tekst, bron, nu=_nu(tekst))


def haal_wrexham(pagina, test, sleutel="wrexham"):
    return _lees(sleutel, pagina, r"/news/\d{4}/[a-z]+/\d+/wrexham-afc-vs-[a-z0-9-]+/", parse_wrexham, "WREXHAM")


# ---------------------------------------------------------------- Derby ('TICKETS: X (H)', 'Match Date' en 'Competition')
DE_TITEL = re.compile(r"^TICKETS:\s*(.+?)\s*\(H\)[^\n]*$", re.M)
DE_DATUM = re.compile(r"(\d{1,2})" + ORD + r"\s+(" + MND + r")\s+(\d{4}),?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)


def parse_derby(tekst, club="derby", bron=""):
    k = DE_TITEL.search(tekst)
    md = re.search(r"Match Date\s*\n+\s*(.+)", tekst)
    if not k or not md:
        return None
    m = DE_DATUM.search(md.group(1))
    if not m:
        return None
    h = int(m.group(4)) % 12 + (12 if m.group(6).lower() == "pm" else 0)
    a = moment_jaar(m.group(1), m.group(2), m.group(3), h, int(m.group(5) or 0))
    comp = re.search(r"Competition\s*\n+\s*(.+)", tekst)
    x = _bouw(club, k.group(1).title(), a, [], tekst, bron, nu=bool(re.search(r"can be purchased online", tekst, re.I)))
    if x and comp and "fa cup" in comp.group(1).lower():
        x["comp"] = "FA Cup"
    return x


def haal_derby(pagina, test, sleutel="derby"):
    return _lees(sleutel, pagina, r"/news/\d{4}/\d+/tickets-[a-z0-9-]+-h(?:-\d+)?$", parse_derby, "DERBY", EXTRA["derby"])


# ---------------------------------------------------------------- Charlton ('... home fixture against X on Saturday, December 26th (3pm GMT) ...')
CH_WEDSTRIJD = re.compile(r"home (?:fixture|game|match|clash)[^.]*?against ([A-Z][A-Za-z.&' ]+?) on (?:" + DAGEN + r"),?\s+(" + MND + r")\s+(\d{1,2})" + ORD + r"\s+\((\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)


def parse_charlton(tekst, club="charlton", bron=""):
    m = CH_WEDSTRIJD.search(tekst)
    if not m:
        return None
    h = int(m.group(4)) % 12 + (12 if m.group(6).lower() == "pm" else 0)
    a = moment(m.group(3), m.group(2), h, int(m.group(5) or 0), terug=45)
    return _bouw(club, m.group(1), a, [], tekst, bron, nu=bool(re.search(r"now on general sale|are now on general sale", tekst, re.I)))


# Bericht met een lijst: 'Saturday, January 9th | Rotherham United | 3pm GMT' gevolgd door de competitie en 'Click here to buy tickets'
CH_LIJST = re.compile(r"(?:" + DAGEN + r"),?\s+(" + MND + r")\s+(\d{1,2})" + ORD + r"\s*\|\s*([A-Z][A-Za-z.&' ]+?)\s*\|\s*(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)


def parse_charlton_lijst(tekst, club="charlton", bron=""):
    tekst = tekst.replace("\xa0", " ")
    treffers = list(CH_LIJST.finditer(tekst))
    uit = []
    for i, m in enumerate(treffers):
        einde = treffers[i + 1].start() if i + 1 < len(treffers) else m.end() + 400
        stuk = tekst[m.start():einde][:400]
        if not re.search(r"buy tickets|tickets from|tickets:", stuk, re.I):
            continue
        h = int(m.group(4)) % 12 + (12 if m.group(6).lower() == "pm" else 0)
        a = moment(m.group(2), m.group(1), h, int(m.group(5) or 0), terug=45)
        w = _bouw(club, m.group(3), a, [], stuk, bron, nu=True)
        if w:
            w["info"], w["noot"] = False, "Kaarten zijn te koop (startmoment niet vermeld)."
            uit.append(w)
    return uit


def parse_charlton_alles(tekst, club="charlton", bron=""):
    uit = parse_charlton_lijst(tekst, club, bron)
    een = parse_charlton(tekst, club, bron)
    if een and not any(x["tegen"] == een["tegen"] and x["aftrap"][:10] == een["aftrap"][:10] for x in uit):
        uit.append(een)
    return uit


def haal_charlton(pagina, test, sleutel="charlton"):
    return _lees(sleutel, pagina, r"/news/[a-z0-9-]*ticket[a-z0-9-]*", parse_charlton_alles, "CHARLTON", EXTRA["charlton"])


# ---------------------------------------------------------------- Bristol City ('Two more home games on priority sale': 'home matches with A and B', 'on Saturday, January 23rd (3pm)', 'general sale ... on Monday, November 23rd (10am)')
BC_MET = re.compile(r"home (?:matches|games|fixtures|match|game|fixture) (?:with|against|versus|v)\s+(.+?)\s+(?:are|is|go|goes|will)\b", re.I)
BC_DATUM = re.compile(r"on\s+(?:" + DAGEN + r"),?\s+(" + MND + r")\s+(\d{1,2})" + ORD + r"\s*\((\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\)", re.I)
BC_ALG = re.compile(r"general sale[^.]*?on\s+(?:" + DAGEN + r"),?\s+(" + MND + r")\s+(\d{1,2})" + ORD + r"\s*\((\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\)", re.I)


def parse_bristol(tekst, club="bristol-city", bron=""):
    tekst = tekst.replace("\xa0", " ")
    mt = BC_MET.search(tekst)
    if not mt:
        return []
    namen = [n.strip() for n in re.split(r"\s*,\s*|\s+and\s+", mt.group(1)) if n.strip()]
    zin = tekst[mt.end():]
    datums = []
    for m in BC_DATUM.finditer(zin):
        if re.search(r"general sale", zin[max(0, m.start() - 60):m.start()], re.I):
            continue  # dit is het begin van de vrije verkoop, geen aftrap
        datums.append(m)
    if not namen or len(namen) != len(datums):
        return []
    fases = []
    ma = BC_ALG.search(tekst)
    if ma:
        h = int(ma.group(3)) % 12 + (12 if ma.group(5).lower() == "pm" else 0)
        mom = moment(ma.group(2), ma.group(1), h, int(ma.group(4) or 0), terug=45)
        if mom:
            fases.append(["vrij", mom, "Vrije verkoop"])
    uit = []
    for n, m in zip(namen, datums):
        h = int(m.group(3)) % 12 + (12 if m.group(5).lower() == "pm" else 0)
        a = moment(m.group(2), m.group(1), h, int(m.group(4) or 0), terug=45)
        x = _bouw(club, n, a, fases, tekst, bron, nu=bool(fases) and fases[0][1] <= __import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M"))
        if x:
            x["noot"] = "Eerst een voorverkoop voor City Members; daarna de vrije verkoop." if fases else ""
            uit.append(x)
    return uit


def haal_bristol(pagina, test, sleutel="bristol-city"):
    return _lees(sleutel, pagina, r"/(?:news|ticket-information)/[a-z0-9-]*(?:sale|ticket|home|game|derby|tickets)[a-z0-9-]*/", parse_bristol, "BRISTOL", EXTRA["bristol-city"])


# ---------------------------------------------------------------- hulpfunctie: pagina's lezen
EXTRA = {
    "middlesbrough": ["https://www.mfc.co.uk/news/2026/november/19/on-sale-dates-confirmed-for-festive-fixtures/"],
    "norwich": ["https://www.canaries.co.uk/news/ticket-information-wolves-charlton-and-lincoln-h"],
    "portsmouth": ["https://www.portsmouthfc.co.uk/news/2026/december/06/ticket-information-for-next-batch-of-home-games/"],
    "watford": ["https://www.watfordfc.com/news/2026/november/27/home-tickets-norwich-sheffield-united/"],
    "cardiff": ["https://www.cardiffcityfc.co.uk/news/ticket-news-winter-fixtures-ccs"],
    "bristol-city": ["https://www.bcfc.co.uk/news/two-more-home-games-set-for-sale/"],
    "derby": ["https://www.dcfc.co.uk/news/2026/12/tickets-sheffield-united-h-202627"],
    "sheffield-united": ["https://www.sufc.co.uk/news/2026/december/17/preston-home-ticket-details/"],
    "qpr": ["https://www.qpr.co.uk/news/2026/december/15/jan-feb-on-sale/"],
    "charlton": ["https://www.cafc.co.uk/news/get-your-tickets-busy-january-valley"],
}


def _lees(sleutel, pagina, patroon, parser, testnaam, extra=()):
    """Lees de overzichtspagina met zijn berichten, plus een paar bekende oudere berichten die niet meer op de overzichtspagina staan maar nog lopen."""
    testmap = os.environ.get(f"{testnaam}_DETAIL_MAP", "")
    uit = []

    def toevoegen(adres, tekst):
        res = parser(tekst, sleutel, adres)
        for w in (res if isinstance(res, list) else [res]):
            if w and not any(x["tegen"] == w["tegen"] and x["aftrap"] == w["aftrap"] for x in uit):
                uit.append(w)

    for adres, tekst in t.haal_paginas(pagina, patroon, 12, testmap):
        toevoegen(adres, tekst)
    if not testmap:
        for adres in extra:
            try:
                toevoegen(adres, t.haal_tekst(adres))
            except Exception as fout:  # noqa: BLE001
                print(f"[{sleutel}] bericht niet gelezen ({adres}): {str(fout).splitlines()[0][:100]}")
    return uit


def _verken(sleutel, pagina, patroon):
    """Clubs zonder eigen lezer: pagina's lezen en bewaren voor het diagnosebestand; geen wedstrijden terug."""
    t.haal_paginas(pagina, patroon, 8, "")
    return []


def _verken_club(patroon):
    return lambda pagina, test, sleutel: _verken(sleutel, pagina, patroon)


# (sleutel, naam, land, lijstnaam, standaardadres, functie, behoud)
CLUBS = [
    ("cardiff", "Cardiff City", "EN", "Cardiff (nieuws)", "https://www.cardiffcityfc.co.uk/news", haal_cardiff, True),
    ("bolton", "Bolton Wanderers", "EN", "Bolton (nieuws)", "https://www.bwfc.co.uk/news?category=1251&field_tags_target_id=All", haal_bolton, True),
    ("wrexham", "Wrexham", "EN", "Wrexham (nieuws)", "https://www.wrexhamafc.co.uk/news", haal_wrexham, True),
    ("charlton", "Charlton Athletic", "EN", "Charlton (nieuws)", "https://www.cafc.co.uk/news", haal_charlton, True),
    ("bristol-city", "Bristol City", "EN", "Bristol City (nieuws)", "https://www.bcfc.co.uk/ticket-information/", haal_bristol, True),
    ("derby", "Derby County", "EN", "Derby (nieuws)", "https://www.dcfc.co.uk/news", haal_derby, True),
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

# Door een eerdere versie foutief gelezen wedstrijden (vrouwenelftal van Birmingham); die houden we niet vast.
for _m in ALLE:
    if _m.CLUB == "norwich":   # bijnaam en zinsdeel als tegenstander gelezen: Derby County (26 jan) en Bristol City (31 jan)
        _m.NEGEER = [("The Rams", "2027-01-26"), ("Robins Travel To Norfolk Later That Week", "2027-01-31")]
    if _m.CLUB == "birmingham":
        _m.NEGEER = [("Nottingham Forest Women", "2026-12-16"), ("Nottingham Forest", "2026-12-20"),
                     ("Nottingham Forest", "2027-01-10"), ("Arsenal", "2027-02-07")]
