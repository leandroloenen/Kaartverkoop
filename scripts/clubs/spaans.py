"""Spaanse clubberichten over de kaartverkoop (Osasuna, Celta, Elche, Valencia, Espanyol): vult wedstrijden aan die nog 'verkoopinfo volgt' tonen.

De clubs zelf (Sevilla, Elche, Osasuna, Deportivo, Celta, Valencia) tonen in hun ticketshop alleen wat nu te koop is; de startmomenten
staan in een nieuwsbericht. We lezen de berichten uit ARTIKELEN (de links die de beheerder aanleverde), zoeken per zin een datum met tijd
en bepalen aan de hand van het trefwoord in die zin welke groep (leden, seizoenkaart, vrije verkoop) het is.

Voorzichtig: een bericht vult alleen een rij zonder fases (controle.dun) en alleen als de tegenstander in het bericht staat. Van elk bericht
bewaren we de gelezen tekst in scripts/diagnose/es-<club>-<n>.txt, zodat we de opmaak kunnen controleren.
"""
import datetime
import re
import unicodedata

from . import controle
from . import tekst as t
from .tekstclubs12 import _jaar_voor_fase

ARTIKELEN = {
    "osasuna": ["https://www.osasuna.es/entradas-osasunabarcelona-2026/27"],
    "celta": ["https://rccelta.es/club/actualidad/o-noso-derbi-vuelve-a-casa-no-te-quedes-sin-tu-entrada/",
              "https://rccelta.es/club/actualidad/entradas-celta-atletico-de-madrid/"],
    "elche": [   # de site blokkeert de update (403): plak de berichten in scripts/handmatig/elche.txt
"https://www.elchecf.es/noticias/elche-cf-atletico-de-madrid-y-elche-cf-sevilla-fc-informacion-de-entradas-para-los-proximos-partidos-en-el-martinez-valero",
              "https://www.elchecf.es/noticias/el-elche-cf-lanza-juntos-a-lo-elche-un-pack-de-entradas-para-los-proximos-tres-partidos-en-el-martinez-valero"],
    "valencia": ["https://www.valenciacf.com/ya-a-la-venta-las-entradas-para-el-partido-de-octavos-de-final-de-la-copa-del-rey-ante-el-deportivo-alaves-en-el-camp-de-mestalla"],
    "rcd-espanyol": ["https://www.rcdespanyol.com/es/noticia/ya-a-la-venta-las-entradas-para-todos-los-partidos-de-la-temporada-en-el-rcde-stadium/20721"],
    "rayo-vallecano": ["https://www.rayovallecano.es/noticias/informacion-de-entradas-para-el-rayo-vallecano-atletico-de-madrid-2026"],   # geblokkeerd (403): plak de tekst in scripts/handmatig/rayo-vallecano.txt
}

MND = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
       "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
DATUM = re.compile(r"(\d{1,2})\s+de\s+(" + "|".join(MND) + r")(?:\s+de\s+(\d{4}))?", re.I)
TIJD = re.compile(r"(?<![\d:])(\d{1,2})[:.](\d{2})\s*(?:h\b|horas?\b)?|\ba\s+las\s+(\d{1,2})\s*(?:h\b|horas?\b)", re.I)
GENERIEK = {"fc", "cf", "ud", "ca", "cd", "rc", "rcd", "sd", "ad", "real", "club", "de", "del", "la", "el", "los", "las", "a", "y", "sad"}
PAKKET = re.compile(r"\b(?:pack|packs|paquete|paquetes|bono|bonos|mini\s*abono)\b", re.I)


def _plat(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def _tokens(naam):
    return {x for x in re.findall(r"[a-z0-9]+", _plat(naam)) if x not in GENERIEK and len(x) > 2}


def _groep(venster):
    """Welke groep hoort bij deze zin? (None = geen verkoopstart voor een groep die we tonen)"""
    z = _plat(venster)
    if PAKKET.search(z):
        return None
    if re.search(r"traspaso|cesion|cede\b|ceder", z):
        return ("seizoen", "Doorverkoop van seizoenkaarten")
    if re.search(r"publico general|venta general|aficionad|venta libre|venta al publico|resto de|abierta al publico|publico en general", z):
        return ("vrij", "Vrije verkoop")
    if re.search(r"carne celtista|carnet celtista|socio|preferente|soy rojill|abonad|carne|carnet|exclusiv", z):
        return ("seizoen", "Seizoenkaarthouders") if re.search(r"abonad", z) and not re.search(r"socio|carne|carnet|preferente|rojill", z) else ("lid", "Leden")
    return None


def _zinnen(tekst):
    regels = [r.strip() for r in tekst.replace("\xa0", " ").split("\n")]
    uit, vorige = [], ""
    for r in regels:
        if not r:
            continue
        for z in re.split(r"(?<=[.!?])\s+", r):
            z = z.strip()
            if z:
                uit.append((vorige, z))
        vorige = r if not DATUM.search(r) and len(r) < 140 else ""
    return uit


def fases_uit_tekst(tekst, aftrap):
    """Lijst [groep, 'JJJJ-MM-DDTUU:MM', label] met de verkoopstart per groep (alleen zinnen met een datum en een tijd)."""
    fases = []
    for kop, z in _zinnen(tekst):
        d = DATUM.search(z)
        if not d:
            continue
        if re.search(r"\bhasta\b[^.]{0,25}$", _plat(z[:d.start()])) or re.search(r"\b(?:hasta|until)\s*$", _plat(z[:d.start()])):
            continue   # einde van een periode, geen start
        u = TIJD.search(z[d.end():d.end() + 60])
        if not u:
            continue
        h = int(u.group(1) if u.group(1) else u.group(3))
        mi = int(u.group(2)) if u.group(2) else 0
        if not (0 <= h < 24 and 0 <= mi < 60):
            continue
        if not re.search(r"a partir|desde|se pondr|pondra|comienz|inici|abrir|se abr|apertur|venta|reserv|disponibles|cesion|traspaso|plazo", _plat(z)):
            continue   # een zin zonder verkoopwoord (bijvoorbeeld de aftrap van de wedstrijd zelf) is geen verkoopstart
        g = _groep(z) or (_groep(kop + " " + z) if kop and not DATUM.search(kop) else None)
        if not g:
            continue
        mnd = MND[d.group(2).lower()]
        jaar = int(d.group(3)) if d.group(3) else _jaar_voor_fase(int(d.group(1)), mnd, aftrap)
        moment = f"{jaar:04d}-{mnd:02d}-{int(d.group(1)):02d}T{h:02d}:{mi:02d}"
        if not any(f[0] == g[0] and f[1] == moment for f in fases):
            fases.append([g[0], moment, g[1]])
    return sorted(fases, key=lambda f: f[1])


def rijen_voor_tekst(tekst, bron, rijen):
    """Welke rijen gaan over dit bericht? Tegenstander in de koptekst (adres + eerste 3000 tekens; de cookiemelding eerst); is er geen, dan per alinea."""
    kop = _plat(bron + " " + tekst[:3000])
    gevonden = [w for w in rijen if _tokens(w["tegen"]) and all(x in kop for x in _tokens(w["tegen"]))]
    # 'Real Madrid' (madrid) zit ook in 'Atlético Madrid': de langere naam wint
    gevonden = [w for w in gevonden if not any(_tokens(w["tegen"]) < _tokens(x["tegen"]) for x in gevonden)]
    return gevonden


def _noemt_datum(tekst, aftrap):
    """Staat de wedstrijddag ('10 de enero') in het begin van het bericht?"""
    dag, mnd = int(aftrap[8:10]), int(aftrap[5:7])
    plat = _plat(tekst[:4000])
    return any(re.search(rf"\b{dag}\s+de\s+{naam}\b", plat) for naam, m in MND.items() if m == mnd)


def verrijk_club(club, rijen, artikelen):
    """artikelen: [(adres, tekst)]. Geeft het aantal ingevulde wedstrijden."""
    aantal = 0
    for n, (adres, tekst) in enumerate(artikelen, 1):
        try:
            t.bewaar_detail(f"es-{club}-{n}", f"ADRES: {adres}\n\n{tekst[:12000]}")
        except Exception:  # noqa: BLE001
            pass
        if re.search(r"Just a moment|Beveiliging wordt geverifieerd|Access Denied|Even geduld", tekst[:600]):
            print(f"    LET OP ({club}): {adres} is niet leesbaar voor de update (beveiligingscontrole); plak de tekst in scripts/handmatig/ of mail ons de tekst")
            continue
        kandidaten = rijen_voor_tekst(tekst, adres, rijen)
        if not kandidaten:
            print(f"    info ({club}): bericht {adres} past bij geen enkele wedstrijd zonder verkoopinfo")
            continue
        if len({frozenset(_tokens(w["tegen"])) for w in kandidaten}) > 1 and not PAKKET.search(tekst[:800]):
            # meer wedstrijden in een bericht: per alinea de wedstrijd bepalen
            blokken = [b for b in re.split(r"\n\s*\n", tekst) if b.strip()]
            toegewezen = {}
            huidig = None
            for b in blokken:
                hier = rijen_voor_tekst("", _plat(b), kandidaten)
                if len(hier) == 1:
                    huidig = hier[0]
                if huidig is not None:
                    toegewezen.setdefault(id(huidig), (huidig, []))[1].append(b)
            lijst = [(w, "\n\n".join(bl)) for w, bl in toegewezen.values()]
            if not lijst:
                print(f"    info ({club}): bericht {adres} noemt meer wedstrijden, maar ik kon de alinea's niet aan een wedstrijd koppelen; niet ingevuld")
        else:
            if len(kandidaten) > 1:   # dezelfde tegenstander vaker in de lijst (competitie en beker): kies op de datum in het bericht
                gekozen = [w for w in kandidaten if _noemt_datum(tekst, w["aftrap"])]
                if not gekozen:
                    print(f"    LET OP ({club}): {kandidaten[0]['tegen']} staat meerdere keren in de lijst en het bericht noemt geen van de data; niet ingevuld")
                    continue
                kandidaten = gekozen
            lijst = [(w, tekst) for w in kandidaten]
        for w, deel in lijst:
            fases = fases_uit_tekst(deel, w["aftrap"])
            if not fases:
                print(f"    info ({club}): bericht over {w['tegen']} {w['aftrap'][:10]} noemt geen startmoment met tijd; niet ingevuld")
                continue
            fases, reden = controle.corrigeer_fases(fases, w["aftrap"])
            if reden:
                print(f"    CONTROLE ({club}): bericht {adres} niet gebruikt voor {w['tegen']} {w['aftrap'][:10]}: {reden}")
                continue
            w["fases"], w["nu"], w["info"], w["noot"], w["bron"] = fases, False, False, "", adres
            aantal += 1
            print(f"[{club}] verkoopinfo uit nieuwsbericht: {w['tegen']} {w['aftrap'][:10]}")
    return aantal


def lees_artikelen(club):
    uit = []
    for adres in ARTIKELEN[club]:
        try:
            tekst = t.haal_tekst(adres, locale="es-ES")
        except Exception as fout:  # noqa: BLE001
            print(f"    let op ({club}): bericht niet gelezen ({adres}): {str(fout).splitlines()[0][:100]}")
            continue
        if re.search(r"The request is blocked|Service unavailable|Access Denied", tekst[:800]):
            print(f"    let op ({club}): de site blokkeert de update (403): {adres}; plak de tekst in scripts/handmatig/{club}.txt")
            continue
        uit.append((adres, tekst))
    hand = t.handmatige_tekst(club)   # zelf geplakte berichten: elk bericht gescheiden door een regel met =====, bovenaan eventueel 'ADRES: <link>'
    if hand:
        for blok in re.split(r"\n\s*={3,}\s*\n", hand):
            if blok.strip():
                link = re.search(r"^ADRES:\s*(\S+)", blok, re.M)
                uit.append((link.group(1) if link else f"handmatig ({club})", blok))
    return uit


def verrijk_spaans(wedstrijden, artikelen_per_club=None):
    nu = datetime.datetime.now(t.NL).date().isoformat()
    totaal = 0
    for club in ARTIKELEN:
        rijen = [w for w in wedstrijden if w["club"] == club and controle.dun(w) and w["aftrap"][:10] >= nu]
        if not rijen:
            continue
        artikelen = artikelen_per_club[club] if artikelen_per_club is not None else lees_artikelen(club)
        totaal += verrijk_club(club, rijen, artikelen)
    return totaal
