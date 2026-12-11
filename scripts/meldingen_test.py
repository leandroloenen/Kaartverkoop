"""Stuurt twee testmeldingen ('verkoopmoment bekend' en 'kaartverkoop begonnen') naar iedereen die zich voor ALLE wedstrijden van een club heeft aangemeld."""
import datetime
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meldingen  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main():
    club = os.environ.get("TEST_CLUB", "").strip()
    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    site = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
    if club not in data["CLUBS"]:
        sys.exit("Onbekende club. Gebruik de sleutel uit data.json, bijvoorbeeld ajax.")
    nu = datetime.datetime.now()
    dag = f"2099-{nu.month:02d}-{(nu.day % 27) + 1:02d}"  # elke dag een andere testdatum, anders zegt de Worker 'al gemeld'
    evs = []
    for soort, fases in (("bekend", [["vrij", "2098-12-01T10:00", "Dit is een testmelding"]]), ("open", [])):
        m = {"club": club, "naam": data["CLUBS"][club]["naam"], "tegen": "Testwedstrijd " + soort, "comp": "Test", "aftrap": dag + "T15:00",
             "nu": soort == "open", "fases": fases, "soort": soort, "noot": "Dit is een test."}
        evs.append(meldingen.bouw_event(m, site["basis_url"].rstrip("/"), data.get("GROEPEN", {})))
    print(json.dumps(meldingen.post(os.environ["MELDINGEN_URL"], os.environ["MELDINGEN_SLEUTEL"], evs), ensure_ascii=False))

if __name__ == "__main__":
    main()
