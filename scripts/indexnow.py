"""Laat Bing (en daarmee ChatGPT, Copilot en andere zoekmachines die IndexNow gebruiken) weten welke pagina's nieuw of gewijzigd zijn.

Stuurt de pagina's waarvan 'lastmod' in sitemap.xml van vandaag is. Faalt dit, dan blijft de site gewoon staan.
De sleutel staat in scripts/indexnow_sleutel.txt; hetzelfde bestand (met die naam + .txt) staat in de hoofdmap van de site.
"""
import datetime
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sleutel = (Path(__file__).resolve().parent / "indexnow_sleutel.txt").read_text(encoding="utf-8").strip()
site = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))["basis_url"].rstrip("/")
host = re.sub(r"^https?://", "", site)

xml = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
urls = []
for m in re.finditer(r"<url><loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", xml):
    if m.group(2) >= (datetime.date.today() - datetime.timedelta(days=1)).isoformat():  # vandaag of gisteren gewijzigd
        urls.append(m.group(1).replace("&amp;", "&"))
urls = urls[:9000]
if not urls:
    print("Geen nieuwe of gewijzigde pagina's om door te geven.")
    raise SystemExit(0)

body = json.dumps({"host": host, "key": sleutel, "keyLocation": f"{site}/{sleutel}.txt", "urlList": urls}).encode("utf-8")
req = urllib.request.Request("https://api.indexnow.org/IndexNow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print(f"IndexNow: {len(urls)} pagina's doorgegeven (antwoord {r.status}).")
except urllib.error.HTTPError as fout:  # noqa: PERF203
    print(f"IndexNow: niet gelukt (antwoord {fout.code}). De site zelf is niet geraakt.")
