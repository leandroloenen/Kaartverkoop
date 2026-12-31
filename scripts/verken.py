"""Dagelijkse update van data.json.

Elke club heeft een eigen 'verzamelaar' in scripts/clubs/. Dit programma draait ze allemaal, voegt de
resultaten samen met wat er al in data.json staat en schrijft het bestand alleen terug als er iets
veranderd is.

Regels:
- Handmatig ingevoerde wedstrijden (zonder "auto": true) met een aftrap-TIJD blijven altijd ongemoeid.
  Dezelfde wedstrijd (zelfde club, zelfde dag) wordt dan niet nogmaals automatisch toegevoegd.
- Handmatige invoer met alleen een datum (zonder tijd) is minder nauwkeurig: die wordt vervangen door de
  automatische versie, of verwijderd als de club de wedstrijd niet meer noemt.
- Automatisch toegevoegde wedstrijden ("auto": true) worden elke dag vervangen door de nieuwste versie,
  maar verkoopfases uit eerdere dagen blijven bewaard (sommige shops tonen steeds maar één fase).
- Faalt een verzamelaar of geeft hij (bijna) niets terug, dan blijven de oude gegevens van die club staan.
"""
import datetime
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clubs  # noqa: E402
import fixtures  # noqa: E402
from clubs import tekst as _tekst  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data.json"
HISTORIE = Path(__file__).resolve().parent.parent / "historie.json"


def zonder_accenten(tekst):
    return "".join(c for c in unicodedata.normalize("NFD", tekst) if unicodedata.category(c) != "Mn").lower()


# Eén schrijfwijze per club, ook als clubs elkaar anders noemen ("PSV Eindhoven", "sc Cambuur", "N.e.c.").
NAAM_GELIJK = {"psv eindhoven": "PSV", "n.e.c.": "N.E.C.", "nec": "N.E.C.", "nec nijmegen": "N.E.C.", "n.e.c. nijmegen": "N.E.C.",
               "sc cambuur": "SC Cambuur", "cambuur": "SC Cambuur", "leipzig": "RB Leipzig", "rb leipzig": "RB Leipzig",
               "afc ajax": "Ajax", "az alkmaar": "AZ", "sc heerenveen": "SC Heerenveen", "heerenveen": "SC Heerenveen",
               "fc utrecht": "FC Utrecht", "fc twente": "FC Twente", "fc groningen": "FC Groningen",
               "borussia m'gladbach": "Borussia Mönchengladbach", "sc freiburg": "SC Freiburg", "sc telstar": "Telstar"}


def gelijke_naam(naam):
    return NAAM_GELIJK.get(zonder_accenten(naam).strip(), naam)


def sleutel(w):
    return (w["club"], zonder_accenten(w["tegen"]), w["aftrap"][:10])


def dag(w):
    return (w["club"], w["aftrap"][:10])


def voeg_fases_samen(oud, nieuw):
    """Behoud fases uit eerdere runs; een fase met dezelfde groep en naam wordt vervangen."""
    def naam_van(f):
        return f[2] if len(f) > 2 else ""

    def zelfde_fase(a, b):
        """Dezelfde fase als de groep en de dag gelijk zijn en de ene naam in de andere zit (de club of ons label is aangepast)."""
        return a[0] == b[0] and a[1][:10] == b[1][:10] and (naam_van(a) in naam_van(b) or naam_van(b) in naam_van(a))

    # Fases met het oude label 'doelgroep onbekend' hadden soms een verkeerde datum: de huidige run vervangt ze.
    def ruwe_tekst(f):
        """Oude fases waarvan het label de ruwe knoptekst is ('Verkoop start 28/10, 11:00 uur', '22-12-2026 | 9.00 uur')."""
        return bool(re.search(r"\d{1,2}[-/.]\d{1,2}[-/.,\s]|^(Verkoop start|Vanaf)", naam_van(f)))

    behouden = [f for f in oud["fases"] if not any(zelfde_fase(f, n) for n in nieuw["fases"])
                and "doelgroep onbekend" not in naam_van(f) and not ruwe_tekst(f)
                and not ("niet vermeld" in naam_van(f) and any(n[1][:10] == f[1][:10] for n in nieuw["fases"]))]
    per_fase = {(f[0], naam_van(f)): f for f in behouden}
    for f in nieuw["fases"]:
        per_fase[(f[0], naam_van(f))] = f
    return sorted(per_fase.values(), key=lambda f: f[1])


def bereken_schatting(wedstrijden):
    """Hoeveel dagen voor de wedstrijd ging de verkoop open (volgens onze eigen waarnemingen)? Per club."""
    per_club = {}
    for w in wedstrijden:
        if w.get("auto") and w.get("eerst_nu"):
            dagen = (datetime.date.fromisoformat(w["aftrap"][:10]) - datetime.date.fromisoformat(w["eerst_nu"])).days
            if dagen >= 0:
                per_club.setdefault(w["club"], []).append(dagen)
    uit = {}
    for club, lijst in per_club.items():
        lijst.sort()
        uit[club] = {"n": len(lijst), "mediaan": lijst[len(lijst) // 2], "min": lijst[0], "max": lijst[-1]}
    return uit


def werk_historie_bij(wedstrijden):
    """Bewaar elke wedstrijd waarvan we verkoopfases zagen, ook als die later uit de lijst verdwijnt.
    Daaruit rekent bouw_site.py statistieken uit (hoeveel dagen vooraf, welke doelgroepen, vrije verkoop of niet)."""
    try:
        oud = json.loads(HISTORIE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        oud = {}
    nieuw = dict(oud)
    vandaag = datetime.date.today().isoformat()
    for w in wedstrijden:
        if not w.get("fases") and not w.get("nu"):
            continue
        sleutel = f'{w["club"]}|{w["aftrap"][:10]}|{w["tegen"]}'
        rec = oud.get(sleutel, {})
        fases = {(f[0], f[1]): f for f in rec.get("fases", [])}  # oude fases blijven staan, ook als de club ze van de site haalt
        for f in w.get("fases", []):
            fases[(f[0], f[1])] = f
        nieuw[sleutel] = {"club": w["club"], "tegen": w["tegen"], "comp": w.get("comp", ""), "aftrap": w["aftrap"],
                          "fases": sorted(fases.values(), key=lambda f: f[1]),
                          "eerst_gezien": rec.get("eerst_gezien", vandaag), "eerst_nu": w.get("eerst_nu") or rec.get("eerst_nu")}
    if nieuw != oud:
        HISTORIE.write_text(json.dumps(nieuw, ensure_ascii=False, sort_keys=True, indent=0), encoding="utf-8")
        print(f"historie.json bijgewerkt ({len(nieuw)} wedstrijden in het archief)")


DIAGNOSE = Path(__file__).resolve().parent / "diagnose"
GEZOND = Path(__file__).resolve().parent / "gezondheid.json"


def noteer_gezondheid(gez, club, uitkomst, aantal=0, fout=""):
    """Houd per club bij of het ophalen lukt; scripts/weekrapport.py maakt daar elke week een overzicht van."""
    g = gez.setdefault(club, {"laatste_ok": "", "n": 0, "max_n": 0, "leeg_op_rij": 0, "fouten_op_rij": 0, "laatste_fout": ""})
    if uitkomst == "ok":
        g.update(laatste_ok=datetime.date.today().isoformat(), n=aantal, leeg_op_rij=0, fouten_op_rij=0, laatste_fout="")
        g["max_n"] = max(g.get("max_n", 0), aantal)
    elif uitkomst == "leeg":
        g.update(n=0, leeg_op_rij=g.get("leeg_op_rij", 0) + 1)
    else:
        g.update(fouten_op_rij=g.get("fouten_op_rij", 0) + 1, laatste_fout=fout[:200])


def bewaar_diagnose(club):
    """Bewaar de tekst die we net van de clubpagina lazen, zodat we kunnen zien waarom er niets (of te weinig) uit kwam."""
    if _tekst.LAATSTE.get("links"):  # lezers die via een overzichtspagina naar berichten zoeken: bewaar wat er op de overzichtspagina stond
        _tekst.bewaar_overzicht(club)
    if _tekst.LAATSTE.get("artikelen"):
        _tekst.bewaar_detail(f"{club}-bericht", "\n\n=====\n\n".join(f"ADRES: {a}\n\n{x}" for a, x in _tekst.LAATSTE["artikelen"]))
    tekst = _tekst.LAATSTE.get("tekst", "")
    if not tekst:
        return
    try:
        DIAGNOSE.mkdir(exist_ok=True)
        (DIAGNOSE / f"{club}.txt").write_text(tekst[:30000], encoding="utf-8")
    except OSError:
        pass


def heeft_verkoop(w):
    return bool(w.get("fases")) or bool(w.get("nu"))


def _verkoopstatus(w, nu_iso):
    """None (geen verkoopinfo), 'bekend' (verkoopmoment in de toekomst) of 'open' (nu te koop of een fase is gestart)."""
    if w.get("nu") or any(f[1] <= nu_iso for f in w.get("fases", [])):
        return "open"
    return "bekend" if w.get("fases") else None


def _vroeger_zoeken(oud, w):
    """Dezelfde wedstrijd in de vorige data: eerst op club + dag, anders zelfde tegenstander binnen 1 dag (de datum schuift soms)."""
    exact = next((x for x in oud if x["club"] == w["club"] and x["aftrap"][:10] == w["aftrap"][:10]), None)
    if exact:
        return exact
    d = datetime.date.fromisoformat(w["aftrap"][:10])
    for x in oud:
        if x["club"] == w["club"] and zonder_accenten(x["tegen"]) == zonder_accenten(w["tegen"]) \
                and abs((datetime.date.fromisoformat(x["aftrap"][:10]) - d).days) <= 1:
            return x
    return None


def zoek_meldingen(oud, nieuw, clubs):
    """Wedstrijden waarvoor een mail moet:
    - soort 'bekend': er is nu een verkoopmoment in de toekomst, en gisteren was er nog niets;
    - soort 'open': de kaartverkoop is net begonnen (ook als er nooit een datum bekend was), of een fase is de afgelopen 2 dagen gestart.
    De Worker onthoudt per wedstrijd en soort wat al gemeld is, dus dubbel versturen kan niet."""
    nu = datetime.datetime.now(_tekst.NL)
    nu_iso = nu.strftime("%Y-%m-%dT%H:%M")
    grens_iso = (nu - datetime.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
    vandaag = nu.date().isoformat()
    uit = []
    for w in nieuw:
        if w["aftrap"][:10] < vandaag or w["club"] not in clubs:
            continue
        status = _verkoopstatus(w, nu_iso)
        if status is None:
            continue
        o = _vroeger_zoeken(oud, w)
        vroeger = _verkoopstatus(o, nu_iso) if o else None
        soort = None
        if status == "bekend" and vroeger is None:
            soort = "bekend"
        elif status == "open":
            net_gestart = any(grens_iso <= f[1] <= nu_iso for f in w.get("fases", []))
            if vroeger is None or (not (o or {}).get("nu") and w.get("nu")) or net_gestart:
                soort = "open"
        if soort:
            uit.append({"club": w["club"], "naam": clubs[w["club"]]["naam"], "tegen": w["tegen"], "comp": w.get("comp", ""),
                        "aftrap": w["aftrap"], "nu": bool(w.get("nu")), "fases": w.get("fases", []), "soort": soort,
                        "noot": w.get("noot", "")})
    return uit


def verrijk_wedstrijdlijst(wedstrijden):
    """Rijen uit de wedstrijdlijst ('Verkoopinfo volgt') krijgen verkoopinfo als de club die in een nieuwsbericht heeft staan."""
    from clubs import tekstclubs4, tekstclubs5, tekstclubs10, manutd
    for naam, functie in (("chelsea", tekstclubs4.verrijk_chelsea), ("manutd", manutd.verrijk_manutd), ("ajax", tekstclubs10.verrijk_ajax)):
        rijen = [w for w in wedstrijden if w["club"] == naam and w.get("fx")]
        if not rijen:
            continue
        try:
            functie(rijen)
        except Exception as fout:  # noqa: BLE001
            print(f"[{naam}] WAARSCHUWING: nieuwsbericht bij wedstrijdlijst niet gelezen ({str(fout).splitlines()[0][:100]})")
            continue
        for w in rijen:
            if not w.get("info", True):
                print(f"[{naam}] verkoopinfo uit nieuwsbericht bij wedstrijdlijst: {w['tegen']} {w['aftrap'][:10]}")
    try:   # Forest: een bericht dat de datum niet noemt ('in January'): koppelen via de tegenstander
        tekstclubs5.verrijk_forest(wedstrijden)
    except Exception as fout:  # noqa: BLE001
        print(f"[forest] WAARSCHUWING: bericht zonder datum niet verwerkt ({str(fout).splitlines()[0][:100]})")
    try:   # Italiaanse clubs: de fases staan in een Italiaans nieuwsbericht
        from clubs import italie
        italie.verrijk_italie(wedstrijden)
    except Exception as fout:  # noqa: BLE001
        print(f"[italie] WAARSCHUWING: Italiaanse nieuwsberichten niet verwerkt ({str(fout).splitlines()[0][:100]})")
    try:   # Duitse clubs (Köln, Frankfurt, Leipzig, Schalke): fases uit een Duits nieuwsbericht
        from clubs import duits
        duits.verrijk_duits(wedstrijden)
    except Exception as fout:  # noqa: BLE001
        print(f"[duits] WAARSCHUWING: Duitse nieuwsberichten niet verwerkt ({str(fout).splitlines()[0][:100]})")
    try:   # Spaanse clubs (Osasuna, Celta, Elche, Valencia, Espanyol): fases uit een bericht op de clubsite
        from clubs import spaans
        spaans.verrijk_spaans(wedstrijden)
    except Exception as fout:  # noqa: BLE001
        print(f"[spaans] WAARSCHUWING: Spaanse nieuwsberichten niet verwerkt ({str(fout).splitlines()[0][:100]})")
    try:   # Franse clubs (Lille, Monaco): fases en voorwaarden uit een nieuwsbericht
        from clubs import frankrijk
        frankrijk.verrijk_frankrijk(wedstrijden)
    except Exception as fout:  # noqa: BLE001
        print(f"[frankrijk] WAARSCHUWING: Franse nieuwsberichten niet verwerkt ({str(fout).splitlines()[0][:100]})")
    from clubs import controle   # controle achteraf: staat er een artikel terwijl de wedstrijd 'Verkoopinfo volgt' toont?
    controle.meld(wedstrijden)
    from clubs import tekst as _tekst
    _tekst.nuttig_afronden()   # onthoud de artikelen waaruit verkoopinfo kwam (ook als de club ze later van de nieuwspagina haalt)


def corrigeer_beker(wedstrijden, rijen):
    """Sommige clubsites noemen een bekerwedstrijd tegen een Engelse club ook 'Premier League'. Staat dezelfde tegenstander
    in de officiele Premier League-lijst op een andere dag, dan is deze wedstrijd een bekerwedstrijd."""
    def datum(w):
        return datetime.date.fromisoformat(w["aftrap"][:10])

    pl = [(w["club"], zonder_accenten(gelijke_naam(w["tegen"])), datum(w)) for w in rijen if w.get("comp") == "Premier League"]
    for w in wedstrijden:
        if w.get("comp") != "Premier League" or w.get("fx"):
            continue
        dagen = [d for c, tg, d in pl if c == w["club"] and tg == zonder_accenten(gelijke_naam(w["tegen"]))]
        if dagen and all(abs((d - datum(w)).days) > 1 for d in dagen):
            w["comp"] = "FA Cup" if datum(w).weekday() >= 5 else "EFL Cup"
            print(f"[{w['club']}] competitie aangepast naar {w['comp']}: {w['tegen']} op {w['aftrap'][:10]} (de Premier League-lijst heeft deze tegenstander op een andere dag)")


def ontdubbel(wedstrijden):
    """Dezelfde wedstrijd (club, dag, tegenstander) twee keer in de lijst? Houd de rij met de meeste fases en meld het."""
    uit, gezien = [], {}
    for w in wedstrijden:
        k = (w["club"], w["aftrap"][:10], re.sub(r"[^a-z0-9]+", " ", zonder_accenten(w["tegen"])).strip())
        if k not in gezien:
            gezien[k] = len(uit)
            uit.append(w)
            continue
        i = gezien[k]
        if len(w.get("fases") or []) > len(uit[i].get("fases") or []):
            uit[i] = w
        print(f"[{w['club']}] DUBBELE RIJ verwijderd: {w['tegen']!r} {w['aftrap'][:16]}")
    return uit


def voeg_fixtures_toe(data, wedstrijden):
    """Vul de agenda aan met thuiswedstrijden uit football-data.org waar nog geen verkoopinfo van is."""
    for k, c in fixtures.EXTRA_CLUBS.items():  # clubs zonder werkende ticketsite-lezer
        data["CLUBS"].setdefault(k, dict(c))
    rijen, gezien = fixtures.haal_fixtures(data["CLUBS"], _tekst.NL)
    if not rijen:
        # geen token of niets gekregen: houd de vorige lijst vast, anders verdwijnt alles bij een storing
        return wedstrijden + [w for w in json.loads(json.dumps(data["WEDSTRIJDEN"])) if w.get("fx")]
    corrigeer_beker(wedstrijden, rijen)
    bezet = {dag(w) for w in wedstrijden}
    nieuw = []
    for w in rijen:
        w["tegen"] = gelijke_naam(w["tegen"])
        if dag(w) in bezet:
            continue
        # zelfde wedstrijd met verkoopinfo op een andere dag (bv. door tijdzone)? dan niet dubbel tonen
        buur = [x for x in wedstrijden if x["club"] == w["club"] and zonder_accenten(x["tegen"]) == zonder_accenten(w["tegen"])
                and abs((datetime.date.fromisoformat(x["aftrap"][:10]) - datetime.date.fromisoformat(w["aftrap"][:10])).days) <= 1]
        if buur:
            continue
        nieuw.append(w)
        bezet.add(dag(w))
    print(f"[football-data] {len(nieuw)} wedstrijden toegevoegd zonder verkoopinfo")
    ontbreekt = sorted(data["CLUBS"][k]["naam"] for k in data["CLUBS"] if k not in gezien)
    if ontbreekt:
        print("[football-data] clubs van onze site die niet in de API gevonden zijn: " + ", ".join(ontbreekt))
    return wedstrijden + nieuw


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    origineel = json.dumps(data, sort_keys=True)
    wedstrijden = [w for w in data["WEDSTRIJDEN"] if not w.get("fx")]  # wedstrijdlijst-rijen worden elke run opnieuw gemaakt
    try:
        gez = json.loads(GEZOND.read_text(encoding="utf-8")) if GEZOND.exists() else {}
    except (OSError, ValueError):
        gez = {}

    for module in clubs.ALLE:
        club = module.CLUB
        oud_auto = [w for w in wedstrijden if w.get("auto") and w["club"] == club]
        rest = [w for w in wedstrijden if not (w.get("auto") and w["club"] == club)]

        _tekst.LAATSTE["tekst"] = ""
        _tekst.LAATSTE["links"] = None
        _tekst.LAATSTE["artikelen"] = []
        try:
            nieuw = module.haal_op()
        except Exception as fout:  # noqa: BLE001
            bewaar_diagnose(club)
            noteer_gezondheid(gez, club, "fout", fout=str(fout).splitlines()[0] if str(fout) else type(fout).__name__)
            print(f"[{club}] WAARSCHUWING: ophalen mislukt ({str(fout).splitlines()[0][:150]}); oude gegevens blijven staan")
            continue
        if not nieuw:
            noteer_gezondheid(gez, club, "leeg")
            bewaar_diagnose(club)
            _gelezen = _tekst.LAATSTE.get("tekst", "").lower()
            if any(x in _gelezen for x in ("request is blocked", "ich bin kein roboter", "request id", "access denied", "not a bot", "waiting-room", "u bent in de wachtrij")):
                print(f"[{club}] WAARSCHUWING: de site blokkeert automatisch lezen of heeft een wachtrij (zie scripts/diagnose/{club}.txt); oude gegevens blijven staan")
            else:
                print(f"[{club}] WAARSCHUWING: geen wedstrijden gevonden; oude gegevens blijven staan")
            continue

        noteer_gezondheid(gez, club, "ok", len(nieuw))
        if any(str(w.get("noot", "")).startswith("Uitverkocht") for w in nieuw):
            bewaar_diagnose(club)  # ter controle: klopt het 'uitverkocht' dat we van de pagina lazen?
        handm = {dag(w): w for w in rest if w["club"] == club}
        toe, weg = [], []
        for w in nieuw:
            w["tegen"] = gelijke_naam(w["tegen"])
            w["auto"] = True
            m = handm.get(dag(w))
            if m is not None:
                if len(m["aftrap"]) == 10:  # handmatige invoer zonder tijd is minder nauwkeurig
                    print(f"[{club}] VERVANGT handmatige invoer zonder tijd: {w['tegen']} {w['aftrap'][:10]}")
                    weg.append(m)
                else:
                    print(f"[{club}] dubbel met handmatige invoer, overgeslagen: {w['tegen']} {w['aftrap'][:10]}")
                    continue
            toe.append(w)

        if getattr(module, "BEHOUD", False):  # clubs met nieuwsberichten: een bericht verdwijnt snel van de overzichtspagina, de wedstrijd blijft
            nu_k = {sleutel(w) for w in toe}
            negeer = {(n.lower(), d) for n, d in getattr(module, "NEGEER", ())}  # foutief gelezen wedstrijden die we niet willen behouden
            for w in oud_auto:
                if (w["tegen"].lower(), w["aftrap"][:10]) in negeer:
                    continue
                if sleutel(w) not in nu_k and w["aftrap"][:10] >= datetime.date.today().isoformat():
                    toe.append(w)

        vandaag_k = datetime.date.today().isoformat()
        oud_toekomst = [w for w in oud_auto if w["aftrap"][:10] >= vandaag_k]  # gespeelde wedstrijden tellen niet mee
        if len(oud_toekomst) >= 4 and len(toe) < len(oud_toekomst) / 2:
            # Waarschijnlijk las de pagina maar een deel (of is de opmaak veranderd). Wat we wel lazen werkt
            # we bij; de overige toekomstige wedstrijden houden we vast tot de pagina ze weer laat zien.
            bewaar_diagnose(club)
            print(f"[{club}] WAARSCHUWING: ineens veel minder wedstrijden ({len(toe)} i.p.v. {len(oud_toekomst)}); "
                  f"gevonden wedstrijden bijgewerkt, de rest van de oude gegevens blijft staan")
            nu_dagen = {dag(w) for w in toe}
            for w in oud_toekomst:
                if dag(w) not in nu_dagen:
                    toe.append(w)

        nieuwe_dagen = {dag(w) for w in toe}
        for k, m in handm.items():  # handmatige invoer zonder tijd die de club niet meer noemt
            if len(m["aftrap"]) == 10 and k not in nieuwe_dagen and m not in weg:
                print(f"[{club}] VERWIJDERT verouderde handmatige invoer zonder tijd: {m['tegen']} op {k[1]}")
                weg.append(m)
        rest = [x for x in rest if not any(x is z for z in weg)]

        if club not in data["CLUBS"]:  # nieuwe club: ook in de clublijst van de pagina zetten
            data["CLUBS"][club] = {"naam": getattr(module, "NAAM", club), "land": getattr(module, "LAND", "NL"),
                                   "mijn": "vrij", "url": getattr(module, "PAGINA", "")}
            print(f"[{club}] nieuwe club toegevoegd aan de clublijst")

        oud_k = {sleutel(w): w for w in oud_auto}
        nieuw_k = {sleutel(w): w for w in toe}
        vandaag = datetime.date.today().isoformat()
        for k, w in nieuw_k.items():  # wanneer zagen we een wedstrijd voor het eerst te koop? (niet bij de allereerste run)
            oud = oud_k.get(k)
            if oud and oud.get("eerst_nu"):
                w["eerst_nu"] = oud["eerst_nu"]
            elif w.get("nu") and oud_auto and (oud is None or not oud.get("nu")):
                w["eerst_nu"] = vandaag
        for k in nieuw_k.keys() & oud_k.keys():
            nieuw_k[k]["fases"] = voeg_fases_samen(oud_k[k], nieuw_k[k])
        for k in nieuw_k.keys() - oud_k.keys():
            print(f"[{club}] NIEUW: {k[1]} op {k[2]}")
        for k in oud_k.keys() - nieuw_k.keys():
            print(f"[{club}] VERWIJDERD: {k[1]} op {k[2]}")
        for k in nieuw_k.keys() & oud_k.keys():
            if nieuw_k[k] != oud_k[k]:
                print(f"[{club}] GEWIJZIGD: {k[1]} op {k[2]}")
        wedstrijden = rest + toe

    try:
        wedstrijden = voeg_fixtures_toe(data, wedstrijden)
        verrijk_wedstrijdlijst(wedstrijden)
        wedstrijden = ontdubbel(wedstrijden)
    except Exception as fout:  # noqa: BLE001
        print(f"[football-data] WAARSCHUWING: wedstrijdlijst mislukt ({str(fout).splitlines()[0][:150]}); oude lijst blijft staan")
        wedstrijden += [w for w in json.loads(origineel)["WEDSTRIJDEN"] if w.get("fx")]
    data["WEDSTRIJDEN"] = wedstrijden
    try:
        GEZOND.write_text(json.dumps(gez, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    except OSError:
        pass
    pad_uit = os.environ.get("MELDINGEN_UIT")
    if pad_uit:
        meldingen = zoek_meldingen(json.loads(origineel)["WEDSTRIJDEN"], wedstrijden, data["CLUBS"])
        Path(pad_uit).write_text(json.dumps(meldingen, ensure_ascii=False), encoding="utf-8")
        for m in meldingen:
            print(f"[meldingen] {'kaartverkoop is begonnen' if m['soort'] == 'open' else 'verkoopmoment nu bekend'}: {m['naam']} - {m['tegen']} op {m['aftrap'][:10]}")
    data["SCHATTING"] = bereken_schatting(wedstrijden)
    try:
        werk_historie_bij(wedstrijden)
    except Exception as fout:  # noqa: BLE001
        print(f"[historie] WAARSCHUWING: archief niet bijgewerkt ({str(fout).splitlines()[0][:150]})")
    if json.dumps(data, sort_keys=True) != origineel:
        data["bijgewerkt"] = datetime.date.today().isoformat()
        DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print("data.json bijgewerkt")
    else:
        print("Geen wijzigingen")


if __name__ == "__main__":
    main()
