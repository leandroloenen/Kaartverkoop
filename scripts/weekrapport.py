"""Weekrapport over de gezondheid van de dagelijkse update.

Wordt elke maandag door GitHub (Actions > Weekrapport) gedraaid en als 'issue' op GitHub gezet, zodat je er een mail van krijgt.
Het leest alleen bestanden uit deze repository: data.json en scripts/gezondheid.json (dat de dagelijkse update bijhoudt).
"""
import datetime
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
vandaag = datetime.date.today()


def laad(pad, standaard):
    try:
        return json.loads(Path(pad).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return standaard


data = laad(ROOT / "data.json", {"CLUBS": {}, "WEDSTRIJDEN": []})
gez = laad(ROOT / "scripts" / "gezondheid.json", {})
clubs = data.get("CLUBS", {})
naam = lambda k: clubs.get(k, {}).get("naam", k)  # noqa: E731
regels = [f"# Weekrapport Football Ticket Scout – {vandaag.isoformat()}", ""]
punten = 0

# 1. clubs die niets opleveren, terwijl ze normaal wel een lijst hebben
stil, fout, bericht_clubs = [], [], []
for k, g in sorted(gez.items()):
    lijstclub = g.get("max_n", 0) >= 4  # clubs die ooit minstens 4 wedstrijden tegelijk gaven, horen een lijst te hebben
    if g.get("fouten_op_rij", 0) >= 2:
        fout.append(f"- **{naam(k)}**: {g['fouten_op_rij']} keer op rij mislukt. {g.get('laatste_fout', '')}")
    elif lijstclub and g.get("leeg_op_rij", 0) >= 3:
        stil.append(f"- **{naam(k)}**: al {g['leeg_op_rij']} dagen niets gevonden (laatst goed: {g.get('laatste_ok') or 'nooit'}). "
                    f"Kijk in `scripts/diagnose/{k}.txt` of de clubpagina is veranderd.")
    elif not lijstclub and g.get("leeg_op_rij", 0) >= 1:
        bericht_clubs.append(naam(k))
if fout:
    punten += 1
    regels += ["## Clubs waar het ophalen mislukt", *fout, ""]
if stil:
    punten += 1
    regels += ["## Clubs die niets meer opleveren", *stil, ""]

# 2. uitverkocht
uitverkocht = [w for w in data["WEDSTRIJDEN"] if w["aftrap"][:10] >= vandaag.isoformat() and str(w.get("noot", "")).startswith("Uitverkocht")]
if uitverkocht:
    regels += ["## Wedstrijden die als uitverkocht staan (controleer een paar op de clubsite)"]
    for w in sorted(uitverkocht, key=lambda x: x["aftrap"])[:20]:
        bron = f" – [bron]({w['bron']})" if str(w.get("bron", "")).startswith("http") else ""
        regels.append(f"- {naam(w['club'])} – {w['tegen']} ({w['aftrap'][:10]}){bron}")
    regels.append("")

# 3. wedstrijden binnen 14 dagen zonder verkoopinfo van een club met eigen lezer
grens = (vandaag + datetime.timedelta(days=14)).isoformat()
zonder = [w for w in data["WEDSTRIJDEN"] if vandaag.isoformat() <= w["aftrap"][:10] <= grens and w.get("auto") and not w.get("fases") and not w.get("nu")]
if len(zonder) >= 8:
    regels += [f"## Ter info: wedstrijden binnen 14 dagen zonder verkoopinfo ({len(zonder)})", "Dat is meestal normaal (de club meldt het nog niet). Alleen opletten als één club er opvallend veel heeft:"]
    teller = {}
    for w in zonder:
        teller[naam(w["club"])] = teller.get(naam(w["club"]), 0) + 1
    regels += [f"- {n}: {a}" for n, a in sorted(teller.items(), key=lambda x: -x[1])[:10]] + [""]

# 4. samenvatting
alle = [w for w in data["WEDSTRIJDEN"] if w["aftrap"][:10] >= vandaag.isoformat()]
met_info = [w for w in alle if w.get("fases") or w.get("nu")]
regels += ["## Cijfers", f"- Komende wedstrijden in het overzicht: {len(alle)}, waarvan met verkoopinfo: {len(met_info)}",
           f"- Clubs op de site: {len(clubs)}", f"- Laatste dataverversing: {data.get('bijgewerkt', 'onbekend')}"]
if bericht_clubs:
    regels += [f"- Clubs zonder actueel kaartverkoopbericht (normaal, geen actie nodig): {len(bericht_clubs)}"]
regels.append("")
regels.insert(2, "**Alles ziet er goed uit: geen actie nodig.**\n" if not punten else f"**Aandachtspunten: {punten}.** Zie hieronder.\n")
print("\n".join(regels))
