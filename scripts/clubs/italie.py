"""Italiaanse kaartverkoopberichten (Milan, Monza, Fiorentina, Roma, Atalanta, Cagliari).

Deze clubs zetten de verkoopfases in een nieuwsbericht in het Italiaans. Het bericht wordt gelezen en de
verkoopfases komen bij de juiste wedstrijd in de lijst (zonder fases of 'Verkoopinfo volgt'), op tegenstander
(en op datum, als het bericht die noemt)."""
import datetime
import os
import re
import unicodedata

from . import controle
from . import tekst as t

MAANDEN = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8,
           "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12}
MND = "|".join(MAANDEN)
DAG = r"(?:luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)"

# per club: naam in de titel ('Milan-Juventus'), nieuwsoverzicht + patroon voor berichtadressen, en bekende berichten
CLUBS = {
    "milan": {"thuis": "Milan", "start": "https://www.acmilan.com/it/news/articoli/ticketing",
              "patroon": r"/it/news/articoli/ticketing/\d{4}-\d{2}-\d{2}/[a-z0-9-]+$",
              "extra": ["https://www.acmilan.com/it/news/articoli/ticketing/2026-12-08/milan-juventus-una-sfida-infinita",
                       "https://www.acmilan.com/it/news/articoli/ticketing/2026-11-30/milan-ararat-armenia-insieme-a-san-siro",
                       "https://www.acmilan.com/it/news/articoli/ticketing/2026-11-26/milan-torino-biglietti-in-vendita"]},
    "monza": {"thuis": "Monza", "start": "https://www.acmonza.com/it/notizie/",
              "patroon": r"/it/news/[a-z0-9-]*(?:biglietti|vendita)[a-z0-9-]*/?$",
              "extra": ["https://www.acmonza.com/it/news/monza-milan-2627-biglietti/",
                       "https://www.acmonza.com/it/news/monza-como-2627-biglietti/",
                       "https://www.acmonza.com/it/news/monza-fiorentina-2627-biglietti/"]},
    "acf-fiorentina": {"thuis": "Fiorentina", "start": "https://www.acffiorentina.com/news",
                       "patroon": r"/news/[a-z0-9-]*(?:biglietti|vendita)[a-z0-9-]*$",
                       "extra": ["https://www.acffiorentina.com/news/vendita-libera-biglietti-fiorentina-vs-lazio-231226",
                                  "https://www.acffiorentina.com/news/info-biglietti-fiorentina-vs-cagliari-161126",
                                  "https://www.acffiorentina.com/news/info-biglietti-fiorentina-vs-juventus-231026"]},
    "roma": {"thuis": "Roma", "start": "https://www.asroma.com/it/notizie/",
             "patroon": r"/it/notizie/\d+/[a-z0-9-]*(?:biglietti|vendita)[a-z0-9-]*$",
             "extra": ["https://www.asroma.com/it/notizie/76356/roma-lille-dal-10-dicembre-in-vendita-i-biglietti-per-la-sfida-dellolimpico",
                      "https://www.asroma.com/it/notizie/76313/roma-milan-il-4-dicembre-parte-la-vendita-dei-biglietti",
                      "https://www.asroma.com/it/notizie/76232/roma-juventus-partita-la-vendita-dei-biglietti-per-la-gara-del-19-dicembre"]},
    "atalanta": {"thuis": "Atalanta", "start": "https://www.atalanta.it/news",
                 "patroon": r"/news/[a-z0-9-]*biglietti[a-z0-9-]*$",
                 "extra": ["https://www.atalanta.it/news/atalanta-como-info-biglietti-serie-a-enilive-2026-27-md18",
                         "https://www.atalanta.it/news/atalanta-napoli-info-biglietti-settore-ospiti"]},
    "como": {"thuis": r"Como(?:\s+1907)?", "start": "https://comofootball.com/ultime-notizie/",
             "patroon": r"/[a-z0-9-]*(?:info-e-modalita-di-vendita|fase-di-vendita)[a-z0-9-]*/?$",
             "extra": ["https://comofootball.com/como-1907-lazio-info-e-modalita-di-vendita/",
                       "https://comofootball.com/uefa-champions-league-como-1907-vs-paris-saint-germain-prima-fase-di-vendita/",
                       "https://comofootball.com/como-1907-lecce-info-e-modalita-di-vendita/"]},
    "parma": {"thuis": "Parma", "start": "https://www.parmacalcio1913.com/news/",
              "patroon": r"/news/[a-z0-9-]*(?:biglietti|prevendita)[a-z0-9-]*/?$",
              "extra": ["https://www.parmacalcio1913.com/news/serie-a-enilive-parma-napoli-info-prevendita-biglietti-3/",
                        "https://www.parmacalcio1913.com/news/serie-a-enilive-parma-venezia-info-prevendita-biglietti/"]},
    "venezia": {"thuis": "Venezia", "start": "https://www.veneziafc.it/news",
                "patroon": r"/news/[a-z0-9-]*(?:prevendita|biglietti|vendita)[a-z0-9-]*$",
                "extra": ["https://www.veneziafc.it/news/serie-a-enilive-26-27-la-prevendita-per-venezia-roma",
                          "https://www.veneziafc.it/news/serie-a-enilive-26-27-la-prevendita-per-venezia-monza",
                          "https://www.veneziafc.it/news/serie-a-enilive-26-27-la-prevendita-per-venezia-sassuolo"]},
    "cagliari": {"thuis": "Cagliari", "start": "https://cagliaricalcio.com/news_cat/ultimissime",
                 "patroon": r"/news/[a-z0-9-]*bigliett[a-z0-9-]*/?$",
                 "extra": ["https://cagliaricalcio.com/news/cagliari-genoa-i-biglietti-due-fasi-di-vendita/",
                         "https://cagliaricalcio.com/news/cagliari-venezia-i-biglietti-due-fasi-di-vendita/",
                         "https://cagliaricalcio.com/news/cagliari-milan-i-biglietti-due-fasi-di-vendita-2/"]},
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


def _jaar_aftrap(dag, maand, nu=None):
    """Datum van een wedstrijd (die nog moet komen of net geweest is): de eerstvolgende keer dat deze dag voorkomt, vanaf 14 dagen geleden."""
    nu = nu or datetime.datetime.now(t.NL).date()
    for j in (nu.year, nu.year + 1):
        try:
            d = datetime.date(j, maand, dag)
        except ValueError:
            continue
        if d >= nu - datetime.timedelta(days=14):
            return d
    return None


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
    if "supporter card" in s and not re.search(r"abbonat|abbonament", s):
        return "clubkaart", "Supporter Card-houders"
    if "milan club" in s:
        return "lid", "Milan Club-leden"
    if "islanders" in s:
        return "lid", "Islanders-leden"
    if re.search(r"abbonat|abbonament", s):
        return "seizoen", "Seizoenkaarthouders"
    return None


def _eenheden(tekst):
    """(kop van de sectie, zin). Een kop is een korte regel zonder dubbele punt en zonder punt aan het eind."""
    kop = ""
    for regel in tekst.split("\n"):
        regel = regel.strip()
        if not regel:
            continue
        if len(regel) < 80 and ":" not in regel and not regel.endswith((".", ";", ",")) and not _datums(regel):
            kop = regel
            continue
        for zin in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])", regel):
            if zin.strip():
                yield kop, zin.strip()


def _tegenstander(tekst, thuis):
    kop = tekst[:4000]
    m = re.search(r"(?im)\b" + thuis + r"\s*(?:[-–]|vs\.?|v)\s*([A-Za-zÀ-ÿ'’. -]{3,30}?)\s*(?::|,|\||\s[-–]\s|\s+(?:info|i biglietti|dal|biglietti|al via|una)\b|$)", kop)
    if not m:
        return None
    naam = m.group(1).strip(" .")
    return naam.title() if naam.isupper() else naam


def _aftrap(tekst):
    """Datum (en tijd) van de wedstrijd als het bericht die noemt; anders None."""
    kop = tekst[:3500]

    def uit(d, mnd, jr, rest):
        dat = datetime.date(int(jr), mnd, d) if jr else _jaar_aftrap(d, mnd)
        if not dat:
            return None
        tm = TIJD.search(rest)
        return f"{dat.isoformat()}T{int(tm.group(1)):02d}:{int(tm.group(2) or 0):02d}" if tm else dat.isoformat()

    # 'in programma domenica 10/01/2027 alle ore 12.30', 'si giocherà ... sabato 2 gennaio alle ore 20:45', 'valida per ... (domenica 3 gennaio, ore 18:00)'
    for k in re.finditer(r"in programma|si giocher[àa]|si disputer[àa]|valida per", kop, re.I):
        zin = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])|\n", kop[k.end():k.end() + 200])[0]
        datums = _datums(zin)
        if datums:
            pos, d, mnd, jr = datums[0]
            res = uit(d, mnd, jr, zin[pos:])
            if res:
                if "T" not in res:   # tijd staat soms elders: 'partita in programma alle 18'
                    tm = re.search(r"(?:in programma|inizio della partita|calcio d.inizio)[^.]{0,40}?\balle\s+(?:ore\s+)?(\d{1,2})(?:[.:](\d{2}))?", kop, re.I)
                    if tm:
                        res += f"T{int(tm.group(1)):02d}:{int(tm.group(2) or 0):02d}"
                return res
    # datum en tijd vóór 'è in programma': 'sabato 2 gennaio, alle ore 12:30, all'Unipol Domus è in programma la sfida'
    for zin in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])|\n", kop):
        if re.search(r"è in programma|[èe] in programma la sfida", zin, re.I) and not re.search(r"vendita", zin, re.I):
            datums = _datums(zin)
            if datums:
                pos, d, mnd, jr = datums[0]
                return uit(d, mnd, jr, zin[pos:])
    return None


def parse_it_artikel(tekst, sleutel, bron=""):
    """Geeft {'tegen', 'aftrap' (of None), 'fases', 'nu', 'noot', 'bron'} of None."""
    cfg = CLUBS[sleutel]
    tekst = _schoon(tekst)
    tegen = _tegenstander(tekst, cfg["thuis"])
    if not tegen:
        return None
    fases, algemeen, gezien = [], [], set()
    hosp_tot, noot_extra = None, ""
    for kop, z in _eenheden(tekst):
        if NEGEER.search(z) or NEGEER.search(kop):
            continue
        mom = _eerste_moment(z)
        if not mom:
            continue
        if re.search(r"fino a .{0,80}esclusivamente .{0,60}hospitality", z, re.I):
            hosp_tot = mom
            continue
        g = _groep(z)
        if not g and re.search(r"fase\s*\d|prelazione", kop, re.I):
            g = _groep(kop + " " + z)
        if g:
            if (g[0], mom) not in gezien:
                gezien.add((g[0], mom))
                fases.append([g[0], mom, g[1]])
        elif re.search(r"\bvendita\b|\bin vendita\b|aprir[àa]|parte\b|prenderà il via", z, re.I):
            algemeen.append(mom)
    if hosp_tot:   # tot dat moment zijn alleen tickets met hospitality te koop; gewone verkoop begint dan
        algemeen = [hosp_tot]
        noot_extra = "Tot dat moment zijn alleen tickets met hospitality te koop."
    if not fases and algemeen:
        fases = [["vrij", min(algemeen), "Vrije verkoop"]]
    nu = False
    noot = ""
    if not fases and re.search(r"sono disponibili i biglietti|al via la vendita libera|[èe] aperta la vendita|in vendita", tekst[:3000], re.I):
        nu, noot = True, "Kaarten zijn te koop (startmoment niet vermeld)."
    if not fases and not nu:
        return None
    if noot_extra and fases:
        noot = noot_extra
    return {"tegen": tegen, "aftrap": _aftrap(tekst), "fases": sorted(fases, key=lambda f: f[1]), "nu": nu, "noot": noot, "bron": bron}


def _tokens(naam):
    delen = re.findall(r"[a-z0-9]+", zonder_accenten(naam))
    if "internazionale" in delen:   # 'FC Internazionale Milano' en 'Inter' zijn dezelfde club (maar 'Milan' is een andere)
        delen = [d for d in delen if d != "milano"]
        delen = ["inter" if d == "internazionale" else d for d in delen]
    return set(delen) - {"fc", "ac", "as", "ss", "us", "afc", "cfc", "calcio", "1907", "1913", "1926", "osc", "losc", "sv", "fsv", "tsg", "vfb", "vfl", "sc", "rb", "1", "04", "05", "07", "1899", "ssc", "hsv"}


def _zelfde(tegen_artikel, tegen_rij):
    a, b = _tokens(tegen_artikel), _tokens(tegen_rij)
    return bool(a) and (a <= b or b <= a)


def _dagen(a, b):
    return abs((datetime.date.fromisoformat(a[:10]) - datetime.date.fromisoformat(b[:10])).days)


BREED = r"^https?://[^#?]*(?:bigliett|ticket|vendita|prevendita|abbonament|campagna)[^#?]*$"   # elke link met een ticketwoord; het bericht zelf bepaalt of er verkoopinfo staat
MAX_BERICHTEN = 12


def lees_artikelen(sleutel):
    """Berichten van de club: het nieuwsoverzicht en de bekende berichten. Fouten worden gemeld, niet opgegooid."""
    cfg = CLUBS[sleutel]
    uit, gezien = [], set()
    testmap = os.environ.get("ITALIE_TEST_MAP", "")
    if testmap:
        return [(b, tk) for b, tk in t.haal_paginas("", "", 0, os.path.join(testmap, sleutel))]
    t.selectief(cfg["start"])
    try:
        for adres, tk in t.haal_paginas(cfg["start"], "(?:" + cfg["patroon"] + ")|(?:" + BREED + ")", MAX_BERICHTEN, ""):
            uit.append((adres, tk))
            gezien.add(adres.rstrip("/"))
    except Exception as fout:  # noqa: BLE001
        print(f"    let op ({sleutel}): nieuwsoverzicht niet gelezen ({str(fout).splitlines()[0][:100]})")
    for adres in cfg["extra"]:
        if adres.rstrip("/") in gezien:
            continue
        try:
            inhoud = t.haal_tekst(adres)
            uit.append((adres, inhoud))
            t.GELEZEN.append((cfg["start"], adres, inhoud[:30000]))   # voor de controle achteraf
        except Exception as fout:  # noqa: BLE001
            print(f"    let op ({sleutel}): bericht niet gelezen ({adres}): {str(fout).splitlines()[0][:100]}")
    return uit


def verrijk_italie(wedstrijden, artikelen_per_club=None):
    """Rijen zonder fases krijgen de fases uit het Italiaanse bericht dat hun tegenstander noemt. Geeft het aantal verrijkte rijen."""
    nu = datetime.datetime.now(t.NL).date().isoformat()
    aantal = 0
    for sleutel in CLUBS:
        rijen = [w for w in wedstrijden if w["club"] == sleutel and controle.dun(w) and w["aftrap"][:10] >= nu]
        if not rijen:
            continue
        artikelen = artikelen_per_club[sleutel] if artikelen_per_club is not None else lees_artikelen(sleutel)
        gelezen = 0
        meldingen = 0   # hoogstens 3 meldingen per club over berichten die nergens bij passen
        gedaan = set()   # rijen die al uit een bericht zijn ingevuld: een volgend bericht overschrijft ze niet
        for adres, tekst in artikelen:
            res = parse_it_artikel(tekst, sleutel, adres)
            if not res:
                continue
            gelezen += 1
            t.nuttig(adres)
            kand = [w for w in rijen if controle.dun(w) and id(w) not in gedaan and _zelfde(res["tegen"], w["tegen"])]
            if res["aftrap"]:
                kand = [w for w in kand if _dagen(w["aftrap"], res["aftrap"]) <= 1]
            kand = sorted(kand, key=lambda w: w["aftrap"])
            if not kand:
                anders = [f"{w['aftrap'][:10]} ({len(w.get('fases') or [])} fase(s))" for w in wedstrijden if w["club"] == sleutel and _zelfde(res["tegen"], w["tegen"])]
                meldingen += 1
                if meldingen <= 3:
                    print(f"    info ({sleutel}): bericht over {res['tegen']} {res['aftrap'] or ''} niet ingevuld; wedstrijden met deze tegenstander in de lijst: {', '.join(anders) or 'geen'}")
                continue
            if not res["aftrap"] and controle.dubbelzinnig(kand):
                print(f"    LET OP ({sleutel}): {res['tegen']} staat meerdere keren in de lijst en het bericht noemt geen datum; niet ingevuld ({adres})")
                continue
            w = kand[0]
            fases, reden = controle.corrigeer_fases(res["fases"], w["aftrap"]) if res["fases"] else ([], None)
            if reden:
                print(f"    CONTROLE ({sleutel}): bericht {adres} niet gebruikt voor {w['tegen']} {w['aftrap'][:10]}: {reden}")
                continue
            res = dict(res, fases=fases)
            w["fases"], w["nu"], w["info"], w["noot"], w["bron"] = res["fases"], res["nu"], False, res["noot"], adres
            aantal += 1
            gedaan.add(id(w))
            print(f"[{sleutel}] verkoopinfo uit nieuwsbericht: {w['tegen']} {w['aftrap'][:10]}")
        print(f"    info ({sleutel}): {len(artikelen)} bericht(en) gelezen, {gelezen} met verkoopinfo")
        if not gelezen:
            print(f"    LET OP ({sleutel}): {len(rijen)} wedstrijd(en) zonder verkoopinfo en geen enkel bericht met verkoopinfo gevonden; controleer de nieuwspagina of plak de tekst in scripts/handmatig/")
    return aantal
