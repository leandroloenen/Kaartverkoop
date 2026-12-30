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
STOPWOORDEN = {"fc", "sc", "sv", "afc", "the", "united", "city", "town", "club", "de", "van", "ac", "as", "cf", "rc", "real", "sporting", "hotspur", "and", "&", "hove", "albion", "county", "athletic", "rovers", "wanderers"}
KLUB_HOST = {"chelsea": "chelseafc.com", "bournemouth": "afcb.co.uk", "forest": "nottinghamforest.co.uk", "coventry": "ccfc.co.uk", "fulham": "fulhamfc.com",
             "ipswich-town": "itfc.co.uk", "liverpool": "liverpoolfc.com", "brighton": "brightonandhovealbion.com", "leeds": "leedsunited.com"}


def _kaal(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s)


def _woorden(tegen):
    w = [x for x in _kaal(tegen).split() if len(x) > 2 and x not in STOPWOORDEN]
    return w or [x for x in _kaal(tegen).split() if len(x) > 2]


def controleer(wedstrijden, vandaag=None):
    """Geef een lijst (club, tegenstander, datum, adres) van wedstrijden zonder verkoopinfo waarvoor wel een artikel bestaat."""
    vandaag = vandaag or datetime.datetime.now(t.NL).date()
    gevonden = []
    for w in wedstrijden:
        if w.get("fases") or str(w.get("noot", "")).startswith("Uitverkocht"):
            continue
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
            if host not in adres:
                continue
            kop = _kaal(adres + " " + inhoud[:400])
            if all(x in kop for x in woorden) and re.search(r"ticket|tickets|ballot|on sale|sale", kop):
                treffer = (adres, inhoud)
                break
        # 2) links die we op overzichtspagina's zagen maar niet als artikel gelezen hebben
        if not treffer:
            for link in sorted(t.GEZIEN_LINKS.get(host, ())):
                slug = _kaal(link.rsplit("/", 2)[-2] if link.endswith("/") else link.rsplit("/", 1)[-1])
                if all(x in slug for x in woorden) and re.search(r"ticket|ballot|sale", slug):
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
