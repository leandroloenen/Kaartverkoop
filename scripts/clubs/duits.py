"""Duitse kaartverkoopberichten (Köln, Frankfurt, Leipzig, Schalke).

Zelfde opzet als italie.py: het bericht wordt gelezen en de verkoopfases komen bij de juiste wedstrijd(en) in de lijst
(rijen zonder fases), op tegenstander en, als het bericht die noemt, op datum. Eén bericht kan meerdere wedstrijden beslaan."""
import datetime
import os
import re

from . import controle
from . import tekst as t
from .italie import _dagen, _jaar, _jaar_aftrap, _zelfde

MAANDEN = {"januar": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8,
           "september": 9, "oktober": 10, "november": 11, "dezember": 12}
MND = "|".join(MAANDEN)
DAG = r"(?:Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag)"
DATUM = re.compile(r"(\d{1,2})\.\s*(" + MND + r")(?:\s+(\d{4}))?", re.I)
DATUM_HAAKJES = re.compile(r"\((\d{1,2})\.(\d{1,2})\.\)")
UUR = re.compile(r"(\d{1,2})(?:[.:](\d{2}))?\s*Uhr", re.I)

CLUBS = {
    "koeln": {"start": "https://fc.de/aktuelles/news#tickets", "patroon": r"/aktuelles/news/[a-z0-9-]*(?:vorverkauf|vvk|ticket)[a-z0-9-]*$",
              "extra": ["https://fc.de/aktuelles/news/rueckrunden-vvk-early-bird-fuer-fc-mitglieder-startet-am-freitag",
                       "https://fc.de/aktuelles/news/early-bird-vorverkauf-exklusiv-fuer-fc-mitglieder",
                       "https://fc.de/aktuelles/news/vvk-start-fuer-das-dfb-pokalauswaertsspiel-bei-holstein-kiel"]},
    "frankfurt": {"start": "https://profis.eintracht.de/news/", "patroon": r"/news/heimtickets-[a-z0-9-]+-\d+/?$",
                  "extra": ["https://profis.eintracht.de/news/heimtickets-gegen-dortmund-paderborn-und-stuttgart-bundesliga-2026-27-180701/",
                            "https://profis.eintracht.de/news/heimtickets-gegen-moenchengladbach-leverkusen-und-elversberg-180794/",
                            "https://profis.eintracht.de/news/heimtickets-eintracht-frankfurt-gegen-1-fc-union-berlin-1-fsv-mainz-05-und-rb-leipzig-2026-27-180489/"]},
    "leipzig": {"start": "https://rbleipzig.com/de/news/rb-leipzig-spiele-ticket-kalender-und-vorverkauf-termine", "patroon": r"/de/news/(?:tickets-infos|vorverkauf)[a-z0-9-]*$",
                "extra": ["https://rbleipzig.com/de/news/tickets-infos-bundesliga-heimspiel-rb-leipzig-vs-sv-werder-bremen",
                          "https://rbleipzig.com/de/news/tickets-infos-bundesliga-heimspiel-rb-leipzig-vs-vfb-stuttgart",
                          "https://rbleipzig.com/de/news/tickets-fuer-champions-league-rb-leipzig-vs-shakhtar-donetsk"]},
    "schalke": {"start": "https://schalke04.de/category/tickets/", "patroon": r"/tickets/[a-z0-9-]*(?:verkaufsphase|vorverkauf|ticket)[a-z0-9-]*/?$",
                "extra": ["https://schalke04.de/tickets/04-ticket-verkaufsphase-der-saison-alle-wichtigen-informationen/",
                        "https://schalke04.de/tickets/dritte-ticket-verkaufsphase-der-saison-alle-wichtigen-informationen/",
                        "https://schalke04.de/tickets/erste-ticket-verkaufsphase-der-saison-2026-2027-alle-wichtigen-informationen/"]},
}


BREED = r"^https?://[^#?]*(?:ticket|vorverkauf|vvk|karten|verkauf|heimspiel)[^#?]*$"   # elke link met een ticketwoord; het bericht zelf bepaalt of er verkoopinfo staat
MAX_BERICHTEN = 12


def _schoon(tekst):
    tekst = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", tekst)
    return re.sub(r"[ \t\xa0]+", " ", tekst)


def _dat(d, mnd, jr=None):
    return datetime.date(int(jr), mnd, d) if jr else _jaar(d, mnd)


def _moment(dat, h, mi):
    return f"{dat.isoformat()}T{int(h):02d}:{int(mi or 0):02d}"


def _eerste_moment(zin):
    """Eerste datum in de zin (met maandnaam of '(6.1.)') met de eerste tijd erna of ervoor."""
    cand = []
    for m in DATUM.finditer(zin):
        cand.append((m.start(), _dat(int(m.group(1)), MAANDEN[m.group(2).lower()], m.group(3))))
    for m in DATUM_HAAKJES.finditer(zin):
        cand.append((m.start(), _dat(int(m.group(1)), int(m.group(2)))))
    if not cand:
        return None
    pos, dat = min(cand)
    uren = [(m.start(), m.group(1), m.group(2)) for m in UUR.finditer(zin)]
    if not uren or not dat:
        return None
    up, h, mi = min(uren, key=lambda x: abs(x[0] - pos))
    return _moment(dat, h, mi)


def _zinnen(tekst):
    for regel in tekst.split("\n"):
        regel = regel.strip()
        if regel:
            yield from (z.strip() for z in re.split(r"(?<=[a-zäöüß\)\"“\d][.!?])\s+(?=(?!(?i:" + MND + r")\b)[A-ZÄÖÜ])", regel) if z.strip())


# ------------------------------------------------------------------ RB Leipzig
def parse_leipzig(tekst, bron=""):
    tekst = _schoon(tekst)
    k = re.search(r"empfang\w*\s+(?:unsere|die)\s+Roten Bullen\s+(?:den|die|das)?\s*([^.\n]+?)\s+(?:in der|zum|im|zu)\b", tekst)
    if not k:   # vaste kop van elk thuisbericht: "TICKET-INFORMATIONEN: RB LEIPZIG – SHAKHTAR DONETSK" (uitwedstrijden hebben die kop niet)
        k = re.search(r"TICKET-INFORMATIONEN:\s*RB LEIPZIG\s*[–-]\s*([^\n]+)", tekst, re.I)
    if not k:
        k = re.search(r"(?:RB Leipzig|RBL)\s+(?:vs\.?|gegen)\s+((?:[A-ZÄÖÜ0-9][\w.ÄÖÜäöüß-]*\s?){1,4})", tekst[:1500])
    if not k:
        k = re.search(r"Tickets (?:für|gegen)[^\n]*?(?:gegen|vs\.?)\s+((?:[A-ZÄÖÜ0-9][\w.ÄÖÜäöüß-]*\s?){1,4})", tekst[:600])
    if not k:
        return []
    a = re.search(r"(?:" + DAG + r",?\s*)?(\d{1,2})\.\s*(" + MND + r")(?:\s+\d{4})?,?\s+um\s+(\d{1,2})[.:](\d{2})\s*Uhr", tekst, re.I)
    aftrap = _moment(_jaar_aftrap(int(a.group(1)), MAANDEN[a.group(2).lower()]), a.group(3), a.group(4)) if a else None
    fases, dag = [], None
    regels = [r.strip() for r in tekst.split("\n") if r.strip()]
    for i, r in enumerate(regels):
        dm = re.match(r"^(?:" + DAG + r"),?\s*(\d{1,2})\.\s*(" + MND + r")\b", r, re.I)
        if dm:
            dag = _dat(int(dm.group(1)), MAANDEN[dm.group(2).lower()])
            continue
        um = re.match(r"^(\d{1,2})[.:](\d{2})\s*Uhr\b[\s:–-]*(.*)$", r, re.I)
        if um and dag:
            wie = (um.group(3) or (regels[i + 1] if i + 1 < len(regels) else "")).lower()
            if "freier verkauf" in wie or "freie verkauf" in wie:
                g, lab = "vrij", "Vrije verkoop"
            elif "vielfahr" in wie:
                g, lab = "lid", "Vielfahrer (veel uitwedstrijden)"
            elif "dauerkarte" in wie or "mitglied" in wie:
                g, lab = "seizoen", "Seizoenkaarthouders en leden"
            elif "heimpartien" in wie or "mindestens" in wie:
                g, lab = "lid", "Fans met 4+ thuiswedstrijden in 2 seizoenen"
            else:
                continue
            f = [g, _moment(dag, um.group(1), um.group(2)), lab]
            if f not in fases:
                fases.append(f)
    if not fases:
        return []
    return [{"tegen": k.group(1).strip(), "aftrap": aftrap, "bereik": None, "fases": sorted(fases, key=lambda f: f[1]), "bron": bron}]


# ------------------------------------------------------------------ Eintracht Frankfurt
def parse_frankfurt(tekst, bron=""):
    tekst = _schoon(tekst).split("Eintracht Frankfurt Fußball Aktiengesellschaft")[0]
    fases = []
    for z in _zinnen(tekst):
        m = _eerste_moment(z)
        if not m:
            continue
        if re.search(r"freie[rn]? Verkauf", z, re.I):
            g = ("vrij", "Vrije verkoop")
        elif re.search(r"Mitglieder", z):
            g = ("lid", "Leden (Mitglieder)")
        else:
            continue
        if not any(f[0] == g[0] and f[1][:10] == m[:10] and (len(f[1]) >= len(m)) for f in fases):
            fases[:] = [f for f in fases if not (f[0] == g[0] and f[1][:10] == m[:10])]   # dezelfde dag eerder zonder tijd genoemd: de versie met tijd wint
            fases.append([g[0], m, g[1]])
    uit = []
    for sp in re.finditer(r"(\d{1,2})\.\s*Spieltag,\s*(?:(?:" + DAG + r"),\s*)?(\d{1,2})\.(?:\s*bis\s*(\d{1,2})\.)?\s*(" + MND + r")[^:\n]*:\s*([^\n]+?)\.?\s*(?:\n|$)", tekst, re.I):
        mnd = MAANDEN[sp.group(4).lower()]
        van = _dat(int(sp.group(2)), mnd)
        tot = _dat(int(sp.group(3)), mnd) if sp.group(3) else van
        if fases and van and tot:
            uit.append({"tegen": sp.group(5).strip(), "aftrap": None, "bereik": (van, tot), "fases": sorted(fases, key=lambda f: f[1]), "bron": bron})
    return uit


# ------------------------------------------------------------------ Schalke 04
def parse_schalke(tekst, bron=""):
    tekst = _schoon(tekst)
    fases = []
    for z in _zinnen(tekst):
        if re.search(r"Behinderung|Familienblock|Spieltagsprogramm|Rollstuhl|Schwerbehinder|Gäste", z):
            continue
        if re.search(r"Mitglieder", z) and re.search(r"Vorverkauf|Verkauf", z) and re.search(r"beginn|start|ab |ab\b", z, re.I):
            m = _eerste_moment(z)
            if m:
                f = ["lid", m, "Leden (Mitglieder)"]
                if f not in fases:
                    fases.append(f)
    if not fases:
        return []
    uit, gezien = [], set()
    DT = r"(?:" + DAG + r"),?\s*(\d{1,2})\.\s*(" + MND + r"),?\s*(?:um\s*)?(\d{1,2})[.:](\d{2})\s*Uhr"
    voorbeelden = [(m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)) for m in re.finditer(
        r"(?:mit dem|mit den|gegen den|gegen die|und den|und dem|den|dem)?\s*([A-ZÄÖÜ0-9][^()\n:]{2,45}?)\s*\(\s*" + DT + r"\s*\)", tekst, re.I)]
    for m in re.finditer(r"([A-ZÄÖÜ0-9][^()\n:]{2,60}?)\s*\(\s*(\d{1,2})\.(\d{1,2})\.,?\s*(\d{1,2})[.:](\d{2})\s*Uhr\s*\)", tekst):
        voorbeelden.append((m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)))   # maand als getal, zie hieronder
    voorbeelden += [(m.group(5).strip(), m.group(1), m.group(2), m.group(3), m.group(4)) for m in re.finditer(
        DT + r"\s*[:–-]\s*([A-ZÄÖÜ0-9][^\n(]{2,40})", tekst, re.I)]
    for tegen, d, mnd, h, mi in voorbeelden:
        tegen = re.sub(r"^.*\b(?:mit dem|mit den|gegen den|gegen die|gegen das|gegen|sowie|und den|und dem|und|den|dem|die|das|Duell|Partien|Partie|Derby)\s+", "", tegen.strip(), flags=re.I)
        if re.search(r"(?:^|\s)(?:FC Schalke 04|Schalke|S04)$", tegen, re.I):
            continue
        dat = _dat(int(d), int(mnd) if str(mnd).isdigit() else MAANDEN[mnd.lower()])
        if not dat or (tegen, dat) in gezien:
            continue
        gezien.add((tegen, dat))
        uit.append({"tegen": tegen, "aftrap": _moment(dat, h, mi), "bereik": None, "fases": fases, "bron": bron})
    return uit


# ------------------------------------------------------------------ 1. FC Köln
def parse_koeln(tekst, bron=""):
    tekst = _schoon(tekst).split("Das könnte dich interessieren")[0]
    regels = [r.strip() for r in tekst.split("\n") if r.strip()]
    uit, fase_moment = {}, None
    for r in regels:
        m = re.match(r"^\d\.\s*Phase:\s*(?:" + DAG + r"),\s*(\d{1,2})\.\s*(" + MND + r"),\s*(\d{1,2})(?:[.:](\d{2}))?\s*Uhr", r, re.I)
        if m:
            fase_moment = _moment(_dat(int(m.group(1)), MAANDEN[m.group(2).lower()]), m.group(3), m.group(4))
            continue
        if fase_moment:
            if len(r) < 40 and not re.search(r"[.:]$", r) and not re.match(r"^(?:Die|Das|Wie|Für)\b", r):
                uit.setdefault(r, []).append(["lid", fase_moment, "Early Bird (leden)"])
            else:
                fase_moment = None
    vrijdag = None
    for z in _zinnen(tekst):
        if re.search(r"20\+ Mitglieder können bereits ab", z):
            vrijdag = _eerste_moment(z)
    # losse zinnen per wedstrijd: 'Für das Heimspiel gegen den VfB Stuttgart starten der 20+-Verkauf am Freitag, 18. Dezember, und der Mitgliederverkauf am Dienstag, 22. Dezember, jeweils um 10 Uhr. Der U25-Verkauf beginnt am Montag, 21. Dezember, um 16 Uhr.'
    for m in re.finditer(r"Heimspiel gegen (?:den |die |das )?([^\n]+?) starten (.+?)(?:\n|$)", tekst):
        tegen, rest = m.group(1).strip(), m.group(2)
        tijd = UUR.search(rest)
        h, mi = (tijd.group(1), tijd.group(2)) if tijd else ("10", None)
        for soort, lab in (("20\\+-Verkauf", "20+-leden"), ("Mitgliederverkauf", "Leden (Mitglieder)")):
            d = re.search(soort + r" am (?:" + DAG + r"),\s*(\d{1,2})\.\s*(" + MND + r")", rest, re.I)
            if d:
                uit.setdefault(tegen, []).append(["lid", _moment(_dat(int(d.group(1)), MAANDEN[d.group(2).lower()]), h, mi), lab])
        u = re.search(r"U25-Verkauf beginnt am (?:" + DAG + r"),\s*(\d{1,2})\.\s*(" + MND + r"),\s*um\s*(\d{1,2})(?:[.:](\d{2}))?\s*Uhr", tekst, re.I)
        if u:
            uit.setdefault(tegen, []).append(["lid", _moment(_dat(int(u.group(1)), MAANDEN[u.group(2).lower()]), u.group(3), u.group(4)), "U25-leden"])
    if vrijdag:
        for tegen in uit:
            uit[tegen].append(["lid", vrijdag, "Early Bird (20+-leden)"])
    return [{"tegen": tegen, "aftrap": None, "bereik": None, "fases": sorted(f, key=lambda x: x[1]), "bron": bron} for tegen, f in uit.items() if f]


PARSERS = {"koeln": parse_koeln, "frankfurt": parse_frankfurt, "leipzig": parse_leipzig, "schalke": parse_schalke}


def lees_artikelen(sleutel):
    cfg = CLUBS[sleutel]
    testmap = os.environ.get("DUITS_TEST_MAP", "")
    if testmap:
        return t.haal_paginas("", "", 0, os.path.join(testmap, sleutel))
    uit, gezien = [], set()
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


def _past(res, w):
    if res["aftrap"]:
        return _dagen(w["aftrap"], res["aftrap"]) <= 1
    if res["bereik"]:
        d = datetime.date.fromisoformat(w["aftrap"][:10])
        return res["bereik"][0] - datetime.timedelta(days=1) <= d <= res["bereik"][1] + datetime.timedelta(days=1)
    return True


def verrijk_duits(wedstrijden, artikelen_per_club=None):
    nu = datetime.datetime.now(t.NL).date().isoformat()
    aantal = 0
    for sleutel in CLUBS:
        rijen = [w for w in wedstrijden if w["club"] == sleutel and controle.dun(w) and w["aftrap"][:10] >= nu]
        if not rijen:
            continue
        artikelen = artikelen_per_club[sleutel] if artikelen_per_club is not None else lees_artikelen(sleutel)
        gelezen = 0
        meldingen = 0   # hoogstens 3 meldingen per club over berichten die nergens bij passen
        leeg = []
        for adres, tekst in artikelen:
            resultaten = PARSERS[sleutel](tekst, adres)
            if not resultaten:
                if adres.rstrip("/") in [x.rstrip("/") for x in CLUBS[sleutel]["extra"]]:
                    leeg.append((adres, tekst))
                continue
            gelezen += 1
            t.nuttig(adres)
            for res in resultaten:
                kand = sorted([w for w in rijen if controle.dun(w) and _zelfde(res["tegen"], w["tegen"]) and _past(res, w)], key=lambda w: w["aftrap"])
                if not kand:
                    anders = [f"{w['aftrap'][:10]} ({len(w.get('fases') or [])} fase(s))" for w in wedstrijden if w["club"] == sleutel and _zelfde(res["tegen"], w["tegen"])]
                    meldingen += 1
                    if meldingen <= 3:
                        print(f"    info ({sleutel}): bericht over {res['tegen']} {res['aftrap'] or ''} niet ingevuld; wedstrijden met deze tegenstander in de lijst: {', '.join(anders) or 'geen'}")
                    continue
                if not res["aftrap"] and not res.get("bereik") and controle.dubbelzinnig(kand):
                    print(f"    LET OP ({sleutel}): {res['tegen']} staat meerdere keren in de lijst en het bericht noemt geen datum; niet ingevuld ({adres})")
                    continue
                w = kand[0]
                fases, reden = controle.corrigeer_fases(res["fases"], w["aftrap"])
                if reden:
                    print(f"    CONTROLE ({sleutel}): bericht {adres} niet gebruikt voor {w['tegen']} {w['aftrap'][:10]}: {reden}")
                    continue
                w["fases"], w["nu"], w["info"], w["noot"], w["bron"] = fases, False, False, "", adres   # (ook een vage voorverkoop wordt vervangen)
                aantal += 1
                print(f"[{sleutel}] verkoopinfo uit nieuwsbericht: {w['tegen']} {w['aftrap'][:10]}")
        print(f"    info ({sleutel}): {len(artikelen)} bericht(en) gelezen, {gelezen} met verkoopinfo")
        if leeg and gelezen < len(artikelen):   # vaste artikelen waar niets uit kwam: bewaar de tekst om te zien waarom
            try:
                t.bewaar_detail(f"duits-{sleutel}-leeg", "\n\n=====\n\n".join(f"ADRES: {a}\n{x[:6000]}" for a, x in leeg[:3]))
            except Exception:  # noqa: BLE001
                pass
        if not gelezen:
            try:   # bewaar de eerste berichten, zodat we kunnen zien waarom er niets uit kwam (scripts/diagnose/duits-<club>.txt)
                t.bewaar_detail(f"duits-{sleutel}", "\n\n=====\n\n".join(f"ADRES: {a}\n{x[:6000]}" for a, x in artikelen[:4]))
            except Exception:  # noqa: BLE001
                pass
            print(f"    LET OP ({sleutel}): {len(rijen)} wedstrijd(en) zonder verkoopinfo en geen enkel bericht met verkoopinfo gevonden; controleer de nieuwspagina of plak de tekst in scripts/handmatig/")
    return aantal
