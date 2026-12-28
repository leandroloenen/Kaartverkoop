"""Maakt elke week drie korte verticale filmpjes (Engels) voor Instagram/TikTok uit data.json.

Gebruik:  python scripts/social/maak_filmpjes-en.py [--datum JJJJ-MM-DD] [--data data.json] [--uit social_uit]
Zonder --datum gebruikt het de datum van vandaag (Amsterdamse tijd). De week loopt van maandag tot en met zondag.
Er komt een map met drie mp4-bestanden en een bestand captions-en.txt met voorgestelde bijschriften.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

HIER = os.path.dirname(os.path.abspath(__file__))
NL = ZoneInfo("Europe/Amsterdam")
W, H, FPS = 1080, 1920, 30
BG1, BG2 = (7, 58, 43), (4, 30, 23)
LIME, WIT, GRIJS = (198, 244, 50), (255, 255, 255), (178, 205, 193)
SITE = "https://footballticketscout.com/en/"
DAGEN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MAANDEN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
GROEPEN = {"seizoen": "Season ticket holders", "lid": "Members", "clubkaart": "Club card holders", "vrij": "General sale", "kids": "Kids club members"}
BEKERS = {"FA Cup": "FA Cup", "EFL Cup": "EFL Cup", "League Cup": "EFL Cup", "Copa del Rey": "Copa del Rey", "Coppa Italia": "Coppa Italia", "DFB-Pokal": "DFB-Pokal", "KNVB Beker": "KNVB Cup"}
COMP_PUNTEN = {"Champions League": 4, "Premier League": 3, "La Liga": 2, "Serie A": 2, "Bundesliga": 2, "FA Cup": 2, "EFL Cup": 2, "Europa League": 2,
               "Eredivisie": 1, "Primeira Liga": 1, "Ligue 1": 1, "Championship": 1}
GROOT = ["real madrid", "barcelona", "manchester city", "manchester united", "liverpool", "arsenal", "chelsea", "tottenham", "bayern", "dortmund",
         "leverkusen", "paris saint", "psg", "inter", "milan", "juventus", "napoli", "atletico", "atlético", "ajax", "psv", "feyenoord", "benfica", "porto", "sporting"]
MIDDEL = ["newcastle", "aston villa", "west ham", "everton", "leeds", "sunderland", "roma", "lazio", "atalanta", "fiorentina", "sevilla", "betis", "villarreal",
          "marseille", "lyon", "monaco", "leipzig", "frankfurt", "stuttgart", "hamburger", "schalke", "celtic", "rangers", "como"]


# ---------------------------------------------------------------- gegevens kiezen
def mooie_naam(n):
    n = {"Internazionale": "Inter", "Internazionale Milano": "Inter"}.get(n, n)
    n = re.sub(r"\b(Calcio|AFC)\b", "", n)
    n = re.sub(r"\b1[89]\d\d\b", "", n)
    return re.sub(r"\s+", " ", n).strip(" -")


def wedstrijdnaam(w, clubs):
    return f"{mooie_naam(clubs[w['club']]['naam'])} – {mooie_naam(w['tegen'])}"


def punten(w, clubs):
    tekst = (clubs[w["club"]]["naam"] + " " + w["tegen"]).lower()
    p = COMP_PUNTEN.get(w.get("comp", ""), 0)
    p += sum(3 for g in GROOT if g in tekst) + sum(1 for m in MIDDEL if m in tekst)
    return p


def datum(s):
    return datetime.date.fromisoformat(s[:10])


def kort(s):
    """'2027-01-02T16:00' -> 'Sat 2 Jan · 16:00' (alleen de datum als de tijd nog onbekend is)."""
    d = datum(s)
    tekst = f"{DAGEN[d.weekday()]} {d.day} {MAANDEN[d.month - 1]}"
    return tekst + (f" · {s[11:16]}" if len(s) > 10 else "")


def dagmaand(s):
    d = datum(s)
    return f"{d.day} {MAANDEN[d.month - 1]}"


def comp_label(w):
    return BEKERS.get(w.get("comp", ""), w.get("comp", ""))


def kies(rijen, n=5):
    """rijen: (score, sorteersleutel, item). Beste n op score, getoond op tijd."""
    top = sorted(rijen, key=lambda r: (-r[0], r[1]))[:n]
    return [r[2] for r in sorted(top, key=lambda r: r[1])]


def maak_specs(data, vandaag):
    clubs, ws = data["CLUBS"], data["WEDSTRIJDEN"]
    ma = vandaag - datetime.timedelta(days=vandaag.weekday())
    zo, volgende_ma = ma + datetime.timedelta(days=6), ma + datetime.timedelta(days=7)
    tz = datetime.datetime(ma.year, ma.month, ma.day, 12, tzinfo=NL).tzname()
    periode = f"{ma.day} {MAANDEN[ma.month - 1]} – {zo.day} {MAANDEN[zo.month - 1]}"
    periode8 = f"{ma.day} {MAANDEN[ma.month - 1]} – {volgende_ma.day} {MAANDEN[volgende_ma.month - 1]}"
    noot = f"Times in Amsterdam time ({tz})"
    uit = [["Link in bio", "Bold", 40, LIME], ["footballticketscout.com/en", "Black", 50, WIT],
           ["Sale start times for every match", "Regular", 36, GRIJS], ["Free alerts per club", "Regular", 36, GRIJS]]
    specs = {}

    # 1. topwedstrijden deze week
    r = []
    for w in ws:
        if ma <= datum(w["aftrap"]) <= zo and not w.get("fx_uit"):
            sc = punten(w, clubs)
            r.append((sc, w["aftrap"], (wedstrijdnaam(w, clubs), f"{comp_label(w)} · {kort(w['aftrap'])}")))
    specs["matches-this-week-en"] = {"titel": "Top football matches", "onder": f"this week · {periode}", "noot": noot,
                                     "outro": [["Want tickets for these games?", "Black", 44, WIT]] + uit, "items": kies(r)}

    # 2. verkoopstarts deze week (per wedstrijd één moment: liefst de vrije verkoop, anders de eerste)
    per = {}
    for w in ws:
        if datum(w["aftrap"]) < vandaag:
            continue
        for f in w["fases"]:
            if ma <= datum(f[1]) <= zo:
                sl = (w["club"], w["tegen"], w["aftrap"][:10])
                if sl not in per or (f[0] == "vrij" and per[sl][1][0] != "vrij") or (f[0] == per[sl][1][0] and f[1] < per[sl][1][1]):
                    per[sl] = (w, f)
    r = []
    for w, f in per.values():
        lab = GROEPEN.get(f[0], "Sale")
        r.append((punten(w, clubs), f[1], (wedstrijdnaam(w, clubs), f"{lab} {kort(f[1])} · match {dagmaand(w['aftrap'])}")))
    specs["sales-this-week-en"] = {"titel": "Football ticket sales", "onder": f"starting this week · {periode}", "noot": noot,
                                   "outro": [["Never miss a sale start", "Black", 44, WIT]] + uit, "items": kies(r)}

    # 3. vrije verkoop (zonder clubkaart): opent in de komende 8 dagen of is de laatste 2 weken geopend
    r = []
    for w in ws:
        if datum(w["aftrap"]) < vandaag or str(w.get("noot", "")).startswith("Uitverkocht"):
            continue
        for f in w["fases"]:
            if f[0] != "vrij":
                continue
            d = datum(f[1])
            if ma <= d <= volgende_ma:
                tekst, sleutel, bonus = f"General sale opens {kort(f[1])}", f[1], 6
            elif ma - datetime.timedelta(days=14) <= d < ma:
                dd = datum(f[1])
                tekst, sleutel, bonus = f"General sale open since {DAGEN[dd.weekday()]} {dd.day} {MAANDEN[dd.month - 1]}", "9" + f[1], 0
            else:
                continue
            naam = wedstrijdnaam(w, clubs) + (f" ({comp_label(w)})" if comp_label(w) in BEKERS.values() else "")
            r.append((punten(w, clubs) + bonus, sleutel, (naam, f"{tekst} · match {dagmaand(w['aftrap'])}")))
            break
    specs["no-club-card-en"] = {"titel": "Football tickets, no club card", "onder": f"general sale · {periode8}", "noot": noot,
                                "outro": [["Every general sale in one place", "Black", 44, WIT]] + uit, "items": kies(r)}
    return specs, periode


# ---------------------------------------------------------------- tekenen
def font(naam, px):
    for pad in (os.path.join(HIER, "fonts", f"Inter-{naam}.otf"), f"/usr/share/fonts/opentype/inter/Inter-{naam}.otf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(pad):
            return ImageFont.truetype(pad, px)
    return ImageFont.load_default()


def achtergrond():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(BG1[i] + (BG2[i] - BG1[i]) * k) for i in range(3)))
    lijn = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lijn).ellipse([W // 2 - 380, 620, W // 2 + 380, 1380], outline=(255, 255, 255, 18), width=6)
    ImageDraw.Draw(lijn).line([(0, 1000), (W, 1000)], fill=(255, 255, 255, 18), width=6)
    im.paste(lijn, (0, 0), lijn)
    return im.convert("RGBA")


def passend(tekst, naam, px, breed):
    while px > 24:
        f = font(naam, px)
        if f.getlength(tekst) <= breed:
            return f
        px -= 2
    return font(naam, 24)


def kaart(nr, regel1, regel2):
    laag = Image.new("RGBA", (960, 190), (0, 0, 0, 0))
    d = ImageDraw.Draw(laag)
    d.rounded_rectangle([0, 0, 959, 189], 28, fill=(255, 255, 255, 26))
    d.rounded_rectangle([0, 0, 14, 189], 7, fill=LIME)
    d.ellipse([40, 55, 120, 135], fill=LIME)
    d.text((80, 95), str(nr), font=font("Black", 44), fill=BG2, anchor="mm")
    d.text((150, 62), regel1, font=passend(regel1, "Bold", 50, 780), fill=WIT, anchor="lm")
    d.text((150, 130), regel2, font=passend(regel2, "Regular", 34, 780), fill=GRIJS, anchor="lm")
    return laag


def kop(titel, onder):
    laag = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(laag)
    d.text((60, 40), "FOOTBALL TICKET SCOUT", font=font("Bold", 30), fill=LIME, anchor="lm")
    d.text((60, 140), titel, font=passend(titel, "Black", 92, 960), fill=WIT, anchor="lm")
    d.text((60, 235), onder, font=passend(onder, "Regular", 42, 960), fill=GRIJS, anchor="lm")
    return laag


def slot(spec):
    laag = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(laag)
    d.rounded_rectangle([60, 640, 1020, 1180], 40, fill=(4, 30, 23, 240), outline=LIME, width=4)
    y = 740
    for tekst, naam, px, kleur in spec["outro"]:
        d.text((W // 2, y), tekst, font=passend(tekst, naam, px, 860), fill=kleur, anchor="mm")
        y += px + 40
    return laag


def maal(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def alpha(laag, a):
    if a >= 0.999:
        return laag
    r, g, b, al = laag.split()
    return Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * a))))


def render(spec, pad):
    bg, kopl = achtergrond(), kop(spec["titel"], spec["onder"])
    kaarten = [kaart(i + 1, a, b) for i, (a, b) in enumerate(spec["items"])]
    voet = Image.new("RGBA", (W, 60), (0, 0, 0, 0))
    ImageDraw.Draw(voet).text((60, 30), spec["noot"], font=font("Regular", 28), fill=GRIJS, anchor="lm")
    uitl = slot(spec)
    n = len(kaarten)
    start, stap = 0.9, 1.25
    t_uit = start + stap * n + 2.6
    totaal = t_uit + 3.4
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", pad + ".tmp.mp4"],
                          stdin=subprocess.PIPE)
    for fr in range(int(totaal * FPS)):
        t = fr / FPS
        im = bg.copy()
        k = maal(t / 0.6)
        im.alpha_composite(alpha(kopl, k), (0, int(230 - 30 * (1 - k))))
        dim = 1.0 - 0.78 * maal((t - t_uit) / 0.5)
        for i, kl in enumerate(kaarten):
            e = maal((t - (start + stap * i)) / 0.5)
            if e <= 0:
                continue
            im.alpha_composite(alpha(kl, e * dim), (60 + int(140 * (1 - e)), 560 + i * 210))
        im.alpha_composite(alpha(voet, dim), (0, 1625))
        if t > t_uit:
            im.alpha_composite(alpha(uitl, maal((t - t_uit - 0.2) / 0.5)), (0, 0))
        ff.stdin.write(im.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()
    if ff.returncode != 0:
        raise RuntimeError("ffmpeg mislukt")
    os.replace(pad + ".tmp.mp4", pad)


CAPTIONS = {
    "matches-this-week-en": ("The football matches to watch this week. Want to be there? Find how and when to get tickets for every match on our site (link in bio).",
                             "#football #soccer #premierleague #laliga #seriea #matchday #footballtickets"),
    "sales-this-week-en": ("Ticket sales starting this week, with the exact start times (Amsterdam time). Get free alerts per club on our site (link in bio).",
                           "#footballtickets #tickets #premierleague #matchday #football #soccer #ticketsale"),
    "no-club-card-en": ("No membership or club card? These matches have a general sale open to everyone. All sale start times on our site (link in bio).",
                        "#footballtickets #football #soccer #matchday #tickets #groundhopping #footballtravel"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datum", default="")
    ap.add_argument("--data", default="data.json")
    ap.add_argument("--uit", default="social_uit")
    a = ap.parse_args()
    vandaag = datetime.date.fromisoformat(a.datum) if a.datum else datetime.datetime.now(NL).date()
    data = json.load(open(a.data, encoding="utf-8"))
    specs, periode = maak_specs(data, vandaag)
    os.makedirs(a.uit, exist_ok=True)
    regels = [f"Captions for the week of {periode}", ""]
    for naam, spec in specs.items():
        if len(spec["items"]) < 3:
            print(f"[social] {naam}: slechts {len(spec['items'])} onderdelen gevonden, filmpje overgeslagen")
            continue
        for r in spec["outro"]:
            r[3] = tuple(r[3])
        render(spec, os.path.join(a.uit, naam + ".mp4"))
        tekst, tags = CAPTIONS[naam]
        regels += [f"== {naam}.mp4 ==", tekst, f"Link for the bio (Instagram): {SITE}?utm_source=instagram&utm_medium=social&utm_campaign={naam}",
                   f"Link for the bio (TikTok): {SITE}?utm_source=tiktok&utm_medium=social&utm_campaign={naam}", tags, ""]
        print(f"[social] {naam}: {len(spec['items'])} onderdelen")
    open(os.path.join(a.uit, "captions-en.txt"), "w", encoding="utf-8").write("\n".join(regels))


if __name__ == "__main__":
    sys.exit(main())
