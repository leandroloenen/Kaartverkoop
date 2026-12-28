"""Manchester United: de clubsite heeft geen verkooptabel; de wedstrijdlijst komt uit football-data.
Berichten als 'Tickets available for Forest and Sunderland games' melden dat kaarten voor alle fans te koop zijn.
We lezen die berichten en zetten de wedstrijden uit het bericht op 'te koop' (startmoment staat er niet in)."""
import re
from datetime import datetime

from . import tekst as t

NIEUWS = "https://www.manutd.com/en/news"
PATROON = r"/en/news/[a-z0-9-]*ticket[a-z0-9-]*"
EXTRA = ["https://www.manutd.com/en/news/tickets-for-united-against-forest-sunderland-dec-2026"]
BLOK = re.compile(r"United\s+v\s+([A-Za-z][A-Za-z .&'-]*?)\s*[\n,|-]*\s*(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)[\s,|-]*(\d{1,2})[:.](\d{2})\s*(?:GMT|BST)?", re.I)
NOOT = "Kaarten zijn te koop voor alle fans (startmoment niet vermeld)."


def parse_manutd_bericht(tekst):
    """Lijst van (tegenstander, aftrap 'JJJJ-MM-DDTUU:MM' in Nederlandse tijd) uit een bericht waarin staat dat kaarten voor alle fans te koop zijn."""
    tekst = tekst.replace("\xa0", " ")
    if not re.search(r"available to all fans|on general sale|now on sale|tickets available", tekst, re.I):
        return []
    uit = []
    for m in BLOK.finditer(tekst):
        mnd = t.MAANDEN_EN.get(m.group(3)[:3].lower())
        if not mnd:
            continue
        d = t.jaar_voor_dag(int(m.group(2)), mnd, int(m.group(4)), int(m.group(5)), t.LONDEN, terug=20)
        if d:
            uit.append((m.group(1).strip(), t.tekst_fmt(d)))
    return uit


def _zelfde(a, b):
    from .aanvullen import zelfde_tegenstander
    return zelfde_tegenstander(a, b)


def verrijk_manutd(wedstrijden, haal_paginas=None):
    """Zet fx-wedstrijden van Manchester United die in een verkoopbericht staan op 'te koop'."""
    open_ = [w for w in wedstrijden if w["club"] == "manutd"]
    if not open_:
        return
    paginas = []
    try:
        paginas = list((haal_paginas or t.haal_paginas)(NIEUWS, PATROON, 6, ""))
    except Exception as fout:  # noqa: BLE001
        print(f"    let op (manutd): nieuwspagina niet gelezen: {str(fout).splitlines()[0][:100]}")
    if haal_paginas is None:
        for adres in EXTRA:
            if not any(a == adres for a, _ in paginas):
                try:
                    paginas.append((adres, t.haal_tekst(adres)))
                except Exception as fout:  # noqa: BLE001
                    print(f"    let op (manutd): bericht niet gelezen ({adres}): {str(fout).splitlines()[0][:100]}")
    print(f"    info (manutd): {len(paginas)} pagina('s) gelezen, {len(open_)} wedstrijd(en) in de lijst")
    for adres, tekst in paginas:
        gevonden = parse_manutd_bericht(tekst)
        if "ticket" in adres:
            print(f"    info (manutd): {adres.rsplit('/', 1)[-1][:60]}: {len(gevonden)} wedstrijd(en) herkend")
        for tegen, aftrap in gevonden:
            for w in open_:
                if w.get("fases") or w.get("nu"):
                    continue
                if _zelfde(w["tegen"], tegen) and abs((datetime.fromisoformat(w["aftrap"][:10]) - datetime.fromisoformat(aftrap[:10])).days) <= 1:
                    w["nu"], w["info"], w["noot"], w["bron"] = True, False, NOOT, adres
