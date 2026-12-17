"""Verstuurt de e-mailmeldingen 'verkoopmoment bekend'.

update.py schrijft de wedstrijden waarvan het verkoopmoment sinds gisteren bekend is naar een bestand
(MELDINGEN_UIT). Dit programma maakt er Nederlandse en Engelse teksten van en geeft ze aan de Worker
(MELDINGEN_URL), die de mails naar de aanmelders stuurt. Zonder instellingen doet het niets.
"""
import datetime
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vertaal  # noqa: E402
from bouw_site import DAGEN, MAANDEN, slug  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def fmt(iso, taal):
    d = datetime.datetime.fromisoformat(iso if len(iso) > 10 else iso + "T00:00")
    uit = f"{DAGEN[taal][d.weekday()]} {d.day} {MAANDEN[taal][d.month - 1]} {d.year}"
    if len(iso) > 10:
        uit += f" {'at' if taal == 'en' else 'om'} {d:%H:%M} {'(Dutch time)' if taal == 'en' else '(Nederlandse tijd)'}"
    return uit


def bouw_event(m, basis, groepen):
    dag = m["aftrap"][:10]
    nu = datetime.datetime.now().isoformat(timespec="minutes")
    fases = []
    for f in sorted(m.get("fases", []), key=lambda x: x[1]):
        label = f[2] if len(f) > 2 else groepen.get(f[0], {}).get("l", f[0])
        voorbij = f[1] < nu
        fases.append({"nl": label, "en": vertaal.vertaal(label),
                      "datum_nl": fmt(f[1], "nl") + (" (al gestart)" if voorbij else ""),
                      "datum_en": fmt(f[1], "en") + (" (already started)" if voorbij else "")})
    if not fases and m.get("nu"):
        fases.append({"nl": "Kaartverkoop", "en": "Ticket sale", "datum_nl": "nu open", "datum_en": "open now"})
    wed_slug = f"{slug(m['naam'])}-{slug(m['tegen'])}-{dag}"
    pad = f"wedstrijd/{wed_slug}/"  # elke komende thuiswedstrijd heeft een eigen pagina
    noot = (m.get("noot") or "").strip()
    return {"club": m["club"], "naam": m["naam"], "tegen": m["tegen"], "aftrap": m["aftrap"],
            "soort": m.get("soort", "bekend"), "noot_nl": noot, "noot_en": vertaal.vertaal(noot) if noot else "",
            "aftrap_nl": fmt(m["aftrap"], "nl"), "aftrap_en": fmt(m["aftrap"], "en"),
            "url": f"{basis}/{pad}", "url_en": f"{basis}/en/{pad}", "fases": fases}


def post(url, sleutel, events):
    req = urllib.request.Request(url.rstrip("/") + "/melden", data=json.dumps({"events": events}).encode("utf-8"),
                                 headers={"Authorization": "Bearer " + sleutel, "Content-Type": "application/json",
                                          "User-Agent": "FootballTicketScout-update/1.0 (+https://footballticketscout.com)"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    pad = os.environ.get("MELDINGEN_UIT")
    url = os.environ.get("MELDINGEN_URL", "").strip().strip("\"'").strip()
    if url and not url.startswith(("http://", "https://")):
        url = "https://" + url  # het geheim in GitHub mag ook zonder https:// zijn ingevuld
    sleutel = os.environ.get("MELDINGEN_SLEUTEL", "").strip()
    if not (pad and url and sleutel):
        print("[meldingen] niet ingesteld; overgeslagen")
        return
    if not Path(pad).exists():
        print("[meldingen] geen bestand met nieuwe verkoopmomenten; niets te doen")
        return
    lijst = json.loads(Path(pad).read_text(encoding="utf-8"))
    if not lijst:
        print("[meldingen] geen nieuwe verkoopmomenten vandaag")
        return
    site = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    basis = site["basis_url"].rstrip("/")
    events = [bouw_event(m, basis, data.get("GROEPEN", {})) for m in lijst]
    for i in range(0, len(events), 6):  # de Worker verwerkt er per keer maximaal een paar
        for poging in (1, 2):
            try:
                uit = post(url, sleutel, events[i:i + 6])
                for r in uit.get("uit", []):
                    print(f"[meldingen] {r['club']} {r['dag']} ({r.get('soort', 'bekend')}): "
                          + (f"{r['verzonden']} mail(s) verstuurd" if "verzonden" in r else r.get("overgeslagen") or ("MISLUKT: " + str(r.get("fout")))))
                break
            except Exception as fout:  # noqa: BLE001
                print(f"[meldingen] WAARSCHUWING: versturen mislukt, poging {poging} ({str(fout)[:150]})")


if __name__ == "__main__":
    main()
