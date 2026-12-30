"""Athletic Club (Bilbao): de verkoopmomenten uit de ticketberichten op athletic-club.eus.

Elk bericht heet 'Club Athletic: entradas para el Athletic Club - <tegenstander> (J17-LaLiga)'. In de tekst staan de voorverkoop
voor leden van Club Athletic en de start van de algemene verkoop; onderaan staat het blok 'Partido relacionado' met datum en tijd.
Alle tijden zijn Spaanse tijd (= Nederlandse tijd).
"""
import os
import re
from datetime import datetime
from types import SimpleNamespace

from . import tekst as t
from .tekstclubs import wedstrijd

MND_ES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
          "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
TITEL = re.compile(r"entradas\s+para\s+el\s+Athletic\s+Club\s*[-–]\s*(.+?)\s*\(\s*(?:J\s*\d+|[^)]*?)\s*[-–]?\s*([A-Za-zÀ-ÿ .]*?)\s*\)", re.I)
DATUM_ES = re.compile(r"(\d{1,2})\s+de\s+(" + "|".join(MND_ES) + r")(?:\s+de\s+(\d{4}))?", re.I)
UUR_ES = re.compile(r"(?<![\d:])(\d{1,2})[:.](\d{2})\s*(?:h\b|horas?\b)?")
NL_MND = {1: "januari", 2: "februari", 3: "maart", 4: "april", 5: "mei", 6: "juni", 7: "juli", 8: "augustus", 9: "september", 10: "oktober", 11: "november", 12: "december"}
GEEN_JAAR = re.compile(r"/noticias/(\d{4})/(\d{1,2})/(\d{1,2})/")
RELATED = re.compile(r"(\d{4})-(\d{2})-(\d{2})\s*(?:Jornada[^\n]*\n)?[\s\S]{0,80}?(\d{1,2})/(\d{2})\s*(\d{2}):(\d{2})\s*h", re.I)
COMP_ES = {"laliga": "La Liga", "liga": "La Liga", "copa": "Copa del Rey", "copa del rey": "Copa del Rey", "europa league": "Europa League",
           "uefa europa league": "Europa League", "champions": "Champions League", "champions league": "Champions League", "supercopa": "Supercopa"}
TEGEN = {"real betis": "Real Betis", "atlético de madrid": "Atlético Madrid", "atletico de madrid": "Atlético Madrid", "rc celta": "Celta de Vigo",
         "celta": "Celta de Vigo", "real sociedad": "Real Sociedad", "fc barcelona": "FC Barcelona", "sevilla fc": "Sevilla"}


def _jaar_bericht(bron):
    m = GEEN_JAAR.search(bron or "")
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def _moment(dag, mnd, jaar_art, mnd_art, h, mi):
    """Spaanse tijd -> 'JJJJ-MM-DDTHH:MM'. Het jaar halen we uit het adres van het bericht (een maand eerder dan het bericht = volgend jaar)."""
    m = MND_ES[mnd.lower()]
    if jaar_art:
        jaar = jaar_art + (1 if m < mnd_art - 1 else 0)
    else:
        d = t.jaar_voor_dag(dag, m, h, mi, terug=365)
        return t.tekst_fmt(d) if d else None
    try:
        return f"{jaar:04d}-{m:02d}-{dag:02d}T{h:02d}:{mi:02d}"
    except ValueError:
        return None


def _zinnen(tekst):
    tekst = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", tekst)
    return [z.strip() for z in re.split(r"(?<=[.!?])\s+|\n+", tekst) if z.strip()]


def parse_athletic(tekst, club="athletic", bron=""):
    m = TITEL.search(tekst)
    if not m:
        return []
    tegen_ruw = re.sub(r"\s+", " ", m.group(1)).strip()
    if re.search(r"athletic", tegen_ruw, re.I):
        return []
    tegen = TEGEN.get(tegen_ruw.lower(), tegen_ruw)
    comp = COMP_ES.get(m.group(2).strip().lower(), m.group(2).strip() or "La Liga")
    jaar_art, mnd_art = _jaar_bericht(bron)
    # wedstrijd: datum en tijd uit het blok 'Partido relacionado'
    aftrap = None
    r = RELATED.search(tekst)
    if r:
        aftrap = f"{r.group(1)}-{r.group(2)}-{r.group(3)}T{int(r.group(6)):02d}:{r.group(7)}"
    else:
        r2 = re.search(r"(\d{4})-(\d{2})-(\d{2})", tekst)
        if r2:
            aftrap = f"{r2.group(1)}-{r2.group(2)}-{r2.group(3)}"
    if not aftrap:
        z = re.search(r"fin\s+de\s+semana\s+del\s+(\d{1,2})\s+de\s+(" + "|".join(MND_ES) + ")", tekst, re.I)
        if z:
            aftrap = _moment(int(z.group(1)), z.group(2), jaar_art, mnd_art, 0, 0)
            aftrap = aftrap[:10] if aftrap else None
    if not aftrap:
        return []
    fases, noten = [], []
    einde_voor = None
    for z in _zinnen(tekst):  # eerst het einde van de voorverkoop zoeken; de algemene verkoop begint meestal op dat moment
        zl = z.lower()
        if re.search(r"preventa|exclusiva|de manera preferente", zl) and re.search(r"hasta|permanecer", zl):
            d0 = DATUM_ES.search(z)
            u0 = UUR_ES.search(z[d0.end():]) if d0 else None
            if u0:
                einde_voor = (int(u0.group(1)), int(u0.group(2)))
    for z in _zinnen(tekst):
        zl = z.lower()
        d = DATUM_ES.search(z)
        if not d:
            continue
        jaar = int(d.group(3)) if d.group(3) else jaar_art
        u = UUR_ES.search(z[d.end():]) or UUR_ES.search(z)
        h, mi = (int(u.group(1)), int(u.group(2))) if u else (None, 0)
        if "venta general" in zl and re.search(r"comenzar|comienza|empieza|arranca|a partir|abre|inicia", zl):
            if h is None and einde_voor:
                h, mi = einde_voor
                noten.append("Starttijd algemene verkoop niet vermeld; we nemen het einde van de voorverkoop.")
            mom = _moment(int(d.group(1)), d.group(2), jaar, mnd_art, h if h is not None else 0, mi)
            if mom:
                fases.append(("vrij", mom, "Algemene verkoop"))
        elif re.search(r"preventa|exclusiva|de manera preferente", zl) and re.search(r"hasta|permanecer", zl):
            if u:
                einde_voor = (h, mi)
            noten.append(f"Voorverkoop voor leden van Club Athletic tot {int(d.group(1))} {NL_MND[MND_ES[d.group(2).lower()]]}" + (f" {h:02d}:{mi:02d}." if u else "."))
        elif re.search(r"abonad", zl) and re.search(r"desde|a partir|comenzar|comienza", zl):
            mom = _moment(int(d.group(1)), d.group(2), jaar, mnd_art, h or 0, mi)
            if mom:
                fases.append(("seizoen", mom, "Seizoenkaarthouders"))
    if re.search(r"dos entradas|2 entradas", tekst, re.I):
        noten.append("Maximaal 2 kaarten per lid (één mag een kinderkaart zijn).")
    if not fases:
        return []
    vrij = [f for f in fases if f[0] == "vrij"]
    nu = bool(vrij) and vrij[0][1] <= datetime.now(t.NL).strftime("%Y-%m-%dT%H:%M")
    return [wedstrijd(club, tegen, comp, aftrap, fases=fases, nu=nu, noot=" ".join(dict.fromkeys(noten)), bron=bron)]


EXTRA = ["https://www.athletic-club.eus/club-athletic/noticias/2026/11/26/club-athletic-entradas-para-el-athletic-club-real-betis-j17-laliga/"]
PATROON = r"/noticias/\d{4}/\d{1,2}/\d{1,2}/club-athletic-entradas-para-el-athletic-club[a-z0-9-]*"


def haal_athletic(pagina, test, sleutel="athletic"):
    testmap = os.environ.get("ATHLETIC_DETAIL_MAP", "")
    uit = []

    def toevoegen(adres, tekst):
        for w in parse_athletic(tekst, sleutel, adres):
            if not any(x["tegen"] == w["tegen"] and x["aftrap"][:10] == w["aftrap"][:10] for x in uit):
                uit.append(w)

    try:
        for adres, tekst in t.haal_paginas(pagina, PATROON, 12, testmap):
            toevoegen(adres, tekst)
    except Exception as fout:  # noqa: BLE001
        print(f"[athletic] nieuwsoverzicht niet gelezen ({str(fout).splitlines()[0][:100]})")
    if not testmap:
        for adres in EXTRA:
            try:
                toevoegen(adres, t.haal_tekst(adres))
            except Exception as fout:  # noqa: BLE001
                print(f"[athletic] bericht niet gelezen ({adres}): {str(fout).splitlines()[0][:100]}")
    if not uit and not testmap:   # de hele site (ook de berichten) zit achter de Cloudflare-controle: gebruik de zelf geplakte berichten
        hand = t.handmatige_tekst("athletic")
        if hand:
            for blok in re.split(r"\n\s*={3,}\s*\n", hand):
                if blok.strip():   # staat de link van het bericht erboven (ADRES: ...), dan halen we daar het jaar uit
                    link = re.search(r"https?://\S*/noticias/\d{4}/\d{1,2}/\d{1,2}/\S*", blok)
                    toevoegen(link.group(0) if link else "handmatig (scripts/handmatig/athletic.txt)", blok)
            print(f"[athletic] handmatig: {len(uit)} wedstrijd(en) uit scripts/handmatig/athletic.txt")
    return uit


def _maak():
    test = os.environ.get("ATHLETIC_TEKST_BESTAND", "")
    pagina = t.adres_uit_lijst("Athletic Club (nieuws)", "https://www.athletic-club.eus/club-athletic/noticias")
    return SimpleNamespace(CLUB="athletic", NAAM="Athletic Club", PAGINA=pagina, LAND="ES", BEHOUD=True, haal_op=lambda: haal_athletic(pagina, test))


ALLE = [_maak()]
