"""Controle achteraf: staat er voor een aankomende wedstrijd zonder verkoopinfo toch een artikel dat erover gaat?

De update leest artikelen per club. Als een wedstrijd 'Verkoopinfo volgt' houdt terwijl de clubsite er wel een artikel over heeft,
dan is er iets mis met het uitlezen. Deze controle zoekt dat op en meldt het in het log ('CONTROLE ...'). De tekst van zo'n artikel
bewaren we in scripts/diagnose/controle-<club>-<tegenstander>.txt, zodat we de uitlezing kunnen aanpassen.
Er wordt hier niets geraden: de controle verandert geen wedstrijd.
"""
import datetime
import re
import unicodedata

from . import tekst as t

MAX_MELDINGEN = 12     # niet het hele log vullen als er veel ontbreekt
MAX_DAGEN = 75
STOPWOORDEN = {"fc", "sc", "sv", "afc", "the", "united", "city", "town", "club", "de", "van", "ac", "as", "cf", "rc", "real", "sporting", "hotspur", "and", "&", "hove", "albion", "county", "athletic", "rovers", "wanderers",
              "calcio", "cfc", "ssc", "spa", "football", "1913", "1907", "1909", "1899", "1900"}   # 'Parma Calcio 1913': het kenmerkende woord is 'parma', niet 'calcio' (staat in de naam van elke Italiaanse clubsite)
KLUB_HOST = {"koeln": "fc.de", "frankfurt": "eintracht.de", "leipzig": "rbleipzig.com", "schalke": "schalke04.de",
             "milan": "acmilan.com", "monza": "acmonza.com", "acf-fiorentina": "acffiorentina.com", "roma": "asroma.com", "atalanta": "atalanta.it",
             "como": "comofootball.com", "parma": "parmacalcio1913.com", "venezia": "veneziafc.it", "cagliari": "cagliaricalcio.com",
             "chelsea": "chelseafc.com", "bournemouth": "afcb.co.uk", "forest": "nottinghamforest.co.uk", "coventry": "ccfc.co.uk", "fulham": "fulhamfc.com",
             "ipswich-town": "itfc.co.uk", "liverpool": "liverpoolfc.com", "brighton": "brightonandhovealbion.com", "leeds": "leedsunited.com"}


def _kaal(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s)


TICKETWOORD = re.compile(r"ticket|ballot|sale|biglietti|bigliett|vendita|prevendita|karten|vorverkauf|vvk|verkaufsphase|heimtickets")


AMBIG = {"manchester", "sheffield", "nottingham", "west", "bristol", "birmingham", "real", "inter", "newcastle", "athletic"}
UITWEDSTRIJD = re.compile(r"(?:--|-)a-?/?$|[-/](?:away|trip|travel)\b|settore-ospiti|tifosi-ospiti|trasferta|allocation|gaestebereich|gaesteblock|auswaerts|-ospiti", re.I)
DAMES = re.compile(r"\bwomen s\b|\bwomens\b|\bwsl|\bu21\b|\bu18\b|\bu23\b|\bserie a women\b|\btre fontane\b")   # 'women' alleen is te vaag: het menu van sommige clubsites bevat 'Forest Women'


GASTEN = re.compile(r"tifosi ospiti|settore ospiti|gaestefans|gaestebereich|visiting supporters|away supporters", re.I)
CLUB_STOP = {"acf", "ac", "us", "fc", "as", "ssc", "sc", "afc", "sv", "cf"}


def uit_volgorde(club, woorden, slug):
    """Italiaanse clubs schrijven 'Thuisclub-Uitclub': staat de eigen clubnaam NA de tegenstander in de slug ('genoa-monza-2627-biglietti' bij Monza), dan is het een uitwedstrijd."""
    eigen = [x for x in _kaal(club.replace("-", " ")).split() if x not in CLUB_STOP and len(x) > 2]
    if not eigen or not woorden:
        return False
    s = _kaal(slug)
    p_tegen, p_eigen = s.find(woorden[0]), s.find(eigen[-1])
    return 0 <= p_tegen < p_eigen


def _woorden(tegen):
    """Het langste kenmerkende woord van de tegenstander: clubsites schrijven namen anders ('Bayern Munich' of 'Bayern München'), dus alleen dat woord moet erin staan."""
    w = [x for x in _kaal(tegen).split() if len(x) > 2 and x not in STOPWOORDEN]
    w = w or [x for x in _kaal(tegen).split() if len(x) > 2]
    if not w:
        return []
    langste = max(w, key=len)
    if langste in AMBIG:   # 'Manchester United' en 'Manchester City': dan moet de hele naam erin staan
        return list(dict.fromkeys(_kaal(tegen).split()))
    return [langste]


def corrigeer_fases(fases, aftrap):
    """Een verkoopmoment ligt vóór de wedstrijd, en niet maanden of een jaar ervoor. Klopt het jaar niet (artikelen noemen vaak geen jaar), dan proberen we het
    vorige of volgende jaar. Lukt dat niet, dan is de combinatie niet te vertrouwen: geef (None, reden). Anders (nieuwe lijst, None)."""
    try:
        d = datetime.date.fromisoformat(aftrap[:10])
    except Exception:  # noqa: BLE001
        return None, "wedstrijddatum onbekend"
    uit = []
    for f in fases:
        try:
            fd = datetime.date.fromisoformat(f[1][:10])
        except Exception:  # noqa: BLE001
            return None, f"onleesbaar verkoopmoment {f[1]}"
        nieuw = fd
        if fd > d:
            try:
                nieuw = fd.replace(year=fd.year - 1)
            except ValueError:
                nieuw = None
        elif (d - fd).days > 330:
            try:
                nieuw = fd.replace(year=fd.year + 1)
            except ValueError:
                nieuw = None
        if nieuw is None or nieuw > d or (d - nieuw).days > 330:
            return None, f"verkoopmoment {f[1]} past niet bij wedstrijd op {aftrap[:10]}"
        uit.append([f[0], nieuw.isoformat() + f[1][10:]] + list(f[2:]))
    return sorted(uit, key=lambda f: f[1]), None


def dun(w):
    """Rij zonder verkoopfases, of met alleen een vage voorverkoop zonder doelgroep (Leipzig): een artikel met details mag zo'n rij aanvullen."""
    return not w.get("fases") or all(str(f[2]).startswith("Voorverkoop (doelgroep niet") for f in w["fases"])


def dubbelzinnig(kandidaten):
    """Meer dan een toekomstige rij tegen dezelfde tegenstander (liga en beker, bijvoorbeeld) die verder dan 3 dagen uit elkaar liggen."""
    if len(kandidaten) < 2:
        return False
    a = datetime.date.fromisoformat(min(k["aftrap"] for k in kandidaten)[:10])
    b = datetime.date.fromisoformat(max(k["aftrap"] for k in kandidaten)[:10])
    return (b - a).days > 3


def controleer(wedstrijden, vandaag=None):
    """Geef een lijst (club, tegenstander, datum, adres) van wedstrijden zonder verkoopinfo waarvoor wel een artikel bestaat."""
    vandaag = vandaag or datetime.datetime.now(t.NL).date()
    gevonden = []
    for w in wedstrijden:
        if w.get("fases") or w.get("nu") or w.get("info") is False or str(w.get("noot", "")).startswith("Uitverkocht"):
            continue   # (nu = verkoop is open; info = False: de lezer heeft de wedstrijd al beoordeeld)
        try:
            d = datetime.date.fromisoformat(w["aftrap"][:10])
        except Exception:  # noqa: BLE001
            continue
        if not (0 <= (d - vandaag).days <= MAX_DAGEN):
            continue
        woorden = _woorden(w["tegen"])
        host = KLUB_HOST.get(w["club"])
        if not woorden or not host:
            continue
        # 1) artikelen die we deze run gelezen hebben
        treffer = None
        for _, adres, inhoud in t.GELEZEN:
            if host not in adres or UITWEDSTRIJD.search(adres.lower()) or uit_volgorde(w["club"], woorden, adres.rstrip("/").rsplit("/", 1)[-1]):
                continue
            if GASTEN.search(inhoud[:1200]):
                continue   # artikel over de kaarten voor gasten: het is een uitwedstrijd van deze club
            # alleen de titel (begin van de pagina) telt: algemene ticketpagina's noemen alle tegenstanders ergens verderop
            kop = _kaal(adres + " " + inhoud[:300])
            if DAMES.search(_kaal(adres) + " " + _kaal(inhoud[:3500].split("LATEST NEWS")[0])):
                continue   # damesteam of jeugd: hoort niet bij de herenwedstrijd
            if all(x in kop for x in woorden) and TICKETWOORD.search(kop):
                treffer = (adres, inhoud)
                break
        # 2) links die we op overzichtspagina's zagen maar niet als artikel gelezen hebben
        if not treffer:
            gelezen_adressen = {a for _, a, _ in t.GELEZEN}
            for link in sorted(t.GEZIEN_LINKS.get(host, ())):
                if link in gelezen_adressen or UITWEDSTRIJD.search(link.lower()) or uit_volgorde(w["club"], woorden, link.rstrip("/").rsplit("/", 1)[-1]):
                    continue   # al gelezen en beoordeeld, of een uitwedstrijd
                slug = _kaal(link.rsplit("/", 2)[-2] if link.endswith("/") else link.rsplit("/", 1)[-1])
                if all(x in slug for x in woorden) and TICKETWOORD.search(slug):
                    treffer = (link, "")
                    break
        if treffer:
            gevonden.append((w["club"], w["tegen"], w["aftrap"][:10], treffer[0], treffer[1]))
    return gevonden


def meld(wedstrijden):
    try:
        gevonden = controleer(wedstrijden)
    except Exception as fout:  # noqa: BLE001
        print(f"[controle] WAARSCHUWING: controle niet uitgevoerd ({str(fout).splitlines()[0][:100]})")
        return
    for club, tegen, datum, adres, inhoud in gevonden[:MAX_MELDINGEN]:
        print(f"CONTROLE ({club}): {tegen} {datum} heeft geen verkoopinfo, maar er staat wel een artikel: {adres}")
        if inhoud:
            t.bewaar_detail(f"controle-{club}-{re.sub(r'[^a-z0-9]+', '-', _kaal(tegen)).strip('-')}", f"ADRES: {adres}\n\n{inhoud}")
    if len(gevonden) > MAX_MELDINGEN:
        print(f"CONTROLE: nog {len(gevonden) - MAX_MELDINGEN} andere wedstrijd(en) met een artikel maar zonder verkoopinfo")
    try:
        lees_zaden()
    except Exception as fout:  # noqa: BLE001
        print(f"[controle] WAARSCHUWING: zelf toegevoegde artikelen niet gelezen ({str(fout).splitlines()[0][:100]})")
    if not gevonden:
        print("[controle] geen wedstrijden gevonden met een artikel maar zonder verkoopinfo")


def lees_zaden(maximum=6):
    """Zelf toegevoegde links (scripts/handmatig/artikelen.txt) die nog niet gelezen zijn, bewaren we eenmalig als tekst in scripts/diagnose/zaad-*.txt,
    zodat de opmaak van het artikel bekend is. Dit verandert geen wedstrijd."""
    gedaan = 0
    for adres in t.zaad_urls():
        if gedaan >= maximum:
            break
        pad = t._map_scripts() / "diagnose" / f"zaad-{t._slug(adres)}.txt"
        if pad.exists():
            continue
        gedaan += 1
        try:
            inhoud = t.haal_tekst(adres, "", "en-GB")
            if inhoud and len(inhoud) > 200:
                t.bewaar_zaad_eenmalig(adres, inhoud)
                print(f"[controle] tekst van zelf toegevoegd artikel bewaard: {adres}")
            else:
                print(f"[controle] LET OP: zelf toegevoegd artikel leeg of niet leesbaar: {adres}")
        except Exception as fout:  # noqa: BLE001
            print(f"[controle] LET OP: zelf toegevoegd artikel niet gelezen ({adres}): {str(fout).splitlines()[0][:100]}")
