"""Hulpfuncties voor clubs waarvan we de zichtbare tekst van de pagina lezen (geen nette gegevensbron)."""
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

NL = ZoneInfo("Europe/Amsterdam")
LONDEN = ZoneInfo("Europe/London")
MAANDEN_EN = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
ZELF_HOOFDLETTERS = {"FC", "SC", "SV", "TSG", "FSV", "AS", "AC", "RB", "BSC", "AFC", "CF", "UD", "CD", "RCD", "FK", "SK", "NK", "PSV", "AZ"}
SPECIAAL = {"vfb": "VfB", "vfl": "VfL", "m'gladbach": "M'gladbach"}


LAATSTE = {"tekst": ""}  # de laatst gelezen paginatekst; update.py bewaart die als een club niets (bruikbaars) oplevert

NET = {}  # adres -> netwerkdiagnose van de laatste keer dat we die pagina openden (voor de diagnosebestanden)


def _volg(page):
    """Luister mee met wat de pagina doet; geeft een lijst waar de gebeurtenissen in komen."""
    log = {"hoofd": None, "calls": [], "fout": [], "console": []}

    def antwoord(r):
        try:
            kop = r.headers
            if r.request.resource_type == "document" and r.request.frame == page.main_frame and log["hoofd"] is None:
                log["hoofd"] = f"{r.status} {r.url[:120]} server={kop.get('server', '-')} cf-ray={'ja' if 'cf-ray' in kop else 'nee'} " \
                               f"inhoud={kop.get('content-type', '-')}"
            elif r.request.resource_type in ("xhr", "fetch") and len(log["calls"]) < 25:
                log["calls"].append(f"{r.status} {r.request.method} {r.url[:140]} ({kop.get('content-type', '-')[:30]})")
        except Exception:  # noqa: BLE001
            pass

    page.on("response", antwoord)
    page.on("requestfailed", lambda r: log["fout"].append(f"{r.url[:120]} -> {r.failure}") if len(log["fout"]) < 10 else None)
    page.on("console", lambda m: log["console"].append(m.text[:150]) if m.type == "error" and len(log["console"]) < 5 else None)
    return log


def _net_tekst(page, log, adres):
    try:
        titel = page.title()
    except Exception:  # noqa: BLE001
        titel = "?"
    try:
        html = page.content()
    except Exception:  # noqa: BLE001
        html = ""
    regels = ["", "----- NETWERKDIAGNOSE -----", f"hoofdpagina: {log['hoofd']}", f"eindadres: {page.url[:160]}", f"titel: {titel[:120]}",
              f"lengte html: {len(html)} tekens; frames: {len(page.frames)}"]
    regels += ["xhr/fetch: " + c for c in log["calls"]] or ["xhr/fetch: geen"]
    regels += ["mislukt: " + f for f in log["fout"]]
    regels += ["console-fout: " + c for c in log["console"]]
    regels.append("begin html: " + html[:500].replace("\n", " "))
    NET[adres] = "\n".join(regels)
    return NET[adres]



def handmatige_leeftijd(pad):
    """Aantal dagen sinds de inhoud van een handmatig bestand voor het laatst veranderde.

    De wijzigingsdatum van het bestand zelf is onbruikbaar: GitHub zet bij elke run alle bestanden vers neer (dus altijd '0 dagen').
    Daarom onthouden we per bestand een vingerafdruk en de datum waarop die voor het eerst gezien is, in handmatig/_stempel.json.
    Dat bestand wordt door de dagelijkse update mee gecommit."""
    import datetime
    import hashlib
    import json

    stempelpad = pad.parent / "_stempel.json"
    try:
        stempel = json.loads(stempelpad.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        stempel = {}
    vandaag = datetime.date.today()
    vinger = hashlib.sha1(pad.read_bytes()).hexdigest()
    rij = stempel.get(pad.name)
    if not rij or rij.get("vingerafdruk") != vinger:
        rij = {"vingerafdruk": vinger, "datum": vandaag.isoformat()}
        stempel[pad.name] = rij
        try:
            stempelpad.write_text(json.dumps(stempel, indent=1, sort_keys=True), encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    return (vandaag - datetime.date.fromisoformat(rij["datum"])).days


def handmatige_tekst(sleutel):
    """Tekst die je zelf in scripts/handmatig/<club>.txt hebt geplakt (voor sites die automatisch lezen blokkeren), of None. Meldt hoe oud het bestand is."""
    from pathlib import Path

    pad = Path(__file__).resolve().parent.parent / "handmatig" / f"{sleutel}.txt"
    if not pad.exists():
        return None
    dagen = handmatige_leeftijd(pad)
    print(f"[{sleutel}] site niet leesbaar: tekst uit scripts/handmatig/{sleutel}.txt gebruikt (tekst is {dagen} dagen geleden bijgewerkt)"
          + (" - VERVERS DIT BESTAND, de statussen kunnen niet meer kloppen" if dagen > 7 else ""))
    return pad.read_text(encoding="utf-8").replace("\xa0", " ")


def haal_tekst(pagina, testbestand="", locale="nl-NL"):
    """Geef de zichtbare tekst van een pagina. Met testbestand lezen we dat in plaats van de site."""
    if testbestand:
        return open(testbestand, encoding="utf-8").read()
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(locale=locale)
            log = _volg(page)
            page.goto(pagina, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:  # noqa: BLE001
                pass
            for _ in range(3):  # scrollen zodat lange lijsten volledig laden
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1200)
            if any(c.startswith("429 ") for c in log["calls"]):  # de site vraagt om even te wachten (rate limit): rustig wachten en één keer opnieuw laden
                page.wait_for_timeout(45000)
                log["calls"].clear()
                page.reload(wait_until="domcontentloaded", timeout=45000)
                try:
                    page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:  # noqa: BLE001
                    pass
                for _ in range(3):
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    page.wait_for_timeout(1200)
            tekst = page.inner_text("body")
            LAATSTE["tekst"] = "ADRES: " + pagina + "\n\n" + tekst + _net_tekst(page, log, pagina)
            return tekst
        finally:
            browser.close()


def bewaar_overzicht(naam):
    """Bewaar de links van de laatste overzichtspagina (nieuws/kalender) die haal_paginas las, voor als er geen berichten gevonden werden."""
    d = LAATSTE.get("links")
    if not d:
        bewaar_detail(naam + "-overzicht", "(haal_paginas heeft geen overzichtspagina gelezen)")
        return
    tekst = (f"ADRES: {d['start']}\npatroon: {d['patroon']}\naantal links op de pagina: {d['aantal']}\n\n"
             + "\n".join(d["alle"]) + "\n" + d["net"])
    bewaar_detail(naam + "-overzicht", tekst)


def bewaar_detail(naam, tekst):
    """Bewaar de tekst van een detailpagina of bericht in scripts/diagnose/<naam>.txt, zodat we kunnen zien waarom de uitlezing niets vond."""
    try:
        from pathlib import Path

        map_ = Path(__file__).resolve().parent.parent / "diagnose"
        map_.mkdir(exist_ok=True)
        eerste = tekst.split("\n", 1)[0]
        extra = NET.get(eerste[len("ADRES: "):].strip(), "") if eerste.startswith("ADRES: ") and "NETWERKDIAGNOSE" not in tekst else ""
        (map_ / f"{naam}.txt").write_text(tekst[:30000] + extra, encoding="utf-8")
    except OSError:
        pass


def haal_tekst_klik(pagina, linktekst, locale="nl-NL"):
    """Zoals haal_tekst, maar klikt na het laden eerst op een menu-onderdeel (de pagina wisselt dan van inhoud zonder ander adres)."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(locale=locale)
            log = _volg(page)
            page.goto(pagina, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:  # noqa: BLE001
                pass
            try:  # een cookiebanner kan de klik blokkeren
                page.get_by_role("button", name=re.compile(r"alle akzeptieren|accept all|alles accepteren|akzeptieren", re.I)).first.click(timeout=4000)
                page.wait_for_timeout(1000)
            except Exception:  # noqa: BLE001
                pass
            voor = page.url
            try:
                page.get_by_text(linktekst, exact=True).first.click(timeout=10000)
                page.wait_for_timeout(2500)
                try:
                    page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:  # noqa: BLE001
                    pass
            except Exception:  # noqa: BLE001
                pass
            if page.url == voor:  # de klik deed niets: open het adres van de link zelf
                try:
                    href = page.evaluate("(t) => { const a = Array.from(document.querySelectorAll('a')).find(x => (x.innerText || '').trim() === t); return a ? a.href : ''; }", linktekst)
                    if href and href.split("#")[0] != voor.split("#")[0]:
                        page.goto(href, wait_until="domcontentloaded", timeout=45000)
                        page.wait_for_timeout(2500)
                        try:
                            page.wait_for_load_state("networkidle", timeout=15000)
                        except Exception:  # noqa: BLE001
                            pass
                except Exception:  # noqa: BLE001
                    pass
            for _ in range(3):
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1200)
            tekst = page.inner_text("body")
            LAATSTE["tekst"] = "ADRES: " + pagina + " (na klik op " + linktekst + ")\n\n" + tekst + _net_tekst(page, log, pagina)
            return tekst
        finally:
            browser.close()


def mooie_naam(tekst):
    """'BAYER 04 VS. VFB STUTTGART' -> 'VfB Stuttgart'-achtige schrijfwijze."""
    uit = []
    for w in tekst.strip().split():
        laag = w.lower()
        if laag in SPECIAAL:
            uit.append(SPECIAAL[laag])
        elif w.upper() in ZELF_HOOFDLETTERS:
            uit.append(w.upper())
        else:
            uit.append(w[:1].upper() + w[1:].lower())
    return " ".join(uit)


def naar_nl(d, zone):
    return d.replace(tzinfo=zone).astimezone(NL)


def tekst_fmt(d, alleen_datum=False):
    return d.strftime("%Y-%m-%d" if alleen_datum else "%Y-%m-%dT%H:%M")


def jaar_voor(dag, maand, uur, minuut, aftrap, zone):
    """Kies het jaar waarin een verkoopmoment voor de aftrap valt."""
    for jaar in (aftrap.year, aftrap.year - 1):
        try:
            d = datetime(jaar, maand, dag, uur, minuut, tzinfo=zone).astimezone(NL)
        except ValueError:
            continue
        if d <= aftrap:
            return d
    return None


def klok(tekst):
    """'8:45 pm' / '9 pm' / '12 am' -> (uur, minuut) in 24 uur. '12 am' lezen we als 12:00 (zie opmerking in dortmund.py)."""
    m = re.match(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", tekst.strip(), re.I)
    uur, minuut, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3).lower()
    if ap == "pm" and uur != 12:
        uur += 12
    return uur, minuut


MAANDEN_NL = {"jan": 1, "feb": 2, "mrt": 3, "maa": 3, "apr": 4, "mei": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "okt": 10, "nov": 11, "dec": 12}
MAANDEN_DE = {"jan": 1, "feb": 2, "mär": 3, "mar": 3, "apr": 4, "mai": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "okt": 10, "nov": 11, "dez": 12}
MAANDEN_DE_LANG = {"januar": 1, "februar": 2, "märz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8, "september": 9,
                   "oktober": 10, "november": 11, "dezember": 12}
MAANDEN_NL_LANG = {"januari": 1, "februari": 2, "maart": 3, "april": 4, "mei": 5, "juni": 6, "juli": 7, "augustus": 8, "september": 9,
                   "oktober": 10, "november": 11, "december": 12}


def adres_uit_lijst(naam, standaard):
    """Het adres van een club staat in scripts/verken_lijst.txt; dat is het exacte adres dat jij hebt ingevuld."""
    from pathlib import Path

    pad = Path(__file__).resolve().parent.parent / "verken_lijst.txt"
    if pad.exists():
        for regel in pad.read_text(encoding="utf-8").splitlines():
            n, _, a = regel.partition("|")
            if n.strip().lower() == naam.lower() and a.strip():
                return a.strip()
    return standaard


def jaar_voor_dag(dag, maand, uur=0, minuut=0, zone=NL, terug=45):
    """Datums op clubsites hebben geen jaar: kies het jaar waarbij de datum niet langer dan 'terug' dagen geleden is."""
    nu = datetime.now(zone)
    for jaar in (nu.year, nu.year + 1):
        try:
            d = datetime(jaar, maand, dag, uur, minuut, tzinfo=zone)
        except ValueError:
            continue
        if (nu - d).days <= terug:
            return d.astimezone(NL)
    return None


def haal_paginas(startpagina, link_patroon, maximum=20, testmap="", tekst_patroon=None, tekst_basis=""):
    """Lees een overzichtspagina en daarna de pagina's waar die naar linkt (adres met 'link_patroon').

    Geeft een lijst (adres, tekst). Met testmap lezen we alle *.txt-bestanden uit die map in plaats van de site."""
    if testmap:
        import glob
        return [(b, open(b, encoding="utf-8").read()) for b in sorted(glob.glob(os.path.join(testmap, "*.txt")))]
    import re as _re
    from playwright.sync_api import sync_playwright

    uit = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(locale="en-GB")
            log = _volg(page)
            bodies = []

            def bij_antwoord(r):  # sommige sites laden hun nieuwslijst via een achtergrondverzoek (JSON) en tonen geen gewone links
                try:
                    if tekst_patroon and r.request.resource_type in ("xhr", "fetch") and r.status == 200:
                        bodies.append(r.text()[:3_000_000])
                except Exception:  # noqa: BLE001
                    pass

            page.on("response", bij_antwoord)
            page.goto(startpagina, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:  # noqa: BLE001
                pass
            for _ in range(3):
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(1200)
            hrefs = page.evaluate("() => Array.from(document.querySelectorAll('a[href]')).map(a => a.href)")
            if tekst_patroon:
                bronnen = [b.replace("\\/", "/") for b in bodies]
                try:
                    bronnen.append(page.content())
                except Exception:  # noqa: BLE001
                    pass
                for b in bronnen:
                    for m in _re.finditer(tekst_patroon, b):
                        hrefs.append(m.group(0) if m.group(0).startswith("http") else tekst_basis + m.group(0).lstrip("/"))
            delen = _re.compile(r"^https?://(?:[a-z0-9-]+\.)*(?:wa\.me|whatsapp\.com|twitter\.com|x\.com|facebook\.com|linkedin\.com|t\.me|pinterest\.com)/", _re.I)  # deellinks bevatten het artikeladres als tekst
            doelen = list(dict.fromkeys(h.split("#")[0] for h in hrefs if _re.search(link_patroon, h) and not delen.match(h)))[:maximum]
            LAATSTE["links"] = {"start": startpagina, "patroon": link_patroon, "aantal": len(hrefs), "alle": list(dict.fromkeys(hrefs))[:120],
                                "net": _net_tekst(page, log, startpagina)}
            if _re.search(link_patroon, startpagina) and startpagina.split("#")[0] not in doelen:
                doelen.insert(0, startpagina.split("#")[0])  # de startpagina is zelf een artikel
            for doel in doelen:
                try:
                    page.goto(doel, wait_until="domcontentloaded", timeout=45000)
                    try:
                        page.wait_for_load_state("networkidle", timeout=10000)
                    except Exception:  # noqa: BLE001
                        pass
                    page.wait_for_timeout(1500)
                    uit.append((doel, page.inner_text("body")))
                except Exception:  # noqa: BLE001
                    continue
        finally:
            browser.close()
    LAATSTE["artikelen"] = [(a, x[:12000]) for a, x in uit[:2]]  # voor het diagnosebestand als er geen wedstrijd uit komt
    return uit


def haal_json(pagina, woord, testbestand=""):
    """Open de pagina en geef alle JSON-antwoorden (als tekst) die 'woord' bevatten. Met testbestand lezen we dat bestand."""
    if testbestand:
        return [open(testbestand, encoding="utf-8").read()]
    from playwright.sync_api import sync_playwright

    gevonden = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(locale="en-GB")

            def bij_antwoord(r):
                try:
                    if r.request.resource_type in ("xhr", "fetch") and r.status == 200 and "json" in r.headers.get("content-type", ""):
                        tekst = r.text()
                        if woord in tekst:
                            gevonden.append(tekst)
                except Exception:  # noqa: BLE001
                    pass

            page.on("response", bij_antwoord)
            page.goto(pagina, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:  # noqa: BLE001
                pass
            page.wait_for_timeout(4000)
        finally:
            browser.close()
    return gevonden
