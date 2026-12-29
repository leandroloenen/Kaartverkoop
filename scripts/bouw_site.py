"""Bouwt de losse pagina's voor zoekmachines uit data.json, in het Nederlands (hoofdmap) en in het Engels (map en/).

Per taal: een pagina per club, per competitie, een overzicht van alle clubs, tips, Over en Privacy. Daarnaast de hoofdpagina,
data_en.json (de Engelse versie van data.json), sitemap.xml (met hreflang) en robots.txt.
Teksten per club staan in clubs_info/<sleutel>.md (Nederlands) en clubs_info_en/<sleutel>.md (Engels). Hetzelfde geldt voor
tips_info en pagina_info. Een Engelse pagina zonder vertaalde tekst laat die tekst weg; er komt nooit Nederlands op een Engelse pagina.
"""
import datetime
import hashlib
import html
import json
import os
import re
import sys
import unicodedata
from urllib.parse import quote
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vertaal  # noqa: E402
import teksten_pagina  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NL = ZoneInfo("Europe/Amsterdam")
TALEN = ["nl", "en", "es", "de"]   # nl staat in de hoofdmap, de andere talen in een eigen map (en/, es/, de/)
HTML_TAAL = {"nl": "nl", "en": "en", "es": "es", "de": "de"}
LOCALE = {"nl": "nl-NL", "en": "en-GB", "es": "es-ES", "de": "de-DE"}
DAGEN = {"nl": ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"],
         "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
         "es": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
         "de": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]}
MAANDEN = {"nl": ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december"],
           "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
           "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
           "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]}
LIGAS = ["Eredivisie", "Premier League", "Bundesliga", "La Liga", "Serie A", "Eerste Divisie", "Championship", "2. Bundesliga", "La Liga 2", "Ligue 1", "Primeira Liga", "Jupiler Pro League"]
MAPPEN = {"nl": {"clubs": "clubs_info", "tips": "tips_info", "pagina": "pagina_info"},
          "en": {"clubs": "clubs_info_en", "tips": "tips_info_en", "pagina": "pagina_info_en"},
          "es": {"clubs": "clubs_info_es", "tips": "tips_info_es", "pagina": "pagina_info_es"},
          "de": {"clubs": "clubs_info_de", "tips": "tips_info_de", "pagina": "pagina_info_de"}}
e = html.escape
CFG = {}
TAAL = "nl"
PAGINAS = []  # (taal, pad, pad in de andere taal of None): voor sitemap en hreflang
P1 = {}   # uit p1.json: feed ("nl"/"com") -> "club|datum" -> {dest, camref}; leeg als er geen P1-koppeling is
WED_SLUG = {}   # (club, datum) -> adres van de wedstrijdpagina; voor beide talen gelijk (gevuld in main)

TXT = {
    "nl": {
        "home": "Home", "clubs": "Clubs", "tips": "Tips", "over": "Over", "hoofdmenu": "Hoofdmenu", "menu_open": "Menu openen", "taal_kies": "Taal kiezen",
        "terug": "← Naar het volledige overzicht met filters",
        "hn_v": "Deze week in de verkoop", "hn_g": "Deze week gespeeld", "hn_alles": "Alles bekijken →", "hn_link": "Bekijk deze week →",
        "hn_leeg_v": "Komende 7 dagen geen verkoopstart bekend. Eerstvolgende:", "hn_leeg_g": "De komende 7 dagen staat er geen wedstrijd in ons overzicht.",
        "nieuws": "Deze week", "nieuws_pad": "nieuws", "pad_verkoop": "deze-week-in-de-verkoop", "pad_gespeeld": "deze-week-gespeeld",
        "nw_titel": "Deze week | {site}", "nw_beschr": "Welke voetbalwedstrijden gaan deze week in de kaartverkoop en welke worden er gespeeld? Elke dag bijgewerkt.",
        "nw_h1": "Deze week: kaartverkoop en wedstrijden",
        "nw_intro": "Elke dag automatisch bijgewerkt: welke kaartverkoop start er de komende dagen, en welke wedstrijden worden er gespeeld?",
        "nw_archief": "Eerdere weken", "nw_geen_archief": "Het archief vult zich vanzelf: na afloop van elke week komt die week hier te staan.",
        "vk_h1": "Deze week in de verkoop: {van} t/m {tot}", "vk_titel": "Kaartverkoop deze week: wedstrijden die in de verkoop gaan | {site}",
        "vk_beschr": "Alle voetbalwedstrijden waarvan de kaartverkoop de komende 7 dagen start, per dag en per doelgroep. Elke dag bijgewerkt.",
        "vk_intro": "De komende zeven dagen start de kaartverkoop voor {n} {mom} bij {m} {cl}. Hieronder staat per dag wat er in de verkoop gaat en voor wie.",
        "vk_intro_geen": "De komende zeven dagen is er geen verkoopstart bekend. Hieronder zie je de eerstvolgende verkoopmomenten.",
        "vk_geen_kop": "Eerstvolgende verkoopmomenten",
        "vk_week_h1": "In de verkoop in week {week} van {jaar}", "vk_week_titel": "Kaartverkoop week {week} {jaar}: wat ging er in de verkoop? | {site}",
        "vk_week_beschr": "Overzicht van de voetbalkaartverkoop die startte in week {week} van {jaar} ({van} t/m {tot}).",
        "gp_h1": "Deze week gespeeld: {van} t/m {tot}", "gp_titel": "Voetbal deze week: wedstrijden en kaartverkoop | {site}",
        "gp_beschr": "Alle voetbalwedstrijden van de komende 7 dagen met de status van de kaartverkoop en waarom de wedstrijd de moeite waard is. Elke dag bijgewerkt.",
        "gp_intro": "De komende zeven dagen worden {n} {wed} gespeeld bij {m} {cl}. Per wedstrijd zie je de stand van de kaartverkoop.",
        "gp_intro_geen": "De komende zeven dagen is er geen wedstrijd in ons overzicht. Kijk voor alle wedstrijden op het volledige overzicht.",
        "gp_week_h1": "Gespeeld in week {week} van {jaar}", "gp_week_titel": "Voetbal week {week} {jaar}: gespeelde wedstrijden | {site}",
        "gp_week_beschr": "De voetbalwedstrijden uit ons overzicht in week {week} van {jaar} ({van} t/m {tot}).",
        "mom_1": "verkoopmoment", "mom_n": "verkoopmomenten", "cl_1": "club", "cl_n": "clubs",
        "st_open": "Kaartverkoop is open", "st_start": "Verkoop start {datum}", "st_gestart": "Verkoop is gestart", "st_info": "Verkoopinfo volgt",
        "waarom": "Waarom de moeite waard", "arch_terug": "← Naar de actuele pagina",
        "w_derby": "Stadsderby: beide clubs komen uit {stad}.", "w_europa": "Europese avond in {stadion}.", "w_beker": "Bekerwedstrijd: de winnaar gaat door, dus het is alles of niets.",
        "w_stadion": "Gespeeld in {stadion} ({stad}).", "w_vrij": "Ook zonder lidmaatschap te koop (vrije verkoop).",
        "w_moeilijk": "Kaarten zijn bij deze club doorgaans moeilijk te krijgen: wees er vroeg bij.",
        "w_combi": "Te combineren met {tegen} - {thuis} in {stad} op {dag}.",
        "w_tip": "Meer ideeën: ", "w_tip_link": "meerdere wedstrijden in één trip combineren",
        "disclaimer": "Dit overzicht is niet gelieerd aan de genoemde clubs. Controleer verkoopmomenten altijd op de officiële ticketsite van de club.",
        "tijdnoot": "Tijden worden getoond in jouw eigen tijdzone. Zonder JavaScript zie je Nederlandse tijd (CET/CEST).",
        "voet_tips": "Tips voor het kopen van kaarten", "voet_over": "Over deze site", "voet_privacy": "Privacyverklaring", "voet_cookie": "Cookie-instellingen",
        "nu": "Nu te koop", "info": "Verkoopinfo volgt", "gestart": " (gestart)", "om": " om ",
        "alle_clubs": "Alle clubs", "wedstrijd_1": "wedstrijd", "wedstrijd_n": "wedstrijden",
        "club_h1": "{naam} tickets: wanneer gaat de kaartverkoop open?",
        "club_intro": "Op deze pagina zie je per thuiswedstrijd van {naam} wanneer de kaartverkoop begint, en voor wie (seizoenkaarthouders, leden of vrije verkoop). Laatst gecontroleerd op {datum}.",
        "club_h2_wedstrijden": "Komende wedstrijden en verkoopmomenten",
        "club_officieel": 'Officiële tickets koop je op <a href="{url}" rel="noopener">de ticketsite van {naam}</a>.',
        "bron_lbl": "Bron", "meld_club": "\U0001F514 Mail mij zodra er een nieuw verkoopmoment van {naam} bekend is", "meld_wed": "\U0001F514 Mail mij als het verkoopmoment bekend is",
        "meld_email": "Je e-mailadres", "meld_knop": "Meld mij aan", "meld_akkoord": 'Ik ga akkoord met de <a href="{privacy}">privacyverklaring</a>. Je krijgt direct een korte e-mail ter bevestiging van je aanmelding.',
        "meld_ok": "Gelukt! Je bent aangemeld. Je krijgt direct een korte bevestiging per e-mail (kijk eventueel ook in je spam). Je hoeft niets aan te klikken.", "meld_fout": "Aanmelden is niet gelukt. Controleer je e-mailadres en probeer het later opnieuw.", "meld_druk": "Je hebt vandaag al vaak geprobeerd. Probeer het morgen opnieuw.", "faq": "Veelgestelde vragen", "ics_knop": "Zet de verkoopmomenten van {naam} in je agenda", "ics_uitleg": "Je agenda vult zichzelf aan zodra er nieuwe verkoopmomenten bekend zijn.", "ics_naam": "Kaartverkoop {naam}", "ics_titel": "Kaartverkoop {naam} – {tegen}: {fase}", "klopt_niet": "Klopt dit niet?", "fb_subj": "Klopt niet: {club} – {tegen} ({datum})", "fb_body": "Wat klopt er niet?\n\n\n(Wedstrijd: {club} – {tegen}, {datum})", "fav_label": "Alleen mijn clubs", "faq_q": "Wanneer gaat de kaartverkoop van {naam} open?",
        "ant_volgende": "De eerstvolgende bekende verkoopstart is {datum}: {label} voor {naam} – {tegen}.",
        "ant_open": "Voor een of meer thuiswedstrijden van {naam} is de verkoop al open. Zie de lijst hierboven.",
        "ant_geen": "Er is op dit moment geen verkoopstart voor {naam} bekend. Wij werken dit overzicht dagelijks bij.",
        "ant_schatting": " Volgens onze waarnemingen opent {naam} de verkoop meestal ongeveer {mediaan} dagen voor de wedstrijd (op basis van {n} waarnemingen).",
        "club_over": "Over {naam}",
        "club_titel": "{naam} tickets: kaartverkoop en verkoopmomenten | {site}",
        "club_beschr_volgende": "{naam} tickets: volgende verkoopmoment {datum}, {label}. Alle verkoopmomenten per thuiswedstrijd.",
        "wed_titel": "{club} – {tegen} tickets: kaartverkoop en verkoopmomenten | {site}",
        "wed_h1": "{club} – {tegen} tickets: wanneer begint de kaartverkoop?",
        "wed_intro": "{comp} · {datum}. Hieronder zie je per doelgroep wanneer de kaartverkoop voor deze wedstrijd begint. Laatst gecontroleerd op {bij}.",
        "wed_volgende": "De eerstvolgende verkoopfase voor {club} – {tegen} is {label} op {datum}.",
        "wed_gestart": "Alle bekende verkoopfasen voor {club} – {tegen} zijn gestart. Kijk op de ticketsite van de club of er nog kaarten zijn.",
        "wed_beschr": "{club} – {tegen} tickets: volgende verkoopmoment {datum}, {label}. Alle verkoopfasen per doelgroep.",
        "wed_beschr_gestart": "Wanneer ging de kaartverkoop voor {club} – {tegen} open? Alle verkoopfasen per doelgroep, dagelijks bijgewerkt.",
        "wed_open": "De kaartverkoop voor {club} – {tegen} is al open. Kijk op de ticketsite van de club of er nog kaarten zijn.",
        "wed_volgt": "Voor {club} – {tegen} is nog geen verkoopmoment bekend: de club heeft de kaartverkoop voor deze wedstrijd nog niet bekendgemaakt. Wij werken dit dagelijks bij.",
        "wed_beschr_open": "{club} – {tegen} tickets: de kaartverkoop is open. Alle verkoopfasen per doelgroep, dagelijks bijgewerkt.",
        "wed_beschr_volgt": "{club} – {tegen} tickets: de club heeft het verkoopmoment nog niet bekendgemaakt. Wij werken dit dagelijks bij.",
        "faq_q_koop": "Hoe koop ik kaarten voor {naam}?",
        "faq_a_koop": "Officiële tickets koop je via de ticketsite van {naam}. Wij verkopen zelf geen kaarten. Vaak is er eerst een voorverkoop voor seizoenkaarthouders of leden en daarna een vrije verkoop; op deze pagina zie je per wedstrijd wanneer welke fase begint.",
        "faq_q_vroeg": "Hoeveel dagen voor de wedstrijd begint de kaartverkoop van {naam} meestal?",
        "faq_a_vroeg": "Volgens onze waarnemingen opent {naam} de verkoop meestal ongeveer {mediaan} dagen voor de wedstrijd (op basis van {n} waarnemingen).",
        "faq_q_stadion": "Waar speelt {naam} zijn thuiswedstrijden?",
        "faq_a_stadion": "{naam} speelt zijn thuiswedstrijden in {stadion}{stad}.",
        "faq_stad": " in {stad}",
        "faq_q_meld": "Hoe krijg ik een melding als de kaartverkoop van {naam} bekend is?",
        "faq_a_meld": "Laat je e-mailadres achter via het formulier op deze pagina. Je krijgt dan een e-mail zodra er een nieuw verkoopmoment bekend is. Dat is gratis en je kunt je altijd weer afmelden.",
        "faq_q_wed_wanneer": "Wanneer begint de kaartverkoop voor {club} – {tegen}?",
        "faq_q_wed_waar": "Wanneer wordt {club} – {tegen} gespeeld?",
        "faq_a_wed_waar": "{club} – {tegen} staat gepland op {datum} ({comp}){plaats}.",
        "faq_plaats": ", in {stadion}",
        "faq_q_wed_koop": "Waar koop ik tickets voor {club} – {tegen}?",
        "g_seizoen": "Seizoenkaarthouders", "g_lid": "Leden", "g_clubkaart": "Clubkaarthouders", "g_vrij": "Vrije verkoop", "g_kids": "Kidsclubleden",
        "zo_h2": "Zo werkt de kaartverkoop bij {naam}",
        "zo_intro_1": "Op basis van 1 wedstrijd waarvan we de verkoopfases hebben vastgelegd, verloopt de kaartverkoop bij {naam} zo (een indicatie):",
        "zo_intro_n": "Op basis van {n} wedstrijden waarvan we de verkoopfases hebben vastgelegd, verloopt de kaartverkoop bij {naam} meestal zo:",
        "zo_stap": "{groep}: ca. {dagen} dagen voor de wedstrijd", "zo_stap0": "{groep}: pas op de dag van de wedstrijd",
        "zo_tijd": ", meestal om {tijd} uur (Nederlandse tijd)", "zo_n1": " (1 wedstrijd)", "zo_nn": " ({n} wedstrijden)",
        "zo_vrij_ja": "Bij {nv} van de {n} wedstrijden zagen we een vrije verkoop, waarvoor je geen lid of houder hoeft te zijn.",
        "zo_vrij_nee": "Bij deze wedstrijden zagen we nog geen vrije verkoop. Dat kan betekenen dat de kaarten eerst naar leden of houders gaan, of dat de vrije verkoop pas later wordt bekendgemaakt.",
        "zo_rang": 'Vergelijk met andere clubs: <a href="{href}">bij welke clubs is het makkelijk of moeilijk om kaarten te krijgen?</a>',
        "zo_kort": "{groep} (ca. {dagen} dagen vooraf)", "zo_kort0": "{groep} (op de dag van de wedstrijd)",
        "faq_q_zo": "Hoe verloopt de kaartverkoop bij {naam}?", "faq_a_zo": "Op basis van onze waarnemingen: {stappen}.",
        "faq_q_wie": "Moet ik lid zijn om kaarten te kopen bij {naam}?",
        "rang_titel": "Makkelijk of moeilijk aan voetbalkaarten komen? Overzicht per club | {site}",
        "rang_beschr": "Bij welke clubs kun je makkelijk kaarten krijgen en bij welke moeilijk? Overzicht op basis van de verkoopfases die we zagen: vrije verkoop of alleen voorverkoop.",
        "rang_h1": "Bij welke clubs kun je makkelijk of moeilijk kaarten krijgen?",
        "rang_ant": "Van de {n} clubs waarvan we genoeg verkoopfases hebben vastgelegd, zagen we bij {nv} een vrije verkoop (kaarten zonder lidmaatschap). Bij {nz} clubs zagen we tot nu toe alleen voorverkoop voor leden of houders. Dit is een indicatie op basis van onze waarnemingen, geen garantie: of een wedstrijd uitverkocht raakt, zien we niet.",
        "rang_intro": "Laatst bijgewerkt op {datum}. We tellen alleen clubs waarvan we minstens 2 wedstrijden met bekende verkoopfases hebben vastgelegd. Het overzicht wordt dagelijks bijgewerkt en wordt nauwkeuriger naarmate we meer wedstrijden vastleggen.",
        "rang_h2_vrij": "Clubs met vrije verkoop", "rang_t_vrij": "Bij deze clubs zagen we een vrije verkoop, waarvoor je geen lid hoeft te zijn. Gesorteerd op hoe vaak dat voorkwam.",
        "rang_item_vrij": "vrije verkoop bij {nv} van {n} wedstrijden",
        "rang_h2_voor": "Clubs met (tot nu toe) alleen voorverkoop", "rang_t_voor": "Bij deze clubs zagen we alleen verkoop voor leden of houders. Dat kan betekenen dat kaarten zonder lidmaatschap moeilijk te krijgen zijn, maar ook dat de vrije verkoop pas later bekend wordt.",
        "rang_item_voor": "{n} wedstrijden, geen vrije verkoop gezien",
        "rang_h2_band": "Hoe moeilijk is het volgens Soccertrippers?", "rang_t_band": "Een externe beoordeling voor een beperkt aantal clubs. Die hebben wij niet zelf vastgesteld.",
        "rang_h2_vroeg": "Hoe vroeg begint de verkoop?", "rang_t_vroeg": "Zo veel dagen voor de wedstrijd ging de verkoop open, volgens onze waarnemingen (clubs met minstens 2 waarnemingen).",
        "rang_item_vroeg": "ca. {mediaan} dagen vooraf ({n} waarnemingen)",
        "rang_h2_weinig": "Te weinig gegevens", "rang_t_weinig": "Van deze clubs hebben we nog te weinig wedstrijden met bekende verkoopfases:",
        "rang_faq_q1": "Bij welke clubs is het makkelijk om kaarten te krijgen?",
        "rang_faq_a1": "Bij deze clubs zagen we het vaakst een vrije verkoop zonder lidmaatschap: {lijst}. Het is een indicatie op basis van onze waarnemingen, geen garantie dat er kaarten beschikbaar blijven.",
        "rang_faq_q2": "Waar is dit overzicht op gebaseerd?",
        "rang_faq_a2": "Op de verkoopfases per wedstrijd die we dagelijks van de officiële clubsites verzamelen en bewaren. We kijken of er een vrije verkoop is (zonder lidmaatschap) en hoeveel dagen voor de wedstrijd de verkoop begint. Of een wedstrijd uitverkocht raakt, zien we niet.",
        "club_pagina": "Clubpagina {naam}",
        "wed_h2_koop": "Zo koop je tickets",
        "wed_tips": 'Uitleg over verkoopfases en wat je doet als een wedstrijd is uitverkocht vind je bij de <a href="{href}">tips</a>.',
        "p1_h2": "Tickets en reispakketten via P1 Travel", "p1_adv": "Advertentie: dit is een affiliate-link. Als je via deze link iets koopt, ontvangen wij een commissie. Voor jou kost het niets extra.",
        "p1_tekst": "P1 Travel biedt tickets en reispakketten aan voor {club} \u2013 {tegen}. Dit aanbod en de prijzen zijn niet die van de club en kunnen hoger zijn dan de officiële prijs. Kijk daarom altijd eerst bij de officiële kaartverkoop van de club.",
        "p1_knop": "Bekijk het aanbod bij P1 Travel",
        "p1_kort_adv": "Advertentie", "p1_kort_voor": "Geen tickets meer beschikbaar? Boek dan jouw tickets bij ", "p1_kort_link": "P1 Travel", "p1_kort_na": "!",
        "wed_meer": "Meer wedstrijden van {club}",
        "wed_alle": "Alle wedstrijden en verkoopmomenten van {club}",
        "club_beschr": "Wanneer gaan de {naam}-tickets in de verkoop? Per thuiswedstrijd de verkoopmomenten voor leden, seizoenkaarthouders en vrije verkoop. Dagelijks bijgewerkt.",
        "comp_h1": "{comp} tickets: wanneer gaat de kaartverkoop open?",
        "comp_intro": "Alle bekende verkoopmomenten voor {comp}-wedstrijden op één plek, gesorteerd op datum van de wedstrijd. Laatst gecontroleerd op {datum}.",
        "comp_meer": "Bekijk een club voor meer details:",
        "comp_titel": "{comp} tickets: kaartverkoop en verkoopmomenten | {site}",
        "comp_beschr": "Overzicht van de kaartverkoop voor {comp}-wedstrijden: wanneer gaan de tickets in de verkoop, voor leden of vrije verkoop? Dagelijks bijgewerkt.",
        "clubs_intro": "Kies een club om te zien wanneer de kaartverkoop voor de komende thuiswedstrijden begint.",
        "clubs_titel": "Alle clubs | {site}",
        "clubs_beschr": "Alle clubs op een rij: per club zie je wanneer de kaartverkoop voor de komende thuiswedstrijden begint.",
        "tips_h1": "Tips voor het kopen van wedstrijdkaarten",
        "tips_intro": "Elke club regelt de kaartverkoop net even anders. Op deze pagina's lees je wat je doorgaans moet doen en waar je op moet letten, zodat je rechtstreeks bij de club kaarten kunt kopen.",
        "tips_titel": "Tips voor het kopen van wedstrijdkaarten | {site}",
        "tips_beschr": "Praktische tips voor het kopen van voetbaltickets: stappen, verkoopfases, waar je op moet letten en wat je doet als een wedstrijd is uitverkocht.",
        "tips_meer": "Meer tips",
        "over_titel": "Over {site}", "privacy_titel": "Privacyverklaring | {site}",
        "pagina_beschr": "{titel}: wie wij zijn en hoe wij met gegevens omgaan.",
        "contact_fallback": "het contactadres op deze site",
        "onderhoud_waarschuwing": "LET OP: vul 'contact_email' in site.json in; zonder dat worden de pagina's Over en Privacy niet gemaakt",
        "home_titel": "{site}: wanneer gaan voetbaltickets in de verkoop?",
        "home_beschr": "Wanneer gaan voetbaltickets in de verkoop? Overzicht van de kaartverkoop van clubs uit de Eredivisie, Bundesliga, La Liga en meer, per doelgroep en dagelijks bijgewerkt.",
    },
    "en": {
        "home": "Home", "clubs": "Clubs", "tips": "Tips", "over": "About", "hoofdmenu": "Main menu", "menu_open": "Open menu", "taal_kies": "Choose language",
        "terug": "← Back to the full overview with filters",
        "hn_v": "On sale this week", "hn_g": "Matches this week", "hn_alles": "See all →", "hn_link": "See this week →",
        "hn_leeg_v": "No sale start known for the next 7 days. Next up:", "hn_leeg_g": "No matches in our overview for the next 7 days.",
        "nieuws": "This week", "nieuws_pad": "news", "pad_verkoop": "on-sale-this-week", "pad_gespeeld": "matches-this-week",
        "nw_titel": "This week | {site}", "nw_beschr": "Which football matches go on sale this week and which are being played? Updated every day.",
        "nw_h1": "This week: ticket sales and matches",
        "nw_intro": "Updated automatically every day: which ticket sales start in the coming days, and which matches are being played?",
        "nw_archief": "Previous weeks", "nw_geen_archief": "The archive fills itself: after each week ends, that week will appear here.",
        "vk_h1": "On sale this week: {van} to {tot}", "vk_titel": "Ticket sales this week: matches going on sale | {site}",
        "vk_beschr": "All football matches whose ticket sales start in the next 7 days, by day and by audience. Updated every day.",
        "vk_intro": "In the next seven days, ticket sales start for {n} {mom} at {m} {cl}. Below you can see per day what goes on sale and for whom.",
        "vk_intro_geen": "No sale start is known for the next seven days. Below you can see the next upcoming sale moments.",
        "vk_geen_kop": "Next sale moments",
        "vk_week_h1": "On sale in week {week} of {jaar}", "vk_week_titel": "Ticket sales week {week} {jaar}: what went on sale? | {site}",
        "vk_week_beschr": "Overview of the football ticket sales that started in week {week} of {jaar} ({van} to {tot}).",
        "gp_h1": "Matches this week: {van} to {tot}", "gp_titel": "Football this week: matches and ticket sales | {site}",
        "gp_beschr": "All football matches in the next 7 days with the ticket sale status and why the match is worth going to. Updated every day.",
        "gp_intro": "In the next seven days, {n} {wed} are being played at {m} {cl}. For each match you can see the state of ticket sales.",
        "gp_intro_geen": "No matches in our overview in the next seven days. See the full overview for all matches.",
        "gp_week_h1": "Played in week {week} of {jaar}", "gp_week_titel": "Football week {week} {jaar}: matches played | {site}",
        "gp_week_beschr": "The football matches in our overview in week {week} of {jaar} ({van} to {tot}).",
        "mom_1": "sale moment", "mom_n": "sale moments", "cl_1": "club", "cl_n": "clubs",
        "st_open": "Tickets on sale", "st_start": "Sale starts {datum}", "st_gestart": "Sale has started", "st_info": "Sale info to follow",
        "waarom": "Why it is worth it", "arch_terug": "← To the current page",
        "w_derby": "City derby: both clubs are from {stad}.", "w_europa": "European night at {stadion}.", "w_beker": "Cup tie: the winner goes through, so it is all or nothing.",
        "w_stadion": "Played at {stadion} ({stad}).", "w_vrij": "Available without a membership (general sale).",
        "w_moeilijk": "Tickets are usually hard to get at this club: be early.",
        "w_combi": "Can be combined with {tegen} - {thuis} in {stad} on {dag}.",
        "w_tip": "More ideas: ", "w_tip_link": "combining several matches in one trip",
        "disclaimer": "This overview is not affiliated with the clubs mentioned. Always check sale moments on the club's official ticket site.",
        "tijdnoot": "Times are shown in your own time zone. Without JavaScript you see Dutch time (CET/CEST).",
        "voet_tips": "Tips for buying tickets", "voet_over": "About this site", "voet_privacy": "Privacy policy", "voet_cookie": "Cookie settings",
        "nu": "On sale now", "info": "Sale info to follow", "gestart": " (started)", "om": " at ",
        "alle_clubs": "All clubs", "wedstrijd_1": "match", "wedstrijd_n": "matches",
        "club_h1": "{naam} tickets: when do ticket sales open?",
        "club_intro": "On this page you can see, for each home match of {naam}, when ticket sales start and for whom (season ticket holders, members or general sale). Last checked on {datum}.",
        "club_h2_wedstrijden": "Upcoming matches and sale moments",
        "club_officieel": 'You can buy official tickets on <a href="{url}" rel="noopener">the {naam} ticket site</a>.',
        "bron_lbl": "Source", "meld_club": "\U0001F514 E-mail me when a new ticket sale moment for {naam} is known", "meld_wed": "\U0001F514 E-mail me when the sale moment is known",
        "meld_email": "Your e-mail address", "meld_knop": "Sign me up", "meld_akkoord": 'I agree to the <a href="{privacy}">privacy policy</a>. You will get a short confirmation e-mail right away.',
        "meld_ok": "Done! You're signed up. You'll get a short confirmation e-mail right away (check your spam folder too). You don't need to click anything.", "meld_fout": "Signing up failed. Check your e-mail address and try again later.", "meld_druk": "You have already tried many times today. Please try again tomorrow.", "faq": "Frequently asked questions", "ics_knop": "Add the {naam} ticket sale moments to your calendar", "ics_uitleg": "Your calendar fills itself as new sale moments become known.", "ics_naam": "Ticket sales {naam}", "ics_titel": "Ticket sale {naam} – {tegen}: {fase}", "klopt_niet": "Something wrong?", "fb_subj": "Something wrong: {club} – {tegen} ({datum})", "fb_body": "What is wrong?\n\n\n(Match: {club} – {tegen}, {datum})", "fav_label": "Only my clubs", "faq_q": "When do {naam} ticket sales open?",
        "ant_volgende": "The next known sale start is {datum}: {label} for {naam} – {tegen}.",
        "ant_open": "For one or more home matches of {naam}, sales are already open. See the list above.",
        "ant_geen": "No sale start is known for {naam} at the moment. We update this overview daily.",
        "ant_schatting": " According to our observations, {naam} usually opens sales about {mediaan} days before the match (based on {n} observations).",
        "club_over": "About {naam}",
        "club_titel": "{naam} tickets: on sale dates and ticket sales | {site}",
        "club_beschr_volgende": "{naam} tickets: next on sale date {datum}, {label}. All sale dates per home match.",
        "wed_titel": "{club} vs {tegen} tickets: on sale dates and ticket sales | {site}",
        "wed_h1": "{club} vs {tegen} tickets: when do they go on sale?",
        "wed_intro": "{comp} · {datum}. Below you can see, per audience, when ticket sales for this match start. Last checked on {bij}.",
        "wed_volgende": "The next sale phase for {club} vs {tegen} is {label} on {datum}.",
        "wed_gestart": "All known sale phases for {club} vs {tegen} have started. Check the club's ticket site to see whether tickets are still available.",
        "wed_beschr": "{club} vs {tegen} tickets: next on sale date {datum}, {label}. All sale phases per audience.",
        "wed_beschr_gestart": "When did ticket sales for {club} vs {tegen} open? All sale phases per audience, updated daily.",
        "wed_open": "Ticket sales for {club} vs {tegen} are already open. Check the club's ticket site to see whether tickets are still available.",
        "wed_volgt": "No on-sale date is known yet for {club} vs {tegen}: the club has not announced ticket sales for this match. We update this daily.",
        "wed_beschr_open": "{club} vs {tegen} tickets: ticket sales are open. All sale phases per audience, updated daily.",
        "wed_beschr_volgt": "{club} vs {tegen} tickets: the club has not announced the on-sale date yet. We update this daily.",
        "faq_q_koop": "How do I buy tickets for {naam}?",
        "faq_a_koop": "Buy official tickets through the {naam} ticket site. We do not sell tickets ourselves. There is often a presale for season ticket holders or members first, followed by a general sale; on this page you can see for each match when each phase starts.",
        "faq_q_vroeg": "How many days before the match do ticket sales for {naam} usually start?",
        "faq_a_vroeg": "According to our observations, {naam} usually opens sales about {mediaan} days before the match (based on {n} observations).",
        "faq_q_stadion": "Where does {naam} play its home matches?",
        "faq_a_stadion": "{naam} plays its home matches at {stadion}{stad}.",
        "faq_stad": " in {stad}",
        "faq_q_meld": "How do I get notified when ticket sales for {naam} are announced?",
        "faq_a_meld": "Leave your e-mail address using the form on this page. You will then receive an e-mail as soon as a new sale moment is known. It is free and you can unsubscribe at any time.",
        "faq_q_wed_wanneer": "When do ticket sales start for {club} vs {tegen}?",
        "faq_q_wed_waar": "When is {club} vs {tegen} played?",
        "faq_a_wed_waar": "{club} vs {tegen} is scheduled for {datum} ({comp}){plaats}.",
        "faq_plaats": ", at {stadion}",
        "faq_q_wed_koop": "Where do I buy tickets for {club} vs {tegen}?",
        "g_seizoen": "Season ticket holders", "g_lid": "Members", "g_clubkaart": "Club card holders", "g_vrij": "General sale", "g_kids": "Kids club members",
        "zo_h2": "How ticket sales work at {naam}",
        "zo_intro_1": "Based on 1 match for which we recorded the sale phases, ticket sales at {naam} work like this (an indication):",
        "zo_intro_n": "Based on {n} matches for which we recorded the sale phases, ticket sales at {naam} usually work like this:",
        "zo_stap": "{groep}: about {dagen} days before the match", "zo_stap0": "{groep}: only on match day",
        "zo_tijd": ", usually at {tijd} (Dutch time)", "zo_n1": " (1 match)", "zo_nn": " ({n} matches)",
        "zo_vrij_ja": "For {nv} of the {n} matches we saw a general sale, for which you do not need to be a member or holder.",
        "zo_vrij_nee": "For these matches we have not seen a general sale yet. That may mean tickets go to members or holders first, or that the general sale is announced later.",
        "zo_rang": 'Compare with other clubs: <a href="{href}">which clubs make it easy or hard to get tickets?</a>',
        "zo_kort": "{groep} (about {dagen} days before)", "zo_kort0": "{groep} (on match day)",
        "faq_q_zo": "How do ticket sales work at {naam}?", "faq_a_zo": "Based on our observations: {stappen}.",
        "faq_q_wie": "Do I need to be a member to buy tickets at {naam}?",
        "rang_titel": "Easy or hard to get football tickets? Overview per club | {site}",
        "rang_beschr": "At which clubs is it easy to get tickets, and at which is it hard? Overview based on the sale phases we recorded: general sale or presale only.",
        "rang_h1": "At which clubs is it easy or hard to get tickets?",
        "rang_ant": "Of the {n} clubs for which we recorded enough sale phases, we saw a general sale (tickets without membership) at {nv}. At {nz} clubs we have so far only seen presales for members or holders. This is an indication based on our observations, not a guarantee: we cannot see whether a match sells out.",
        "rang_intro": "Last updated on {datum}. We only count clubs for which we recorded at least 2 matches with known sale phases. The overview is updated daily and becomes more accurate as we record more matches.",
        "rang_h2_vrij": "Clubs with a general sale", "rang_t_vrij": "At these clubs we saw a general sale, for which you do not need to be a member. Sorted by how often that happened.",
        "rang_item_vrij": "general sale for {nv} of {n} matches",
        "rang_h2_voor": "Clubs with (so far) presale only", "rang_t_voor": "At these clubs we only saw sales for members or holders. That may mean tickets are hard to get without membership, but also that the general sale is announced later.",
        "rang_item_voor": "{n} matches, no general sale seen",
        "rang_h2_band": "How hard is it according to Soccertrippers?", "rang_t_band": "An external rating for a limited number of clubs. We did not determine these ourselves.",
        "rang_h2_vroeg": "How early do sales start?", "rang_t_vroeg": "This many days before the match sales opened, according to our observations (clubs with at least 2 observations).",
        "rang_item_vroeg": "about {mediaan} days before ({n} observations)",
        "rang_h2_weinig": "Not enough data", "rang_t_weinig": "For these clubs we have recorded too few matches with known sale phases:",
        "rang_faq_q1": "At which clubs is it easy to get tickets?",
        "rang_faq_a1": "At these clubs we most often saw a general sale without membership: {lijst}. It is an indication based on our observations, not a guarantee that tickets stay available.",
        "rang_faq_q2": "What is this overview based on?",
        "rang_faq_a2": "On the sale phases per match that we collect daily from official club sites and store. We check whether there is a general sale (without membership) and how many days before the match sales start. We cannot see whether a match sells out.",
        "club_pagina": "Club page {naam}",
        "wed_h2_koop": "How to buy tickets",
        "wed_tips": 'Explanations of sale phases and what to do if a match is sold out can be found in the <a href="{href}">tips</a>.',
        "p1_h2": "Tickets and travel packages via P1 Travel", "p1_adv": "Advertisement: this is an affiliate link. If you buy something through this link, we receive a commission. It costs you nothing extra.",
        "p1_tekst": "P1 Travel offers tickets and travel packages for {club} \u2013 {tegen}. This offer and its prices are not those of the club and may be higher than the official price. So always check the club's official ticket sale first.",
        "p1_knop": "See the offer at P1 Travel",
        "p1_kort_adv": "Advertisement", "p1_kort_voor": "No tickets left? Then book your tickets at ", "p1_kort_link": "P1 Travel", "p1_kort_na": "!",
        "wed_meer": "More {club} matches",
        "wed_alle": "All matches and sale dates for {club}",
        "club_beschr": "When do {naam} tickets go on sale? For each home match, the sale moments for members, season ticket holders and general sale. Updated daily.",
        "comp_h1": "{comp} tickets: when do ticket sales open?",
        "comp_intro": "All known sale moments for {comp} matches in one place, sorted by match date. Last checked on {datum}.",
        "comp_meer": "See a club for more details:",
        "comp_titel": "{comp} tickets: ticket sales and sale dates | {site}",
        "comp_beschr": "Overview of ticket sales for {comp} matches: when do tickets go on sale, for members or general sale? Updated daily.",
        "clubs_intro": "Choose a club to see when ticket sales for the upcoming home matches begin.",
        "clubs_titel": "All clubs | {site}",
        "clubs_beschr": "All clubs at a glance: for each club you can see when ticket sales for the upcoming home matches begin.",
        "tips_h1": "Tips for buying match tickets",
        "tips_intro": "Every club handles ticket sales a little differently. These pages explain what you usually need to do and what to watch out for, so you can buy tickets directly from the club.",
        "tips_titel": "Tips for buying match tickets | {site}",
        "tips_beschr": "Practical tips for buying football tickets: steps, sale phases, what to watch out for and what to do if a match is sold out.",
        "tips_meer": "More tips",
        "over_titel": "About {site}", "privacy_titel": "Privacy policy | {site}",
        "pagina_beschr": "{titel}: who we are and how we handle data.",
        "contact_fallback": "the contact address on this site",
        "onderhoud_waarschuwing": "NOTE: fill in 'contact_email' in site.json; without it the About and Privacy pages are not built",
        "home_titel": "{site}: when do football tickets go on sale?",
        "home_beschr": "When do football tickets go on sale? Overview of ticket sales of clubs in the Eredivisie, Bundesliga, La Liga and more, per audience and updated daily.",
    },
}


from teksten_es import TXT_ES  # noqa: E402
from teksten_de import TXT_DE  # noqa: E402
TXT["es"], TXT["de"] = TXT_ES, TXT_DE


def tr(sleutel, **kw):
    s = TXT[TAAL][sleutel]
    return s.format(**kw) if kw else s


CSS = """:root{--bg:#f3f1ec;--card:#fffdf8;--ink:#14213d;--mute:#5b6378;--line:#d9d5c8;--accent:#e8a500;--open:#1b7f4b}
@media (prefers-color-scheme:dark){:root{--bg:#0f1526;--card:#18203a;--ink:#eef0f7;--mute:#9aa3bd;--line:#2b3556;--accent:#f2b705;--open:#4cc38a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.55}
main{max-width:820px;margin:0 auto;padding:22px 16px 56px}a{color:var(--ink)}h1{font-size:clamp(1.7rem,5vw,2.4rem);line-height:1.2;margin:.4em 0}
h2{margin-top:1.8em}h3{font-weight:800;font-size:1.15rem;margin:1.4em 0 .3em}.mute{color:var(--mute)}.kaart{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:10px 0}
.kaart b{font-size:1.05rem}.fase{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:4px 0;border-top:1px solid var(--line);font-size:.95rem}
.voorbij{opacity:.55}.label{display:inline-block;font-size:.8rem;font-weight:600;border:1px solid var(--line);border-radius:99px;padding:1px 9px;margin-left:6px}
.nu{color:var(--open)}nav.clubs a{display:inline-block;margin:2px 10px 2px 0}.terug{font-weight:600}footer{margin-top:3em;font-size:.85rem}
.waarom{margin:.5em 0 0;padding-left:1.1em;font-size:.92rem;color:var(--mute)}.waarom-k{font-size:.8rem;font-weight:700;margin-top:.6em;text-transform:uppercase;letter-spacing:.03em}
.tijd{font-weight:700}
.meldblok{margin:10px 0;border:1px dashed var(--line);border-radius:10px;padding:8px 12px;background:var(--card)}.meldblok summary{cursor:pointer;font-weight:600}
form.meld{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:8px}form.meld input[type=email]{flex:1 1 220px;padding:9px 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);font:inherit}
form.meld button{padding:9px 14px;border:0;border-radius:8px;background:var(--accent);color:#14213d;cursor:pointer;font:inherit;font-weight:700}
form.meld label{flex:1 1 100%;font-size:.85rem;color:var(--mute)}form.meld .hp{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}.meld-status{flex:1 1 100%;font-size:.9rem}"""


KLEUR_PAD = Path(__file__).resolve().parent / "clubkleuren.txt"
KL_CSS = (".kl{display:inline-block;width:.9em;height:.9em;border-radius:50%;margin-right:.4em;vertical-align:-.03em;"
          "box-shadow:inset 0 0 0 1px rgba(0,0,0,.3);flex:none}"
          ".kband{height:7px;border-radius:7px;margin:2px 0 14px;box-shadow:inset 0 0 0 1px rgba(0,0,0,.18)}"
          ".ticket>.kband{border-radius:0;margin:0;box-shadow:none}"
          ".label.nu,.st-nu{background:#1b7f4b;color:#fff;border-color:#1b7f4b}.st-nu::before{color:#fff}"
          ".label.info,.st-volgt{background:#fff1cf;color:#6b4700;border-color:#e8a500}.st-volgt::before{color:#e8a500}"
          ".badge,.ph .badge{background:#1b7f4b;color:#fff;border-radius:99px;padding:1px 9px}"
          "@media (prefers-color-scheme:dark){.kl,.kband{box-shadow:inset 0 0 0 1px rgba(255,255,255,.45)}.ticket>.kband{box-shadow:none}"
          ".label.info,.st-volgt{background:#3b2f0d;color:#f6d98a;border-color:#a87b0a}}")
KL_CSS_INDEX = "/*DONKER*/@media (prefers-color-scheme:dark){a:not([class]){color:#9db8ff}}"


def _verloop(cols, hoek):
    totaal = sum(w for _, w in cols)
    pos, stops = 0.0, []
    for c, w in cols:
        nxt = pos + 100 * w / totaal
        stops.append(f"{c} {pos:.1f}% {nxt:.1f}%")
        pos = nxt
    return f"linear-gradient({hoek},{','.join(stops)})"


def laad_kleuren(band=False):
    """Lees scripts/clubkleuren.txt en maak er per club een CSS-achtergrond van (alleen kleurverloop, geen plaatjes: kost niets aan laadtijd)."""
    uit = {}
    if not KLEUR_PAD.exists():
        return uit
    for regel in KLEUR_PAD.read_text(encoding="utf-8").splitlines():
        if not regel.strip() or regel.strip().startswith("#") or regel.count("|") < 2:
            continue
        sleutel, soort, kleuren = (x.strip() for x in regel.split("|", 2))
        delen = [x.split(":") for x in kleuren.split()]
        cols = [("#" + d[0].lstrip("#"), float(d[1]) if len(d) > 1 else 1.0) for d in delen]
        if soort == "vlak":
            uit[sleutel] = cols[0][0]
            continue
        hoek = "180deg" if (soort == "hoepel" and not band) else "90deg"
        if soort in ("streep", "hoepel") and len(cols) == 2:
            cols = [cols[0], cols[1]] * (8 if band else 2)  # in de smalle band meer, dunnere strepen
        uit[sleutel] = _verloop(cols, hoek)
    return uit


KLEUR = laad_kleuren()
KLEUR_BAND = laad_kleuren(band=True)


def kband(k):
    """Dunne kleurband in de clubkleuren, bovenaan club- en wedstrijdpagina's."""
    css = KLEUR_BAND.get(k)
    return f'<div class="kband" aria-hidden="true" style="background:{css}"></div>' if css else ""


def bol(k):
    """Bolletje met de clubkleuren (leeg als de club niet in clubkleuren.txt staat)."""
    css = KLEUR.get(k)
    return f'<i class="kl" aria-hidden="true" style="background:{css}"></i>' if css else ""


MENU_CSS = """.topmenu{position:relative;display:flex;align-items:center;justify-content:space-between;gap:10px;max-width:820px;margin:0 auto;padding:12px 16px 0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
.topmenu .merk{font-weight:700;color:var(--ink);text-decoration:none;min-width:0}
.topmenu .mbtn{flex:none;display:flex;align-items:center;justify-content:center;width:42px;height:40px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
.topmenu .mbtn:hover{border-color:var(--accent)}
.topmenu .mpanel{display:none;position:absolute;right:0;top:calc(100% + 6px);min-width:190px;flex-direction:column;gap:2px;padding:6px;background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.18);z-index:50}
.topmenu .mpanel.open{display:flex}
.topmenu a.item{color:var(--ink);text-decoration:none;font-weight:600;padding:10px 14px;border-radius:8px}
.topmenu a.item:hover{background:var(--bg)}.topmenu a.item.actief{background:var(--accent);color:#14213d}
.compvak{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:14px 0}
.compvak h3{margin:0 0 10px;font-size:1.1rem}.compvak h3 a{color:inherit;text-decoration:none;border-bottom:2px solid var(--accent)}
.chips{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px}
.chip{display:flex;flex-direction:column;gap:2px;padding:9px 12px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--ink);text-decoration:none}
.chip:hover{border-color:var(--accent)}.chip b{font-size:.95rem}.chip span{font-size:.8rem;color:var(--mute)}
@media (max-width:480px){.chips{grid-template-columns:1fr 1fr}}
.topmenu .rechts{display:flex;align-items:center;gap:8px}
.topmenu .dd{position:relative}
.topmenu .tbtn{display:flex;align-items:center;gap:6px;height:40px;padding:0 12px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;font:inherit;font-weight:700;font-size:.9rem}
.topmenu .tbtn:hover{border-color:var(--accent)}
.topmenu .tpanel{display:none;position:absolute;right:0;top:calc(100% + 6px);min-width:150px;flex-direction:column;gap:2px;padding:6px;background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.18);z-index:50}
.topmenu .tpanel.open{display:flex}
.topmenu .tpanel a{color:var(--ink);text-decoration:none;font-weight:600;padding:10px 14px;border-radius:8px}
.topmenu .tpanel a:hover{background:var(--bg)}.topmenu .tpanel a.actief{background:var(--accent);color:#14213d}"""


MENU_JS = ("<script>(function(){var dd=document.querySelectorAll('.topmenu .dd');if(!dd.length)return;"
           "function z(x){dd.forEach(function(d){var p=d.querySelector('.mpanel,.tpanel'),b=d.querySelector('button');"
           "var o=(d===x)&&!p.classList.contains('open');p.classList.toggle('open',o);b.setAttribute('aria-expanded',o?'true':'false')})}"
           "dd.forEach(function(d){d.querySelector('button').addEventListener('click',function(ev){ev.stopPropagation();z(d)})});"
           "document.addEventListener('click',function(e){if(!e.target.closest('.topmenu'))z(null)});"
           "document.addEventListener('keydown',function(e){if(e.key==='Escape')z(null)})})();</script>")
MENU_ICOON = ('<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 5h14M3 10h14M3 15h14" stroke="currentColor" '
              'stroke-width="2" stroke-linecap="round" fill="none"/></svg>')
PIJL = '<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M1 3l4 4 4-4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'


def basis_taal(taal=None):
    taal = taal or TAAL
    return CFG["basis"] + ("" if taal == "nl" else "/" + taal)


def taalmap(taal):
    """'' voor Nederlands, anders 'en/', 'es/', 'de/'."""
    return "" if taal == "nl" else taal + "/"


def alt_voor(alt, taal):
    """Het adres van deze pagina in een andere taal. alt: None (geen vertaling), een tekst (voor alle talen gelijk) of een dict taal -> adres."""
    if isinstance(alt, dict):
        return alt.get(taal)
    return alt


def prefix_van(pad):
    return "../" * len([x for x in pad.split("/") if x])


def taal_hrefs(pad, alt_pad, prefix):
    """Relatieve adressen van alle taalversies van deze pagina (taal -> adres). Zonder vertaling: naar de hoofdpagina van die taal."""
    uit = {}
    wortel = prefix + ("" if TAAL == "nl" else "../")
    for t_ in TALEN:
        if t_ == TAAL:
            uit[t_] = (prefix + pad) or "./"
        else:
            a = alt_voor(alt_pad, t_)
            uit[t_] = (f"{wortel}{taalmap(t_)}{a or ''}") or "./"
    return uit


def menu(prefix, actief="", pad="", alt_pad=None):
    """Menu rechtsboven: taalknop (NL/EN) en knop met drie streepjes (Home, Clubs, Tips, Over)."""
    items = [("home", tr("home"), prefix or "./"), ("clubs", tr("clubs"), f"{prefix}club/")]
    items.append(("nieuws", tr("nieuws"), f"{prefix}{tr('nieuws_pad')}/"))
    if CFG.get("tips"):
        items.append(("tips", tr("tips"), f"{prefix}tips/"))
    if CFG.get("email"):
        items.append(("over", tr("over"), f"{prefix}over/"))
    links = ""
    for k, t, h in items:
        extra = ' actief" aria-current="page' if k == actief else ""
        links += f'<a class="item{extra}" href="{h}">{t}</a>'
    hrefs = taal_hrefs(pad, alt_pad, prefix)
    namen = {"nl": "Nederlands", "en": "English", "es": "Español", "de": "Deutsch"}
    talen = "".join(f'<a href="{hrefs[t_]}" hreflang="{t_}" lang="{t_}"{" class=actief aria-current=true" if t_ == TAAL else ""}>{namen[t_]}</a>'.replace("class=actief aria-current=true", 'class="actief" aria-current="true"')
                    for t_ in TALEN if t_ in hrefs)
    thuis = prefix or "./"
    return (f'<nav class="topmenu" aria-label="{tr("hoofdmenu")}"><a class="merk" href="{thuis}">{e(CFG.get("sitenaam", ""))}</a>'
            f'<div class="rechts"><div class="dd"><button class="tbtn" type="button" aria-label="{tr("taal_kies")}" aria-expanded="false">{TAAL.upper()}{PIJL}</button>'
            f'<div class="tpanel">{talen}</div></div>'
            f'<div class="dd"><button class="mbtn" type="button" aria-label="{tr("menu_open")}" aria-expanded="false">{MENU_ICOON}</button>'
            f'<div class="mpanel">{links}</div></div></div></nav>{MENU_JS}')


def slug(tekst):
    t = unicodedata.normalize("NFKD", tekst).encode("ascii", "ignore").decode().lower().replace(".", "")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def aware(s):
    d = datetime.datetime.fromisoformat(s if len(s) > 10 else s + "T00:00")
    return d.replace(tzinfo=NL)


LT_A, LT_B, LT_C = "\ue000", "\ue001", "\ue002"   # onzichtbare markeringen rond een tijdstip; zie lt_verwerk()


def lt_mark(formaat, iso, tekst):
    return f"{LT_A}{formaat}|{iso}{LT_B}{tekst}{LT_C}"


def lt_plat(s):
    """Haal de markeringen weg en laat de (Nederlandse) tekst staan: voor titels, meta-tekst, JSON-LD, agenda-bestanden."""
    return re.sub(LT_A + r"[^" + LT_B + "]*" + LT_B + "|" + LT_C, "", s)


def lt_verwerk(html_):
    """Zet de markeringen in de zichtbare tekst om in <time class="lt" ...> (het script in de pagina rekent het om naar de tijdzone van de bezoeker);
    overal anders (hoofd van de pagina, attributen, scripts) blijft de Nederlandse tekst staan."""
    if LT_A not in html_:
        return html_
    kop, sep, rest = html_.partition("<body")
    delen = re.split(r"(<[^>]*>)", rest)
    uit, binnen = [], None
    mark = re.compile(LT_A + r"([a-z])\|([^" + LT_B + r"]*)" + LT_B + r"(.*?)" + LT_C, re.S)
    for d in delen:
        if d.startswith("<"):
            m = re.match(r"<(/?)(script|style|title|textarea)\b", d, re.I)
            if m:
                binnen = None if m.group(1) else m.group(2).lower()
            uit.append(lt_plat(d))
        elif binnen:
            uit.append(lt_plat(d))
        else:
            uit.append(mark.sub(lambda m: f'<time class="lt" data-f="{m.group(1)}" datetime="{m.group(2)}">{m.group(3)}</time>', d))
    return lt_plat(kop) + sep + "".join(uit)


LT_JS = ("<script>(function(){var T=document.documentElement.lang,LL={nl:'nl-NL',en:'en-GB',es:'es-ES',de:'de-DE'},WW={nl:' om ',en:' at ',es:' a las ',de:' um '},"
         "NN={nl:'Nederlandse tijd: ',en:'Dutch time: ',es:'Hora neerlandesa: ',de:'Niederländische Zeit: '},L=LL[T]||'en-GB';"
         "document.querySelectorAll('time.lt').forEach(function(t){var d=new Date(t.getAttribute('datetime'));if(isNaN(d))return;"
         "var k=t.getAttribute('data-f')==='k',o=t.textContent,"
         "tijd=d.toLocaleTimeString(L,{hour:'2-digit',minute:'2-digit'}),"
         "dag=k?d.toLocaleDateString(L,{weekday:'short',day:'numeric',month:'short'}):d.toLocaleDateString(L,{weekday:'long',day:'numeric',month:'long',year:'numeric'});"
         "t.textContent=k?dag+' '+tijd:dag+(WW[T]||' at ')+tijd;t.title=(NN[T]||'Dutch time: ')+o;});})();</script>")


def datum(s, met_tijd=True):
    d = aware(s)
    uit = f"{DAGEN[TAAL][d.weekday()]} {d.day} {MAANDEN[TAAL][d.month - 1]} {d.year}"
    if met_tijd and len(s) > 10:
        return lt_mark("l", d.isoformat(), f"{uit}{tr('om')}{d:%H:%M}")
    return uit


def mini_markdown(tekst):
    uit = []
    for blok in re.split(r"\n\s*\n", tekst.strip()):
        regels = [r for r in blok.splitlines() if r.strip() and not r.startswith("#") or r.startswith("##")]
        if not regels:
            continue
        if regels[0].startswith("## "):
            uit.append(f"<h3>{e(regels[0][3:].strip())}</h3>")
            regels = regels[1:]
        if not regels:
            continue

        def inline(x):
            x = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(x))
            # [tekst](adres): alleen https-adressen en adressen binnen de site
            return re.sub(r"\[(.+?)\]\(((?:https://|/)[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', x)
        if all(r.lstrip().startswith("- ") for r in regels):
            uit.append("<ul>" + "".join(f"<li>{inline(r.lstrip()[2:])}</li>" for r in regels) + "</ul>")
        else:
            uit.append("<p>" + inline(" ".join(r.strip() for r in regels)) + "</p>")
    return "\n".join(uit)


def lees_verhaal(pad):
    """Lees een .md-bestand met kopgegevens (titel, beschrijving, ...) tussen --- regels. Tegen Windows-regeleinden en BOM bestand."""
    if not pad.exists():
        return {}, ""
    tekst = pad.read_text(encoding="utf-8").lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    meta = {}
    m = re.match(r"^\s*---[ \t]*\n(.*?)\n---[ \t]*(?:\n(.*))?$", tekst, re.S)
    if m:
        for regel in m.group(1).splitlines():
            k, _, v = regel.partition(":")
            v = v.strip()
            if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            if k.strip():
                meta[k.strip().lower()] = v
        tekst = m.group(2) or ""
    return meta, tekst


def p1_url(club, dag, plaats):
    """Affiliate-link naar P1 Travel voor een thuiswedstrijd, of None. plaats = home / club / wedstrijd (komt in de adref, zodat P1 ziet waar de klik vandaan komt)."""
    v = P1.get("nl" if TAAL == "nl" else "com", {}).get(f"{club}|{dag}")
    if not v:
        return None
    sl_ = WED_SLUG.get((club, dag)) or f"{club}-{dag}"
    adref = f"{TAAL}-{plaats}-{sl_}"[:80]
    return f"https://p1travel.prf.hn/click/camref:{v['camref']}/pubref:footballticketscout/ar:{adref}/destination:{v['dest']}"


def p1_regel(url, club, dag, plaats):
    """Korte advertentieregel voor onder een wedstrijdkaart."""
    return (f'<div class="p1" style="font-size:.9rem;margin-top:8px;padding-top:8px;border-top:1px dashed var(--line)">'
            f'<span class="mute" style="font-size:.75rem;text-transform:uppercase;letter-spacing:.04em;margin-right:6px">{e(tr("p1_kort_adv"))}</span>'
            f'{e(tr("p1_kort_voor"))}<a href="{e(url)}" rel="sponsored nofollow noopener" target="_blank" '
            f'onclick="window.ftsEvent&&ftsEvent(\'p1_klik\',{{wedstrijd:\'{club}-{dag}\',taal:\'{TAAL}\',plaats:\'{plaats}\'}})"><strong>{e(tr("p1_kort_link"))}</strong></a>{e(tr("p1_kort_na"))}</div>')


def kaartje(w, club_naam, club_url, vandaag, href=None, meld_club=None, club_pag=None, p1_plaats=None):
    aftrap = datum(w["aftrap"])
    labels = ""
    if w.get("nu"):
        labels += f'<span class="label nu">{tr("nu")}</span>'
    if w.get("info"):
        labels += f'<span class="label info">{tr("info")}</span>'
    fases = ""
    for f in sorted(w.get("fases", []), key=lambda x: x[1]):
        voorbij = aware(f[1]) < vandaag
        fases += (f'<div class="fase{" voorbij" if voorbij else ""}"><span>{e(f[2] if len(f) > 2 else f[0])}</span>'
                  f'<span>{e(datum(f[1]))}{tr("gestart") if voorbij else ""}</span></div>')
    noot = f'<div class="mute" style="font-size:.9rem">{e(w["noot"])}</div>' if w.get("noot") else ""
    if str(w.get("bron", "")).startswith("http"):
        bron_dom = re.sub(r"^https?://(www\.)?", "", w["bron"]).split("/")[0]
        noot += f'<div class="mute" style="font-size:.85rem">{tr("bron_lbl")}: <a href="{e(w["bron"])}" rel="noopener nofollow">{e(bron_dom)}</a></div>'
    if club_pag:
        noot += f'<div class="mute" style="font-size:.85rem"><a href="{e(club_pag)}">{e(tr("club_pagina", naam=club_naam))}</a></div>'
    if CFG.get("email"):
        _d = w["aftrap"][:10]
        _mail = (f'mailto:{CFG["email"]}?subject=' + quote(tr("fb_subj", club=club_naam, tegen=w["tegen"], datum=_d))
                 + "&body=" + quote(tr("fb_body", club=club_naam, tegen=w["tegen"], datum=_d)))
        noot += (f'<div class="mute" style="font-size:.85rem"><a data-ev="klopt_niet_klik" data-club="{e(w.get("club", ""))}" '
                 f'href="{e(_mail)}">{e(tr("klopt_niet"))}</a></div>')
    if meld_club and w.get("info") and not w.get("fases") and not w.get("nu"):
        noot += melding_formulier(meld_club, club_naam, w["tegen"], w["aftrap"][:10])
    if p1_plaats and w.get("club"):
        _u = p1_url(w["club"], w["aftrap"][:10], p1_plaats)
        if _u:
            noot += p1_regel(_u, w["club"], w["aftrap"][:10], p1_plaats)
    titel = f'{bol(w.get("club", ""))}{e(club_naam)} – {e(w["tegen"])}'
    if href:
        titel = f'<a href="{e(href)}">{titel}</a>'
    return (f'<div class="kaart"><b>{titel}</b>{labels}<div class="mute">{e(w["comp"])} · {e(aftrap)}</div>{fases}{noot}</div>')


def voet(prefix):
    tips = f'<a href="{prefix}tips/">{tr("voet_tips")}</a> · ' if CFG.get("tips") else ""
    return (f'<p class="mute">{tips}<a href="{prefix}over/">{tr("voet_over")}</a> · <a href="{prefix}privacy/">{tr("voet_privacy")}</a>'
            f' · <a href="https://www.instagram.com/footballticketscout/" target="_blank" rel="noopener me">Instagram</a>'
            f' · <a href="#" onclick="window.cookieInstellingen&&cookieInstellingen();return false">{tr("voet_cookie")}</a></p>')


def analytics_tag(prefix):
    if not CFG.get("ga"):
        return ""
    wortel = prefix + ("" if TAAL == "nl" else "../")
    return f'<script defer src="{wortel}consent.js" data-ga="{e(CFG["ga"])}" data-privacy="{prefix}privacy/" data-lang="{TAAL}"></script>'


def hreflang_tags(pad, alt_pad):
    if alt_pad is None:
        return ""
    adressen = {TAAL: f"{CFG['basis']}/{taalmap(TAAL)}{pad}"}
    for t_ in TALEN:
        if t_ != TAAL and alt_voor(alt_pad, t_) is not None:
            adressen[t_] = f"{CFG['basis']}/{taalmap(t_)}{alt_voor(alt_pad, t_)}"
    tags = "".join(f'<link rel="alternate" hreflang="{t_}" href="{e(adressen[t_])}">' for t_ in TALEN if t_ in adressen)
    return tags + f'<link rel="alternate" hreflang="x-default" href="{e(adressen.get("nl") or adressen[TAAL])}">'


MELD_JS = """<script>(function(){var h=location.hash;if(h.indexOf("#meld")===0){var d=document.getElementById(h.slice(1));if(d){d.open=true;d.scrollIntoView()}}})();document.addEventListener("submit",function(ev){var f=ev.target;if(!f.classList||!f.classList.contains("meld"))return;ev.preventDefault();
var s=f.querySelector(".meld-status"),b=f.querySelector("button");b.disabled=true;
fetch(f.dataset.url+"/aanmelden",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:f.querySelector("input[type=email]").value,club:f.dataset.club,naam:f.dataset.naam,tegen:f.dataset.tegen,datum:f.dataset.datum,taal:f.dataset.taal,website:f.querySelector(".hp").value})})
.then(function(r){if(r.ok){if(window.ftsEvent)ftsEvent("aanmelding_gelukt",{club:f.dataset.club});s.textContent=f.dataset.ok;f.querySelector("input[type=email]").value=""}else{r.json().catch(function(){return {}}).then(function(j){s.textContent=r.status==429?f.dataset.druk:f.dataset.fout+" ("+(j.fout||r.status)+")";b.disabled=false})}})
.catch(function(){s.textContent=f.dataset.fout;b.disabled=false})});</script>"""


ICS_STAMP = "20260101T000000Z"


def _ics_tekst(t):
    return str(t).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _ics_vouw(regel):
    """Regels in een agendabestand mogen maximaal 75 bytes lang zijn; langere regels worden gevouwen."""
    b = regel.encode("utf-8")
    if len(b) <= 75:
        return regel
    delen, eerste = [], True
    while b:
        n = 75 if eerste else 74
        stuk = b[:n]
        while True:
            try:
                tekst = stuk.decode("utf-8")
                break
            except UnicodeDecodeError:
                stuk = stuk[:-1]
        delen.append(tekst if eerste else " " + tekst)
        b = b[len(stuk):]
        eerste = False
    return "\r\n".join(delen)


def maak_ics(k, naam, wedstrijden, pagina_url):
    """Agendabestand (.ics) met alle bekende verkoopmomenten van een club; bezoekers kunnen zich erop abonneren."""
    grens = vandaag_ics() - datetime.timedelta(days=1)
    regels = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Football Ticket Scout//NL", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
              "X-WR-CALNAME:" + _ics_tekst(tr("ics_naam", naam=naam)), "X-WR-TIMEZONE:Europe/Amsterdam",
              "REFRESH-INTERVAL;VALUE=DURATION:P1D", "X-PUBLISHED-TTL:P1D"]
    n = 0
    for w in sorted(wedstrijden, key=lambda x: x["aftrap"]):
        for i, f in enumerate(sorted(w.get("fases", []), key=lambda x: x[1])):
            start = aware(f[1])
            if start < grens:
                continue
            label = f[2] if len(f) > 2 and f[2] else f[0]
            titel = tr("ics_titel", naam=naam, tegen=w["tegen"], fase=label)
            uid = f"{k}-{w['aftrap'][:10]}-{f[0]}-{i}@footballticketscout.com"
            beschr = f"{label}. {naam} – {w['tegen']} ({w['comp']}, {lt_plat(datum(w['aftrap']))}). {pagina_url}"
            regels += ["BEGIN:VEVENT", "UID:" + uid, "DTSTAMP:" + ICS_STAMP]
            if len(f[1]) <= 10:
                dag_ = start.date()
                regels += [f"DTSTART;VALUE=DATE:{dag_:%Y%m%d}", f"DTEND;VALUE=DATE:{dag_ + datetime.timedelta(days=1):%Y%m%d}"]
            else:
                u = start.astimezone(datetime.timezone.utc)
                regels += [f"DTSTART:{u:%Y%m%dT%H%M%SZ}", f"DTEND:{u + datetime.timedelta(minutes=15):%Y%m%dT%H%M%SZ}"]
            regels += ["SUMMARY:" + _ics_tekst(titel), "DESCRIPTION:" + _ics_tekst(beschr), "URL:" + pagina_url]
            if len(f[1]) > 10:
                regels += ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + _ics_tekst(titel), "TRIGGER:-PT30M", "END:VALARM"]
            regels.append("END:VEVENT")
            n += 1
    regels.append("END:VCALENDAR")
    return "\r\n".join(_ics_vouw(r) for r in regels) + "\r\n", n


def vandaag_ics():
    return datetime.datetime.now(NL)


def melding_formulier(club, naam, tegen="", datum="", privacy="../../privacy/", titel=""):
    TAAL_FORM = TAAL if TAAL in ("nl", "en") else "en"   # de meldingenserver kent alleen nl en en; es en de krijgen voorlopig Engelse mails
    """Inschrijfformulier voor de e-mailmelding; alleen als site.json een meldingen_url heeft."""
    if not CFG.get("meldingen_url"):
        return ""
    kop = titel or (tr("meld_wed") if datum else tr("meld_club", naam=naam))
    return (f'<details class="meldblok" id="{"meld-" + datum if datum else "meld"}"><summary>{e(kop)}</summary>'
            f'<form class="meld" data-url="{e(CFG["meldingen_url"])}" data-club="{e(club)}" data-naam="{e(naam)}" data-tegen="{e(tegen)}" data-datum="{e(datum)}" data-taal="{TAAL_FORM}" '
            f'data-ok="{e(tr("meld_ok"))}" data-fout="{e(tr("meld_fout"))}" data-druk="{e(tr("meld_druk"))}">'
            f'<input type="email" required maxlength="254" autocomplete="email" placeholder="{e(tr("meld_email"))}" aria-label="{e(tr("meld_email"))}">'
            f'<input type="text" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">'
            f'<button type="submit">{e(tr("meld_knop"))}</button>'
            f'<label>{tr("meld_akkoord", privacy=e(privacy))}</label><span class="meld-status" role="status"></span></form></details>')


INDEX_MELD_FUNCTIE = """const MELD_LBL=T("Mail mij als het verkoopmoment bekend is","E-mail me when the sale moment is known","Avísame por correo cuando se conozca el momento de venta","Benachrichtige mich per E-Mail, sobald der Verkaufstermin bekannt ist");
function slugNaam(t){return t.normalize("NFKD").replace(/[^\\x00-\\x7F]/g,"").toLowerCase().replace(/\\./g,"").replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"")}
function meldKnop(r,c){return r.info&&!r.nu?`<div class="note"><a href="club/${slugNaam(c.naam)}/#meld-${r.w.aftrap.slice(0,10)}">\\u{1F514} ${MELD_LBL}</a></div>`:""}
"""


INDEX_WED_FUNCTIE = """function slugNaamW(t){return t.normalize("NFKD").replace(/[^\\x00-\\x7F]/g,"").toLowerCase().replace(/\\./g,"").replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"")}
function wedKop(c,w,af){const t=c.naam+" \u2013 "+w.tegen;const n=new Date();n.setHours(0,0,0,0);if(af<n)return t;return `<a class="matchlink" href="wedstrijd/${slugNaamW(c.naam)}-${slugNaamW(w.tegen)}-${w.aftrap.slice(0,10)}/">${t}</a>`}
"""


def patch_index_wedstrijd(s):
    """Maak op de hoofdpagina de wedstrijdtitel een link naar de wedstrijdpagina (alleen voor komende wedstrijden). Mag vaker draaien."""
    if "function wedKop(" in s:
        return s
    oud = '<div class="match">${c.naam} \u2013 ${r.w.tegen}</div>'.replace("\\u2013", "\u2013")
    oud = '<div class="match">${c.naam} – ${r.w.tegen}</div>'
    if oud not in s or "function toon(){" not in s or "</style>" not in s:
        print("LET OP: wedstrijdlinks niet op de hoofdpagina gezet (onderdeel niet gevonden)")
        return s
    s = s.replace(oud, '<div class="match">${wedKop(c,r.w,af)}</div>', 1)
    s = s.replace("function toon(){", INDEX_WED_FUNCTIE + "function toon(){", 1)
    return s.replace("</style>", ".match a{color:inherit;text-decoration:none}.match a:hover{text-decoration:underline}</style>", 1)


INDEX_CLUB_FUNCTIE = """function slugClub(t){return t.normalize("NFKD").replace(/[^\\x00-\\x7F]/g,"").toLowerCase().replace(/\\./g,"").replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"")}
function clubLink(c){const s=slugClub(c.naam);return CLUBPAG.has(s)?`<a href="club/${s}/">${T("Clubpagina ","Club page ","Página del club ","Vereinsseite ")}${c.naam}</a>`:""}
"""


def patch_index_clubpagina(s, clubslugs):
    """Zet op elke wedstrijdkaart op de hoofdpagina ook een link naar de eigen clubpagina. De lijst met bestaande clubpagina's wordt elke run ververst."""
    lijst = "const CLUBPAG=new Set(" + json.dumps(sorted(clubslugs)) + ");/*CLUBPAG*/"
    if "/*CLUBPAG*/" in s:
        return re.sub(r"const CLUBPAG=new Set\(.*?\);/\*CLUBPAG\*/", lambda m: lijst, s, flags=re.S)
    oud = "${L.ticketpagina}${c.naam}</a></div></div>"
    if oud not in s or "function toon(){" not in s:
        print("LET OP: clubpaginalink niet op de hoofdpagina gezet (onderdeel niet gevonden)")
        return s
    s = s.replace(oud, "${L.ticketpagina}${c.naam}</a>${clubLink(c)}</div></div>", 1)
    return s.replace("function toon(){", lijst + "\n" + INDEX_CLUB_FUNCTIE + "function toon(){", 1)


INDEX_P1_FUNCTIE = """function p1Regel(w){const u=P1L[w.club+"|"+w.aftrap.slice(0,10)];if(!u)return"";const id=w.club+"-"+w.aftrap.slice(0,10);return `<div class="p1"><span class="p1adv">${P1T[0]}</span> ${P1T[1]}<a href="${u}" rel="sponsored nofollow noopener" target="_blank" onclick="window.ftsEvent&&ftsEvent('p1_klik',{wedstrijd:'${id}',taal:'${LANG}',plaats:'home'})"><strong>${P1T[2]}</strong></a>${P1T[3]}</div>`}
"""
P1_CSS = ".p1{font-size:.9rem;margin:10px 0 0;padding-top:8px;border-top:1px dashed rgba(128,128,128,.4)}.p1adv{font-size:.75rem;text-transform:uppercase;letter-spacing:.04em;opacity:.7;margin-right:6px}"


def patch_index_p1(s, wedstrijden):
    """Hoofdpagina: onder elke wedstrijdkaart met een P1-aanbod een korte advertentieregel. De linklijst en teksten worden elke run ververst."""
    links = {}
    for w in wedstrijden:
        if w.get("club") and aware(w["aftrap"]).date() >= datetime.datetime.now(NL).date():
            u = p1_url(w["club"], w["aftrap"][:10], "home")
            if u:
                links[f'{w["club"]}|{w["aftrap"][:10]}'] = u
    teksten = [tr("p1_kort_adv"), tr("p1_kort_voor"), tr("p1_kort_link"), tr("p1_kort_na")]
    lijst = ("const P1L=" + json.dumps(links, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
             + ";const P1T=" + json.dumps(teksten, ensure_ascii=False) + ";/*P1*/")
    if "/*P1*/" in s:
        return re.sub(r"const P1L=.*?;/\*P1\*/", lambda m: lijst, s, flags=re.S)
    oud = '<div class="foot">${r.w.bron?'
    if oud not in s or "function toon(){" not in s or "</style>" not in s:
        print("LET OP: P1-regel niet op de hoofdpagina gezet (onderdeel niet gevonden)")
        return s
    s = s.replace(oud, "${p1Regel(r.w)}" + oud, 1)
    s = s.replace("function toon(){", lijst + "\n" + INDEX_P1_FUNCTIE + "function toon(){", 1)
    return s.replace("</style>", P1_CSS + "</style>", 1)


INDEX_KLEUR_FUNCTIE = """function kl(k){return KL[k]?'<i class="kl" aria-hidden="true" style="background:'+KL[k]+'"></i>':""}
"""


def patch_index_kleur(s):
    """Zet een bolletje met de clubkleuren voor de wedstrijdtitel op de hoofdpagina. De kleurenlijst wordt elke run ververst."""
    lijst = "const KL=" + json.dumps(KLEUR, ensure_ascii=False, separators=(",", ":")) + ";/*KLEUR*/"
    if "/*KLEUR*/" in s:
        return re.sub(r"const KL=.*?;/\*KLEUR\*/", lambda m: lijst, s, flags=re.S)
    oud = '<div class="match">'
    if oud not in s or "function toon(){" not in s or "</style>" not in s:
        print("LET OP: clubkleuren niet op de hoofdpagina gezet (onderdeel niet gevonden)")
        return s
    s = s.replace(oud, '<div class="match">${kl(r.w.club)}', 1)
    s = s.replace("function toon(){", lijst + "\n" + INDEX_KLEUR_FUNCTIE + "function toon(){", 1)
    return s.replace("</style>", KL_CSS + "</style>", 1)


INDEX_BAND_FUNCTIE = """function kb(k){return KB[k]?'<div class="kband" aria-hidden="true" style="background:'+KB[k]+'"></div>':""}
"""


def patch_index_band_status(s):
    """Hoofdpagina: kleurband boven elke wedstrijdkaart en opvallender statuslabels. Mag vaker draaien."""
    lijst = "const KB=" + json.dumps(KLEUR_BAND, ensure_ascii=False, separators=(",", ":")) + ";/*KB*/"
    if "/*KB*/" in s:
        return re.sub(r"const KB=.*?;/\*KB\*/", lambda m: lijst, s, flags=re.S)
    oud = '<div class="ticket"><div class="head">'
    if oud not in s or "function kl(" not in s:
        print("LET OP: kleurband niet op de hoofdpagina gezet (onderdeel niet gevonden)")
        return s
    s = s.replace(oud, '<div class="ticket">${kb(r.w.club)}<div class="head">', 1)
    s = s.replace('class="band often-available" style="margin-left:6px">', 'class="band st-nu" style="margin-left:6px">', 1)
    s = s.replace('class="band variable" style="margin-left:6px">', 'class="band st-volgt" style="margin-left:6px">', 1)
    s = s.replace("function kl(", lijst + "\n" + INDEX_BAND_FUNCTIE + "function kl(", 1)
    return s.replace("</style>", KL_CSS[KL_CSS.index(".kband"):] + "</style>", 1)


def patch_index_donker(s):
    """Hoofdpagina in donkere modus: gewone links leesbaar maken (stonden standaard donkerblauw op donker). Mag vaker draaien."""
    if "/*DONKER*/" in s or "</style>" not in s:
        return s
    return s.replace("</style>", KL_CSS_INDEX + "</style>", 1)


INDEX_EXTRA_JS = r"""function favs(){try{return JSON.parse(localStorage.getItem("fts_fav")||"[]")}catch(e){return []}}
function favSet(a){try{localStorage.setItem("fts_fav",JSON.stringify(a))}catch(e){}}
function favOk(k){const c=document.getElementById("fFav");return !(c&&c.checked)||favs().indexOf(k)>=0}
function favKnop(k){const a=favs().indexOf(k)>=0;return `<button type="button" class="fav${a?" aan":""}" data-fav="${k}" data-ev="favoriet_klik" data-club="${k}" aria-pressed="${a}" title="${T("Volg deze club","Follow this club","Seguir este club","Diesem Verein folgen")}">${a?"\u2605":"\u2606"}</button>`}
const FB_MAIL="__MAIL__";
function fbLink(c,w){if(!FB_MAIL)return "";const t=c.naam+" \u2013 "+w.tegen+" ("+w.aftrap.slice(0,10)+")";
  const sub=T("Klopt niet: ","Something wrong: ","Hay un error: ","Stimmt nicht: ")+t, body=T("Wat klopt er niet?\n\n\n(Wedstrijd: ","What is wrong?\n\n\n(Match: ","¿Qué no es correcto?\n\n\n(Partido: ","Was stimmt nicht?\n\n\n(Spiel: ")+t+")";
  return `<a class="fb" data-ev="klopt_niet_klik" data-club="${w.club}" href="mailto:${FB_MAIL}?subject=${encodeURIComponent(sub)}&body=${encodeURIComponent(body)}">${T("Klopt dit niet?","Something wrong?","¿Hay algún error?","Stimmt etwas nicht?")}</a>`}
const LIMIET=30;/*EXTRA*/
"""
INDEX_EXTRA_CSS = ".fav{background:none;border:0;font-size:1.15rem;line-height:1;cursor:pointer;color:var(--mute);margin-left:8px;padding:0 2px;vertical-align:middle}.fav.aan{color:var(--accent)}.fav:hover{color:var(--accent)}.meer{text-align:center;margin:18px 0}.meer button{font:inherit;font-weight:600;padding:10px 22px;border-radius:10px;border:2px solid var(--ink);background:var(--card);color:var(--ink);cursor:pointer}.foot a.fb{color:var(--mute);font-size:.85rem}"


def patch_index_extra(s, taal, mail):
    """Hoofdpagina: eerst 30 kaarten met 'toon meer', ster voor 'Mijn clubs' (alleen in de browser van de bezoeker) en 'Klopt dit niet?'-link. Mag vaker draaien."""
    if "/*EXTRA*/" in s:
        return s
    vervangingen = [
        ("${wedKop(c,r.w,af)}</div>", "${wedKop(c,r.w,af)}${favKnop(r.w.club)}</div>"),
        ("${clubLink(c)}</div></div>", "${clubLink(c)}${fbLink(c,r.w)}</div></div>"),
        ("  rijen.forEach(r=>{\n    const c=CLUBS[r.w.club]", "  (window.fts_alles?rijen:rijen.slice(0,LIMIET)).forEach(r=>{\n    const c=CLUBS[r.w.club]"),
        ("  if(!html) html=", "  const fc0=document.getElementById(\"fFav\");\n  if(rijen.length>LIMIET&&!window.fts_alles) html+=`<p class=\"meer\"><button type=\"button\" id=\"meer\">${T(\"Toon meer\",\"Show more\",\"Mostrar más\",\"Mehr anzeigen\")} (${rijen.length-LIMIET})</button></p>`;\n"
         "  if(!html&&fc0&&fc0.checked&&!favs().length) html=`<p class=\"empty\">${T(\"Je hebt nog geen clubs gekozen. Klik op de ster bij een wedstrijd om een club te volgen.\",\"You have not picked any clubs yet. Tap the star next to a match to follow a club.\",\"Todavía no has elegido ningún club. Toca la estrella junto a un partido para seguir a un club.\",\"Du hast noch keine Vereine gewählt. Tippe auf den Stern neben einem Spiel, um einem Verein zu folgen.\")}</p>`;\n  if(!html) html="),
        ("  $(\"list\").innerHTML=html;", "  $(\"list\").innerHTML=html;\n  const mb=$(\"meer\");if(mb)mb.onclick=()=>{window.fts_alles=true;toon()};\n"
         "  document.querySelectorAll(\".fav\").forEach(b=>b.onclick=()=>{const k=b.dataset.fav,a=favs(),i=a.indexOf(k);if(i>=0)a.splice(i,1);else a.push(k);favSet(a);toon()});"),
        ("WEDSTRIJDEN.filter(w=>CLUBS[w.club]&&", "WEDSTRIJDEN.filter(w=>CLUBS[w.club]&&favOk(w.club)&&"),
        ("[\"fComp\",\"fClub\",\"fPast\",\"fVan\",\"fTot\"].forEach(i=>$(i).addEventListener(\"change\",toon));",
         "[\"fComp\",\"fClub\",\"fPast\",\"fVan\",\"fTot\",\"fFav\"].forEach(i=>$(i).addEventListener(\"change\",()=>{window.fts_alles=false;if(i===\"fFav\"){try{localStorage.setItem(\"fts_favaan\",$(i).checked?\"1\":\"0\")}catch(e){}}toon()}));\n"
         "try{if(localStorage.getItem(\"fts_favaan\")===\"1\"&&favs().length)$(\"fFav\").checked=true}catch(e){}"),
    ]
    for oud, nieuw in vervangingen:
        if oud not in s:
            print("LET OP: onderdeel voor Mijn clubs/toon meer niet gevonden op de hoofdpagina:", oud[:50])
            return s
    for oud, nieuw in vervangingen:
        s = s.replace(oud, nieuw, 1)
    anker = re.search(r'id="fPast">[^<]*</label>', s)
    if not anker or "function toon(){" not in s:
        print("LET OP: filter 'Alleen mijn clubs' niet op de hoofdpagina gezet")
        return s
    s = s[:anker.end()] + f'<label class="chk"><input type="checkbox" id="fFav"> {e(TXT["nl"]["fav_label"])}</label>' + s[anker.end():]
    s = s.replace("function toon(){", INDEX_EXTRA_JS.replace("__MAIL__", e(mail or "")) + "function toon(){", 1)
    return s.replace("</style>", INDEX_EXTRA_CSS + "</style>", 1)


def patch_index_meld(s):
    """Zet op de hoofdpagina bij 'Verkoopinfo volgt' een knop die naar het meldingenformulier op de clubpagina springt."""
    if "function meldKnop" in s:
        return s
    anker = "+schatting(r)+`"   # volgt daarna <div class="foot"> of (met P1) ${p1Regel(r.w)}<div class="foot">
    if s.count(anker) != 1 or "function toon(){" not in s:
        print("LET OP: meldingenknop niet op de hoofdpagina gezet (onderdeel niet gevonden)")
        return s
    s = s.replace(anker, "+schatting(r)+meldKnop(r,c)+`", 1)
    return s.replace("function toon(){", INDEX_MELD_FUNCTIE + "function toon(){", 1)


def seo_ld(url, titel, gecontroleerd, faq=None):
    """WebPage met dateModified, en eventueel een FAQPage, als schema.org-gegevens."""
    lijst = [{"@context": "https://schema.org", "@type": "WebPage", "name": titel, "url": url, "inLanguage": TAAL,
              "dateModified": gecontroleerd, "isPartOf": {"@type": "WebSite", "name": CFG["sitenaam"], "url": CFG["basis"]}}]
    if faq:
        lijst.append({"@context": "https://schema.org", "@type": "FAQPage",
                      "mainEntity": [{"@type": "Question", "name": v, "acceptedAnswer": {"@type": "Answer", "text": a}} for v, a in faq]})
    return '<script type="application/ld+json">' + json.dumps(lijst, ensure_ascii=False) + "</script>"


def faq_html(faq):
    """Zichtbaar FAQ-blok; dezelfde vragen gaan als FAQPage in de schema.org-gegevens."""
    return f"<h2>{tr('faq')}</h2>" + "".join(f"<h3>{e(v)}</h3><p>{e(a)}</p>" for v, a in faq)


PAGINA_HASH = {}   # (taal, pad) -> vingerafdruk van de inhoud, voor de lastmod in de sitemap


def hash_voor_sitemap(html_):
    """Vingerafdruk van een pagina zonder de datum van vandaag, zodat alleen echte wijzigingen een nieuwe lastmod geven."""
    nu = datetime.datetime.now(NL)
    iso = nu.date().isoformat()
    tekst = html_.replace(iso, "").replace(datum(iso, False), "")
    return hashlib.md5(tekst.encode("utf-8")).hexdigest()


OG_MAP = ROOT / "og"
OG_VERSIE = "1"
OG_HTML = """<!DOCTYPE html><html><body style="margin:0;width:1200px;height:630px;background:#f3f1ec;font-family:Inter,'Segoe UI','Helvetica Neue',Arial,'DejaVu Sans',sans-serif;color:#14213d;position:relative;overflow:hidden">
<div style="height:36px;background:__BAND__"></div>
<div style="padding:70px 80px 0">
<div style="display:flex;align-items:center;gap:40px"><div style="width:160px;height:160px;border-radius:50%;background:__CSS__;box-shadow:inset 0 0 0 5px rgba(0,0,0,.25);flex:none"></div>
<div style="font-size:__GROOT__px;font-weight:800;line-height:1.05">__NAAM__</div></div>
<div style="margin-top:60px;font-size:48px;font-weight:700;color:#5b6378">Kaartverkoop &middot; Ticket sales</div>
<div style="margin-top:14px;font-size:34px;color:#5b6378">Wanneer gaat de verkoop open? &middot; When do tickets go on sale?</div></div>
<div style="position:absolute;left:80px;bottom:62px;font-size:36px;font-weight:800">__SITE__</div>
<div style="position:absolute;right:80px;bottom:64px;font-size:30px;color:#5b6378">footballticketscout.com</div>
<div style="position:absolute;left:0;right:0;bottom:0;height:36px;background:__BAND__"></div></body></html>"""


def maak_og_afbeeldingen(namen, sitenaam):
    """Maak per club een plaatje (1200x630) voor als een pagina wordt gedeeld. Alleen nieuwe of gewijzigde plaatjes worden gemaakt."""
    OG_MAP.mkdir(exist_ok=True)
    try:
        stempels = json.loads((OG_MAP / "_stempel.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        stempels = {}
    alle = {"site": (sitenaam, None)}
    alle.update(namen)
    te_maken = []
    for sl, (naam, k) in alle.items():
        css = KLEUR.get(k, "#e8a500" if k is None else "#14213d")
        band = KLEUR_BAND.get(k, css)
        stempel = hashlib.md5(f"{OG_VERSIE}|{naam}|{css}|{band}".encode("utf-8")).hexdigest()
        if stempels.get(sl) != stempel or not (OG_MAP / f"{sl}.png").exists():
            te_maken.append((sl, naam, css, band, stempel))
        else:
            OG_BESCHIKBAAR.add(sl)
    if not te_maken:
        return 0
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("LET OP: deelplaatjes niet gemaakt (Playwright ontbreekt)")
        return 0
    gemaakt = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            pagina_ = browser.new_page(viewport={"width": 1200, "height": 630})
            for sl, naam, css, band, stempel in te_maken:
                groot = 100 if len(naam) <= 16 else 84 if len(naam) <= 22 else 68
                inhoud_ = (OG_HTML.replace("__BAND__", band).replace("__CSS__", css).replace("__GROOT__", str(groot))
                           .replace("__NAAM__", e(naam)).replace("__SITE__", e(sitenaam)))
                pagina_.set_content(inhoud_)
                pagina_.screenshot(path=str(OG_MAP / f"{sl}.png"), type="png")
                stempels[sl] = stempel
                OG_BESCHIKBAAR.add(sl)
                gemaakt += 1
        finally:
            browser.close()
    (OG_MAP / "_stempel.json").write_text(json.dumps(stempels, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    return gemaakt


def og_tags(club_slug):
    """Plaatje en kaarttype voor als de pagina wordt gedeeld (WhatsApp, Facebook, LinkedIn, X)."""
    naam_bestand = club_slug if club_slug and club_slug in OG_BESCHIKBAAR else "site"
    if naam_bestand not in OG_BESCHIKBAAR:
        return ""
    url = f"{CFG['basis']}/og/{naam_bestand}.png"
    return (f'<meta property="og:image" content="{e(url)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{e(url)}">')


OG_BESCHIKBAAR = set()


def pagina(titel, beschrijving, pad, inhoud, jsonld="", nav="", actief="", alt_pad="=", terug=True, og_club=None):
    """Een volledige pagina. 'pad' is het adres binnen de taalmap (bijvoorbeeld club/ajax/); alt_pad hetzelfde in de andere taal."""
    alt = pad if alt_pad == "=" else alt_pad
    prefix = prefix_van(pad)
    canonical = f"{basis_taal()}/{pad}"
    PAGINAS.append((TAAL, pad, alt))
    terugregel = f'<a class="terug" href="{prefix or "./"}">{tr("terug")}</a>\n' if terug else ""
    tijdnoot = f'<p class="mute" style="margin-top:1.4em">{tr("tijdnoot")}</p>' if tr("tijdnoot") else ""
    uit = f"""<!DOCTYPE html>
<html lang="{TAAL}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titel)}</title><meta name="description" content="{e(beschrijving)}"><link rel="canonical" href="{e(canonical)}">{hreflang_tags(pad, alt)}
<meta property="og:title" content="{e(titel)}"><meta property="og:description" content="{e(beschrijving)}"><meta property="og:type" content="website"><meta property="og:url" content="{e(canonical)}">{og_tags(og_club)}
<style>{CSS}\n{MENU_CSS}{KL_CSS}</style>{jsonld}{analytics_tag(prefix)}</head><body>{menu(prefix, actief, pad, alt)}<main>
{terugregel}{inhoud}
{nav}
<footer class="mute">{voet(prefix)}{tr("disclaimer")}{tijdnoot}</footer>
</main>{LT_JS}</body></html>"""
    uit = lt_verwerk(uit)
    PAGINA_HASH[(TAAL, pad)] = hash_voor_sitemap(uit)
    return uit


def contact_html():
    if CFG.get("email"):
        return f'<a href="mailto:{e(CFG["email"])}">{e(CFG["email"])}</a>'
    return tr("contact_fallback")


def tekstpagina_over(aantal_clubs, aantal_wedstrijden, bijgewerkt, waarom_md):
    nm = e(CFG["sitenaam"])
    if TAAL in ("es", "de"):
        if TAAL == "es":
            waarom = ("<h2>¿Por qué esta web?</h2>" + mini_markdown(waarom_md)) if waarom_md.strip() else ""
        else:
            waarom = ("<h2>Warum diese Seite?</h2>" + mini_markdown(waarom_md)) if waarom_md.strip() else ""
        return teksten_pagina.over(TAAL, nm, aantal_clubs, aantal_wedstrijden, e(datum(bijgewerkt, False)), waarom, bool(CFG.get("tips")), contact_html())
    if TAAL == "nl":
        waarom = ("<h2>Waarom deze site?</h2>" + mini_markdown(waarom_md)) if waarom_md.strip() else ""
        tips = '<p>Hulp nodig bij het kopen van kaarten? Lees onze <a href="../tips/">tips voor het kopen van wedstrijdkaarten</a>.</p>' if CFG.get("tips") else ""
        return f"""<h1>Over {nm}</h1>
<p>{nm} laat zien wanneer de kaartverkoop voor voetbalwedstrijden begint, en voor wie: seizoenkaarthouders, leden of vrije verkoop. Zo hoef je niet langs tientallen clubwebsites om te weten wanneer je moet opletten.</p>
{waarom}{tips}
<h2>Wat vind je hier?</h2>
<ul><li>Op dit moment staan er {aantal_clubs} clubs en {aantal_wedstrijden} komende thuiswedstrijden in het overzicht. Het overzicht wordt dagelijks bijgewerkt; laatst bijgewerkt op {e(datum(bijgewerkt, False))}.</li>
<li>Waar een club geen startmoment bekendmaakt, laten wij zien of de verkoop al open is of nog moet beginnen. Soms staat er een schatting bij; dat staat er dan duidelijk bij.</li></ul>
<h2>Let op</h2>
<ul><li>Verkoopmomenten kunnen veranderen. Controleer ze altijd op de officiële ticketsite van de club voordat je erop rekent.</li>
<li>Wij verkopen zelf geen tickets en zijn niet gelieerd aan de genoemde clubs of competities. Namen van clubs gebruiken wij uitsluitend om te vertellen over de kaartverkoop.</li>
<li>De verhalen over clubs, steden en stadions zijn een algemene introductie. Capaciteiten, stadionnamen en kaartregels veranderen regelmatig.</li></ul>
<h2>Een fout gevonden of een club gemist?</h2>
<p>Laat het ons weten via {contact_html()}. Wij kijken er graag naar.</p>
<p><a href="../privacy/">Lees onze privacyverklaring</a>.</p>"""
    waarom = ("<h2>Why this site?</h2>" + mini_markdown(waarom_md)) if waarom_md.strip() else ""
    tips = '<p>Need help buying tickets? Read our <a href="../tips/">tips for buying match tickets</a>.</p>' if CFG.get("tips") else ""
    return f"""<h1>About {nm}</h1>
<p>{nm} shows when ticket sales for football matches start, and for whom: season ticket holders, members or general sale. That way you do not have to visit dozens of club websites to know when to pay attention.</p>
{waarom}{tips}
<h2>What can you find here?</h2>
<ul><li>At the moment the overview contains {aantal_clubs} clubs and {aantal_wedstrijden} upcoming home matches. The overview is updated daily; last updated on {e(datum(bijgewerkt, False))}.</li>
<li>Where a club does not announce a start moment, we show whether sales are already open or still to begin. Sometimes an estimate is shown; it is then clearly marked as such.</li></ul>
<h2>Please note</h2>
<ul><li>Sale moments can change. Always check them on the club's official ticket site before relying on them.</li>
<li>We do not sell tickets ourselves and are not affiliated with the clubs or competitions mentioned. We use club names solely to describe their ticket sales.</li>
<li>The stories about clubs, cities and stadiums are a general introduction. Capacities, stadium names and ticket rules change regularly.</li></ul>
<h2>Found a mistake or missing a club?</h2>
<p>Let us know via {contact_html()}. We are happy to look into it.</p>
<p><a href="../privacy/">Read our privacy policy</a>.</p>"""


def _privacy_basis(bijgewerkt):
    nm = e(CFG["sitenaam"])
    cookies = '<a href="#" onclick="window.cookieInstellingen&&cookieInstellingen();return false">{}</a>'
    if TAAL == "nl":
        wie = e(CFG.get("beheerder") or "de beheerder van deze site")
        return f"""<h1>Privacyverklaring</h1>
<p class="mute">Laatst bijgewerkt op {e(datum(bijgewerkt, False))}</p>
<h2>Wie zijn wij?</h2>
<p>{nm} wordt beheerd door {wie}. Voor vragen over privacy kun je contact opnemen via {contact_html()}.</p>
<h2>Welke gegevens verwerken wij?</h2>
<p>Op deze site kun je geen account aanmaken en geen formulieren invullen. Wij vragen je dus niet om persoonsgegevens.</p>
<ul>
<li><strong>Instellingen op je eigen apparaat.</strong> Je keuze over cookies en, als je die gebruikt, je favoriete clubs ("Mijn clubs") bewaart je browser op je eigen apparaat. Dat wordt niet naar ons gestuurd.</li>
<li><strong>Bezoekersstatistieken (alleen met toestemming).</strong> Als je op "Accepteren" klikt, gebruiken wij Google Analytics om te zien welke pagina's worden bezocht. Google plaatst daarvoor cookies (<code>_ga</code> en <code>_ga_…</code>) en verwerkt gegevens zoals je IP-adres, apparaat- en browsergegevens, een globale locatie en de pagina's die je bekijkt. In onze rapporten zien wij alleen samengevatte cijfers en geen IP-adressen. Klik je op "Weigeren", dan wordt Google Analytics niet geladen en meten wij niets.</li>
<li><strong>Hosting.</strong> Deze site wordt aangeboden via GitHub Pages. Om de site te kunnen tonen verwerkt GitHub technische gegevens, zoals je IP-adres, in zijn serverlogboeken. Ons domein wordt beheerd bij Cloudflare.</li>
</ul>
<h2>Waarvoor en op welke grondslag?</h2>
<ul><li>Bezoekersstatistiek: om te begrijpen hoe de site wordt gebruikt en haar te verbeteren. Grondslag: jouw toestemming.</li>
<li>Het tonen van de site (hosting): grondslag is ons gerechtvaardigd belang om de site te kunnen aanbieden.</li></ul>
<h2>Hoe lang bewaren wij gegevens?</h2>
<p>Gegevens uit Google Analytics bewaren wij maximaal {e(CFG.get("bewaartermijn") or "2 maanden")}. Daarna worden ze automatisch verwijderd.</p>
<h2>Delen en doorgifte</h2>
<p>Google en GitHub zijn gevestigd in de Verenigde Staten. Gegevens kunnen daardoor buiten de Europese Economische Ruimte worden verwerkt. Dat gebeurt op basis van waarborgen die de Europese Commissie erkent, zoals het EU-VS Data Privacy Framework of standaardcontractbepalingen. Wij verkopen geen gegevens en delen ze niet met anderen dan hier genoemd.</p>
<h2>Jouw rechten</h2>
<p>Je mag vragen om inzage, correctie of verwijdering van gegevens die wij van je hebben, en bezwaar maken tegen verwerking. Omdat wij zelf geen persoonsgegevens bijhouden, bepaalt Google bij Analytics de uitvoering. Je kunt je toestemming op elk moment intrekken via {cookies.format("Cookie-instellingen")}. Heb je een klacht? Neem dan contact met ons op, of dien een klacht in bij de Autoriteit Persoonsgegevens.</p>
<h2>Links naar andere sites</h2>
<p>Wij verwijzen naar de ticketsites van clubs. Voor die sites geldt het privacybeleid van de betreffende club.</p>"""
    wie = e(CFG.get("beheerder") or "the operator of this site")
    return f"""<h1>Privacy policy</h1>
<p class="mute">Last updated on {e(datum(bijgewerkt, False))}</p>
<h2>Who are we?</h2>
<p>{nm} is operated by {wie}. For questions about privacy you can contact us via {contact_html()}.</p>
<h2>Which data do we process?</h2>
<p>On this site you cannot create an account or fill in forms. We therefore do not ask you for personal data.</p>
<ul>
<li><strong>Settings on your own device.</strong> Your browser stores your choice about cookies and, if you use it, your favourite clubs ("My clubs") on your own device. This is not sent to us.</li>
<li><strong>Visitor statistics (only with consent).</strong> If you click "Accept", we use Google Analytics to see which pages are visited. Google places cookies for this (<code>_ga</code> and <code>_ga_…</code>) and processes data such as your IP address, device and browser data, an approximate location and the pages you view. In our reports we only see summarised figures and no IP addresses. If you click "Decline", Google Analytics is not loaded and we do not measure anything.</li>
<li><strong>Hosting.</strong> This site is served through GitHub Pages. To show the site, GitHub processes technical data, such as your IP address, in its server logs. Our domain is managed at Cloudflare.</li>
</ul>
<h2>For what purpose and on what legal basis?</h2>
<ul><li>Visitor statistics: to understand how the site is used and to improve it. Legal basis: your consent.</li>
<li>Showing the site (hosting): the legal basis is our legitimate interest in being able to offer the site.</li></ul>
<h2>How long do we keep data?</h2>
<p>We keep Google Analytics data for a maximum of {e(CFG.get("bewaartermijn_en") or CFG.get("bewaartermijn") or "2 months")}. After that it is deleted automatically.</p>
<h2>Sharing and transfers</h2>
<p>Google and GitHub are based in the United States. Data may therefore be processed outside the European Economic Area. This happens on the basis of safeguards recognised by the European Commission, such as the EU-US Data Privacy Framework or standard contractual clauses. We do not sell data and do not share it with anyone other than those named here.</p>
<h2>Your rights</h2>
<p>You may ask for access to, correction or deletion of the data we hold about you, and object to processing. Because we do not keep personal data ourselves, Google carries out the request for Analytics. You can withdraw your consent at any time via {cookies.format("Cookie settings")}. Do you have a complaint? Please contact us, or file a complaint with the Dutch Data Protection Authority (Autoriteit Persoonsgegevens).</p>
<h2>Links to other sites</h2>
<p>We link to the ticket sites of clubs. The privacy policy of the club in question applies to those sites.</p>"""


def tekstpagina_privacy(bijgewerkt):
    """Privacyverklaring, met een alinea over affiliate-links als er P1-links op de site staan."""
    if TAAL in ("es", "de"):
        cookies = '<a href="#" onclick="window.cookieInstellingen&&cookieInstellingen();return false">{}</a>'
        return teksten_pagina.privacy(TAAL, e(CFG["sitenaam"]), e(CFG.get("beheerder") or ""), contact_html(), e(datum(bijgewerkt, False)),
                                      e(teksten_pagina.bewaar(TAAL, CFG.get("bewaartermijn"))), cookies, bool(CFG.get("meldingen_url")), bool(P1.get("com")))
    tekst = _tekstpagina_privacy_meldingen(bijgewerkt)
    if not P1.get("nl" if TAAL == "nl" else "com"):
        return tekst
    if TAAL == "nl":
        a, b = "<h2>Links naar andere sites</h2>", ("<h2>Affiliate-links</h2>\n<p>Op sommige wedstrijdpagina's staat een link naar P1 Travel, gemarkeerd als advertentie. Klik je erop en koop je daar iets, dan ontvangen wij via het affiliatenetwerk Partnerize een commissie. Voor jou verandert de prijs niet. Als je op de link klikt, geven wij de pagina waarvandaan je kwam door aan Partnerize en P1 Travel, zodat zij de aankoop aan ons kunnen toekennen. Partnerize en P1 Travel kunnen daarvoor eigen cookies plaatsen; daarvoor geldt hun privacybeleid. Wij meten het klikken op de link alleen als je Google Analytics hebt geaccepteerd.</p>\n")
    else:
        a, b = "<h2>Links to other sites</h2>", ("<h2>Affiliate links</h2>\n<p>Some match pages contain a link to P1 Travel, marked as an advertisement. If you click it and buy something there, we receive a commission through the affiliate network Partnerize. The price does not change for you. When you click the link, we pass on the page you came from to Partnerize and P1 Travel, so that they can attribute the purchase to us. Partnerize and P1 Travel may place their own cookies for this; their privacy policies apply. We only measure clicks on the link if you have accepted Google Analytics.</p>\n")
    return tekst.replace(a, b + a, 1)


def _tekstpagina_privacy_meldingen(bijgewerkt):
    """Privacyverklaring; met een alinea over e-mailmeldingen als die functie aan staat."""
    tekst = _privacy_basis(bijgewerkt)
    if not CFG.get("meldingen_url"):
        return tekst
    if TAAL == "nl":
        vervangingen = [
            ("Op deze site kun je geen account aanmaken en geen formulieren invullen. Wij vragen je dus niet om persoonsgegevens.",
             "Op deze site kun je geen account aanmaken. Alleen als je je aanmeldt voor een e-mailmelding vragen wij om je e-mailadres."),
            ("<ul>\n<li><strong>Instellingen op je eigen apparaat.",
             "<ul>\n<li><strong>E-mailmeldingen (alleen als je je aanmeldt).</strong> Als je je aanmeldt, bewaren wij je e-mailadres, de gekozen club of wedstrijd en je taal. Direct na je aanmelding sturen wij een korte e-mail ter bevestiging, met een afmeldlink. Wij mailen je alleen over het verkoopmoment waarvoor je je hebt aangemeld, en in elke mail staat een afmeldlink. Na afmelden verwijderen wij je aanmelding. Een aanmelding voor één wedstrijd verwijderen wij na de melding, of uiterlijk een week na de wedstrijd. Je gegevens staan bij Cloudflare (opslag) en de e-mails worden verstuurd via Brevo (Frankrijk).</li>\n<li><strong>Instellingen op je eigen apparaat."),
            ("<li>Het tonen van de site (hosting)", "<li>E-mailmeldingen: om je het gevraagde bericht te sturen. Grondslag: jouw toestemming (je aanmelding).</li>\n<li>Het tonen van de site (hosting)"),
            ("Omdat wij zelf geen persoonsgegevens bijhouden, bepaalt Google bij Analytics de uitvoering.",
             "Je e-mailadres kun je op elk moment laten verwijderen via de afmeldlink in elke mail, of door ons te mailen. Bij Analytics bepaalt Google de uitvoering."),
            ("Google en GitHub zijn gevestigd", "Cloudflare (opslag van meldingen) en Brevo (versturen van e-mail) verwerken je e-mailadres in onze opdracht. Google en GitHub zijn gevestigd"),
        ]
    else:
        vervangingen = [
            ("On this site you cannot create an account or fill in forms. We therefore do not ask you for personal data.",
             "On this site you cannot create an account. Only if you sign up for an e-mail alert do we ask for your e-mail address."),
            ("<ul>\n<li><strong>Settings on your own device.",
             "<ul>\n<li><strong>E-mail alerts (only if you sign up).</strong> If you sign up, we store your e-mail address, the club or match you chose and your language. Right after you sign up we send a short confirmation e-mail with an unsubscribe link. We only e-mail you about the sale moment you signed up for, and every e-mail has an unsubscribe link. After you unsubscribe we delete your sign-up. A sign-up for a single match is deleted after the alert, or at the latest a week after the match. Your data is stored at Cloudflare and the e-mails are sent via Brevo (France).</li>\n<li><strong>Settings on your own device."),
            ("<li>Showing the site (hosting)", "<li>E-mail alerts: to send you the message you asked for. Legal basis: your consent (your sign-up).</li>\n<li>Showing the site (hosting)"),
            ("Because we do not keep personal data ourselves, Google carries out the request for Analytics.",
             "You can have your e-mail address deleted at any time via the unsubscribe link in every e-mail, or by e-mailing us. For Analytics, Google carries out the request."),
            ("Google and GitHub are based", "Cloudflare (storing alerts) and Brevo (sending e-mail) process your e-mail address on our behalf. Google and GitHub are based"),
        ]
    for a, b in vervangingen:
        assert a in tekst, a
        tekst = tekst.replace(a, b, 1)
    return tekst


def laad_tips(taal):
    """Lees de tips van een taal (tips_info of tips_info_en); geeft een lijst, gesorteerd op volgorde."""
    tipsmap = ROOT / MAPPEN[taal]["tips"]
    bestanden = [p for p in (sorted(tipsmap.glob("*.md")) if tipsmap.exists() else []) if not p.stem.startswith("_")]
    lijst = []
    for pad in bestanden:
        meta, tekst = lees_verhaal(pad)
        if not tekst.strip():
            continue
        try:
            volgorde = int(meta.get("volgorde", "99"))
        except ValueError:
            volgorde = 99
        titel = meta.get("titel", "")
        if not titel:  # geen kopgegevens: gebruik de eerste kop (# ...) of maak een titel van de bestandsnaam
            kop = re.match(r"^\s*#\s+(.+?)\s*\n", tekst)
            if kop:
                titel, tekst = kop.group(1), tekst[kop.end():]
            else:
                titel = re.sub(r"^\d+-", "", pad.stem).replace("-", " ").capitalize()
        beschrijving = meta.get("beschrijving", "")
        if not beschrijving:  # eerste alinea, ingekort
            alinea = next((b for b in re.split(r"\n\s*\n", tekst.strip()) if b.strip() and not b.lstrip().startswith(("#", "-", "*", "|"))), "")
            beschrijving = re.sub(r"[*_`]|\[(.*?)\]\(.*?\)", lambda m_: m_.group(1) or "", " ".join(alinea.split()))
            if len(beschrijving) > 155:
                beschrijving = beschrijving[:152].rsplit(" ", 1)[0] + "..."
        lijst.append({"stem": pad.stem, "sleutel": re.sub(r"-(en|es|de)$", "", pad.stem), "slug": meta.get("slug") or slug(re.sub(r"^\d+-", "", pad.stem)), "titel": titel,
                      "beschrijving": beschrijving, "volgorde": volgorde, "tekst": tekst})
    uniek = {}
    for t in lijst:  # twee bestanden met dezelfde slug: het bestand met -en in de naam wint (handig bij het uploaden van Engelse versies)
        if t["slug"] not in uniek or t["stem"].endswith(("-en", "-es", "-de")):
            uniek[t["slug"]] = t
    lijst = list(uniek.values())
    lijst.sort(key=lambda x: (x["volgorde"], x["titel"]))
    return lijst


def verhaal_voor(k, naam, taal):
    namen = []
    for sleutel in (k, slug(naam)):
        if taal != "nl":
            namen.append(f"{sleutel}-{taal}")  # vertaalde bestanden mogen <sleutel>-en.md, -es.md of -de.md heten; dat is onderscheidend bij het uploaden
        namen.append(sleutel)
    for bestand in namen:
        meta, tekst = lees_verhaal(ROOT / MAPPEN[taal]["clubs"] / f"{bestand}.md")
        if tekst.strip():
            return meta, tekst
    return {}, ""


# Teksten op de hoofdpagina die voor de Engelse versie worden vervangen (de rest staat in het script van index.html)
INDEX_VERT = {}
INDEX_VERT['en'] = [
    ('<html lang="nl">', '<html lang="en">'),
    ("<h1>Wanneer gaan de tickets in de verkoop?</h1>", "<h1>When do tickets go on sale?</h1>"),
    ("Per wedstrijd zie je onder elkaar wanneer de verkoop start voor elke doelgroep. Filter hieronder op competitie, club of datum.",
     "For every match you can see below each other when sales start for each audience. Filter below by competition, club or date. Times are shown in your own time zone."),
    ('aria-label="Competitie"><option value="">Alle competities</option>', 'aria-label="Competition"><option value="">All competitions</option>'),
    ('aria-label="Club"><option value="">Alle clubs</option>', 'aria-label="Club"><option value="">All clubs</option>'),
    (" Toon al gestarte verkoop", " Show sales that already started"),
    (" Alleen mijn clubs</label>", " Only my clubs</label>"),
    ('Wedstrijd tussen <input type="date" id="fVan" aria-label="Vanaf datum"> en <input type="date" id="fTot" aria-label="Tot en met datum">',
     'Match between <input type="date" id="fVan" aria-label="From date"> and <input type="date" id="fTot" aria-label="Until date">'),
]


def _index_vert(taal, h1, intro, comp_aria, alle_comp, club_aria, alle_clubs, gestart, mijn, tussen, van_aria, en_, tot_aria):
    return [
        ('<html lang="nl">', f'<html lang="{taal}">'),
        ("<h1>Wanneer gaan de tickets in de verkoop?</h1>", f"<h1>{h1}</h1>"),
        ("Per wedstrijd zie je onder elkaar wanneer de verkoop start voor elke doelgroep. Filter hieronder op competitie, club of datum.", intro),
        ('aria-label="Competitie"><option value="">Alle competities</option>', f'aria-label="{comp_aria}"><option value="">{alle_comp}</option>'),
        ('aria-label="Club"><option value="">Alle clubs</option>', f'aria-label="{club_aria}"><option value="">{alle_clubs}</option>'),
        (" Toon al gestarte verkoop", f" {gestart}"),
        (" Alleen mijn clubs</label>", f" {mijn}</label>"),
        ('Wedstrijd tussen <input type="date" id="fVan" aria-label="Vanaf datum"> en <input type="date" id="fTot" aria-label="Tot en met datum">',
         f'{tussen} <input type="date" id="fVan" aria-label="{van_aria}"> {en_} <input type="date" id="fTot" aria-label="{tot_aria}">'),
    ]


INDEX_VERT["es"] = _index_vert("es", "¿Cuándo salen a la venta las entradas?",
                               "De cada partido ves, una debajo de otra, las fechas en que empieza la venta para cada público. Filtra abajo por competición, club o fecha. Las horas se muestran en tu propia zona horaria.",
                               "Competición", "Todas las competiciones", "Club", "Todos los clubes", "Mostrar ventas ya iniciadas", "Solo mis clubes",
                               "Partido entre el", "Desde la fecha", "y el", "Hasta la fecha")
INDEX_VERT["de"] = _index_vert("de", "Wann gehen die Tickets in den Verkauf?",
                               "Zu jedem Spiel siehst du untereinander, wann der Verkauf für jede Zielgruppe startet. Filtere unten nach Wettbewerb, Verein oder Datum. Die Zeiten werden in deiner eigenen Zeitzone angezeigt.",
                               "Wettbewerb", "Alle Wettbewerbe", "Verein", "Alle Vereine", "Bereits gestartete Verkäufe anzeigen", "Nur meine Vereine",
                               "Spiel zwischen dem", "Ab Datum", "und dem", "Bis Datum")


LOS_WOORDEN = {"fc", "afc", "ac", "as", "sc", "ssc", "us", "ss", "cf", "cfc", "rcd", "ud", "ca", "1", "04", "05", "1907", "vfb", "vfl", "sv", "rb", "fsv", "tsg", "calcio", "bayer", "borussia", "real"}
BEKERS = ("Pokal", "Beker", "FA Cup", "Coppa", "Copa del Rey", "EFL Cup", "League Cup", "Coupe")
EUROPA = ("Champions League", "Europa League", "Conference League", "UEFA")


def norm_club(naam):
    return "-".join(x for x in slug(naam).split("-") if x not in LOS_WOORDEN)


def lees_notities():
    """nieuws_info/notities.txt: per regel 'club | tegenstander | JJJJ-MM-DD | tekst NL | tekst EN' (regels met # worden genegeerd)."""
    uit = {}
    pad = ROOT / "nieuws_info" / "notities.txt"
    if not pad.exists():
        return uit
    for regel in pad.read_text(encoding="utf-8").splitlines():
        delen = [x.strip() for x in regel.split("|")]
        if regel.strip().startswith("#") or len(delen) < 4:
            continue
        nl = delen[3]
        en = delen[4] if len(delen) > 4 and delen[4] else ""
        es = delen[5] if len(delen) > 5 and delen[5] else ""
        de = delen[6] if len(delen) > 6 and delen[6] else ""
        uit.setdefault((slug(delen[0]), slug(delen[1]), delen[2]), {"nl": nl, "en": en, "es": es, "de": de})
    return uit


def week_van(d):
    jaar, week, _ = d.isocalendar()
    maandag = d - datetime.timedelta(days=d.weekday())
    return jaar, week, maandag, maandag + datetime.timedelta(days=6)


def ontlink_clubs(html_tekst, geldig, prefix):
    """Links naar clubpagina's in tips: kies de bestaande pagina (ook bij een iets andere slug) of laat de link vervallen."""
    norm_map = {}
    for g in geldig:
        norm_map.setdefault(norm_club(g), g)

    def vervang(m):
        wortel, sl, tekst = m.group(1), m.group(2), m.group(3)
        if sl in geldig:
            return m.group(0)
        doel = norm_map.get(norm_club(sl))
        if doel:
            return f'<a href="{wortel}{doel}/" rel="noopener">{tekst}</a>'
        return tekst
    return re.sub(r'<a href="(' + re.escape(prefix) + r')([a-z0-9-]+)/" rel="noopener">(.*?)</a>', vervang, html_tekst)



def bouw_nieuws(taal, data, toekomst, clubs, slugs, mijn_tips, schrijf, vandaag, sitenaam):
    notities = lees_notities()
    nl_stad = {}
    for f in (ROOT / "clubs_info").glob("*.md"):
        if f.stem.startswith("_"):
            continue
        m_, _ = lees_verhaal(f)
        if m_.get("naam") and m_.get("stad"):
            nl_stad[norm_club(m_["naam"])] = m_["stad"]
    club_meta = {}
    for k, c in clubs.items():
        nl_m = verhaal_voor(k, c["naam"], "nl")[0]
        t_m = nl_m if taal == "nl" else (verhaal_voor(k, c["naam"], taal)[0] or nl_m)
        club_meta[k] = {"stad_nl": nl_m.get("stad", ""), "stad": t_m.get("stad") or nl_m.get("stad", ""), "stadion": t_m.get("stadion") or nl_m.get("stadion", "")}
    groepen = data.get("GROEPEN", {})

    def waarom(k, w):
        c, m = clubs[k], club_meta[k]
        r = []
        nota = notities.get((slugs[k], slug(w["tegen"]), w["aftrap"][:10])) or notities.get((slug(k), slug(w["tegen"]), w["aftrap"][:10]))
        if nota and (nota.get(taal) or (taal == "nl" and nota.get("nl"))):
            r.append(nota[taal])
        if m["stad_nl"] and nl_stad.get(norm_club(w["tegen"])) == m["stad_nl"] and norm_club(w["tegen"]) != norm_club(c["naam"]):
            r.append(tr("w_derby", stad=m["stad"]))
        if any(x in w["comp"] for x in EUROPA):
            if m["stadion"]:
                r.append(tr("w_europa", stadion=m["stadion"]))
        elif any(x in w["comp"] for x in BEKERS):
            r.append(tr("w_beker"))
        d0 = aware(w["aftrap"]).date()
        if m["stad_nl"]:
            for k2, lijst in toekomst.items():
                if k2 == k or club_meta[k2]["stad_nl"] != m["stad_nl"]:
                    continue
                for w2 in lijst:
                    if abs((aware(w2["aftrap"]).date() - d0).days) == 1:
                        dag = f"{DAGEN[TAAL][aware(w2['aftrap']).weekday()]} {aware(w2['aftrap']).day} {MAANDEN[TAAL][aware(w2['aftrap']).month - 1]}"
                        r.append(tr("w_combi", tegen=clubs[k2]["naam"], thuis=w2["tegen"], stad=m["stad"], dag=dag))
                        break
                else:
                    continue
                break
        if c.get("band") != "very-limited" and (any(f[0] == "vrij" for f in w.get("fases", [])) or c.get("band") == "often-available"):
            r.append(tr("w_vrij"))
        if c.get("band") == "very-limited":
            r.append(tr("w_moeilijk"))
        if m["stadion"] and m["stad"]:
            r.append(tr("w_stadion", stadion=m["stadion"], stad=m["stad"]))
        return r[:5]

    def status(w):
        if w.get("nu"):
            return tr("st_open")
        fs = sorted(f[1] for f in w.get("fases", []) if aware(f[1]) >= vandaag)
        if fs:
            return tr("st_start", datum=datum(fs[0]))
        if w.get("fases"):
            return tr("st_gestart")
        if "uitverkocht" in (w.get("noot") or "").lower():
            return tr("st_gestart")
        return tr("st_info")

    def maak_items(van, tot):
        verkoop, wed = [], []
        for k, lijst in toekomst.items():
            for w in lijst:
                basis_it = {"k": k, "naam": clubs[k]["naam"], "tegen": w["tegen"], "comp": w["comp"], "aftrap": w["aftrap"],
                            "stadion": club_meta[k]["stadion"], "stad": club_meta[k]["stad"]}
                ad = aware(w["aftrap"]).date()
                wr = None
                if van <= ad <= tot:
                    wr = waarom(k, w)
                    wed.append({**basis_it, "status": status(w), "waarom": wr})
                for f in w.get("fases", []):
                    if van <= aware(f[1]).date() <= tot:
                        wr = wr if wr is not None else waarom(k, w)
                        label = f[2] if len(f) > 2 else groepen.get(f[0], {}).get("l", f[0])
                        verkoop.append({**basis_it, "moment": f[1], "label": label, "waarom": wr})
        verkoop.sort(key=lambda x: (x["moment"], x["naam"]))
        wed.sort(key=lambda x: (x["aftrap"], x["naam"]))
        return verkoop, wed

    def sleutel_it(it, soort):
        return (it["k"], it["tegen"], it["aftrap"]) + ((it["moment"], it["label"]) if soort == "verkoop" else ())

    arch = ROOT / "nieuws_archief"

    def snapshot(jaar, week, soort, nieuw=None):
        f = arch / f"{taal}-{jaar}-w{week:02d}-{soort}.json"
        oud = []
        if f.exists():
            try:
                oud = json.loads(f.read_text(encoding="utf-8"))
            except ValueError:
                oud = []
        if nieuw is None:
            return oud
        samen = {sleutel_it(x, soort): x for x in oud}
        for x in nieuw:
            samen[sleutel_it(x, soort)] = x
        uit = sorted(samen.values(), key=lambda x: (x.get("moment", x["aftrap"]), x["naam"]))
        arch.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(uit, ensure_ascii=False, indent=1), encoding="utf-8")
        return uit

    def pad_van(t, soort, jaar=None, week=None):
        pre = TXT[t]["nieuws_pad"] + "/" + TXT[t]["pad_verkoop" if soort == "verkoop" else "pad_gespeeld"] + "/"
        return pre + (f"{jaar}-{'week' if t == 'nl' else 'week'}-{week}/" if jaar else "")

    def link_club(it, prefix):
        if it["k"] in slugs:
            return f'{bol(it["k"])}<a href="{prefix}club/{slugs[it["k"]]}/">{e(it["naam"])}</a>'
        return bol(it["k"]) + e(it["naam"])

    def waarom_html(lijst):
        if not lijst:
            return ""
        return f'<div class="waarom-k mute">{tr("waarom")}</div><ul class="waarom">' + "".join(f"<li>{e(x)}</li>" for x in lijst) + "</ul>"

    def render_verkoop(items, prefix):
        uit, dag = "", None
        for it in items:
            d = it["moment"][:10]
            if d != dag:
                dag = d
                uit += f"<h2>{e(datum(d, False))}</h2>"
            tijd = f'<span class="tijd">{it["moment"][11:16]}</span> · ' if len(it["moment"]) > 10 else ""
            uit += (f'<div class="kaart">{tijd}<b>{link_club(it, prefix)} – {e(it["tegen"])}</b>'
                    f'<div>{e(it["label"])}</div><div class="mute">{e(it["comp"])} · {e(datum(it["aftrap"]))}</div>{waarom_html(it["waarom"])}</div>')
        return uit

    def render_wed(items, prefix, met_status=True):
        uit, dag = "", None
        for it in items:
            d = it["aftrap"][:10]
            if d != dag:
                dag = d
                uit += f"<h2>{e(datum(d, False))}</h2>"
            tijd = f'<span class="tijd">{it["aftrap"][11:16]}</span> · ' if len(it["aftrap"]) > 10 else ""
            st = f'<span class="label">{e(it["status"])}</span>' if met_status and it.get("status") else ""
            uit += (f'<div class="kaart">{tijd}<b>{link_club(it, prefix)} – {e(it["tegen"])}</b>{st}'
                    f'<div class="mute">{e(it["comp"])}</div>{waarom_html(it["waarom"])}</div>')
        return uit

    def events_ld(items):
        ev = []
        for it in items[:20]:
            if it.get("stadion"):
                ev.append({"@type": "SportsEvent", "name": f"{it['naam']} - {it['tegen']}", "startDate": aware(it["aftrap"]).isoformat(),
                           "eventStatus": "https://schema.org/EventScheduled",
                           "location": {"@type": "Place", "name": it["stadion"], "address": {"@type": "PostalAddress", "addressLocality": it["stad"]}}})
        return '<script type="application/ld+json">' + json.dumps(ev, ensure_ascii=False) + "</script>" if ev else ""

    def meervoud(n, een, meer):
        return tr(een) if n == 1 else tr(meer)

    vd = vandaag.date()
    t7 = vd + datetime.timedelta(days=6)
    jaar, week, maandag, zondag = week_van(vd)
    verkoop7, wed7 = maak_items(vd, t7)
    # weekarchief bijwerken: de hele lopende week (met wat er al in het archief stond)
    v_week, w_week = maak_items(maandag, zondag)
    snapshot(jaar, week, "verkoop", v_week)
    snapshot(jaar, week, "gespeeld", w_week)

    van_t, tot_t = datum(vd.isoformat(), False), datum(t7.isoformat(), False)
    # --- actuele pagina's
    pad = pad_van(taal, "verkoop")
    alt = {t_: pad_van(t_, "verkoop") for t_ in TALEN if t_ != taal}
    pre = prefix_van(pad)
    if verkoop7:
        n_cl = len({x["k"] for x in verkoop7})
        inhoud = f"<h1>{e(tr('vk_h1', van=van_t, tot=tot_t))}</h1><p>{e(tr('vk_intro', n=len(verkoop7), mom=meervoud(len(verkoop7), 'mom_1', 'mom_n'), m=n_cl, cl=meervoud(n_cl, 'cl_1', 'cl_n')))}</p>" + render_verkoop(verkoop7, pre)
    else:
        komende = []
        for k, lijst in toekomst.items():
            for w in lijst:
                for f in w.get("fases", []):
                    if aware(f[1]) >= vandaag:
                        label = f[2] if len(f) > 2 else groepen.get(f[0], {}).get("l", f[0])
                        komende.append({"k": k, "naam": clubs[k]["naam"], "tegen": w["tegen"], "comp": w["comp"], "aftrap": w["aftrap"], "moment": f[1], "label": label, "waarom": waarom(k, w)})
        komende.sort(key=lambda x: (x["moment"], x["naam"]))
        inhoud = (f"<h1>{e(tr('vk_h1', van=van_t, tot=tot_t))}</h1><p>{e(tr('vk_intro_geen'))}</p><h2>{tr('vk_geen_kop')}</h2>"
                  + render_verkoop(komende[:8], pre).replace("<h2>", "<h3>").replace("</h2>", "</h3>"))
    inhoud += f'<p><a href="{pre}{tr("nieuws_pad")}/">{tr("nw_archief")}</a></p>'
    schrijf(pad, pagina(tr("vk_titel", site=sitenaam), tr("vk_beschr"), pad, inhoud, "", "", "nieuws", alt_pad=alt))

    pad = pad_van(taal, "gespeeld")
    alt = {t_: pad_van(t_, "gespeeld") for t_ in TALEN if t_ != taal}
    pre = prefix_van(pad)
    if wed7:
        n_cl = len({x["k"] for x in wed7})
        inhoud = (f"<h1>{e(tr('gp_h1', van=van_t, tot=tot_t))}</h1><p>{e(tr('gp_intro', n=len(wed7), wed=meervoud(len(wed7), 'wedstrijd_1', 'wedstrijd_n'), m=n_cl, cl=meervoud(n_cl, 'cl_1', 'cl_n')))}</p>"
                  + render_wed(wed7, pre))
    else:
        inhoud = f"<h1>{e(tr('gp_h1', van=van_t, tot=tot_t))}</h1><p>{e(tr('gp_intro_geen'))}</p>"
    trip = next((x for x in mijn_tips if x["stem"].startswith("07-")), None)
    if trip:
        inhoud += f'<p>{tr("w_tip")}<a href="{pre}tips/{trip["slug"]}/">{e(trip["titel"])}</a></p>'
    inhoud += f'<p><a href="{pre}{tr("nieuws_pad")}/">{tr("nw_archief")}</a></p>'
    schrijf(pad, pagina(tr("gp_titel", site=sitenaam), tr("gp_beschr"), pad, inhoud, events_ld(wed7), "", "nieuws", alt_pad=alt))

    # --- archiefpagina's van afgelopen weken
    weken = {}
    if arch.exists():
        for f in sorted(arch.glob(f"{taal}-*-w*-*.json")):
            m = re.match(rf"{taal}-(\d{{4}})-w(\d{{2}})-(verkoop|gespeeld)\.json$", f.name)
            if m:
                weken.setdefault((int(m.group(1)), int(m.group(2))), set()).add(m.group(3))
    afgelopen = []
    for (j, wk) in sorted(weken, reverse=True):
        mon = datetime.date.fromisocalendar(j, wk, 1)
        zon = mon + datetime.timedelta(days=6)
        if zon >= vd:
            continue
        afgelopen.append((j, wk, mon, zon))
        for soort in ("verkoop", "gespeeld"):
            items = snapshot(j, wk, soort)
            if not items:
                continue
            pad = pad_van(taal, soort, j, wk)
            alt = {t_: pad_van(t_, soort, j, wk) for t_ in TALEN if t_ != taal}
            pre = prefix_van(pad)
            van_s, tot_s = datum(mon.isoformat(), False), datum(zon.isoformat(), False)
            actueel = pad_van(taal, soort)
            kop = tr("vk_week_h1" if soort == "verkoop" else "gp_week_h1", week=wk, jaar=j)
            tit = tr("vk_week_titel" if soort == "verkoop" else "gp_week_titel", week=wk, jaar=j, site=sitenaam)
            bes = tr("vk_week_beschr" if soort == "verkoop" else "gp_week_beschr", week=wk, jaar=j, van=van_s, tot=tot_s)
            body = render_verkoop(items, pre) if soort == "verkoop" else render_wed(items, pre, met_status=False)
            inhoud = f'<h1>{e(kop)}</h1><p class="mute">{e(van_s)} – {e(tot_s)}</p>{body}<p><a href="{pre}{actueel}">{tr("arch_terug")}</a></p>'
            schrijf(pad, pagina(tit, bes, pad, inhoud, events_ld(items) if soort == "gespeeld" else "", "", "nieuws", alt_pad=alt))

    # --- overzichtspagina van het nieuws
    pad = tr("nieuws_pad") + "/"
    alt = {t_: TXT[t_]["nieuws_pad"] + "/" for t_ in TALEN if t_ != taal}
    pre = prefix_van(pad)
    kaarten = "".join(f'<div class="kaart"><b><a href="{pre}{pad_van(taal, s_)}">{e(tr(t_).replace(" | {site}", ""))}</a></b><div class="mute">{e(tr(b_))}</div></div>'
                      for s_, t_, b_ in (("verkoop", "vk_titel", "vk_beschr"), ("gespeeld", "gp_titel", "gp_beschr")))
    arch_html = f"<h2>{tr('nw_archief')}</h2>"
    if afgelopen:
        arch_html += "<ul>"
        for j, wk, mon, zon in afgelopen[:60]:
            links = " · ".join(f'<a href="{pre}{pad_van(taal, s_, j, wk)}">{e(tr("pad_" + s_).replace("-", " ").capitalize())}</a>'
                               for s_ in ("verkoop", "gespeeld") if weken[(j, wk)] and s_ in weken[(j, wk)] and snapshot(j, wk, s_))
            arch_html += f"<li>{wk} / {j} ({e(datum(mon.isoformat(), False))}): {links}</li>"
        arch_html += "</ul>"
    else:
        arch_html += f'<p class="mute">{tr("nw_geen_archief")}</p>'
    inhoud = f"<h1>{tr('nw_h1')}</h1><p>{tr('nw_intro')}</p>{kaarten}{arch_html}"
    schrijf(pad, pagina(tr("nw_titel", site=sitenaam), tr("nw_beschr"), pad, inhoud, "", "", "nieuws", alt_pad=alt))

    # --- blokjes voor de hoofdpagina (boven de filters)
    def kort(d):
        dt = aware(d)
        dag = DAGEN[TAAL][dt.weekday()]
        uit = f"{dag[:2] if TAAL in ('nl', 'de') else dag[:3].capitalize()} {dt.day} {MAANDEN[TAAL][dt.month - 1][:3]}"
        return lt_mark("k", dt.isoformat(), f"{uit} {dt:%H:%M}") if len(d) > 10 else uit

    def hn_rij(tijd, it, extra):
        naam_html = f'<a href="club/{slugs[it["k"]]}/">{e(it["naam"])}</a>' if it["k"] in slugs else e(it["naam"])
        return f'<li><span class="nw-t">{e(tijd)}</span><span><b>{naam_html} – {e(it["tegen"])}</b><br><span class="nw-m">{e(extra)}</span></span></li>'

    komende_h = []
    for k, lijst in toekomst.items():
        for w in lijst:
            for f in w.get("fases", []):
                if aware(f[1]) >= vandaag:
                    label = f[2] if len(f) > 2 else groepen.get(f[0], {}).get("l", f[0])
                    komende_h.append({"k": k, "naam": clubs[k]["naam"], "tegen": w["tegen"], "comp": w["comp"], "moment": f[1], "label": label})
    komende_h.sort(key=lambda x: (x["moment"], x["naam"]))
    if verkoop7:
        v_rijen = "".join(hn_rij(kort(x["moment"]), x, f'{x["label"]} · {x["comp"]}') for x in verkoop7[:5])
        v_meer = len(verkoop7) > 5
        v_kop_extra = ""
    else:
        v_rijen = "".join(hn_rij(kort(x["moment"]), x, f'{x["label"]} · {x["comp"]}') for x in komende_h[:3])
        v_meer, v_kop_extra = True, f'<p class="nw-m">{tr("hn_leeg_v")}</p>'
    if wed7:
        g_rijen = "".join(hn_rij(kort(x["aftrap"]), x, f'{x["comp"]} · {x["status"]}') for x in wed7[:5])
        g_kop_extra = ""
    else:
        g_rijen, g_kop_extra = "", f'<p class="nw-m">{tr("hn_leeg_g")}</p>'
    css = ("<style>.nw{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin:0 0 22px}"
           ".nw-k{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px}"
           ".nw-k h2{font-size:1.15rem;margin:0 0 6px}.nw-k ul{list-style:none;margin:0;padding:0}"
           ".nw-k li{display:flex;gap:10px;padding:6px 0;border-top:1px solid var(--line);font-size:.93rem}"
           ".nw-t{min-width:6.5em;font-weight:700;color:var(--soon)}.nw-m{color:var(--mute);font-size:.85rem}"
           ".nw-k p{margin:4px 0}.nw-k .nw-alle{display:inline-block;margin-top:6px;font-weight:600}</style>")
    blok_h = (f'<section class="nw-uit" style="margin:0 0 22px"><p class="mute" style="margin:0">{e(tr("nw_intro"))} '
              f'<a href="{tr("nieuws_pad")}/"><b>{tr("hn_link")}</b></a></p></section>')
    return blok_h



RANG_PAD = {"nl": "kaarten-krijgen/", "en": "getting-tickets/", "es": "conseguir-entradas/", "de": "karten-bekommen/"}
STAT = {}   # club -> verkoopstatistieken uit data.json + archief (taalonafhankelijk, gevuld in main)


def bereken_stat(data, hist):
    """Per club: welke doelgroepen, hoeveel dagen voor de wedstrijd en hoe vaak er een vrije verkoop was."""
    recs = dict(hist)
    for w in data["WEDSTRIJDEN"]:
        if w.get("fases"):
            recs[f'{w["club"]}|{w["aftrap"][:10]}|{w["tegen"]}'] = w
    per_club = {}
    for r in recs.values():
        groepen = {}
        for f in r.get("fases", []):
            if len(f) > 2 and ("niet vermeld" in f[2] or "onbekend" in f[2]):
                continue  # doelgroep onbekend: telt niet mee
            if f[0] not in groepen or f[1] < groepen[f[0]]:
                groepen[f[0]] = f[1]
        if not groepen:
            continue
        c = per_club.setdefault(r["club"], {"n": 0, "vrij": 0, "g": {}})
        c["n"] += 1
        c["vrij"] += "vrij" in groepen
        for g, start in groepen.items():
            dagen = (datetime.date.fromisoformat(r["aftrap"][:10]) - datetime.date.fromisoformat(start[:10])).days
            if dagen >= 0:
                c["g"].setdefault(g, []).append((dagen, start[11:16] if len(start) > 10 else ""))
    uit = {}
    for k, c in per_club.items():
        groepen = {}
        for g, lijst in c["g"].items():
            dagen = sorted(d for d, _ in lijst)
            tijden = [t for _, t in lijst if t]
            tijd = ""
            if tijden:
                top = max(set(tijden), key=lambda t: (tijden.count(t), t))
                tijd = top if tijden.count(top) * 2 >= len(tijden) else ""
            groepen[g] = {"n": len(dagen), "mediaan": dagen[len(dagen) // 2], "tijd": tijd}
        uit[k] = {"n": c["n"], "vrij": c["vrij"], "groepen": groepen}
    return uit


def verkoop_stappen(st):
    """De doelgroepen van een club, van vroegste naar laatste verkoopstart."""
    return sorted(st["groepen"].items(), key=lambda gi: (-gi[1]["mediaan"], gi[0]))


def vrij_zin(st):
    return tr("zo_vrij_ja", nv=st["vrij"], n=st["n"]) if st["vrij"] else tr("zo_vrij_nee")


def zo_werkt_html(k, naam):
    """Sectie 'Zo werkt de kaartverkoop bij ...' en de bijbehorende FAQ-vragen; leeg als er geen gegevens zijn."""
    st = STAT.get(k)
    if not st or not st["groepen"]:
        return "", []
    items, kort = "", []
    for g, i in verkoop_stappen(st):
        groep = tr("g_" + g) if ("g_" + g) in TXT[TAAL] else g
        regel = tr("zo_stap0", groep=groep) if i["mediaan"] == 0 else tr("zo_stap", groep=groep, dagen=i["mediaan"])
        if i["tijd"]:
            regel += tr("zo_tijd", tijd=i["tijd"])
        regel += tr("zo_n1") if i["n"] == 1 else tr("zo_nn", n=i["n"])
        items += f"<li>{e(regel)}</li>"
        kort.append(tr("zo_kort0", groep=groep) if i["mediaan"] == 0 else tr("zo_kort", groep=groep, dagen=i["mediaan"]))
    intro = tr("zo_intro_1", naam=naam) if st["n"] == 1 else tr("zo_intro_n", naam=naam, n=st["n"])
    html_ = f"<h2>{e(tr('zo_h2', naam=naam))}</h2><p>{e(intro)}</p><ol>{items}</ol><p>{e(vrij_zin(st))}</p>"
    faq = [(tr("faq_q_zo", naam=naam), tr("faq_a_zo", stappen="; ".join(kort))), (tr("faq_q_wie", naam=naam), vrij_zin(st))]
    return html_, faq


def bouw_taal(taal, data, tips, index_bron, vandaag, bijgewerkt):
    """Bouw alle pagina's van een taal. Nederlands komt in de hoofdmap, Engels in en/."""
    global TAAL
    TAAL = taal
    UIT = ROOT if taal == "nl" else ROOT / taal
    sitenaam = CFG["sitenaam"]
    CFG["tips"] = bool(tips[taal])
    schatting = data.get("SCHATTING", {})

    def schrijf(pad, inhoud_html):
        map_ = UIT / pad if pad else UIT
        map_.mkdir(parents=True, exist_ok=True)
        (map_ / "index.html").write_text(inhoud_html, encoding="utf-8")

    toekomst = {}
    for w in data["WEDSTRIJDEN"]:
        if aware(w["aftrap"]).date() >= vandaag.date() and w["club"] in data["CLUBS"]:
            toekomst.setdefault(w["club"], []).append(w)
    clubs = {k: v for k, v in data["CLUBS"].items() if k in toekomst}
    slugs = {k: slug(v["naam"]) for k, v in clubs.items()}

    def hoofdcompetitie(k):
        """De competitie van een club: de landelijke competitie als die er is, anders de competitie met de meeste wedstrijden."""
        tel = {}
        for w in toekomst[k]:
            tel[w["comp"]] = tel.get(w["comp"], 0) + 1
        liga = [c for c in tel if c in LIGAS]
        kies = liga or list(tel)
        return max(kies, key=lambda c: (tel[c], c)) if kies else "Overig"

    def nav_html(prefix):
        """Per competitie een vak met de clubs eronder."""
        per_comp_clubs = {}
        for k in clubs:
            per_comp_clubs.setdefault(hoofdcompetitie(k), []).append(k)
        tellers = {}
        for lijst in toekomst.values():
            for w in lijst:
                tellers[w["comp"]] = tellers.get(w["comp"], 0) + 1
        volgorde = sorted(per_comp_clubs, key=lambda c: (LIGAS.index(c) if c in LIGAS else 99, c))
        uit = f'<h2>{tr("alle_clubs")}</h2>'
        for comp in volgorde:
            kop = e(comp)
            if tellers.get(comp, 0) >= 3:
                kop = f'<a href="{prefix}competitie/{slug(comp)}/">{kop}</a>'
            chips = "".join(
                f'<a class="chip" href="{prefix}club/{slugs[k]}/"><b>{bol(k)}{e(clubs[k]["naam"])}</b>'
                f'<span>{len(toekomst[k])} {tr("wedstrijd_1") if len(toekomst[k]) == 1 else tr("wedstrijd_n")}</span></a>'
                for k in sorted(per_comp_clubs[comp], key=lambda x: clubs[x]["naam"]))
            uit += f'<section class="compvak"><h3>{kop}</h3><div class="chips">{chips}</div></section>'
        return uit

    # ---------- clubpagina's
    for k, club in clubs.items():
        meta, verhaal = verhaal_voor(k, club["naam"], taal)
        meta_nl = meta if taal == "nl" else verhaal_voor(k, club["naam"], "nl")[0]
        wedstrijden = sorted(toekomst[k], key=lambda w: w["aftrap"])[:12]
        naam = club["naam"]
        volgende = None
        for w in wedstrijden:
            for f in sorted(w.get("fases", []), key=lambda x: x[1]):
                if aware(f[1]) >= vandaag:
                    volgende = (w, f)
                    break
            if volgende:
                break
        if volgende:
            antwoord = tr("ant_volgende", datum=datum(volgende[1][1]), label=volgende[1][2] if len(volgende[1]) > 2 else "", naam=naam, tegen=volgende[0]["tegen"])
        elif any(w.get("nu") for w in wedstrijden):
            antwoord = tr("ant_open", naam=naam)
        else:
            antwoord = tr("ant_geen", naam=naam)
        sc = schatting.get(k)
        if sc and sc["n"] >= 2:
            antwoord += tr("ant_schatting", naam=naam, mediaan=sc["mediaan"], n=sc["n"])
        ics_naam = {"nl": "kaartverkoop.ics", "en": "ticket-sales.ics", "es": "venta-entradas.ics", "de": "kartenverkauf.ics"}[taal]
        ics_pad = f"club/{slugs[k]}/"
        ics_url = f"{basis_taal()}/{ics_pad}"
        ics_tekst, ics_n = maak_ics(k, naam, toekomst[k], ics_url)
        (UIT / ics_pad).mkdir(parents=True, exist_ok=True)
        with open(UIT / ics_pad / ics_naam, "w", encoding="utf-8", newline="") as _f:
            _f.write(ics_tekst)
        ics_blok = (f'<p class="ics"><a data-ev="agenda_abonnement" data-club="{e(k)}" href="webcal://{ics_url.split("://", 1)[1]}{ics_naam}">\U0001F4C5 '
                    f'{e(tr("ics_knop", naam=naam))}</a> <span class="mute">(<a data-ev="agenda_download" data-club="{e(k)}" href="{ics_naam}" download>download</a>) {e(tr("ics_uitleg"))}</span></p>')
        inhoud = f"{kband(k)}<h1>{bol(k)}{e(tr('club_h1', naam=naam))}</h1><p><strong>{e(antwoord)}</strong></p><p>{e(tr('club_intro', naam=naam, datum=datum(vandaag.date().isoformat(), False)))}</p>{melding_formulier(k, naam)}{ics_blok}{MELD_JS if CFG.get("meldingen_url") else ""}"
        zo_html, zo_faq = zo_werkt_html(k, naam)
        inhoud += f"<h2>{tr('club_h2_wedstrijden')}</h2>" + "".join(kaartje(w, naam, club.get("url", ""), vandaag, href=(f"../../wedstrijd/{WED_SLUG[(k, w['aftrap'][:10])]}/" if (k, w["aftrap"][:10]) in WED_SLUG else None), meld_club=k, p1_plaats="club") for w in wedstrijden)
        if club.get("url"):
            inhoud += "<p>" + tr("club_officieel", url=e(club["url"]), naam=e(naam)) + "</p>"
        inhoud += zo_html
        if len(STAT) >= 2:
            inhoud += "<p>" + tr("zo_rang", href=f"../../{RANG_PAD[taal]}") + "</p>"
        faq = [(tr("faq_q", naam=naam), antwoord), (tr("faq_q_koop", naam=naam), tr("faq_a_koop", naam=naam))] + zo_faq
        if sc and sc["n"] >= 2:
            faq.append((tr("faq_q_vroeg", naam=naam), tr("faq_a_vroeg", naam=naam, mediaan=sc["mediaan"], n=sc["n"])))
        if meta_nl.get("stadion"):
            stad = tr("faq_stad", stad=meta_nl["stad"]) if meta_nl.get("stad") else ""
            faq.append((tr("faq_q_stadion", naam=naam), tr("faq_a_stadion", naam=naam, stadion=meta_nl["stadion"], stad=stad)))
        if CFG.get("meldingen_url"):
            faq.append((tr("faq_q_meld", naam=naam), tr("faq_a_meld")))
        inhoud += faq_html(faq)
        if verhaal.strip():
            inhoud += "<h2>" + e(tr("club_over", naam=naam)) + "</h2>" + mini_markdown(verhaal)
        pad = f"club/{slugs[k]}/"
        url = f"{basis_taal()}/{pad}"
        jsonld = ""
        if meta_nl.get("stadion"):
            events = []
            for w in wedstrijden[:8]:
                events.append({"@context": "https://schema.org", "@type": "SportsEvent", "name": f"{naam} - {w['tegen']}", "startDate": aware(w["aftrap"]).isoformat(),
                               "eventStatus": "https://schema.org/EventScheduled", "url": url,
                               "location": {"@type": "Place", "name": meta_nl["stadion"],
                                            "address": {"@type": "PostalAddress", "addressLocality": meta_nl.get("stad", "")}}})
            jsonld = '<script type="application/ld+json">' + json.dumps(events, ensure_ascii=False) + "</script>"
        jsonld += seo_ld(url, tr("club_titel", naam=naam, site=sitenaam), vandaag.date().isoformat(), faq)
        beschrijving = tr("club_beschr", naam=naam)
        if volgende and len(volgende[1]) > 2 and volgende[1][2]:
            beschrijving = tr("club_beschr_volgende", naam=naam, datum=datum(volgende[1][1]), label=volgende[1][2])
            if len(beschrijving) > 160:
                beschrijving = beschrijving[:157].rsplit(" ", 1)[0] + "..."
        schrijf(pad, pagina(tr("club_titel", naam=naam, site=sitenaam), beschrijving, pad, inhoud, jsonld, nav_html("../../"), "clubs", og_club=slugs[k]))

    # ---------- wedstrijdpagina's (alle komende thuiswedstrijden, ook als het verkoopmoment nog niet bekend is)
    wmap = UIT / "wedstrijd"
    gebouwd = set()
    for k, club in clubs.items():
        naam = club["naam"]
        meta_nl = verhaal_voor(k, naam, "nl")[0]
        alle = sorted((w for w in toekomst[k] if (k, w["aftrap"][:10]) in WED_SLUG), key=lambda w: w["aftrap"])
        for w in alle:
            sl = WED_SLUG[(k, w["aftrap"][:10])]
            pad = f"wedstrijd/{sl}/"
            gebouwd.add(sl)
            volgende_w = None
            for f in sorted(w.get("fases", []), key=lambda x: x[1]):
                if aware(f[1]) >= vandaag:
                    volgende_w = f
                    break
            label = (volgende_w[2] if volgende_w and len(volgende_w) > 2 else (volgende_w[0] if volgende_w else ""))
            if volgende_w:
                antwoord = tr("wed_volgende", club=naam, tegen=w["tegen"], label=label, datum=datum(volgende_w[1]))
                beschrijving = tr("wed_beschr", club=naam, tegen=w["tegen"], datum=datum(volgende_w[1]), label=label)
                if len(beschrijving) > 160:
                    beschrijving = beschrijving[:157].rsplit(" ", 1)[0] + "..."
            elif w.get("nu"):
                antwoord = tr("wed_open", club=naam, tegen=w["tegen"])
                beschrijving = tr("wed_beschr_open", club=naam, tegen=w["tegen"])
            elif w.get("fases"):
                antwoord = tr("wed_gestart", club=naam, tegen=w["tegen"])
                beschrijving = tr("wed_beschr_gestart", club=naam, tegen=w["tegen"])
            else:
                antwoord = tr("wed_volgt", club=naam, tegen=w["tegen"])
                beschrijving = tr("wed_beschr_volgt", club=naam, tegen=w["tegen"])
            inhoud = f"{kband(k)}<h1>{bol(k)}{e(tr('wed_h1', club=naam, tegen=w['tegen']))}</h1>"
            inhoud += f"<p>{e(tr('wed_intro', comp=w['comp'], datum=datum(w['aftrap']), bij=datum(vandaag.date().isoformat(), False)))}</p>"
            inhoud += f"<p><strong>{e(antwoord)}</strong></p>"
            inhoud += kaartje(w, naam, club.get("url", ""), vandaag, meld_club=k) + (MELD_JS if CFG.get("meldingen_url") else "")
            inhoud += f"<h2>{tr('wed_h2_koop')}</h2>"
            if club.get("url"):
                inhoud += "<p>" + tr("club_officieel", url=e(club["url"]), naam=e(naam)) + "</p>"
            p1v = P1.get("nl" if TAAL == "nl" else "com", {}).get(f"{k}|{w['aftrap'][:10]}")
            if p1v:
                p1_url_w = p1_url(k, w["aftrap"][:10], "wedstrijd")
                inhoud += (f"<h2>{tr('p1_h2')}</h2><p class=\"mute\">{e(tr('p1_adv'))}</p><p>{e(tr('p1_tekst', club=naam, tegen=w['tegen']))}</p>"
                           f"<p><a href=\"{e(p1_url_w)}\" rel=\"sponsored nofollow noopener\" target=\"_blank\" "
                           f"onclick=\"window.ftsEvent&&ftsEvent('p1_klik',{{wedstrijd:'{sl}',taal:'{TAAL}'}})\"><strong>{e(tr('p1_knop'))}</strong></a></p>")
            if CFG.get("tips"):
                inhoud += "<p>" + tr("wed_tips", href="../../tips/") + "</p>"
            ander_w = [x for x in alle if x is not w][:4]
            inhoud += f"<h2>{e(tr('wed_meer', club=naam))}</h2><nav class=\"clubs\">"
            inhoud += "".join(f'<a href="../{WED_SLUG[(k, x["aftrap"][:10])]}/">{e(naam)} – {e(x["tegen"])}</a>' for x in ander_w)
            inhoud += f'<a href="../../club/{slugs[k]}/">{e(tr("wed_alle", club=naam))}</a></nav>'
            jsonld = ""
            if meta_nl.get("stadion"):
                ev = {"@context": "https://schema.org", "@type": "SportsEvent", "name": f"{naam} - {w['tegen']}", "startDate": aware(w["aftrap"]).isoformat(),
                      "eventStatus": "https://schema.org/EventScheduled", "url": f"{basis_taal()}/{pad}",
                      "location": {"@type": "Place", "name": meta_nl["stadion"], "address": {"@type": "PostalAddress", "addressLocality": meta_nl.get("stad", "")}}}
                jsonld = '<script type="application/ld+json">' + json.dumps(ev, ensure_ascii=False) + "</script>"
            plaats = tr("faq_plaats", stadion=meta_nl["stadion"]) if meta_nl.get("stadion") else ""
            faq = [(tr("faq_q_wed_wanneer", club=naam, tegen=w["tegen"]), antwoord),
                   (tr("faq_q_wed_waar", club=naam, tegen=w["tegen"]), tr("faq_a_wed_waar", club=naam, tegen=w["tegen"], datum=datum(w["aftrap"]), comp=w["comp"], plaats=plaats)),
                   (tr("faq_q_wed_koop", club=naam, tegen=w["tegen"]), tr("faq_a_koop", naam=naam))]
            inhoud += faq_html(faq)
            jsonld += seo_ld(f"{basis_taal()}/{pad}", tr("wed_titel", club=naam, tegen=w["tegen"], site=sitenaam), vandaag.date().isoformat(), faq)
            schrijf(pad, pagina(tr("wed_titel", club=naam, tegen=w["tegen"], site=sitenaam), beschrijving, pad, inhoud, jsonld, nav_html("../../"), "clubs", og_club=slugs[k]))
    # Pagina's van wedstrijden die niet meer in de lijst staan (gespeeld of verwijderd): stuur door naar de clubpagina
    if wmap.exists():
        for oud in sorted(p for p in wmap.iterdir() if p.is_dir() and p.name not in gebouwd):
            doel = next((slugs[x] for x in sorted(slugs, key=lambda x: -len(slugs[x])) if oud.name.startswith(slugs[x] + "-")), None)
            href = f"../../club/{doel}/" if doel else "../../club/"
            (oud / "index.html").write_text(
                f'<!DOCTYPE html><html lang="{taal}"><head><meta charset="utf-8"><meta name="robots" content="noindex">'
                f'<meta http-equiv="refresh" content="0; url={href}"><link rel="canonical" href="{e(basis_taal())}/{href[6:]}"><title>{e(sitenaam)}</title></head>'
                f'<body><p><a href="{href}">{e(sitenaam)}</a></p></body></html>', encoding="utf-8")

    # ---------- competitiepagina's
    per_comp = {}
    for k, lijst in toekomst.items():
        for w in lijst:
            per_comp.setdefault(w["comp"], []).append((k, w))
    for comp, rijen in per_comp.items():
        if len(rijen) < 3:
            continue
        rijen.sort(key=lambda kw: kw[1]["aftrap"])
        cs = slug(comp)
        inhoud = f"<h1>{e(tr('comp_h1', comp=comp))}</h1><p>{e(tr('comp_intro', comp=comp, datum=datum(vandaag.date().isoformat(), False)))}</p>"
        inhoud += "".join(kaartje(w, clubs[k]["naam"], "", vandaag, href=(f"../../wedstrijd/{WED_SLUG[(k, w['aftrap'][:10])]}/" if (k, w["aftrap"][:10]) in WED_SLUG else None), club_pag=f"../../club/{slugs[k]}/") for k, w in rijen[:40])
        inhoud += f'<p class="mute">{tr("comp_meer")}</p><nav class="clubs">' + "".join(
            f'<a href="../../club/{slugs[k]}/">{e(clubs[k]["naam"])}</a>' for k in sorted({k for k, _ in rijen}, key=lambda x: clubs[x]["naam"])) + "</nav>"
        pad = f"competitie/{cs}/"
        schrijf(pad, pagina(tr("comp_titel", comp=comp, site=sitenaam), tr("comp_beschr", comp=comp), pad, inhoud, seo_ld(f"{basis_taal()}/{pad}", tr("comp_titel", comp=comp, site=sitenaam), vandaag.date().isoformat()), nav_html("../../")))

    # ---------- overzicht: makkelijk of moeilijk aan kaarten komen
    def club_naam_link(k):
        naam_k = data["CLUBS"].get(k, {}).get("naam", k)
        return f'<a href="../club/{slugs[k]}/">{e(naam_k)}</a>' if k in slugs else e(naam_k)

    genoeg = {k: st for k, st in STAT.items() if st["n"] >= 2 and k in data["CLUBS"]}
    if len(genoeg) >= 4:
        met_vrij = sorted((k for k, st in genoeg.items() if st["vrij"]), key=lambda k: (-genoeg[k]["vrij"] / genoeg[k]["n"], -genoeg[k]["n"], k))
        zonder = sorted((k for k, st in genoeg.items() if not st["vrij"]), key=lambda k: (-genoeg[k]["n"], k))
        weinig = sorted((k for k, st in STAT.items() if st["n"] < 2 and k in data["CLUBS"]), key=lambda k: data["CLUBS"][k]["naam"])
        antwoord = tr("rang_ant", n=len(genoeg), nv=len(met_vrij), nz=len(zonder))
        inhoud = f"<h1>{e(tr('rang_h1'))}</h1><p><strong>{e(antwoord)}</strong></p><p>{e(tr('rang_intro', datum=datum(vandaag.date().isoformat(), False)))}</p>"
        inhoud += f"<h2>{tr('rang_h2_vrij')}</h2><p>{e(tr('rang_t_vrij'))}</p><ul>" + "".join(
            f"<li>{club_naam_link(k)}: {e(tr('rang_item_vrij', nv=genoeg[k]['vrij'], n=genoeg[k]['n']))}</li>" for k in met_vrij) + "</ul>"
        if zonder:
            inhoud += f"<h2>{tr('rang_h2_voor')}</h2><p>{e(tr('rang_t_voor'))}</p><ul>" + "".join(
                f"<li>{club_naam_link(k)}: {e(tr('rang_item_voor', n=genoeg[k]['n']))}</li>" for k in zonder) + "</ul>"
        banden = [(k, c["band"]) for k, c in data["CLUBS"].items() if c.get("band") in data.get("BANDEN", {})]
        if banden:
            volgorde = list(data["BANDEN"])
            banden.sort(key=lambda kb: (volgorde.index(kb[1]), data["CLUBS"][kb[0]]["naam"]))
            inhoud += f"<h2>{tr('rang_h2_band')}</h2><p>{e(tr('rang_t_band'))}</p><ul>" + "".join(
                f"<li>{club_naam_link(k)}: {e(data['BANDEN'][b])}</li>" for k, b in banden) + "</ul>"
        vroeg = sorted(((k, v) for k, v in data.get("SCHATTING", {}).items() if v["n"] >= 2 and k in data["CLUBS"]), key=lambda kv: (-kv[1]["mediaan"], kv[0]))
        if vroeg:
            inhoud += f"<h2>{tr('rang_h2_vroeg')}</h2><p>{e(tr('rang_t_vroeg'))}</p><ul>" + "".join(
                f"<li>{club_naam_link(k)}: {e(tr('rang_item_vroeg', mediaan=v['mediaan'], n=v['n']))}</li>" for k, v in vroeg) + "</ul>"
        if weinig:
            inhoud += f"<h2>{tr('rang_h2_weinig')}</h2><p>{e(tr('rang_t_weinig'))} " + ", ".join(club_naam_link(k) for k in weinig) + "</p>"
        top = ", ".join(data["CLUBS"][k]["naam"] for k in met_vrij[:5])
        faq = [(tr("rang_faq_q1"), tr("rang_faq_a1", lijst=top)), (tr("rang_faq_q2"), tr("rang_faq_a2"))]
        inhoud += faq_html(faq)
        pad = RANG_PAD[taal]
        alt = {t_: RANG_PAD[t_] for t_ in TALEN if t_ != taal}
        schrijf(pad, pagina(tr("rang_titel", site=sitenaam), tr("rang_beschr"), pad, inhoud,
                            seo_ld(f"{basis_taal()}/{pad}", tr("rang_titel", site=sitenaam), vandaag.date().isoformat(), faq), nav_html("../"), "clubs", alt_pad=alt))

    # ---------- tips voor het kopen van kaarten
    mijn_tips = tips[taal]
    stems_ander = {t_: {x["sleutel"]: x["slug"] for x in tips[t_]} for t_ in TALEN if t_ != taal}
    if mijn_tips:
        def tips_nav(prefix, huidig=""):
            return (f'<h2>{tr("tips_meer")}</h2><ul>' + "".join(f'<li><a href="{prefix}tips/{x["slug"]}/">{e(x["titel"])}</a></li>' for x in mijn_tips if x["slug"] != huidig) + "</ul>")
        intro = (f"<h1>{tr('tips_h1')}</h1><p>{tr('tips_intro')}</p>"
                 + "".join(f'<div class="kaart"><b><a href="{x["slug"]}/">{e(x["titel"])}</a></b><div class="mute">{e(x["beschrijving"])}</div></div>' for x in mijn_tips))
        schrijf("tips/", pagina(tr("tips_titel", site=sitenaam), tr("tips_beschr"), "tips/", intro, "", "", "tips", alt_pad={t_: "tips/" for t_ in TALEN if t_ != taal and tips[t_]} or None))
        for x in mijn_tips:
            pad = f"tips/{x['slug']}/"
            alt = {t_: f"tips/{stems_ander[t_][x['sleutel']]}/" for t_ in stems_ander if x["sleutel"] in stems_ander[t_]} or None
            inhoud = f"<h1>{e(x['titel'])}</h1>" + ontlink_clubs(mini_markdown(x["tekst"]), set(slugs.values()), "/club/" if taal == "nl" else f"/{taal}/club/")
            schrijf(pad, pagina(f"{x['titel']} | {sitenaam}", x["beschrijving"], pad, inhoud, "", tips_nav("../../", x["slug"]), "tips", alt_pad=alt))

    # ---------- nieuws: deze week in de verkoop en deze week gespeeld
    nieuws_home = bouw_nieuws(taal, data, toekomst, clubs, slugs, mijn_tips, schrijf, vandaag, sitenaam)

    # ---------- Over en Privacy
    aantal_w = sum(len(v) for v in toekomst.values())
    if CFG["email"]:
        _, waarom = lees_verhaal(ROOT / MAPPEN[taal]["pagina"] / "over.md")
        for naam, inhoud, titel in (("over", tekstpagina_over(len(clubs), aantal_w, bijgewerkt, waarom), tr("over_titel", site=sitenaam)),
                                    ("privacy", tekstpagina_privacy(bijgewerkt), tr("privacy_titel", site=sitenaam))):
            pad = f"{naam}/"
            schrijf(pad, pagina(titel, tr("pagina_beschr", titel=titel), pad, inhoud, "", "", "over" if naam == "over" else ""))
    elif taal == "nl":
        print(tr("onderhoud_waarschuwing"))

    # ---------- overzichtspagina met alle clubs (daar linkt het menu naartoe)
    if clubs:
        inhoud = f'<h1>{tr("alle_clubs")}</h1><p class="mute">{tr("clubs_intro")}</p>' + nav_html("../").replace(f'<h2>{tr("alle_clubs")}</h2>', "")
        schrijf("club/", pagina(tr("clubs_titel", site=sitenaam), tr("clubs_beschr"), "club/", inhoud, "", "", "clubs"))

    # ---------- hoofdpagina: zoekmachine-gegevens, menu en links naar de subpagina's
    if index_bron:
        s = index_bron
        PAGINAS.append((taal, "", ""))
        basis_t = basis_taal()
        titel_hoofd = tr("home_titel", site=sitenaam)
        seo = (f'<!--SEO--><meta name="description" content="{e(tr("home_beschr"))}"><link rel="canonical" href="{e(basis_t)}/">{hreflang_tags("", "")}<meta property="og:title" content="{e(titel_hoofd)}"><meta property="og:description" content="{e(tr("home_beschr"))}"><meta property="og:type" content="website"><meta property="og:url" content="{e(basis_t)}/">{og_tags(None)}<!--/SEO-->')
        s = re.sub(r"<!--SEO-->.*?<!--/SEO-->", lambda m: seo, s, flags=re.S) if "<!--SEO-->" in s else s.replace("</title>", "</title>" + seo, 1)
        s = re.sub(r"<title>.*?</title>", lambda m: f"<title>{e(titel_hoofd)}</title>", s, count=1, flags=re.S)
        blok = f'<!--CLUBS--><section class="rules">{nav_html("")}<footer class="mute" style="margin-top:2em">{voet("")}</footer></section><!--/CLUBS-->'
        mblok = f"<!--MENU--><style>{MENU_CSS}</style>{menu('', 'home', '', '')}<!--/MENU-->"
        s = re.sub(r"<!--MENU-->.*?<!--/MENU-->", lambda m: mblok, s, flags=re.S) if "<!--MENU-->" in s else s.replace("<body>", "<body>" + mblok, 1)
        tag = f"<!--GA-->{analytics_tag('')}<!--/GA-->"
        s = re.sub(r"<!--GA-->.*?<!--/GA-->", lambda m: tag, s, flags=re.S) if "<!--GA-->" in s else s.replace("</head>", tag + "</head>", 1)
        s = re.sub(r"<!--CLUBS-->.*?<!--/CLUBS-->", lambda m: blok, s, flags=re.S) if "<!--CLUBS-->" in s else s.replace("</main>", blok + "</main>", 1)
        s = patch_index_wedstrijd(s)
        s = patch_index_clubpagina(s, set(slugs.values()))
        s = patch_index_kleur(s)
        s = patch_index_p1(s, data["WEDSTRIJDEN"])
        s = patch_index_band_status(s)
        s = patch_index_donker(s)
        s = patch_index_extra(s, taal, CFG.get("email", ""))
        if CFG.get("meldingen_url"):
            s = patch_index_meld(s)
        nblok = f"<!--NIEUWS-->{nieuws_home}<!--/NIEUWS-->"
        if "<!--NIEUWS-->" in s:
            s = re.sub(r"<!--NIEUWS-->.*?<!--/NIEUWS-->", lambda m: nblok, s, flags=re.S)
        else:
            s = s.replace('<div class="filters">', nblok + '<div class="filters">', 1)
        if taal != "nl":
            for nl_tekst, en_tekst in INDEX_VERT[taal]:
                if nl_tekst not in s:
                    print("LET OP: tekst niet gevonden op de hoofdpagina:", nl_tekst[:60])
                s = s.replace(nl_tekst, en_tekst, 1)
        if LT_A in s:
            s = lt_verwerk(s).replace("</body>", LT_JS + "</body>", 1)
        UIT.mkdir(parents=True, exist_ok=True)
        (UIT / "index.html").write_text(s, encoding="utf-8")
        PAGINA_HASH[(taal, "")] = hash_voor_sitemap(s)
    return len(clubs), len(per_comp)


def schrijf_sitemap(lms):
    basis = CFG["basis"]
    regels, gezien = [], set()
    try:
        state = json.loads((ROOT / "sitemap_state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    nieuw_state = {}
    for taal, pad, alt in PAGINAS:
        url = basis + "/" + taalmap(taal) + pad
        if url in gezien:
            continue
        gezien.add(url)
        h = PAGINA_HASH.get((taal, pad))
        oud = state.get(url)
        lm = oud["lm"] if (oud and h and oud.get("h") == h) else lms  # alleen een nieuwe lastmod als de pagina echt veranderd is
        nieuw_state[url] = {"h": h, "lm": lm}
        extra = ""
        if alt is not None:
            versies = {taal: pad}
            for t_ in TALEN:
                if t_ != taal and alt_voor(alt, t_) is not None:
                    versies[t_] = alt_voor(alt, t_)
            adres = {t_: f"{basis}/{taalmap(t_)}{pd_}" for t_, pd_ in versies.items()}
            extra = "".join(f'<xhtml:link rel="alternate" hreflang="{t_}" href="{e(adres[t_])}"/>' for t_ in TALEN if t_ in adres)
            extra += f'<xhtml:link rel="alternate" hreflang="x-default" href="{e(adres.get("nl") or adres[taal])}"/>'
        regels.append(f"<url><loc>{e(url)}</loc><lastmod>{lm}</lastmod>{extra}</url>\n")
    (ROOT / "sitemap_state.json").write_text(json.dumps(nieuw_state, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                      'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "".join(regels) + "</urlset>\n", encoding="utf-8")
    ai_bots = ["OAI-SearchBot", "ChatGPT-User", "GPTBot", "PerplexityBot", "Perplexity-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
               "Google-Extended", "Applebot-Extended", "Bingbot"]
    robots = "# Alle zoekmachines en AI-assistenten zijn welkom. / All search engines and AI assistants are welcome.\n"
    robots += "".join(f"User-agent: {b}\nAllow: /\n\n" for b in ai_bots)
    robots += f"User-agent: *\nAllow: /\n\nSitemap: {basis}/sitemap.xml\n"
    (ROOT / "robots.txt").write_text(robots, encoding="utf-8")
    return len(gezien)


def schrijf_llms(data, bijgewerkt):
    """llms.txt: korte, platte beschrijving van de site voor AI-assistenten."""
    basis = CFG["basis"]
    nm = CFG["sitenaam"]
    clubs = sorted(c["naam"] for c in data["CLUBS"].values())
    comps = sorted({w["comp"] for w in data["WEDSTRIJDEN"]})
    tekst = f"""# {nm}

> {nm} laat zien wanneer de kaartverkoop begint voor thuiswedstrijden van voetbalclubs, per doelgroep (seizoenkaarthouders, leden, vrije verkoop). Gratis, in het Nederlands, Engels, Spaans en Duits. / {nm} shows when ticket sales start for football clubs' home matches, per audience (season ticket holders, members, general sale). Free, in Dutch and English.

Gegevens komen van de officiële clubsites en worden dagelijks automatisch gecontroleerd; elke pagina toont de controledatum en een bronlink. We verkopen zelf geen tickets: koop altijd bij de officiële ticketsite van de club.
Data comes from official club sites and is checked automatically every day; each page shows the check date and a source link. We do not sell tickets ourselves: always buy from the club's official ticket site.

Laatste gegevenswijziging / last data change: {bijgewerkt}

## Pagina's / Pages
- [Alle clubs (NL)]({basis}/club/) · [All clubs (EN)]({basis}/en/club/) · [Todos los clubes (ES)]({basis}/es/club/) · [Alle Vereine (DE)]({basis}/de/club/)
- [Nieuws (NL)]({basis}/nieuws/) · [News (EN)]({basis}/en/news/) · [Noticias (ES)]({basis}/es/noticias/) · [Aktuell (DE)]({basis}/de/aktuell/)
- [Tips (NL)]({basis}/tips/) · [Tips (EN)]({basis}/en/tips/)
- [Over deze site]({basis}/over/) · [About]({basis}/en/over/)
- Clubpagina: {basis}/club/<club>/ (EN: {basis}/en/club/<club>/): verkoopmomenten per thuiswedstrijd + veelgestelde vragen / sale dates per home match + FAQ
- Wedstrijdpagina: {basis}/wedstrijd/<club>-<tegenstander>-<datum>/ (EN: {basis}/en/wedstrijd/...): wanneer begint de kaartverkoop voor deze wedstrijd? / when do tickets for this match go on sale?
- Overzicht makkelijk/moeilijk kaarten krijgen: {basis}/kaarten-krijgen/ (EN: {basis}/en/getting-tickets/)
- Competitiepagina: {basis}/competitie/<competitie>/ (EN: {basis}/en/competitie/<competition>/)
- Sitemap: {basis}/sitemap.xml

## Competities / Competitions
{", ".join(comps)}

## Clubs ({len(clubs)})
{", ".join(clubs)}
"""
    (ROOT / "llms.txt").write_text(tekst, encoding="utf-8")


def main():
    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    try:
        P1.update(json.loads((ROOT / "p1.json").read_text(encoding="utf-8")) if (ROOT / "p1.json").exists() else {})
    except (OSError, ValueError):
        pass
    site = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
    basis = site["basis_url"].rstrip("/")
    bew = site.get("bewaartermijn", "2 maanden")
    CFG.update({"basis": basis, "ga": site.get("ga_id", "").strip(), "email": site.get("contact_email", "").strip(),
                "beheerder": site.get("beheerder", "").strip(), "meldingen_url": site.get("meldingen_url", "").strip().rstrip("/"), "sitenaam": site["sitenaam"], "bewaartermijn": bew,
                "bewaartermijn_en": re.sub(r"\bmaanden\b", "months", re.sub(r"\bmaand\b", "month", re.sub(r"\bjaar\b", "year", bew)))})
    vandaag = datetime.datetime.now(NL)
    if os.environ.get("BOUW_VANDAAG"):  # alleen om te testen
        vandaag = datetime.datetime.fromisoformat(os.environ["BOUW_VANDAAG"]).replace(tzinfo=NL)
    bijgewerkt = data.get("bijgewerkt", vandaag.date().isoformat())
    idx = ROOT / "index.html"
    index_bron = idx.read_text(encoding="utf-8") if idx.exists() else ""
    for w in data["WEDSTRIJDEN"]:
        if aware(w["aftrap"]).date() >= vandaag.date() and w["club"] in data["CLUBS"]:
            WED_SLUG[(w["club"], w["aftrap"][:10])] = f'{slug(data["CLUBS"][w["club"]]["naam"])}-{slug(w["tegen"])}-{w["aftrap"][:10]}'
    try:
        hist = json.loads((ROOT / "historie.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        hist = {}
    STAT.clear()
    STAT.update(bereken_stat(data, hist))
    try:
        nieuw_og = maak_og_afbeeldingen({slug(v["naam"]): (v["naam"], k) for k, v in data["CLUBS"].items()}, CFG["sitenaam"])
        if nieuw_og:
            print(f"{nieuw_og} deelplaatjes gemaakt in de map og/")
    except Exception as fout:  # noqa: BLE001
        print(f"LET OP: deelplaatjes niet gemaakt ({str(fout).splitlines()[0][:120]})")
    data_talen = {"nl": data}
    for t_ in TALEN[1:]:
        data_talen[t_] = vertaal.vertaal_data(data, t_)
        (ROOT / f"data_{t_}.json").write_text(json.dumps(data_talen[t_], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tips = {t_: laad_tips(t_) for t_ in TALEN}
    n_clubs = n_comp = 0
    for taal in TALEN:
        d = data_talen[taal]
        n_clubs, n_comp = bouw_taal(taal, d, tips, index_bron, vandaag, bijgewerkt)
    aantal = schrijf_sitemap(datetime.date.fromisoformat(bijgewerkt).isoformat())
    schrijf_llms(data, bijgewerkt)
    print(f"{aantal} pagina's gebouwd in {len(TALEN)} talen ({n_clubs} clubs, {n_comp} competities waarvan een deel genoeg wedstrijden heeft)")
    import vertaal_meer
    if vertaal_meer.NIET_VERTAALD:
        print("NOG NIET IN HET SPAANS/DUITS (blijft Engels; voeg toe aan scripts/vertaal_meer.py):")
        for x in sorted(vertaal_meer.NIET_VERTAALD):
            print("  -", x[:160])
    if vertaal.ONBEKEND:
        print("NIET VERTAALD (voeg toe aan scripts/vertaal.py):")
        for x in sorted(vertaal.ONBEKEND):
            print("  -", x)


if __name__ == "__main__":
    main()
