"""Premier League: Aston Villa, Hull City, Sunderland, Ipswich Town en Crystal Palace.

Villa, Hull, Sunderland en Ipswich publiceren een nieuwsbericht per thuiswedstrijd (die verdwijnen na een paar dagen van de
nieuwsoverzichtspagina, daarom bewaart update.py de wedstrijden van deze clubs: BEHOUD). Palace heeft een tabel met het hele seizoen.
Alle tijden zijn Engelse tijd; wij rekenen ze om naar Nederlandse tijd.
"""
import os
import re
import unicodedata
from types import SimpleNamespace

from . import tekst as t
from .tekstclubs import wedstrijd
from .tekstclubs12 import _jaar_voor_fase
from .tekstclubs5 import DAGEN, ORD, maand, moment, regels_van, toekomst, uur

DAG3 = r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)"
KOP = re.compile(DAG3 + r"[A-Za-z]*\s+(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{1,2}):(\d{2})\s+(.{1,40}?)\s+(HOME|AWAY)\b", re.S | re.I)
TIJD_AM = re.compile(r"(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)
MD = r"(\d{1,2})" + ORD + r"?\s+([A-Za-z]+)"


def _comp(tekst, kop="", bron=""):
    k = (kop + " " + tekst[:1200]).lower() + (" ucl" if re.search(r"[-/]ucl\b", bron) else "")
    for sleutel_c, naam_c in (("champions league", "Champions League"), ("europa league", "Europa League"), ("conference league", "Conference League"),
                              ("fa cup", "FA Cup"), ("carabao", "EFL Cup"), ("efl cup", "EFL Cup"), ("league cup", "EFL Cup"), (" ucl", "Champions League")):
        if sleutel_c in k:
            return naam_c
    return "Premier League"


def _kop(tekst):
    m = KOP.search(tekst)
    if not m or m.group(6).upper() != "HOME":
        return None
    aftrap = moment(m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), terug=20)
    if not aftrap or not toekomst(aftrap):
        return None
    tegen = " ".join(m.group(5).split())
    tegen = re.sub(r"^(?:more info|match info|info|tickets?|buy tickets)\s+", "", tegen, flags=re.I)   # knoppen op het kaartje, geen clubnaam
    if len(tegen) > 40 or re.search(r"\d", tegen):  # geen clubnaam maar een stuk lopende tekst
        return None
    return aftrap, tegen.title()


# ---------------------------------------------------------------- Aston Villa
VI_RIJ = re.compile(r"^" + DAGEN + r",?\s+([A-Za-z]+)\s+(\d{1,2})\t(.+)$", re.M)


def parse_villa_artikel(tekst, club="aston-villa", bron=""):
    kop = _kop(tekst)
    if not kop:
        return None
    aftrap, tegen = kop
    tm = TIJD_AM.search(tekst[tekst.upper().find("ON-SALE DATES"):]) if "ON-SALE DATES" in tekst.upper() else None
    h, mi = (uur(tm.group(1), tm.group(2), tm.group(3)) if tm else (9, 30))
    fases = []
    for r in VI_RIJ.finditer(tekst):
        wie = r.group(3).lower()
        d = moment(r.group(2), r.group(1), h, mi)
        if not d:
            continue
        if "general sale" in wie:
            fases.append(["vrij", d, "Vrije verkoop"])
        elif "season ticket" in wie:
            fases.append(["seizoen", d, "Seizoenkaarthouders"])
        elif "junior" in wie and "member" in wie:
            fases.append(["lid", d, "Leden (volwassenen en junioren)"])
        elif "member" in wie:
            fases.append(["lid", d, "Leden"])
    if not fases:
        return None
    return wedstrijd(club, tegen, _comp(tekst, tegen, bron), aftrap, fases=fases, nu=False, info=False,
                     noot="Eerst alleen voor leden; de club verwacht dat de kaarten voor leden snel uitverkocht zijn.", bron=bron)


def haal_villa(pagina, test, sleutel="aston-villa"):
    return _uit_artikelen(sleutel, parse_villa_artikel, "VILLA", [pagina, "https://www.avfc.co.uk/news/2026/november/06/ticketing-crystal-palace-home-ticket-details-26-27/"],
                          r"/news/\d{4}/[a-z]+/\d+/ticketing-(?![a-z0-9-]*away)[a-z0-9-]*ticket-details")


# ---------------------------------------------------------------- Hull City
HU_VERKOOP = re.compile(r"on sale from\s+" + DAGEN + r"\s+" + MD + r"\s+at\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)


def parse_hull_artikel(tekst, club="hull-city", bron=""):
    kop = _kop(tekst)
    if not kop:
        return None
    aftrap, tegen = kop
    fases = []
    for m in HU_VERKOOP.finditer(tekst):
        h, mi = uur(m.group(3), m.group(4), m.group(5))
        d = moment(m.group(1), m.group(2), h, mi)
        if d:
            n = re.search(r"maximum of (\w+) tickets?", tekst, re.I)
            aantal = {"one": 1, "two": 2, "three": 3, "four": 4}.get(n.group(1).lower(), n.group(1)) if n else ""
            fases.append(["lid", d, "Leden en supporters met aankoopgeschiedenis" + (f" (max. {aantal} tickets)" if aantal else "")])
    if not fases:
        return None
    return wedstrijd(club, tegen, _comp(tekst, tegen, bron), aftrap, fases=fases, nu=False, info=False,
                     noot="Kaarten zijn er alleen voor leden en voor supporters die dit of vorig seizoen een Hull-kaartje kochten.", bron=bron)


def haal_hull(pagina, test, sleutel="hull-city"):
    return _uit_artikelen(sleutel, parse_hull_artikel, "HULL", [pagina, "https://www.wearehullcity.co.uk/news/2026/november/02/ticket-details-totthenham-hotspur-h-26-27/",
                                   "https://www.wearehullcity.co.uk/news/2026/november/24/ticket-details-leeds-united-h-26-27/"],
                          r"/news/\d{4}/[a-z]+/\d+/ticket-(?:details|update)-[a-z0-9-]*-h(?:-[a-z0-9-]*)?/?$")


# ---------------------------------------------------------------- Sunderland
SU_KOP = re.compile(r"^(.+?)\s+v\s+(.+?)\s+\(([HA])\)\s*$")
SU_INFO = re.compile(r"^" + DAGEN + r",?\s+" + MD + r",\s*(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)[^,]*,\s*[^,]+,\s*(.+?)\.?$", re.I)
SU_RIJ = re.compile(r"^" + DAGEN + r",?\s+" + MD + r",\s*(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm|p)\b", re.I)


def parse_sunderland_artikel(tekst, club="sunderland", bron=""):
    regels = [r.strip() for r in tekst.splitlines() if r.strip()]
    uit, i = [], 0
    huidig = None
    while i < len(regels):
        r = regels[i]
        k = SU_KOP.match(r)
        if k:
            if huidig and huidig["fases"]:
                uit.append(huidig)
            huidig = None
            if k.group(3) == "H" and k.group(1).strip().lower() == "sunderland" and i + 1 < len(regels):
                inf = SU_INFO.match(regels[i + 1])
                if inf:
                    h, mi = uur(inf.group(3), inf.group(4), inf.group(5))
                    aftrap = moment(inf.group(1), inf.group(2), h, mi, terug=90)  # een wedstrijd van weken terug is gespeeld, niet volgend jaar
                    if aftrap and toekomst(aftrap):
                        huidig = {"tegen": k.group(2).strip(), "aftrap": aftrap, "comp": _comp("", inf.group(6)), "fases": []}
                i += 2
                continue
        if huidig is not None:
            m = SU_RIJ.match(r)
            if m and i + 2 < len(regels) and not SU_KOP.match(regels[i + 1]):
                ap = "pm" if m.group(5).lower() == "p" else m.group(5)
                h, mi = uur(m.group(3), m.group(4), ap)
                d = moment(m.group(1), m.group(2), h, mi)
                wat, wie = regels[i + 1].lower(), regels[i + 2].lower()
                if d:
                    if "general sale" in wat:
                        huidig["fases"].append(["vrij", d, "Vrije verkoop"])
                    elif "ballot opens" in wat:
                        huidig["fases"].append(["lid", d, "Loting voor leden: aanvragen openen"])
                    elif "seat selection opens" in wat:
                        huidig["fases"].append(["lid", d, "Loting: uitslag en aankoopvenster opent"])
                    elif "seat reservation opens" in wat:
                        huidig["fases"].append(["seizoen", d, "Seizoenkaarthouders: plaatsen reserveren"])
                i += 3
                continue
        i += 1
    if huidig and huidig["fases"]:
        uit.append(huidig)
    return [wedstrijd(club, w["tegen"], w["comp"], w["aftrap"], fases=_uniek(w["fases"]), nu=False, info=False,
                      noot="Kaarten zijn er eerst alleen voor leden (loting).", bron=bron) for w in uit]


def haal_sunderland(pagina, test, sleutel="sunderland"):
    uit = []
    for adres, tekst in _paginas(pagina, [pagina, "https://www.safc.com/news/2026/november/02/ticketing-in-november-key-dates/"], "SUNDERLAND",
                                 r"/news/\d{4}/[a-z]+/\d+/(?:ticketing-[a-z0-9-]*|[a-z0-9-]*key-dates)/?$"):
        for w in parse_sunderland_artikel(tekst, sleutel, adres):
            if not any(x["tegen"] == w["tegen"] and x["aftrap"] == w["aftrap"] for x in uit):
                uit.append(w)
    return uit


# ---------------------------------------------------------------- Ipswich Town
IP_KOP = re.compile(r"^TICKET DETAILS\s*\|\s*(.+?)\s*\(H\)\s*$", re.I | re.M)
IP_AFTRAP = re.compile(r"\bH\s+(\d{1,2}):(\d{2})\s*" + DAG3 + r"\s+(\d{1,2})\s+([A-Za-z]{3})", re.S)
IP_BALLOT = re.compile(r"ballot[^.]{0,120}?open from\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\s+on\s+" + DAGEN + r",?\s+" + MD, re.I)
IP_SUCCES = re.compile(r"ballot[^.]{0,200}?commence from\s+" + DAGEN + r",?\s+" + MD, re.I | re.S)
IP_ALGEMEEN = re.compile(r"from\s+" + DAGEN + r",?\s+" + MD + r",?\s+at\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)


IP_AFTRAP2 = re.compile(r"kick(?:ing)?[- ]off(?: at)?\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\s+on\s+" + DAGEN + r",?\s+" + MD, re.I)


class _Aftrap:
    """Kleine hulp: laat een aftrap uit de lopende tekst eruitzien als de treffer van IP_AFTRAP (uur, minuut, dag, maand)."""
    def __init__(self, uur_, min_, dag, maand_):
        self._g = {1: str(uur_), 2: str(min_), 3: dag, 4: maand_[:3]}

    def group(self, n):
        return self._g[n]


IP_AFTRAP3 = re.compile(r"on\s+" + DAGEN + r",?\s+" + MD + r",?\s+with\s+kick(?:ing)?[- ]off\s+(?:at\s+)?(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", re.I)
IP_OPENT = re.compile(r"ballot[^.]{0,120}?opens\s+at\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\s+on\s+" + DAGEN + r",?\s+" + MD, re.I)
IP_DATUMREGEL = re.compile(r"^" + DAGEN + r",?\s+" + MD + r",?\s*(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)$", re.I)
IP_GROEPEN = (("successful ballot", "lid", "Loting: uitslag en aankoopvenster opent"),
              ("members without a season ticket", "lid", "Leden zonder seizoenkaart"),
              ("members who also hold", "lid", "Leden die ook een seizoenkaart hebben"),
              ("season ticket holders", "seizoen", "Seizoenkaarthouders"),
              ("previous purchase history", "vrij", "Supporters met eerdere aankoopgeschiedenis"))


def _parse_ipswich_nieuw(tekst, k, club, bron):
    """Opmaak van eind december: 'Spurs will visit Portman Road on Saturday, 6 February, with kick-off at 12.30pm' en een tabel 'PRIORITY SALES DATES'
    (groep op een regel, datum 'Friday, 8 January, 10am' op een regel eronder)."""
    a = IP_AFTRAP3.search(tekst)
    if not a:
        return None
    h, mi = uur(a.group(3), a.group(4), a.group(5))
    aftrap = moment(a.group(1), a.group(2), h, mi, terug=20)
    if not aftrap or not toekomst(aftrap):
        return None
    fases = []
    o = IP_OPENT.search(tekst)
    if o:
        h, mi = uur(o.group(1), o.group(2), o.group(3))
        d = moment(o.group(4), o.group(5), h, mi)
        if d:
            fases.append(["lid", d, "Loting voor leden: aanvragen openen"])
    regels = [r.strip() for r in tekst.splitlines()]
    tabel = tekst.upper().find("PRIORITY SALES DATES")
    begin = len(tekst[:tabel].splitlines()) if tabel >= 0 else 0
    for i in range(begin, len(regels)):
        m = IP_DATUMREGEL.match(regels[i])
        if not m:
            continue
        vorige = [x for x in regels[max(begin, i - 6):i] if x]
        if not vorige:
            continue
        groep = next((g for g in IP_GROEPEN if g[0] in vorige[-1].lower()), None)
        if not groep:
            continue
        h, mi = uur(m.group(3), m.group(4), m.group(5))
        d = moment(m.group(1), m.group(2), h, mi)
        if d:
            fases.append([groep[1], d, groep[2]])
    if not fases:
        return None
    return wedstrijd(club, k.group(1).strip().title(), _comp(tekst), aftrap, fases=_uniek(fases), nu=False, info=False,
                     noot="Kaarten zijn er alleen voor leden. Eerst is er een loting.", bron=bron)


def parse_ipswich_artikel(tekst, club="ipswich-town", bron=""):
    if "women-s-" in (bron or "").lower():   # damesberichten: de titel begint met "WOMEN'S"
        return None
    k = IP_KOP.search(tekst)
    nieuw = _parse_ipswich_nieuw(tekst, k, club, bron) if k else None
    if nieuw:
        return nieuw
    a = IP_AFTRAP.search(tekst)
    if not a:  # nieuwe opmaak: "Sat 23 Jan" en "16:00" staan los boven het bericht; dan lezen we de aftrap uit de lopende tekst
        b = IP_AFTRAP2.search(tekst)
        if b:
            a = b
    if not k or not a:
        return None
    if a.re is IP_AFTRAP2:
        uur_a, min_a = uur(a.group(1), a.group(2), a.group(3))
        a = _Aftrap(uur_a, min_a, a.group(4), a.group(5))
    uur_a, min_a = int(a.group(1)), int(a.group(2))
    ko = re.search(r"kick(?:ing)?[- ]off(?: at)?\s+(?:is\s+)?(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", tekst, re.I) or re.search(r"kicking off at\s+(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", tekst, re.I)
    if ko:  # de kop toont de tijd in de tijdzone van wie de pagina opent; de lopende tekst is altijd Engelse tijd
        uur_a, min_a = uur(ko.group(1), ko.group(2), ko.group(3))
    aftrap = moment(a.group(3), a.group(4), uur_a, min_a, terug=20)
    if not aftrap or not toekomst(aftrap):
        return None
    fases = []
    b = IP_BALLOT.search(tekst)
    if b:
        h, mi = uur(b.group(1), b.group(2), b.group(3))
        d = moment(b.group(4), b.group(5), h, mi)
        if d:
            fases.append(["lid", d, "Loting voor leden: aanvragen openen"])
    s = IP_SUCCES.search(tekst)
    if s:
        d = moment(s.group(1), s.group(2))
        if d:
            fases.append(["lid", d[:10], "Loting: uitslag en aankoopvenster opent"])
    g = IP_ALGEMEEN.search(tekst)
    if g:
        h, mi = uur(g.group(3), g.group(4), g.group(5))
        d = moment(g.group(1), g.group(2), h, mi)
        if d:
            fases.append(["lid", d, "Tweede verkoop (leden)"])
    if not fases:
        return None
    return wedstrijd(club, k.group(1).strip().title(), _comp(tekst), aftrap, fases=_uniek(fases), nu=False, info=False,
                     noot="Kaarten zijn er alleen voor leden. Eerst is er een loting.", bron=bron)


def haal_ipswich(pagina, test, sleutel="ipswich-town"):
    return _uit_artikelen(sleutel, parse_ipswich_artikel, "IPSWICH", [pagina, "https://www.itfc.co.uk/news/2026/november/30/ballot-info---coventry-city--h-/"],
                          r"/news/\d{4}/[a-z]+/\d+/[a-z0-9-]*(?:ticket-details|ballot-info)[a-z0-9-]*/?$")


# ---------------------------------------------------------------- Crystal Palace
PA_RIJ = re.compile(r"^(.+?)\t(\d{1,2})(?:st|nd|rd|th)\s+([A-Za-z]+)\t([A-C])\t(\d+)\t(\d{1,2})(?:st|nd|rd|th)\s+([A-Za-z]+)\t(\d{1,2})(?:st|nd|rd|th)\s+([A-Za-z]+)\t(\d{1,2})(?:st|nd|rd|th)\s+([A-Za-z]+)\t(\d+)\s*$", re.M)


def parse_palace(tekst, club="crystal-palace", bron=""):
    deel = tekst.split("TICKET RESALE", 1)[0]
    uit = []
    for m in PA_RIJ.finditer(deel):
        mnd = maand(m.group(3))
        if not mnd:
            continue
        d = t.jaar_voor_dag(int(m.group(2)), mnd, 0, 0, t.NL, terug=20)
        if not d:
            continue
        aftrap = d.strftime("%Y-%m-%d")
        if not toekomst(aftrap):
            continue
        fases = []
        for (dag, mn), groep, label in (((m.group(6), m.group(7)), "lid", "Gold-leden en Season Ticket+-houders (voorrang)"),
                                        ((m.group(8), m.group(9)), "lid", "Overige leden en seizoenkaarthouders"),
                                        ((m.group(10), m.group(11)), "lid", "Gasttickets voor leden en seizoenkaarthouders")):
            mm = maand(mn)
            if mm:
                j = _jaar_voor_fase(int(dag), mm, aftrap)
                fases.append([groep, f"{j:04d}-{mm:02d}-{int(dag):02d}", label])
        uit.append(wedstrijd(club, m.group(1).strip(), "Premier League", aftrap, fases=fases, nu=False, info=False,
                             noot="Voor alle kaarten is een lidmaatschap of seizoenkaart nodig. De aftraptijd is nog niet bekend.", bron=bron))
    return uit


def haal_palace(pagina, test, sleutel="crystal-palace"):
    tekst = t.haal_tekst(pagina, test, "en-GB")
    return parse_palace(tekst, sleutel, pagina)


# ---------------------------------------------------------------- gedeelde hulpjes
def _uniek(fases):
    gezien, uit = set(), []
    for f in sorted(fases, key=lambda f: f[1]):
        if (f[0], f[1]) not in gezien:
            gezien.add((f[0], f[1]))
            uit.append(f)
    return uit


def _paginas(pagina, starts, naam, patroon):
    testmap = os.environ.get(f"{naam}_DETAIL_MAP", "")
    gezien, uit = set(), []
    for start in dict.fromkeys(starts):
        for adres, tekst in t.haal_paginas(start, patroon, 12, testmap):
            if adres not in gezien:
                gezien.add(adres)
                uit.append((adres, tekst))
        if testmap:
            break
    return uit


def _uit_artikelen(sleutel, parser, naam, starts, patroon):
    uit = []
    for adres, tekst in _paginas(starts[0], starts, naam, patroon):
        w = parser(tekst, sleutel, adres)
        if w and not any(x["tegen"] == w["tegen"] and x["aftrap"] == w["aftrap"] for x in uit):
            uit.append(w)
    if not uit:  # niets gevonden: bewaar de links van de overzichtspagina, zodat we zien waarom
        t.bewaar_overzicht(sleutel)
    return uit


# ---------------------------------------------------------------- Liverpool (fases uit de ticket-info-pagina per Europese/League Cup-thuiswedstrijd)
LFC_TIJD = re.compile(r"(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)\s+" + DAGEN + r"\s+" + MD, re.I)
LFC_INFO = {"guaranteed": "gegarandeerd", "guaranteed sale": "gegarandeerd", "non guaranteed": "niet gegarandeerd", "subject to availability": "afhankelijk van beschikbaarheid",
            "only in the event tickets remain - non guaranteed": "alleen als er kaarten over zijn"}
LFC_EINDE = ("we advise", "supporters who", "potential", "only supporters", "full/light", "supporters who require")
LFC_MAP = {"Champions League": ("ticket-info-european-cup-home", "cl"), "EFL Cup": ("league-cup-home", "carabao-cup"),
           "League Cup": ("league-cup-home", "carabao-cup")}   # tekstclubs3.comp_en maakt van 'Carabao Cup' de naam 'League Cup'; zonder deze regel werd de Carabao-pagina nooit gelezen


def _lfc_slug(naam):
    n = "".join(c for c in unicodedata.normalize("NFD", naam) if unicodedata.category(c) != "Mn").lower()
    n = re.sub(r"^(fc|afc|ac|as|sc)\s+", "", n)
    return re.sub(r"[^a-z0-9]+", "-", n).strip("-")


def parse_liverpool_info(tekst, basis_aftrap, bron=""):
    """Fases uit 'Sale Eligibility / Sale Starts / Sale Ends / Information' (eerste tabel; rolstoeltabel slaan we over) + loting voor inwoners."""
    regels = [r.strip() for r in tekst.splitlines() if r.strip()]
    uit, i = [], 0
    try:
        i = regels.index("Sale Eligibility") + 4
    except ValueError:
        return []
    while i + 3 < len(regels) and not regels[i].lstrip("*").lower().startswith(LFC_EINDE):   # de voetnoten ('*Only supporters who...') horen niet in de tabel: stop daar
        wie, start, _einde, info = regels[i], regels[i + 1], regels[i + 2], regels[i + 3]
        i += 4
        if "registration" in wie.lower():
            continue   # aanmeldperiode, geen verkoop
        m = LFC_TIJD.search(start)
        if not m:
            continue
        h, mi = uur(m.group(1), m.group(2), m.group(3))
        f = moment(m.group(4), m.group(5), h, mi, terug=20)
        if not f:
            continue
        zin = LFC_INFO.get(info.lower(), "")
        extra = f" ({zin})" if zin else ""
        if wie.lower().startswith("priority"):
            uit.append(["seizoen", f, "Priority Right Holders" + extra])
        else:
            tm = re.search(r"balance of (\d+)", wie, re.I)
            if tm:
                uit.append(["lid", f, f"Leden met tegoed {tm.group(1)}" + extra])
            elif re.search(r"all season ticket holders", wie, re.I) and "registered" in wie.lower():
                uit.append(["lid", f, "Geregistreerde seizoenkaarthouders en All Red-leden" + extra])
    loting = re.search(r"Registration Opens.*?\n\s*(\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm)\s+" + DAGEN + r"\s+" + MD + ")", "\n".join(regels), re.I | re.S)
    if loting:
        m = LFC_TIJD.search(loting.group(1))
        if m:
            h, mi = uur(m.group(1), m.group(2), m.group(3))
            f = moment(m.group(4), m.group(5), h, mi, terug=20)
            if f:
                uit.append(["vrij", f, "Loting voor inwoners (L-postcode): aanmelden opent"])
    return sorted(uit, key=lambda f: f[1])


LFC_WEDSTRIJD_TIJD = re.compile(r"^(?:mon|tue|wed|thu|fri|sat|sun)\s+(\d{1,2})\s+([a-z]{3})\s+(\d{4}),\s*(\d{1,2}):(\d{2})\s*(am|pm)?$", re.I)


def parse_liverpool_wedstrijdpagina(tekst, bron=""):
    """Fases uit een /tickets/match/-pagina: blokken 'SALE ENDED|SALE STARTS|... / <dag> <d> <mnd> <jaar>, <uur> / <titel> / <wie>'.
    Rolstoel/ambulant en aanmeldperiodes (registration) slaan we over; 'Credit Balance of N' wordt een ledengroep. Tijden zijn Engelse tijd."""
    from datetime import datetime
    regels = [r.strip() for r in tekst.splitlines() if r.strip()]
    uit = []
    for i, r in enumerate(regels):
        m = LFC_WEDSTRIJD_TIJD.match(r)
        if not m or i < 1 or i + 2 >= len(regels):
            continue
        kop, titel, wie = regels[i - 1].lower(), regels[i + 1], regels[i + 2]
        blok = " ".join((kop, titel, wie)).lower()
        if "registration" in blok or "wheelchair" in blok or "ambulant" in blok or "ballot" in blok:
            continue
        mnd = maand(m.group(2))
        if not mnd:
            continue
        uur24 = int(m.group(4))
        if m.group(6) and m.group(6).lower() == "pm" and uur24 < 12:
            uur24 += 12
        if m.group(6) and m.group(6).lower() == "am" and uur24 == 12:
            uur24 = 0
        try:
            d = datetime(int(m.group(3)), mnd, int(m.group(1)), uur24, int(m.group(5)), tzinfo=t.LONDEN)
        except ValueError:
            continue
        f = t.tekst_fmt(d.astimezone(t.NL))   # Engelse tijd -> Nederlandse tijd
        tm = re.search(r"credit balance of (\d+)", wie, re.I)
        if tm:
            uit.append(["lid", f, f"Leden met tegoed {tm.group(1)} of meer"])
        elif "all red" in blok or "season ticket" in blok:
            uit.append(["lid", f, "Leden (All Red)"])
    return sorted(uit, key=lambda x: x[1])


def haal_liverpool_extra():
    """Zoek de Europese en League Cup-thuiswedstrijden van Liverpool en lees hun ticket-info-pagina."""
    from .tekstclubs3 import parse_liverpool
    pagina = t.adres_uit_lijst("Liverpool", "https://www.liverpoolfc.com/tickets")
    uit = []
    for w in parse_liverpool(t.haal_tekst(pagina, os.environ.get("LIVERPOOL_TEKST_BESTAND", "")), "liverpool", pagina):
        if w["comp"] == "Premier League":
            fases, url = [], ""
            slug = _lfc_slug(w["tegen"])
            for kand in (f"liverpool-v-{slug}-2026-27", f"liverpool-v-{slug}-english-premier-league-{w['aftrap'][:10].replace('-', '')}"):
                url = "https://www.liverpoolfc.com/tickets/match/" + kand
                try:
                    fases = parse_liverpool_wedstrijdpagina(t.haal_tekst(url, os.environ.get("LIVERPOOL_MATCH_TEKST_BESTAND", "")), url)
                except Exception:  # noqa: BLE001 - pagina bestaat niet onder deze naam
                    fases = []
                if fases:
                    break
            if fases:
                uit.append(wedstrijd("liverpool", w["tegen"], w["comp"], w["aftrap"], fases=fases, bron=url))
            continue
        if w["comp"] not in LFC_MAP:
            continue
        map_, code = LFC_MAP[w["comp"]]
        url = f"https://www.liverpoolfc.com/tickets/ticket-info/2026-27/{map_}/{_lfc_slug(w['tegen'])}-home-{code}-2627"
        try:
            tekst = t.haal_tekst(url, os.environ.get("LIVERPOOL_INFO_TEKST_BESTAND", ""))
        except Exception:  # noqa: BLE001 - pagina bestaat (nog) niet
            continue
        fases = parse_liverpool_info(tekst, w["aftrap"], url)
        if fases:
            uit.append(wedstrijd("liverpool", w["tegen"], w["comp"], w["aftrap"], fases=fases, bron=url))
    return uit


# ---------------------------------------------------------------- Manchester City (wie mag welke wedstrijd kopen, uit de pagina 'All matches on sale')
CITY_ALIAS = {"man utd": "manchester united", "spurs": "tottenham hotspur", "villa": "aston villa", "forest": "nottingham forest"}
CITY_NOTEN = (
    (r"3\+", "Alleen voor leden die de afgelopen 2 seizoenen 3+ Premier League-wedstrijden in het Etihad kochten; 1 ticket per lid."),
    (r"season ticket members and official members", "Leden en seizoenkaarthouders; max. 4 tickets (seizoenkaarthouders +3)."),
    (r"official members", "Alle leden (Premium, Matchday, Junior); 1 ticket per lid."),
)


def parse_city_criteria(tekst):
    """Rijen 'Man Utd, Arsenal<TAB>Official Members who have purchased 3+ ...<TAB>1' -> {tegenstander (klein): notitie}."""
    uit = {}
    for regel in tekst.splitlines():
        delen = [d.strip() for d in regel.split("\t") if d.strip()]
        if len(delen) < 3 or "," not in delen[0] and len(delen[0].split()) > 3:
            continue
        crit = delen[1].lower()
        noot = next((n for pat, n in CITY_NOTEN if re.search(pat, crit)), None)
        if not noot:
            continue
        for naam in delen[0].split(","):
            naam = naam.strip().lower()
            if naam:
                uit[CITY_ALIAS.get(naam, naam)] = noot
    return uit


def noten_city(basis):
    """Zet vóór de bestaande notitie van elke Premier League-thuiswedstrijd wie kaarten mag kopen."""
    from .aanvullen import zelfde_tegenstander
    adres = "https://www.mancity.com/tickets/mens/202627-all-matches-on-sale"
    try:
        crit = parse_city_criteria(t.haal_tekst(adres, os.environ.get("MANCITY_CRITERIA_TEKST_BESTAND", "")))
    except Exception:  # noqa: BLE001
        return basis
    for w in basis:
        if w["comp"] != "Premier League":
            continue
        for naam, noot in crit.items():
            if zelfde_tegenstander(w["tegen"], naam):
                if noot not in w.get("noot", ""):
                    w["noot"] = (noot + " " + w.get("noot", "")).strip()
                break
    return basis


CLUBS = [
    ("aston-villa", "Aston Villa", "EN", "Aston Villa (artikelen)", "https://www.avfc.co.uk/news/", haal_villa, True),
    ("hull-city", "Hull City", "EN", "Hull City (artikelen)", "https://www.wearehullcity.co.uk/news/", haal_hull, True),
    ("sunderland", "Sunderland", "EN", "Sunderland (artikelen)", "https://www.safc.com/news/", haal_sunderland, True),
    ("ipswich-town", "Ipswich Town", "EN", "Ipswich Town (artikelen)", "https://www.itfc.co.uk/category/tickets", haal_ipswich, True),
    ("crystal-palace", "Crystal Palace", "EN", "Crystal Palace (verkoopdata)", "https://www.cpfc.co.uk/tickets/tickets-on-sale-dates/", haal_palace, False),
]


def _maak(sleutel, naam, land, lijstnaam, standaard, haal, behoud):
    test = os.environ.get(f"{sleutel.upper().replace('-', '_')}_TEKST_BESTAND", "")
    pagina = t.adres_uit_lijst(lijstnaam, standaard)
    return SimpleNamespace(CLUB=sleutel, NAAM=naam, PAGINA=pagina, LAND=land, BEHOUD=behoud, haal_op=lambda: haal(pagina, test, sleutel))


ALLE = [_maak(*c) for c in CLUBS]
