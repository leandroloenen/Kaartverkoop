"""Stuurt een testmelding naar iedereen die zich heeft aangemeld voor alle nieuwe verkoopmomenten van een club."""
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
    m = {"club": club, "naam": data["CLUBS"][club]["naam"], "tegen": "Testwedstrijd", "comp": "Test", "aftrap": "2099-01-01T15:00", "nu": False,
         "fases": [["vrij", "2098-12-01T10:00", "Dit is een testmelding"]]}
    ev = meldingen.bouw_event(m, site["basis_url"].rstrip("/"), data.get("GROEPEN", {}))
    print(json.dumps(meldingen.post(os.environ["MELDINGEN_URL"], os.environ["MELDINGEN_SLEUTEL"], [ev]), ensure_ascii=False))


if __name__ == "__main__":
    main()
