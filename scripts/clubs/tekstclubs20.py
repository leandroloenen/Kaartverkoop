"""Leesprogramma's voor de grotere clubs van Frankrijk, Portugal en België (eerste versie).

Benfica, Olympique Marseille, Lille, AS Monaco, Olympique Lyon, Sporting CP, SC Braga, FC Porto, Anderlecht en KRC Genk.
Alleen Benfica toont de volledige verkoopmomenten per groep. Bij de andere clubs lezen we de wedstrijden uit de kalender en
de status (open / nog niet open / uitverkocht); een startmoment tonen we alleen als de club dat noemt.
Alle thuiswedstrijden komen erin; uitwedstrijden slaan we over.
"""
import os
import re
import unicodedata
from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from . import tekst as t

LISSABON = ZoneInfo("Europe/Lisbon")
OPEN = "Verkoop is open (startmoment niet getoond)."
NOG_NIET = "Nog niet in de verkoop."
AANMELDEN = "Nog niet in de verkoop; je kunt je aanmelden voor een bericht."
TIJD_ONBEKEND = "Aanvangstijd nog niet bevestigd."
VOORRANG = "Eerst voorrang voor abonnees en leden."
LEDEN_ALLEEN = "Alleen voor leden."

COMPETITIES = [("conference", "Conference League"), ("europa", "Europa League"), ("champions", "Champions League"),
               ("liga dos campe", "Champions League"), ("ligue 1", "Ligue 1"), ("coupe de france", "Coupe de France"),
               ("liga portugal", "Primeira Liga"), ("portuguese league", "Primeira Liga"), ("liga betclic", "Primeira Liga"),
               ("league portugal", "Primeira Liga"), ("first division a", "Jupiler Pro League"),
               ("jupiler", "Jupiler Pro League"), ("croky", "Croky Cup"), ("taça", "Taça de Portugal"), ("taca", "Taça de Portugal")]
NAMEN = {
    "PFK LEVSKI SOFIA": "Levski Sofia", "OGC NICE": "Nice", "LOSC LILLE": "Lille", "RCS ANDERLECHT": "Anderlecht", "ESTAC TROYES": "Troyes",
    "ANGERS SCO": "Angers", "STADE RENNAIS FC": "Rennes", "AS MONACO": "Monaco", "AS MONACO FC": "Monaco", "OLYMPIQUE LYONNAIS": "Lyon",
    "O. LYONNAIS": "Lyon", "O. MARSEILLE": "Marseille", "OLYMPIQUE DE MARSEILLE": "Marseille", "OLYMPIQUE MARSEILLE": "Marseille",
    "STADE BRESTOIS 29": "Brest", "AJ AUXERRE": "Auxerre", "RC LENS": "Lens", "FC LORIENT": "Lorient", "CELTA VIGO": "Celta de Vigo",
    "LE MANS FC": "Le Mans", "FC BAYERN MUNICH": "Bayern München", "VFB STUTTGART": "VfB Stuttgart", "RC STRASBOURG": "Strasbourg",
    "SK SLOVAN BRATISLAVA": "Slovan Bratislava", "PARIS FC": "Paris FC", "TOULOUSE FC": "Toulouse", "PARIS SAINT GERMAIN": "Paris Saint-Germain",
    "BRIGHTON & HOVE ALBION": "Brighton", "LINCOLN RED IMPS FC": "Lincoln Red Imps", "HEART OF MIDLOTHIAN FC": "Hearts",
    "OFI CRETE FC": "OFI Crete", "TSG 1899 HOFFENHEIM": "Hoffenheim", "SUNDERLAND AFC": "Sunderland", "R ANTWERP FC": "Antwerp",
    "SPORTING CHARLEROI": "Charleroi", "STANDARD LIÈGE": "Standard Luik", "KV KORTRIJK": "Kortrijk", "KAA GENT": "Gent",
    "KV MECHELEN": "Mechelen", "STVV": "Sint-Truiden", "KVC WESTERLO": "Westerlo", "SK BEVEREN": "Beveren", "UNION SG": "Union SG", "ESTRELA AMADORA": "Estrela da Amadora", "LE HAVRE AC": "Le Havre", "BAYER 04 LEVERKUSEN": "Bayer Leverkusen", "REAL BETIS BALOMPIÉ": "Real Betis", "SK SLAVIA PRAHA": "Slavia Praha", "SV WERDER BREMEN": "Werder Bremen", "SC PADERBORN": "SC Paderborn", "ZULTE-WAREGEM": "Zulte Waregem", "SC CHARLEROI": "Charleroi", "STANDARD DE LIÈGE": "Standard Luik", "RAAL LA LOUVIÈRE": "La Louvière", "FK BODØ/GLIMT": "Bodø/Glimt", "COMO 1907": "Como", "STADE RENNAIS": "Rennes", "AS ROMA": "AS Roma", "UNION SAINT-GILLOISE": "Union SG", "LOMMEL": "Lommel SK", "LOMMEL SK": "Lommel SK",
    "VIKTORIA PLZEŇ": "Viktoria Plzeň", "MANCHESTER UNITED FC": "Manchester United", "CS MARÍTIMO": "Marítimo", "CASA PIA AC": "Casa Pia",
    "AROUCA FC": "Arouca", "ACADÉMICO DE VISEU FC": "Académico de Viseu", "MOREIRENSE FC": "Moreirense", "GIL VICENTE FC": "Gil Vicente",
    "VITÓRIA S.C.": "Vitória SC", "FC FAMALICÃO": "Famalicão", "LIVERPOOL FC": "Liverpool", "OL – LILLESTRØM": "Lillestrøm",
    "OL – AS MONACO": "Monaco", "OL – OLYMPIQUE DE MARSEILLE": "Marseille", "OL – UNION SAINT-GILLOISE": "Union SG",
}
KLEIN = {"fc", "ac", "sc", "as", "rc", "sk", "aj", "cs", "kv", "kaa", "krc", "ogc", "sco"}
FR_MAAND = {"jan": 1, "fev": 2, "mar": 3, "avr": 4, "mai": 5, "aou": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
PT_MAAND = {"janeiro": 1, "fevereiro": 2, "março": 3, "marco": 3, "abril": 4, "maio": 5, "junho": 6, "julho": 7, "agosto": 8,
            "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}


def comp(naam):
    laag = naam.lower()
    for sleutel, net in COMPETITIES:
        if sleutel in laag:
            return net
    return naam.strip()


def schoon(naam):
    naam = " ".join(naam.split())
    if naam.upper() in NAMEN:
        return NAMEN[naam.upper()]
    if naam.isupper():
        return " ".join(w.lower() if w.lower() in ("de", "la", "le") and i else w.upper() if w.lower() in KLEIN else w.capitalize()
                        for i, w in enumerate(naam.split()))
    return naam


def _zonder_accent(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def maand_fr(s):
    s = _zonder_accent(s).strip(". ")
    if s.startswith("jui"):
        return 6 if s[3:4] == "n" else 7 if s[3:4] == "l" else None
    return FR_MAAND.get(s[:3])


def maand_en(s):
    return t.MAANDEN_EN.get(s.strip(".").lower()[:3])


def maand_any(s):
    return maand_en(s) or maand_fr(s)


def wedstrijd(club, tegen, comp_naam, aftrap, status=None, fases=(), bron="", tbc=False):
    """aftrap: datetime (NL-tijd) of 'YYYY-MM-DD'. status: open / leden / aanmelden / nog_niet / uitverkocht / voorrang / None."""
    a = aftrap if isinstance(aftrap, str) else t.tekst_fmt(aftrap)
    nu = info = False
    noot = ""
    if status == "open":
        nu, noot = True, OPEN
    elif status == "leden":
        nu, noot = True, LEDEN_ALLEEN
    elif status == "aanmelden":
        info, noot = True, AANMELDEN
    elif status == "nog_niet":
        info, noot = True, NOG_NIET
    elif status == "voorrang":
        info, noot = True, VOORRANG
    elif status == "uitverkocht":
        noot = "Uitverkocht."
    elif status == "resale":
        noot = "Alleen nog resale beschikbaar."
    if tbc:
        noot = (noot + " " if noot else "") + TIJD_ONBEKEND
    return {"club": club, "tegen": tegen, "comp": comp_naam, "aftrap": a,
            "fases": sorted([list(f) for f in fases], key=lambda f: f[1]), "nu": nu, "info": info, "noot": noot, "bron": bron}


def _aftrap(dag, maand, uur, minuut, tbc, zone=None, jaar=None):
    """Geef een datetime (NL-tijd) of, bij onbekende tijd, een datum-string."""
    if jaar is None:
        d = t.jaar_voor_dag(dag, maand, uur, minuut, zone or t.NL)
        if not d:
            return None
    else:
        try:
            d = datetime(jaar, maand, dag, uur, minuut, tzinfo=zone or t.NL).astimezone(t.NL)
        except ValueError:
            return None
    return d.strftime("%Y-%m-%d") if tbc else d


def _toekomst(a):
    if isinstance(a, str):
        return a >= datetime.now(t.NL).strftime("%Y-%m-%d")
    return a >= datetime.now(t.NL)


# ---------------------------------------------------------------- Franse ticketkalenders (Marseille, Lille, Monaco)
KOP = re.compile(r"^([^\n]+)\n(?:VS|vs)\n([^\n]+)\n", re.M)
DATUM = re.compile(r"(\d{1,2}) ([A-Za-zéèûôîÉ]+) (\d{4}) - (\d{2}):(\d{2})")
WEEKEND = re.compile(r"Week-end du (\d{1,2})(?:-\d{1,2})*\s+([A-Za-zéèûôî]+)")
MAANDKOP = re.compile(r"^([A-Za-zéèûô]+) (\d{4})$", re.M)


def _status_fr(blok):
    laag = blok.lower()
    if "réserver" in laag or re.search(r"^book$", blok, re.I | re.M):
        return "open"
    if "m'alerter" in laag:
        return "aanmelden"
    if re.search(r"^closed$", blok, re.I | re.M):
        return "nog_niet"
    return None


def parse_frans(tekst, club, thuisnaam, bron=""):
    """thuisnaam: hoofdletters-schrijfwijze van de club op de site, bijv. 'OLYMPIQUE DE MARSEILLE', 'LOSC', 'AS MONACO'."""
    koppen = list(KOP.finditer(tekst))
    jaarkoppen = [(m.start(), int(m.group(2))) for m in MAANDKOP.finditer(tekst) if maand_any(m.group(1))]
    uit = []
    for i, m in enumerate(koppen):
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.end():einde]
        if m.group(1).strip().upper() != thuisnaam or re.search(r"EXT[ÉE]RIEUR|D[ÉE]PLACEMENT", blok):
            continue
        cm = re.search(r"^(.+?) • (.+)$", blok, re.M)
        competitie = comp(cm.group(1)) if cm else ""
        d = DATUM.search(blok)
        tbc = bool(re.search(r"Date to be confirmed|non définitifs", blok))
        if d:
            maand = maand_any(d.group(2))
            uur, minuut = int(d.group(4)), int(d.group(5))
            tbc = tbc or (uur == 0 and minuut == 0)
            aftrap = _aftrap(int(d.group(1)), maand, uur, minuut, tbc, jaar=int(d.group(3))) if maand else None
        else:
            w = WEEKEND.search(blok)
            maand = maand_any(w.group(2)) if w else None
            if not maand:
                continue
            jaar = max([j for p, j in jaarkoppen if p < m.start()] or [datetime.now(t.NL).year])
            aftrap = _aftrap(int(w.group(1)), maand, 0, 0, True, jaar=jaar)
            tbc = True
        if not aftrap or not _toekomst(aftrap):
            continue
        uit.append(wedstrijd(club, schoon(m.group(2)), competitie, aftrap, _status_fr(blok), bron=bron, tbc=tbc))
    return _ontdubbel(uit)


def _ontdubbel(wedstrijden):
    """Dezelfde tegenstander binnen drie dagen (de club noemt hem soms twee keer, bijv. 'Angers' en 'Angers SCO'): houd er één over, liefst die met aftraptijd."""
    uit = []
    for w in wedstrijden:
        d = datetime.fromisoformat(str(w["aftrap"])[:10])
        dubbel = next((x for x in uit if x["tegen"].lower() == w["tegen"].lower() and abs((datetime.fromisoformat(str(x["aftrap"])[:10]) - d).days) <= 3), None)
        if dubbel is None:
            uit.append(w)
        elif "T" not in str(dubbel["aftrap"]) and "T" in str(w["aftrap"]):
            uit[uit.index(dubbel)] = w
    return uit


def parse_marseille(tekst, club="marseille", bron=""):
    return parse_frans(tekst, club, "OLYMPIQUE DE MARSEILLE", bron)


def parse_lille(tekst, club="lille", bron=""):
    return parse_frans(tekst, club, "LOSC", bron)


def parse_monaco(tekst, club="monaco", bron=""):
    return parse_frans(tekst, club, "AS MONACO", bron)


# ---------------------------------------------------------------- Lyon (de eerstvolgende thuiswedstrijden op de startpagina van de ticketshop)
# Per wedstrijd: 'Ligue 1 McDonald's • Journée 14' / '13 décembre 20:45' / stadion / lege regel / LYON / vs / TEGENSTANDER / Réserver
LYON = re.compile(r"^([^\n•]+) • [^\n]*\n(\d{1,2}) ([A-Za-zéèûôîÉ]+)(?: (\d{4}))? (\d{1,2}):(\d{2})\n[^\n]*\n\n([^\n]+)\nvs\n([^\n]+)\n([^\n]*)", re.M)


def parse_lyon(tekst, club="lyon", bron=""):
    uit = []
    koppen = list(LYON.finditer(tekst))
    for i, m in enumerate(koppen):
        if m.group(7).strip().upper() != "LYON":
            continue
        maand = maand_any(m.group(3))
        if not maand:
            continue
        aftrap = _aftrap(int(m.group(2)), maand, int(m.group(5)), int(m.group(6)), False, jaar=int(m.group(4)) if m.group(4) else None)
        if not aftrap or not _toekomst(aftrap):
            continue
        # alle knoppen van dit kaartje (tot het volgende): 'Plus d'infos' staat soms vóór 'Réserver'
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.end(8):einde].lower()
        blok = blok.split("voir le calendrier")[0].split("rencontres à venir")[0]
        status = "open" if "réserver" in blok else "nog_niet"
        uit.append(wedstrijd(club, schoon(m.group(8)), comp(m.group(1)), aftrap, status, bron=bron))
    return uit or parse_lyon_accueil(tekst, club, bron)


# Startpagina van de billetterie: 'JEU. 10 DÉC. / OL – Union Saint-Gilloise / Europa League · J6 · 20h00 / Réserver'
LYON_ACC = re.compile(
    r"^(?:LUN|MAR|MER|JEU|VEN|SAM|DIM)\.?\s+(\d{1,2})\s+([A-Za-zéèûôîÉÛ]+)\.?\s*\n"
    r"OL\s*[–-]\s*([^\n]+)\n([^\n]*?)\s*(\d{1,2})h(\d{2})\s*\n", re.M)


def parse_lyon_accueil(tekst, club="lyon", bron=""):
    uit = []
    koppen = list(LYON_ACC.finditer(tekst))
    for i, m in enumerate(koppen):
        maand = maand_any(m.group(2))
        if not maand:
            continue
        aftrap = _aftrap(int(m.group(1)), maand, int(m.group(5)), int(m.group(6)), False)
        if not aftrap or not _toekomst(aftrap):
            continue
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.end():einde].lower()
        blok = blok.split("tout le calendrier")[0].split("à offrir")[0].split("e-carte")[0]
        # kort blok: alleen de knop(pen) direct onder het kaartje
        blok = "\n".join(blok.strip().split("\n")[:3])
        if "réserver" in blok:
            status = "open"
        elif "alert" in blok:
            status = "nog_niet"
        else:
            continue
        comp_naam = re.split(r"\s*·\s*", m.group(4).strip())[0]
        uit.append(wedstrijd(club, schoon(m.group(3)), comp(comp_naam), aftrap, status, bron=bron))
    return uit


# ---------------------------------------------------------------- Benfica (volledige verkoopmomenten)
BF_KOP = re.compile(r"^([^\n]+)\n\nvs\n\n([^\n]+)\nFOOTBALL\n\n([^\n]+)\n\n([^\n]+)\n", re.M)
BF_DATUM = re.compile(r"(\d{1,2}) ([A-Za-z]{3})[a-z]*\.?,?\s*(\d{1,2}):(\d{2})\s*([ap])\.?\s*m", re.I)
BF_REGEL = re.compile(r"^(?:[A-Z][a-z]+day,? )?(\d{1,2})(?: to \d{1,2})? ([A-Z][a-z]+)(?:,|\s)*(?:at|from)?\s*(\d{1,2}):(\d{2})\s*([ap])\.?\s*m\.?\s*[:,]?\s*(.*)$", re.I)
BF_MAANDEN = {**t.MAANDEN_EN, "dez": 12}


def _uur24(uur, ap):
    uur = int(uur)
    if ap.lower() == "p" and uur != 12:
        uur += 12
    if ap.lower() == "a" and uur == 12:
        uur = 0
    return uur


def _benfica_groep(zin):
    laag = zin.lower()
    if "red pass" in laag:
        return "seizoen", "Red Pass-houders"
    if "general public" in laag:
        return "vrij", "Algemene verkoop"
    if "registered" in laag or "casa benfica" in laag:
        return "clubkaart", "Geregistreerde supporters en Casa Benfica-leden" if "casa benfica" in laag else "Geregistreerde supporters"
    if "member" in laag:
        return "lid", "Leden"
    return None, None


def parse_benfica(tekst, club="benfica", bron=""):
    koppen = list(BF_KOP.finditer(tekst))
    uit = []
    for i, m in enumerate(koppen):
        if m.group(1).strip().upper() != "SL BENFICA":
            continue
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.end():einde]
        d = BF_DATUM.search(m.group(4))
        maand = BF_MAANDEN.get(d.group(2).lower()) if d else None
        if not maand:
            continue
        aftrap = _aftrap(int(d.group(1)), maand, _uur24(d.group(3), d.group(5)), int(d.group(4)), False, LISSABON)
        if not aftrap or not _toekomst(aftrap):
            continue
        fases = []
        regels = [x.strip() for x in blok.splitlines()]
        laatste_fase, uit_fase, losse_sold = None, set(), False
        for i_r, regel in enumerate(regels):
            if re.fullmatch(r"Sold out", regel, re.I):
                # staat 'Sold out' tussen twee verkoopregels, dan hoort het bij de fase erboven; anders bij de hele wedstrijd
                volgende = next((x for x in regels[i_r + 1:] if x), "")
                if laatste_fase is not None and BF_REGEL.match(volgende):
                    uit_fase.add(laatste_fase)
                else:
                    losse_sold = True
                continue
            r = BF_REGEL.match(regel)
            if not r:
                continue
            maand_s = BF_MAANDEN.get(r.group(2).lower()[:3])
            groep, label = _benfica_groep(r.group(6))
            if not maand_s or not groep:
                continue
            moment = t.jaar_voor(int(r.group(1)), maand_s, _uur24(r.group(3), r.group(5)), int(r.group(4)), aftrap, LISSABON)
            if moment:
                fases.append([groep, t.tekst_fmt(moment), label])
                laatste_fase = len(fases) - 1
        for n_f in uit_fase:
            fases[n_f][2] += " (uitverkocht)"
        nu_tijd = datetime.now(t.NL)
        # Is de algemene verkoop nog niet begonnen, dan kan de wedstrijd niet 'uitverkocht' zijn: hooguit de voorverkoop (leden / geregistreerde supporters)
        vrij_komt = any(f[0] == "vrij" and datetime.fromisoformat(f[1]).replace(tzinfo=t.NL) > nu_tijd for f in fases)
        uitverkocht = losse_sold and not vrij_komt
        fases.sort(key=lambda f: f[1])
        w = wedstrijd(club, schoon(m.group(2)), comp(m.group(3)), aftrap, "uitverkocht" if uitverkocht else None, fases, bron)
        if not uitverkocht and any(f[0] == "vrij" and datetime.fromisoformat(f[1]).replace(tzinfo=t.NL) <= nu_tijd for f in fases):
            w["nu"] = True
        if not fases and not uitverkocht:
            w["info"], w["noot"] = True, NOG_NIET
        uit.append(w)
    return uit


# ---------------------------------------------------------------- Sporting CP (status per wedstrijd)
SP_DATUM = re.compile(r"^(?:[A-Za-zçãéÇ-]+, )?(\d{1,2}) de ([A-Za-zçÇ]+)$", re.M)


def parse_sporting(tekst, club="sporting", bron=""):
    koppen = list(SP_DATUM.finditer(tekst))
    uit = []
    for i, m in enumerate(koppen):
        maand = PT_MAAND.get(m.group(2).lower())
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.end():einde]
        r = re.search(r"Futebol \| ([^\n]+)\n(\d{1,2}):(\d{2})\n([^\n]+)\n([^\n]+)\n([^\n]*)", blok)
        if not maand or not r or r.group(4).strip().upper() != "SPORTING CP" or "jogo fora" in blok.lower():
            continue
        aftrap = _aftrap(int(m.group(1)), maand, int(r.group(2)), int(r.group(3)), False, LISSABON)
        if not aftrap or not _toekomst(aftrap):
            continue
        s = r.group(6).lower()
        status = "nog_niet" if "breve" in s else "esgotado" if "esgot" in s else None
        if "comprar" in s:
            status = "leden" if "exclusivo sócios" in blok.lower() else "open"
        uit.append(wedstrijd(club, schoon(r.group(5)), comp(r.group(1)), aftrap, "uitverkocht" if status == "esgotado" else status, bron=bron))
    return uit


# ---------------------------------------------------------------- SC Braga
BR_KOP = re.compile(r"Football\n\nFirst team\n\n([^\n]+)\n\n([^\n]+)\n\n([A-Z][a-z]{2}) (\d{1,2}), (\d{4}), (\d{2}):(\d{2})\n\n[^\n]*\n\n([^\n]*)\n([^\n]*)")


def parse_braga(tekst, club="braga", bron=""):
    uit = []
    for m in BR_KOP.finditer(tekst):
        if m.group(1).strip().upper() != "SC BRAGA":
            continue
        maand = maand_en(m.group(3))
        uur, minuut = int(m.group(6)), int(m.group(7))
        tbc = uur == 0 and minuut == 0
        aftrap = _aftrap(int(m.group(4)), maand, uur, minuut, tbc, LISSABON, int(m.group(5))) if maand else None
        if not aftrap or not _toekomst(aftrap):
            continue
        rest = (m.group(8) + " " + m.group(9)).lower()
        status = "open" if re.search(r"\bbuy\b|buy tickets|on sale", rest) else "nog_niet" if "coming soon" in rest else None
        uit.append(wedstrijd(club, schoon(m.group(2)), "Primeira Liga", aftrap, status, bron=bron, tbc=tbc))
    return uit


# ---------------------------------------------------------------- FC Porto (de eerstvolgende wedstrijden)
PO_RIJ = re.compile(r"^(?:([A-Z][a-z]+) (\d{1,2})|(\d{1,2}) of ([A-Z][a-z]+))\n\n[A-Za-z]+day\n\nF\n\nFootball\n\n([^\n]+)\n\n([^\n]+)\n(\d{2}):(\d{2})\n([^\n]+)\nDetails\n([^\n]*)", re.M)


def parse_porto(tekst, club="porto", bron=""):
    uit = []
    for m in PO_RIJ.finditer(tekst):
        if m.group(6).strip().upper() != "FC PORTO":
            continue
        maand = maand_en(m.group(1) or m.group(4))
        if not maand:
            continue
        aftrap = _aftrap(int(m.group(2) or m.group(3)), maand, int(m.group(7)), int(m.group(8)), False, LISSABON)
        if not aftrap or not _toekomst(aftrap):
            continue
        s = m.group(10).strip().lower()
        status = "uitverkocht" if "sold" in s else "open" if s.startswith("buy") else None
        uit.append(wedstrijd(club, schoon(m.group(9)), comp(m.group(5)), aftrap, status, bron=bron))
    return uit


# ---------------------------------------------------------------- Anderlecht
AN_KOP = re.compile(r"^(.+?) vs (.+?)\n(\d{2})/(\d{2})/(\d{4}) - (\d{2}:\d{2}|TBC)\n([^\n]+)\n", re.M)


def parse_anderlecht(tekst, club="anderlecht", bron=""):
    koppen = list(AN_KOP.finditer(tekst))
    uit = []
    for i, m in enumerate(koppen):
        if m.group(1).strip() != "Anderlecht":
            continue
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.end():einde]
        tbc = m.group(6) == "TBC"
        uur, minuut = (0, 0) if tbc else (int(m.group(6)[:2]), int(m.group(6)[3:]))
        aftrap = _aftrap(int(m.group(3)), int(m.group(4)), uur, minuut, tbc, jaar=int(m.group(5)))
        if not aftrap or not _toekomst(aftrap):
            continue
        blok = blok[:120]  # alleen de knoppen direct onder de wedstrijd (daarna volgen maandkoppen en de volgende wedstrijd)
        status = "voorrang" if "Abo & member prio" in blok else "open" if re.search(r"^Tickets$", blok, re.M) else "nog_niet"
        uit.append(wedstrijd(club, schoon(m.group(2)), comp(m.group(7)), aftrap, status, bron=bron, tbc=tbc))
    return uit


# ---------------------------------------------------------------- KRC Genk
GE_KOP = re.compile(r"^(?:[A-Za-z]+dag (\d{1,2})/(\d{2}) om (\d{1,2}):(\d{2})|Weekend van (\d{1,2})/(\d{2}))[^\n]*\n(?:[ \t]*\n)?([^\n]+)\nVS\n([^\n]+)\n", re.M)


def parse_genk(tekst, club="genk", bron=""):
    koppen = list(GE_KOP.finditer(tekst))
    uit = []
    for i, m in enumerate(koppen):
        if m.group(7).strip() != "KRC Genk":
            continue
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.end():einde]
        tbc = m.group(1) is None
        dag, maand = int(m.group(1) or m.group(5)), int(m.group(2) or m.group(6))
        uur, minuut = (0, 0) if tbc else (int(m.group(3)), int(m.group(4)))
        aftrap = _aftrap(dag, maand, uur, minuut, tbc)
        if not aftrap or not _toekomst(aftrap):
            continue
        status = "open" if "Koop tickets" in blok[:80] else "nog_niet"
        uit.append(wedstrijd(club, schoon(m.group(8)), "Jupiler Pro League", aftrap, status, bron=bron, tbc=tbc))
    return uit


# ---------------------------------------------------------------- Bayern München (aanvraagpagina van de officiële ticketshop)
BY_RIJ = re.compile(r"^FC Bayern München - ([^\n]+)\n([^\n]+)\n[A-Za-z]+, ([A-Za-z]+) (\d{1,2}), (\d{4})\nStart:\s*(\d{1,2}):(\d{2}) ?([AP])M\n", re.M)
BY_TOT = re.compile(r"requests are possible until ([A-Za-z]+) (\d{1,2})(?:st|nd|rd|th) (\d{4})(?: until (\d{1,2})(?::(\d{2}))? ?([ap])m)?", re.I)
BY_COMPS = [("bundesliga", "Bundesliga"), ("dfb", "DFB-Pokal"), ("uefa", "Champions League")]


def parse_bayern(tekst, club="bayern", bron=""):
    """Bayern verkoopt via aanvragen (loting). De pagina toont per thuiswedstrijd of aanvragen nog kan, voorbij is (overboekt) of dat er een online shop is."""
    koppen = list(BY_RIJ.finditer(tekst))
    uit = []
    for i, m in enumerate(koppen):
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.end():einde].split("Page ")[0]
        maand = maand_en(m.group(3))
        if not maand:
            continue
        aftrap = _aftrap(int(m.group(4)), maand, _uur24(m.group(6), m.group(8).lower()), int(m.group(7)), False, jaar=int(m.group(5)))
        if not aftrap or not _toekomst(aftrap):
            continue
        laag = m.group(2).lower()
        competitie = next((n for k, n in BY_COMPS if k in laag), m.group(2).strip())
        w = wedstrijd(club, schoon(m.group(1)), competitie, aftrap, None, bron=bron)
        tot = BY_TOT.search(blok)
        if tot and maand_en(tot.group(1)):
            uur = _uur24(tot.group(4), tot.group(6).lower()) if tot.group(4) else 23
            sluit = _aftrap(int(tot.group(2)), maand_en(tot.group(1)), uur, int(tot.group(5) or 0), False, jaar=int(tot.group(3)))
            w["nu"], w["noot"] = True, "Tickets aanvragen kan nu (loting; geen vaste verkoopdatum)."
            if sluit and _toekomst(sluit):
                w["fases"] = [["vrij", t.tekst_fmt(sluit), "Aanvraagperiode sluit"]]
        elif "overbooked" in blok.lower() or "requests were possible" in blok.lower():
            w["noot"] = "Aanvraagperiode voorbij (overboekt); kaarten nu alleen nog via de Ticketmarket (doorverkoop tussen supporters)."
        elif "onlineshop" in blok.lower():
            w["nu"], w["noot"] = True, "Kaarten zijn te koop in de online shop van Bayern."
        else:
            w["info"], w["noot"] = True, "Aanvraagperiode nog niet bekend."
        if not any(x["tegen"] == w["tegen"] and x["aftrap"] == w["aftrap"] for x in uit):
            uit.append(w)
    return uit


def haal_bayern(adres, test, sleutel="bayern"):
    """De lijst heeft meerdere pagina's (vier per keer); we klikken op 'volgende pagina' tot er geen meer is. Lukt dat niet, dan houden we de eerste pagina."""
    if test:
        return parse_bayern(t.haal_tekst(adres, test).replace("\xa0", " "), sleutel, adres)
    from playwright.sync_api import sync_playwright

    teksten = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(locale="en-GB")
            page.goto(adres, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:  # noqa: BLE001
                pass
            for _ in range(8):
                teksten.append(page.inner_text("body"))
                knop = page.get_by_text("go to next page", exact=False)
                if not knop.count() or not knop.first.is_visible():
                    break
                try:
                    knop.first.click(timeout=8000)
                    page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:  # noqa: BLE001
                    break
                if len(teksten) > 1 and teksten[-1] == teksten[-2]:
                    break
        finally:
            browser.close()
    uit = []
    for tekst in teksten:
        for w in parse_bayern(tekst.replace("\xa0", " "), sleutel, adres):
            if not any(x["tegen"] == w["tegen"] and x["aftrap"] == w["aftrap"] for x in uit):
                uit.append(w)
    return uit


# ---------------------------------------------------------------- Arsenal (ticketpagina: per wedstrijd status van de loting)
LONDEN = ZoneInfo("Europe/London")
AR_KOP = re.compile(r"^[A-Z][a-z]{2} ([A-Z][a-z]{2}) (\d{1,2}) at (\d{2}):(\d{2})\n([^\n]+)\n(?:competition logo\n)?(?:[^\n]+ logo\n)?([^\n]+)\n(H|A)\n", re.M)
AR_LOTING = re.compile(r"Ballot Opens\s*[A-Z][a-z]{2} ([A-Z][a-z]{2}) (\d{1,2}) at (\d{2}):(\d{2})\s*\n\s*Ballot Closes\s*[A-Z][a-z]{2} ([A-Z][a-z]{2}) (\d{1,2}) at (\d{2}):(\d{2})")
AR_NAMEN = {"MAN CITY": "Manchester City", "MAN UNITED": "Manchester United", "NEWCASTLE": "Newcastle United", "REAL MADRID CF": "Real Madrid"}


def parse_arsenal(tekst, club="arsenal", bron=""):
    """Alleen thuiswedstrijden (H). De competitie staat niet op de pagina: in het 'Arsenal Stadium' (UEFA-naam) spelen ze Europees, in het Emirates de Premier League."""
    koppen = list(AR_KOP.finditer(tekst))
    uit = []
    for i, m in enumerate(koppen):
        if m.group(7) != "H":
            continue
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.end():einde]
        maand = maand_en(m.group(1))
        aftrap = _aftrap(int(m.group(2)), maand, int(m.group(3)), int(m.group(4)), False, LONDEN) if maand else None
        if not aftrap or not _toekomst(aftrap):
            continue
        tegen = AR_NAMEN.get(m.group(6).strip().upper(), schoon(m.group(6)))
        competitie = "Champions League" if "Arsenal Stadium" in m.group(5) else "Premier League"
        fases = []
        l = AR_LOTING.search(blok)
        if l:
            for g, label in ((l.groups()[0:4], "Loting voor leden: aanvragen openen"), (l.groups()[4:8], "Loting sluit")):
                mo = maand_en(g[0])
                moment = t.jaar_voor(int(g[1]), mo, int(g[2]), int(g[3]), aftrap, LONDEN) if mo else None
                if moment:
                    fases.append(["lid", t.tekst_fmt(moment), label])
        w = wedstrijd(club, tegen, competitie, aftrap, None, fases, bron)
        if fases:
            w["noot"] = "Kaarten zijn alleen voor leden, via loting."
        elif "Ballot Closed" in blok:
            w["noot"] = "Loting gesloten; kaarten nu alleen nog via de Ticket Exchange (doorverkoop tussen supporters)."
        else:
            w["info"], w["noot"] = True, "Loting nog niet aangekondigd."
        uit.append(w)
    return uit


# ---------------------------------------------------------------- Union SG (kalender; de pagina toont per keer één competitie, nu de Pro League)
UN_KOP = re.compile(r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) (\d{1,2})\.(\d{2})$")
UN_RIJ = re.compile(r"^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\.? (\d{1,2})/(\d{2})$")
UN_TIJD = re.compile(r"^(\d{2}):(\d{2})(?: \| .*)?$")
UNION = "Union Saint-Gilloise"


def parse_union_sg(tekst, club="union-sg", bron="", competitie="Jupiler Pro League"):
    """Eerst de eerstvolgende wedstrijd ('Sunday 13.12' / '18:30 | stadion' / thuis / VS / uit / 'Get tickets'),
    daarna per wedstrijd vier regels: thuis, uit, 'Sun. 20/12', '18:30'. De eerst genoemde club speelt thuis.
    Een tijd als 01:00 of 02:00 is een plaatsvervanger voor 'tijd nog niet bekend'."""
    regels = [r.strip() for r in tekst.splitlines() if r.strip()]
    start = next((i for i, r in enumerate(regels) if r == "Belgian Cup"), 0)
    eind = next((i for i in range(start, len(regels)) if regels[i] == "Ranking"), len(regels))
    regels = regels[start + 1:eind]
    uit = []

    def voeg_toe(thuis, tegen, dag, maand, uur, minuut, open_verkoop):
        if thuis != UNION:
            return
        tbc = uur < 3
        aftrap = _aftrap(dag, maand, uur, minuut, tbc)
        if aftrap and _toekomst(aftrap):
            uit.append(wedstrijd(club, schoon(tegen), competitie, aftrap, "open" if open_verkoop else "nog_niet", bron=bron, tbc=tbc))

    i = 0
    while i < len(regels):
        k = UN_KOP.match(regels[i])
        if k and i + 4 < len(regels) and UN_TIJD.match(regels[i + 1]) and regels[i + 3].upper() == "VS":
            tijd = UN_TIJD.match(regels[i + 1])
            open_verkoop = i + 5 < len(regels) and regels[i + 5] == "Get tickets"
            voeg_toe(regels[i + 2], regels[i + 4], int(k.group(1)), int(k.group(2)), int(tijd.group(1)), int(tijd.group(2)), open_verkoop)
            i += 6 if open_verkoop else 5
            continue
        if i + 3 < len(regels) and UN_RIJ.match(regels[i + 2]) and UN_TIJD.match(regels[i + 3]):
            d, tijd = UN_RIJ.match(regels[i + 2]), UN_TIJD.match(regels[i + 3])
            voeg_toe(regels[i], regels[i + 1], int(d.group(1)), int(d.group(2)), int(tijd.group(1)), int(tijd.group(2)), False)
            i += 4
            continue
        i += 1
    return uit


UNION_PAGINAS = [("https://rusg.brussels/nl/kalender?calendar-filter=869&ranking-filter=867", "Jupiler Pro League"),
                 ("https://rusg.brussels/nl/kalender?calendar-filter=868&ranking-filter=867", "Europa League"),
                 ("https://rusg.brussels/nl/kalender?calendar-filter=870&ranking-filter=867", "Croky Cup")]


def haal_union_sg(adres, test, sleutel="union-sg"):
    uit = []
    for pagina, competitie in UNION_PAGINAS:
        try:
            tekst = t.haal_tekst(pagina, test).replace("\xa0", " ")
            uit += parse_union_sg(tekst, sleutel, pagina, competitie)
        except Exception as fout:  # noqa: BLE001
            print(f"[union-sg] {competitie}: overgeslagen ({str(fout).splitlines()[0][:100]})")
        if test:
            break  # bij een test gebruiken we één bestand
    return uit


# ---------------------------------------------------------------- Club Brugge (hulppagina over de ticketverkoop; alleen het A-team)
NL_MAANDEN = {"januari": 1, "februari": 2, "maart": 3, "april": 4, "mei": 5, "juni": 6, "juli": 7, "augustus": 8, "september": 9,
              "oktober": 10, "november": 11, "december": 12}
CB_KOP = re.compile(r"^(?:(\d{2})/(\d{2})/(\d{4})\s*[–-]\s*(\d{1,2})u(\d{2})|TBD\s*[–-]\s*TBD)\s*[–-]\s*([^–\n]+?)\s*[–-]\s*Club Brugge\s*[–-]\s*([^\n]+)$", re.M)
CB_FASE = re.compile(r"^(Abonnees|Club Members|Vrije verkoop):\s*(?:vanaf\s+)?(?:[a-z]+\s+)?(\d{1,2}) ([a-z]+) om (\d{1,2})u(\d{2})?", re.M)
CB_GROEP = {"Abonnees": ("seizoen", "Abonnees"), "Club Members": ("lid", "Club Members"), "Vrije verkoop": ("vrij", "Vrije verkoop")}


def parse_clubbrugge(tekst, club="club-brugge", bron=""):
    eind = tekst.find("Club NXT")
    if eind > 0:
        tekst = tekst[:eind]  # onder die kop staan de jeugdteams
    koppen = list(CB_KOP.finditer(tekst))
    uit = []
    for i, m in enumerate(koppen):
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.end():einde]
        if not m.group(1):
            continue  # datum nog niet bekend: zonder datum kunnen we de wedstrijd niet plaatsen
        aftrap = _aftrap(int(m.group(1)), int(m.group(2)), int(m.group(4)), int(m.group(5)), False, jaar=int(m.group(3)))
        if not aftrap or not _toekomst(aftrap):
            continue
        fases = []
        for f in CB_FASE.finditer(blok):
            maand = NL_MAANDEN.get(f.group(3))
            moment = t.jaar_voor(int(f.group(2)), maand, int(f.group(4)), int(f.group(5) or 0), aftrap, t.NL) if maand else None
            if moment:
                fases.append([CB_GROEP[f.group(1)][0], t.tekst_fmt(moment), CB_GROEP[f.group(1)][1]])
        laag = blok.lower()
        status = "nog_niet" if "nog niet in verkoop" in laag else "open" if ("in verkoop" in laag or "beschikbaar" in laag) else None
        w = wedstrijd(club, schoon(m.group(7)), comp(m.group(6)), aftrap, None if fases else status, fases, bron)
        if "account van vóór de loting" in laag:
            w["nu"], w["noot"] = True, "Alleen voor fans met een account van vóór de loting op 27/08."
        elif fases and any(f[0] == "vrij" and datetime.fromisoformat(f[1]).replace(tzinfo=t.NL) <= datetime.now(t.NL) for f in fases):
            w["nu"] = True
        uit.append(w)
    return uit


# ---------------------------------------------------------------- Paris Saint-Germain
# De ticketsite van PSG blokkeert de onzichtbare browser (Cloudflare). Lukt het lezen niet, dan gebruiken we een tekst die jij
# zelf in scripts/handmatig/psg.txt zet (Ctrl+A, Ctrl+C op https://billetterie.psg.fr/en/schedule). Die tekst veroudert, dus ververs hem af en toe.
PSG_KOP = re.compile(r"^[^\n]+ • [^\n]+\n([^\n]+)\n\1\nvs\n([^\n]+)\n\2\n", re.M)


def parse_psg(tekst, club="psg", bron=""):
    koppen = list(PSG_KOP.finditer(tekst))
    uit = []
    for i, m in enumerate(koppen):
        if m.group(1).strip().upper() != "PARIS":
            continue
        einde = koppen[i + 1].start() if i + 1 < len(koppen) else len(tekst)
        blok = tekst[m.start():einde]
        cm = re.match(r"([^\n]+) • ", blok)
        d = DATUM.search(blok)
        maand = maand_any(d.group(2)) if d else None
        if not maand:
            continue
        uur, minuut = int(d.group(4)), int(d.group(5))
        tbc = "Date to be confirmed" in blok
        aftrap = _aftrap(int(d.group(1)), maand, uur, minuut, tbc, jaar=int(d.group(3)))
        if not aftrap or not _toekomst(aftrap):
            continue
        laag = blok.lower()
        status = ("uitverkocht" if "sold-out" in laag or "sold out" in laag else "open" if "see offers" in laag
                  else "resale" if "tickets resale" in laag else "aanmelden" if "alert me" in laag else None)
        uit.append(wedstrijd(club, schoon(m.group(2)), comp(cm.group(1)), aftrap, status, bron=bron, tbc=tbc))
    return uit


def haal_psg(adres, test, sleutel="psg"):
    from pathlib import Path

    uit = []
    try:
        uit = parse_psg(t.haal_tekst(adres, test, "en-GB").replace("\xa0", " "), sleutel, adres)
    except Exception as fout:  # noqa: BLE001
        print(f"[psg] lezen op de site mislukt: {str(fout).splitlines()[0][:120]}")
    pad = Path(__file__).resolve().parent.parent / "handmatig" / "psg.txt"
    if not uit and not test and pad.exists():
        from time import time as _nu

        dagen = int((_nu() - pad.stat().st_mtime) / 86400)
        print(f"[psg] site niet leesbaar: tekst uit scripts/handmatig/psg.txt gebruikt (bestand is {dagen} dagen oud)" + (" - VERVERS DIT BESTAND, de statussen kunnen niet meer kloppen" if dagen > 7 else ""))
        uit = parse_psg(pad.read_text(encoding="utf-8").replace("\xa0", " "), sleutel, adres + " (handmatig)")
    return uit


# ---------------------------------------------------------------- Portugese clubs: verkoopfases uit nieuwsberichten
def _aftrap_dt(w):
    return datetime.fromisoformat(str(w["aftrap"])[:16]).replace(tzinfo=t.NL)


def _pt_moment(jaar, maand, dag, uur, minuut):
    return t.tekst_fmt(datetime(jaar, maand, dag, uur, minuut, tzinfo=LISSABON).astimezone(t.NL))


# Sporting: "Phase 1 | Early Lion | ..." / "Starting at 11:00 AM on November 11" (Engelse tekst van het bericht)
SPO_AFTRAP = re.compile(r"scheduled for\s+([A-Za-z]+)\s+(\d{1,2}),\s+(\d{4}),?\s+at\s+(\d{1,2}):(\d{2})\s*(AM|PM)", re.I)
SPO_FASE = re.compile(r"(Phase|Step)\s*(\d)\s*\|\s*([^|\n]+?)\s*\|\s*([^\n]+)\n(.*?)(?=\n\s*(?:Phase|Step)\s*\d\s*\||\n\s*Tickets are available|\Z)", re.S | re.I)
SPO_START = re.compile(r"Starting at\s+(\d{1,2}):(\d{2})\s*(AM|PM)\s+on\s+([A-Za-z]+)\s+(\d{1,2})", re.I)
SPO_EERSTE = re.compile(r"Partners with GB National\s*\n\s*([A-Za-z]+)\s+(\d{1,2})\s*\|[^|\n]*\|\s*(\d{1,2}):(\d{2})\s*(AM|PM)", re.I)


def _u12(u, ap):
    return int(u) % 12 + (12 if ap.lower() == "pm" else 0)


SPO_PT_AFTRAP = re.compile(r"agendado para\s+(\d{1,2})\s+de\s+([A-Za-zçÇãÃ]+),?\s+[àa]s\s+(\d{1,2})h(\d{2})?", re.I)
SPO_PT_EARLY = re.compile(r"(?:esta|nesta)\s+[a-zç-]+,?\s+(\d{1,2})\s+de\s+([A-Za-zçÇãÃ]+),?\s+[àa]s\s+(\d{1,2})h(\d{2})?,?\s+ser[ãa]o disponibilizados", re.I)
SPO_PT_EARLY2 = re.compile(r"ser[ãa]o disponibilizados\s+[àa]s\s+(\d{1,2})h(\d{2})?\s+(?:desta|deste|nesta|neste)\s+[a-zç-]+,?\s+(?:dia\s+)?(\d{1,2})\s+de\s+([A-Za-zçÇãÃ]+)", re.I)
SPO_PT_ADEPTOS = re.compile(r"Adeptos\s*\n\s*(\d{1,2})\s+de\s+([A-Za-zçÇãÃ]+)\s*\|[^|\n]*\|\s*a partir das\s+(\d{1,2})h(\d{2})?", re.I)


SPO_CRIT = re.compile(r"^[ \t]*(S[óo]cios com (\d+) a (\d+) anos de S[óo]cio|S[óo]cios com (\d+) anos ou mais de S[óo]cio|Lion Seats sem Gamebox|Todos os S[óo]cios|Adeptos)\s*\n\s*(\d{1,2}) de ([A-Za-zçÇãÃ]+)\s*\|[^|\n]*\|\s*a partir das\s+(\d{1,2})h(\d{2})?", re.I | re.M)
SPO_FASE2 = re.compile(r"Fase 2\s*\|\s*Valor regular:\s*a partir de\s+(\d{1,2}) de ([A-Za-zçÇãÃ]+)\s+[àa]s\s+(\d{1,2})h(\d{2})?", re.I)


def _sporting_criteria(tekst, aftrap_nl):
    """Fases per ledengroep (Early Lion), supporters en de tweede fase uit het bericht, of []."""
    fases = []
    for m in SPO_CRIT.finditer(tekst):
        mm = PT_MAAND.get(m.group(6).lower())
        if not mm:
            continue
        v = t.jaar_voor(int(m.group(5)), mm, int(m.group(7)), int(m.group(8) or 0), aftrap_nl, LISSABON)
        if not v:
            continue
        k = m.group(1).lower()
        if m.group(2):
            g, label = "lid", f"Early Lion: leden met {m.group(2)}\u2013{m.group(3)} jaar lidmaatschap"
        elif m.group(4):
            g, label = "lid", f"Early Lion: leden met {m.group(4)}+ jaar lidmaatschap"
        elif k.startswith("lion"):
            g, label = "lid", "Early Lion: Lion Seat-houders (zonder Gamebox)"
        elif k.startswith("todos"):
            g, label = "lid", "Early Lion: alle leden"
        else:
            g, label = "vrij", "Supporters (normale prijs)"
        fases.append([g, t.tekst_fmt(v), label])
    f2 = SPO_FASE2.search(tekst)
    mm = PT_MAAND.get(f2.group(2).lower()) if f2 else None
    if fases and f2 and mm:
        v = t.jaar_voor(int(f2.group(1)), mm, int(f2.group(3)), int(f2.group(4) or 0), aftrap_nl, LISSABON)
        if v:
            fases.append(["vrij", t.tekst_fmt(v), "Normale prijs voor leden en supporters"])
    return fases


def parse_sporting_artikel_pt(tekst):
    """Portugees bericht 'Bilhetes para a recepção ao X': (aftrap-datum, fases) of None. Tijden: Portugese tijd, omgezet naar Nederlandse tijd."""
    tekst = tekst.replace("\xa0", " ")
    af = SPO_PT_AFTRAP.search(tekst)
    ma = PT_MAAND.get(af.group(2).lower()) if af else None
    if not af or not ma:
        return None
    jaar = datetime.now(t.NL).year
    aftrap = datetime(jaar, ma, int(af.group(1)), int(af.group(3)), int(af.group(4) or 0), tzinfo=LISSABON)
    if aftrap < datetime.now(t.NL) - timedelta(days=30):
        aftrap = aftrap.replace(year=jaar + 1)
    fases = []
    for rx, groep, label in ((SPO_PT_EARLY, "lid", "Early Lion: leden met korting (op volgorde van lidmaatschapsduur)"),
                             (SPO_PT_ADEPTOS, "vrij", "Vrije verkoop (reguliere prijs)")):
        m = rx.search(tekst)
        dag_i, maand_i, uur_i, min_i = 1, 2, 3, 4
        if not m and rx is SPO_PT_EARLY:  # andere zinsvolgorde: "serão disponibilizados às 11h00 desta terça-feira, 15 de Dezembro"
            m = SPO_PT_EARLY2.search(tekst)
            dag_i, maand_i, uur_i, min_i = 3, 4, 1, 2
        mm = PT_MAAND.get(m.group(maand_i).lower()) if m else None
        if m and mm:
            v = t.jaar_voor(int(m.group(dag_i)), mm, int(m.group(uur_i)), int(m.group(min_i) or 0), aftrap.astimezone(t.NL), LISSABON)
            if v:
                fases.append([groep, t.tekst_fmt(v), label])
    uitgebreid = _sporting_criteria(tekst, aftrap.astimezone(t.NL))
    if len(uitgebreid) >= 3:
        fases = uitgebreid
    if not fases:
        return None
    fases.sort(key=lambda f: f[1])
    return t.tekst_fmt(aftrap.astimezone(t.NL))[:10], fases


def parse_sporting_artikel(tekst):
    """(aftrap-datum 'JJJJ-MM-DD', fases) uit een bericht van Sporting, of None. Tijden: Portugese tijd."""
    tekst = tekst.replace("\xa0", " ")
    af = SPO_AFTRAP.search(tekst)
    ma = maand_en(af.group(1)) if af else None
    if not af or not ma:
        return None
    aftrap = datetime(int(af.group(3)), ma, int(af.group(2)), _u12(af.group(4), af.group(6)), int(af.group(5)), tzinfo=LISSABON).astimezone(t.NL)
    alleen_leden = "exclusive to members" in tekst.lower()
    fases = []
    for f in SPO_FASE.finditer(tekst):
        naam_f = f.group(3).strip()
        body = f.group(5)
        st = SPO_START.search(body)
        if st:
            mm = maand_en(st.group(4))
            if not mm:
                continue
            moment = t.jaar_voor(int(st.group(5)), mm, _u12(st.group(1), st.group(3)), int(st.group(2)), aftrap, LISSABON)
        else:
            e = SPO_EERSTE.search(tekst)  # fase 1: het begin staat in de tabel met voorwaarden
            mm = maand_en(e.group(1)) if e else None
            moment = t.jaar_voor(int(e.group(2)), mm, _u12(e.group(3), e.group(5)), int(e.group(4)), aftrap, LISSABON) if mm else None
        if not moment:
            continue
        n_l, w_l = naam_f.lower(), f.group(4).lower()
        soort = "Reguliere prijs" if "regular" in n_l else "Early Lion-korting" if "early lion" in n_l else naam_f
        wie = "Gamebox National-leden" if "gamebox" in w_l else "alle leden" if "partners" in w_l else f.group(4).strip()
        kort = f"{soort}: {wie}"
        fases.append(["lid" if alleen_leden else "vrij", t.tekst_fmt(moment), kort])
    if not fases:
        return None
    fases.sort(key=lambda f: f[1])
    return t.tekst_fmt(aftrap)[:10], fases


# Porto: "agendado para as 20h00 do dia 19 de janeiro" / "reservada até às 15h00 do próximo domingo, dia 29 de novembro" / "Segunda fase da venda arranca às 16h00"
POR_AFTRAP = re.compile(r"agendado para as\s+(\d{1,2})h(\d{2})?\s+do dia\s+(\d{1,2})\s+de\s+([a-zçã]+)", re.I)
POR_DATUM = re.compile(r"(\d{1,2}) de ([A-Za-zçÇ]+) de (\d{4}) (\d{1,2}):(\d{2})", re.I)
POR_RES = re.compile(r"reservad[ao]s?\s+at[ée]\s+(?:[àa]s\s+)?(\d{1,2})h(\d{2})?\s+(?:do pr[óo]ximo|deste)\s+[a-zç-]+,\s+dia\s+(\d{1,2})\s+de\s+([a-zç]+)", re.I)
POR_SEG = re.compile(r"Segunda fase da venda arranca [àa]s\s+(\d{1,2})h(\d{2})?", re.I)


POR_AFTRAP2 = re.compile(r"\((\d{1,2}) de ([a-zçã]+),\s*(\d{1,2})h(\d{2})?\)", re.I)


class _PorAftrap:
    """Laat een aftrap uit POR_AFTRAP2 eruitzien als een treffer van POR_AFTRAP (uur, minuut, dag, maand)."""
    def __init__(self, uur_, min_, dag, maand_):
        self._g = {1: uur_, 2: min_, 3: dag, 4: maand_}

    def group(self, n):
        return self._g[n]


POR_TACA = re.compile(r"jogo entre o FC Porto e (?:o |a )?([^,]+?),\s*referente [àa]\s+([^,]+?)\s+e agendado para as\s+(\d{1,2})h(\d{2})?\s+do dia\s+(\d{1,2})\s+de\s+([a-zçã]+)(?:.{0,200}?no\s+(Est[áa]dio[^,]+?),\s*em\s+([A-ZÀ-Ú][\wà-ú]+))?", re.I | re.S)
POR_CRIT = re.compile(r"a partir das\s+(\d{1,2})h(\d{2})?\s+de\s+(segunda|ter[çc]a|quarta|quinta|sexta|s[áa]bado|domingo)[a-z-]*,\s*a venda\s+[ée]\s+(?:exclusiva|alargada)\s+(?:aos|a)\s+([^;.\n]+)", re.I)
PT_WEEKDAG = {"segunda": 0, "terca": 1, "terça": 1, "quarta": 2, "quinta": 3, "sexta": 4, "sabado": 5, "sábado": 5, "domingo": 6}


def parse_porto_taca(tekst):
    """Bekerbericht (Taça da Liga): (aftrap-datum, fases, details) of None. Verkoop alleen aan leden, in stappen op aanwezigheid."""
    tekst = tekst.replace("\xa0", " ")
    a, pub = POR_TACA.search(tekst), POR_DATUM.search(tekst)
    if not a or not pub:
        return None
    ma, mp = PT_MAAND.get(a.group(6).lower()), PT_MAAND.get(pub.group(2).lower())
    if not ma or not mp:
        return None
    jaar = int(pub.group(3))
    pubdatum = datetime(jaar, mp, int(pub.group(1))).date()
    aftrap = datetime(jaar if (ma, int(a.group(5))) >= (mp, int(pub.group(1))) else jaar + 1, ma, int(a.group(5)), int(a.group(3)), int(a.group(4) or 0), tzinfo=LISSABON).astimezone(t.NL)
    fases = []
    for c in POR_CRIT.finditer(tekst):
        wd = PT_WEEKDAG.get(c.group(3).lower())
        if wd is None:
            continue
        dag = pubdatum + timedelta(days=(wd - pubdatum.weekday()) % 7)
        v = datetime(dag.year, dag.month, dag.day, int(c.group(1)), int(c.group(2) or 0), tzinfo=LISSABON).astimezone(t.NL)
        n = re.search(r"presentes em (\d+) jogos", c.group(4))
        label = f"Leden met minstens {n.group(1)} bezochte wedstrijden" if n else "Alle leden"
        fases.append(["lid", t.tekst_fmt(v), label])
    if not fases:
        return None
    ronde = a.group(2).strip().lower()
    comp = "Taça da Liga" if "taça da liga" in ronde or "taca da liga" in ronde or "Taça da Liga" in tekst else a.group(2).strip()
    return t.tekst_fmt(aftrap)[:10], sorted(fases, key=lambda f: f[1]), {"tegen": a.group(1).strip(), "aftrap": t.tekst_fmt(aftrap), "comp": comp, "stadion": (a.group(7) or "").strip(), "stad": (a.group(8) or "").strip()}


POR_OPEN = re.compile(r"J[áa] est[ãa]o dispon[íi]veis os bilhetes para o jogo entre o FC Porto e (?:o |a )?[^.]+?\.\s*O embate.*?no fim de semana de (\d{1,2}) de ([a-zçã]+)", re.I | re.S)


def parse_porto_open(tekst):
    """'Bilhetes à venda voor FC Porto-X': de verkoop is open op het moment van publicatie; de wedstrijd staat 'in het weekend van D maand'."""
    tekst = tekst.replace("\xa0", " ")
    a, pub = POR_OPEN.search(tekst), POR_DATUM.search(tekst)
    if not a or not pub:
        return None
    ma, mp = PT_MAAND.get(a.group(2).lower()), PT_MAAND.get(pub.group(2).lower())
    if not ma or not mp:
        return None
    jaar = int(pub.group(3))
    jr = jaar if (ma, int(a.group(1))) >= (mp, int(pub.group(1))) else jaar + 1
    moment = _pt_moment(jaar, mp, int(pub.group(1)), int(pub.group(4)), int(pub.group(5)))
    return f"{jr:04d}-{ma:02d}-{int(a.group(1)):02d}", [["vrij", moment, "Vrije verkoop (geregistreerde supporters)"]]


def parse_porto_artikel_alles(tekst):
    """Eerst het bekerbericht, dan 'bilhetes à venda' (verkoop is open), anders de gewone Porto-berichten."""
    r = parse_porto_taca(tekst)
    if r:
        return r[0], r[1]
    r = parse_porto_artikel(tekst)
    if r:
        return r
    return parse_porto_open(tekst)


def _porto_maak(tekst, datum, fases, adres):
    r = parse_porto_taca(tekst)
    if not r or r[0] != datum:
        return None
    d = r[2]
    if not _toekomst(d["aftrap"]):
        return None
    noot = "Alleen voor leden; verkoop in stappen op basis van het aantal bezochte wedstrijden."
    if d["stad"]:
        noot += f" Gespeeld in {d['stad']} ({d['stadion']})."
    w = wedstrijd("porto", schoon(d["tegen"]), d["comp"], d["aftrap"], fases=fases, bron=adres)
    w["noot"] = noot
    return w


def parse_porto_artikel(tekst):
    tekst = tekst.replace("\xa0", " ")
    af, pub = POR_AFTRAP.search(tekst), POR_DATUM.search(tekst)
    tweede_fase_bericht = not af
    if not af:  # tweede-fase-bericht: "... (19 de janeiro, 20h00)"
        b = POR_AFTRAP2.search(tekst)
        if b:
            af = _PorAftrap(b.group(3), b.group(4), b.group(1), b.group(2))
    ma = PT_MAAND.get(af.group(4).lower()) if af else None
    mp = PT_MAAND.get(pub.group(2).lower()) if pub else None
    if not af or not ma or not pub or not mp:
        return None
    jaar = int(pub.group(3))
    jr_aftrap = jaar if (ma, int(af.group(3))) >= (mp, int(pub.group(1))) else jaar + 1
    aftrap = datetime(jr_aftrap, ma, int(af.group(3)), int(af.group(1)), int(af.group(2) or 0), tzinfo=LISSABON).astimezone(t.NL)
    fases = [] if tweede_fase_bericht else [["seizoen", _pt_moment(jaar, mp, int(pub.group(1)), int(pub.group(4)), int(pub.group(5))), "Jaarkaarthouders (hun plek is gereserveerd)"]]
    res, seg = POR_RES.search(tekst), POR_SEG.search(tekst)
    if res and seg:
        mr = PT_MAAND.get(res.group(4).lower())
        if mr:
            fases.append(["vrij", _pt_moment(jaar, mr, int(res.group(3)), int(seg.group(1)), int(seg.group(2) or 0)), "Tweede fase: vrije verkoop"])
    fases.sort(key=lambda f: f[1])
    return t.tekst_fmt(aftrap)[:10], fases


# Braga: "Bilhetes | SC Braga vs FC Arouca" met "dia 5 de dezembro, sábado às 20h30" en een publicatiedatum
BRA_AFTRAP = re.compile(r"dia\s+(\d{1,2})\s+de\s+([a-zçã]+),\s*[a-zçáé-]+\s+[àa]s\s+(\d{1,2})h(\d{2})?", re.I)
BRA_PUB = re.compile(r"^(\d{1,2}) ([A-Za-z]+) (\d{4})\s*$", re.M)


BRA_ANDERE_SPORT = re.compile(r"^\s*(?:Voleibol|Basquetebol|Futsal|Andebol|H[óo]quei|Atletismo|Nata[çc][ãa]o|Ciclismo|T[ée]nis|Hóquei)[^\n]*$", re.I | re.M)


def parse_braga_artikel(tekst):
    tekst = tekst.replace("\xa0", " ")
    kop = tekst.split("BILHETES")[0]
    if BRA_ANDERE_SPORT.search(kop[-400:]):  # bericht over volleybal, basketbal enz., geen voetbal
        return None
    af, pub = BRA_AFTRAP.search(tekst), BRA_PUB.search(tekst)
    ma = PT_MAAND.get(af.group(2).lower()) if af else None
    mp = maand_en(pub.group(2)) if pub else None
    if not af or not ma or not pub or not mp:
        return None
    jaar = int(pub.group(3))
    jr_aftrap = jaar if (ma, int(af.group(1))) >= (mp, int(pub.group(1))) else jaar + 1
    aftrap = datetime(jr_aftrap, ma, int(af.group(1)), int(af.group(3)), int(af.group(4) or 0), tzinfo=LISSABON).astimezone(t.NL)
    publiek = re.search(r"P[úu]blico Geral\s*[–-]\s*(\d+)\s*€", tekst)
    fases = [["lid", f"{jaar:04d}-{mp:02d}-{int(pub.group(1)):02d}", "Leden (en begeleider)"]]
    if publiek:
        fases.append(["vrij", f"{jaar:04d}-{mp:02d}-{int(pub.group(1)):02d}", f"Algemeen publiek (€{publiek.group(1)})"])
    return t.tekst_fmt(aftrap)[:10], fases


def _dagen_verschil(a, b):
    return abs((datetime.fromisoformat(str(a)[:10]) - datetime.fromisoformat(str(b)[:10])).days)


def _met_artikelen(uit, start, patroon, lezer, naam_club, testmap_naam, tekst_patroon=None, tekst_basis="", maak=None, extra=(), dagen=0):
    """Zet de fases uit nieuwsberichten bij de wedstrijd met dezelfde datum."""
    if not uit:
        return uit
    testmap = os.environ.get(testmap_naam, "")
    try:
        paginas = t.haal_paginas(start, patroon, 14, testmap, tekst_patroon, tekst_basis)
    except Exception as e:  # noqa: BLE001
        print(f"    let op ({naam_club}): berichten overgeslagen: {str(e).splitlines()[0][:120]}")
        return uit
    if not testmap:   # bekende berichten die de nieuwspagina soms niet laat zien
        gezien = {a.split("#")[0].rstrip("/") for a, _ in paginas}
        for adres in extra:
            if adres.rstrip("/") in gezien:
                continue
            try:
                paginas.append((adres, t.haal_tekst(adres).replace("\xa0", " ")))
            except Exception as e:  # noqa: BLE001
                print(f"    let op ({naam_club}): bericht niet gelezen ({adres}): {str(e).splitlines()[0][:100]}")
    gelezen = 0
    ontleed = 0
    for adres, tekst in paginas:
        res = lezer(tekst)
        if not res:
            continue
        ontleed += 1
        datum, fases = res
        gevonden = False
        for w in uit:
            if _dagen_verschil(w["aftrap"], datum) <= dagen and not w["fases"]:
                w["fases"], w["bron"] = fases, adres
                w["info"] = False
                if any(f[0] == "vrij" and f[1] <= datetime.now(t.NL).strftime("%Y-%m-%dT%H:%M") for f in fases):
                    w["nu"] = True
                gelezen += 1
                gevonden = True
            elif _dagen_verschil(w["aftrap"], datum) <= dagen:
                gevonden = True  # de wedstrijd staat er al met verkoopmomenten
        if not gevonden and maak:  # de wedstrijd staat niet op de kaartpagina van de club, wel in het bericht: dan maken we hem aan
            nieuw = maak(tekst, datum, fases, adres)
            if nieuw:
                if any(f[0] == "vrij" and f[1] <= datetime.now(t.NL).strftime("%Y-%m-%dT%H:%M") for f in fases):
                    nieuw["nu"] = True
                uit.append(nieuw)
                gelezen += 1
                print(f"    info ({naam_club}): wedstrijd {nieuw['tegen']} {nieuw['aftrap'][:10]} uit het bericht toegevoegd (stond niet op de kaartpagina)")
    if not paginas:
        print(f"    let op ({naam_club}): geen berichten gevonden op {start} (zie scripts/diagnose/{naam_club}-overzicht.txt)")
        t.bewaar_overzicht(naam_club)
    elif not gelezen:
        if ontleed:
            print(f"    let op ({naam_club}): {ontleed} bericht(en) gelezen, maar de wedstrijd staat niet in onze lijst (zie scripts/diagnose/{naam_club}-bericht.txt)")
        else:
            print(f"    info ({naam_club}): {len(paginas)} bericht(en) gelezen, geen daarvan gaat over een thuiswedstrijd in de voetbalcompetitie (uitwedstrijd, beker uit of andere sport)")
        t.bewaar_detail(f"{naam_club}-bericht", "\n\n=====\n\n".join(f"ADRES: {a}\n\n{x}" for a, x in paginas[:3]) + "\n\nWEDSTRIJDEN: " + ", ".join(f"{w['tegen']} {str(w['aftrap'])[:10]}" for w in uit[:12]))
    return uit


SPO_PT_TEGEN = re.compile(r"recep[çc][ãa]o (?:ao|à|a)\s+([^\n]+?)\s+com\s+desconto", re.I)


def _sporting_maak(tekst, datum, fases, adres):
    tg = SPO_PT_TEGEN.search(tekst.replace("\xa0", " "))
    af = SPO_PT_AFTRAP.search(tekst.replace("\xa0", " "))
    if not tg or not af:
        return None
    ma = PT_MAAND.get(af.group(2).lower())
    if not ma:
        return None
    jaar = int(datum[:4])
    aftrap = datetime(jaar, ma, int(af.group(1)), int(af.group(3)), int(af.group(4) or 0), tzinfo=LISSABON).astimezone(t.NL)
    if not _toekomst(t.tekst_fmt(aftrap)):
        return None
    return wedstrijd("sporting", schoon(tg.group(1)), "Primeira Liga", t.tekst_fmt(aftrap), fases=fases, bron=adres)


SPORTING_EXTRA = ["https://sporting.pt/noticias/bilhetes-para-a-recepcao-ao-cd-santa-clara-com-desconto-ate-55-para-socios-em-ea",
                  "https://sporting.pt/noticias/bilhetes-para-a-recepcao-ao-cf-estrela-da-amadora-com-desconto-ate-55-para-socio"]


def sporting_met_berichten(uit):
    return _met_artikelen(uit, "https://sporting.pt/noticias", r"/noticias/bilhetes-para-[a-z0-9-]+", lambda x: parse_sporting_artikel(x) or parse_sporting_artikel_pt(x), "sporting", "SPORTING_DETAIL_MAP",
                          tekst_patroon=r"bilhetes-para-[a-z0-9-]+", tekst_basis="https://sporting.pt/noticias/", maak=_sporting_maak, extra=SPORTING_EXTRA)  # de nieuwslijst komt uit een achtergrondverzoek, niet uit gewone links


PORTO_EXTRA = ["https://www.fcporto.pt/pt/noticias/20261228-pt-taca-da-liga-bilhetes-a-venda-para-o-fc-porto-benfica",
               "https://www.fcporto.pt/pt/noticias/20261224-pt-taca-da-liga-bilhetes-a-venda-a-partir-de-terca-feira"]


def porto_met_berichten(uit):
    return _met_artikelen(uit, "https://www.fcporto.pt/pt/noticias/?category=1", r"/pt/noticias/\d{8}-pt-[a-z0-9-]*bilhetes[a-z0-9-]*", parse_porto_artikel_alles, "porto", "PORTO_DETAIL_MAP",
                          tekst_patroon=r"\d{8}-pt-[a-z0-9-]*bilhetes[a-z0-9-]*", tekst_basis="https://www.fcporto.pt/pt/noticias/", maak=_porto_maak, extra=PORTO_EXTRA, dagen=1)  # de nieuwslijst komt ook uit een achtergrondverzoek (api.app.fcporto.pt)


def braga_met_berichten(uit):
    return _met_artikelen(uit, "https://scbraga.pt/en/news", r"/en/news/bilhetes-or-sc-braga-vs-[a-z0-9-]+$", parse_braga_artikel, "braga", "BRAGA_DETAIL_MAP")


BERICHTEN = {"sporting": sporting_met_berichten, "porto": porto_met_berichten, "braga": braga_met_berichten}


# ---------------------------------------------------------------- registratie
ENGELS = {"porto"}  # sites die in de taal van de browser antwoorden: daar vragen we Engels (de teksten die we kennen)


def _maak(sleutel, naam, land, adres, parser):
    test = os.environ.get(f"{sleutel.upper().replace('-', '_')}_TEKST_BESTAND", "")

    def haal_op():
        tekst = t.haal_tekst(adres, test, "en-GB" if sleutel in ENGELS else "nl-NL").replace("\xa0", " ").replace("\u202f", " ")  # harde spaties op de sites
        uit = parser(tekst, sleutel, adres)
        if sleutel in BERICHTEN and not test:
            uit = BERICHTEN[sleutel](uit)
        return uit

    if sleutel == "bayern":
        haal_op = lambda: haal_bayern(adres, test, sleutel)  # noqa: E731
    if sleutel == "union-sg":
        haal_op = lambda: haal_union_sg(adres, test, sleutel)  # noqa: E731
    if sleutel == "psg":
        haal_op = lambda: haal_psg(adres, test, sleutel)  # noqa: E731
    elif sleutel in UITGEZET:  # deze sites proberen we niet meer automatisch: alleen de tekst die je zelf in scripts/handmatig/<club>.txt hebt geplakt
        def haal_op():  # noqa: F811
            hand = t.handmatige_tekst(sleutel)
            return parser(hand.replace("\xa0", " ").replace("\u202f", " "), sleutel, adres + " (handmatig)") if hand else []
    else:  # site blokkeert ons of geeft niets: gebruik de tekst die je zelf in scripts/handmatig/<club>.txt hebt geplakt (als die er is)
        normaal = haal_op

        def haal_op():  # noqa: F811
            uit = []
            try:
                uit = normaal()
            except Exception as fout:  # noqa: BLE001
                print(f"[{sleutel}] lezen op de site mislukt: {str(fout).splitlines()[0][:120]}")
            if not uit and not test:
                hand = t.handmatige_tekst(sleutel)
                if hand:
                    uit = parser(hand.replace("\xa0", " ").replace("\u202f", " "), sleutel, adres + " (handmatig)")
            return uit
    return SimpleNamespace(CLUB=sleutel, NAAM=naam, PAGINA=adres, LAND=land, BEHOUD=False, haal_op=haal_op)


CLUBS = [
    # sleutel, naam, land, adres van de kalender, lezer (we gebruiken hier bewust vaste kalenderadressen en niet de startadressen uit verken_lijst.txt)
    ("benfica", "SL Benfica", "PT", "https://www.slbenfica.pt/en-us/loja/bilhetes/futebol-modalidades", parse_benfica),
    ("psg", "Paris Saint-Germain", "FR", "https://billetterie.psg.fr/en/schedule", parse_psg),
    ("club-brugge", "Club Brugge", "BE", "https://www.askclub.be/hc/nl/articles/53695700949652-Voor-welke-wedstrijden-kan-ik-tickets-kopen", parse_clubbrugge),
    ("bayern", "FC Bayern München", "DE", "https://tickets.fcbayern.com/internetverkaufanfragen/EventList.aspx", parse_bayern),
    ("arsenal", "Arsenal", "EN", "https://www.arsenal.com/tickets/men", parse_arsenal),
    ("union-sg", "Union SG", "BE", "https://rusg.brussels/nl/kalender?calendar-filter=869&ranking-filter=867", parse_union_sg),
    ("marseille", "Olympique Marseille", "FR", "https://billetterie.om.fr/fr/calendrier-equipe-premiere", parse_marseille),
    ("lille", "Lille OSC", "FR", "https://billetterie.losc.fr/en/calendar", parse_lille),
    ("monaco", "AS Monaco", "FR", "https://billetterie.asmonaco.com/en/matches", parse_monaco),
    ("lyon", "Olympique Lyon", "FR", "https://billetterie.ol.fr/", parse_lyon),
    ("sporting", "Sporting CP", "PT", "https://tickets.sporting.pt/pt", parse_sporting),
    ("braga", "SC Braga", "PT", "https://scbraga.pt/en/ticketing", parse_braga),
    ("porto", "FC Porto", "PT", "https://bilhetes.fcporto.pt/", parse_porto),
    ("anderlecht", "RSC Anderlecht", "BE", "https://www.rsca.be/en/fixture/list/20", parse_anderlecht),
    ("genk", "KRC Genk", "BE", "https://www.krcgenk.be/nl/kalender/wedstrijdkalender", parse_genk),
]

UITGEZET = {"arsenal", "bayern", "club-brugge"}  # de sites geven de update een foutpagina, 'Access Denied' of een bot-controle; deze wedstrijden komen uit de wedstrijdlijst (fixtures.py) of niet
def _heeft_handmatig(sleutel):
    from pathlib import Path
    return (Path(__file__).resolve().parent.parent / "handmatig" / f"{sleutel}.txt").exists()


ALLE = [_maak(*c) for c in CLUBS if c[0] not in UITGEZET or _heeft_handmatig(c[0])]
