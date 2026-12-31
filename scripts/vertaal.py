"""Vertaalt de Nederlandse labels en notities uit data.json naar het Engels voor de Engelse versie van de site.

De leesprogramma's schrijven hun teksten in het Nederlands. Voor de Engelse pagina's vertalen we ze hier met een lijst
vaste zinnen en een aantal woordregels. Teksten die we niet kennen blijven Nederlands staan en worden aan het eind van de
bouw gemeld (zie ONBEKEND), zodat je ze hier kunt aanvullen.
"""
import re

ONBEKEND = set()

# Hele zinnen (na het weghalen van witruimte aan de randen)
ZINNEN = {
    "Algemene verkoop is gestart (startmoment niet getoond).": "General sale has started (start time not shown).",
    "Leden Het Legioen / Junior Kameraadjes (max. 1 ticket)": "Members of Het Legioen / Junior Kameraadjes (max. 1 ticket)",
    "Leden Het Legioen / Junior Kameraadjes (max. 4 tickets)": "Members of Het Legioen / Junior Kameraadjes (max. 4 tickets)",
    "Leden vragen kaarten aan in een venster dat sluit op 29-10 om 13:00 uur (NL-tijd); je krijgt achteraf bericht of je kaarten hebt.": "Members apply for tickets in a window that closes on 29-10 at 13:00 (Dutch time); you will be told afterwards whether you got tickets.",
    "Staat in de shop, maar de verkoop is nog niet open.": "Listed in the shop, but sales are not open yet.",
    "Staat in de shop, maar de verkoop is nog niet open. Datum en tijd zijn nog niet definitief.": "Listed in the shop, but sales are not open yet. Date and time are not final.",
    "Verkoopmomenten nog niet bekendgemaakt (NTB).": "Sale moments not announced yet (TBA).",
    "Verkoopstatus niet getoond; kaarten zijn alleen voor leden (All Red).": "Sale status not shown; tickets are for members only (All Red).",
    "Aanvraagperiode sluit": "Request period closes",
    "Tickets aanvragen kan nu (loting; geen vaste verkoopdatum).": "Ticket requests are open now (ballot; no fixed sale date).",
    "Aanvraagperiode voorbij (overboekt); kaarten nu alleen nog via de Ticketmarket (doorverkoop tussen supporters).": "Request period is over (oversubscribed); tickets are now only available via the Ticketmarket (resale between supporters).",
    "Kaarten zijn te koop in de online shop van Bayern.": "Tickets are on sale in Bayern's online shop.",
    "Aanvraagperiode nog niet bekend.": "Request period not known yet.",
    "Geen vaste verkoopdatum (aanvragen of loting via de club). Op de officiële Zweitmarkt kunnen nu alleen leden boeken.": "No fixed sale date (requests or ballot via the club). On the official resale market only members can book right now.",
    "Geen vaste verkoopdatum (aanvragen of loting via de club). Doorverkochte kaarten zijn nu te koop op de officiële Zweitmarkt (inloggen nodig).": "No fixed sale date (requests or ballot via the club). Resold tickets are on sale now on the official resale market (login required).",
    "Loting sluit": "Ballot closes",
    "Kaarten zijn alleen voor leden, via loting.": "Tickets are for members only, via ballot.",
    "Loting gesloten; kaarten nu alleen nog via de Ticket Exchange (doorverkoop tussen supporters).": "Ballot closed; tickets are now only available via the Ticket Exchange (resale between supporters).",
    "Loting nog niet aangekondigd.": "Ballot not announced yet.",
    "Alleen voor fans met een account van vóór de loting op 27/08.": "Only for fans with an account from before the 27/08 ballot.",
    "Abonnees": "Season ticket holders",
    "Club Members": "Club Members",
    "Red Pass-houders": "Red Pass holders",
    "Geregistreerde supporters en Casa Benfica-leden": "Registered supporters and Casa Benfica members",
    "Geregistreerde supporters": "Registered supporters",
    "Algemene verkoop": "General sale",
    "Alleen voor leden.": "Members only.",
    "Verkoopinfo volgt: de club heeft de kaartverkoop voor deze wedstrijd nog niet bekendgemaakt.": "Ticket info to follow: the club has not yet announced ticket sales for this match.",
    "Eerst voorrang voor abonnees en leden.": "Priority for season ticket holders and members first.",
    "Getroffen UEFA-leden": "Affected UEFA members",
    "Leden zonder seizoenkaart": "Members without a season ticket",
    "Madridistas Platinum/Premium": "Madridistas Platinum/Premium",
    "Verkoopmomenten per groep volgen.": "Sale times per group will follow.",
    "Priority Right Holders (gegarandeerd)": "Priority Right Holders (guaranteed)",
    "Loting voor inwoners (L-postcode): aanmelden opent": "Local ballot (L postcodes): registration opens",
    "Kaarten zijn alleen voor leden (All Red).": "Tickets are for members only (All Red).",
    "Aanvangstijd nog niet bevestigd.": "Kick-off time not yet confirmed.",
    "InViola Premium Card-houders": "InViola Premium Card holders",
    "Wedstrijddag (tarief op de dag zelf)": "Matchday (matchday price)",
    "Leden (1896 Membership Programme)": "Members (1896 Membership Programme)",
    "ADO Den Haag+ en ADO Den Haag Kids": "ADO Den Haag+ and ADO Den Haag Kids",
    "Reguliere kaartverkoop": "Regular ticket sale",
    "In de eerste week kun je alleen kopen met ADO Den Haag+.": "In the first week you can only buy with ADO Den Haag+.",
    "Seizoenclubkaarthouders (SCC)": "Season club card holders (SCC)",
    "Max. 4 tickets per persoon.": "Max. 4 tickets per person.",
    "Seizoenkaarthouders, 1901 Club-leden en gasten van MyAlbion+-leden": "Season ticket holders, 1901 Club members and guests of MyAlbion+ members",
    "MyAlbion Baller en Little Albion": "MyAlbion Baller and Little Albion",
    "Start verkoop (doelgroep niet vermeld)": "Sales start (audience not stated)",
    "Seizoenkaarthouders (korting op 2 tickets)": "Season ticket holders (2 discounted tickets)",
    "Tickets voor Tribuna Sud zijn alleen voor houders van de SassuoloCard.": "Tribuna Sud tickets are only for SassuoloCard holders.",
    "Seizoenkaarthouders (fase 1)": "Season ticket holders (phase 1)",
    "Daarna volgen fases voor Fidelity Card-houders, Premium Members en de vrije verkoop; de data daarvan staan niet in het bericht.": "Later phases for Fidelity Card holders, Premium Members and general sale follow; their dates are not in the announcement.",
    "Bestelperiode leden opent": "Members' ordering period opens",
    "Bestelperiode leden sluit": "Members' ordering period closes",
    "Dag en tijd van de wedstrijd zijn nog niet bekend.": "Day and time of the match are not yet known.",
    "Seizoen Club Card-houders": "Season Club Card holders",
    "Betalende leden": "Paying members",
    "Club Card-houders en supportersvereniging": "Club Card holders and supporters' association",
    "Seizoenkaart- en clubkaarthouders (extra kaarten)": "Season ticket and club card holders (extra tickets)",
    "Seizoenkaarthouders hebben gratis toegang tot hun eigen plaats.": "Season ticket holders get free entry to their own seat.",
    "Start verkoop": "Sales start",
    "Kaarten zijn nu te koop voor leden en Club Card-houders.": "Tickets are on sale now for members and Club Card holders.",
    "Leden, seizoenkaarthouders en fanclubs": "Members, season ticket holders and fan clubs",
    "De ledenvoorverkoop is nu open.": "The members' presale is open now.",
    "Vrije verkoop is nu open.": "General sale is open now.",
    "Dag en tijd van de wedstrijd zijn nog niet bekend; dit is de eerste dag van het speelweekend.": "Day and time of the match are not yet known; this is the first day of the match weekend.",
    "Volgens de club start eerst een voorverkoop voor leden; de datum volgt.": "According to the club, a members' presale comes first; the date will follow.",
    "Tickets beschikbaar in de ticketshop; mogelijk eerst alleen voor leden.": "Tickets are available in the ticket shop; possibly members only at first.",
    "Seizoenkaarthouders en leden": "Season ticket holders and members",
    "Vrije verkoop": "General sale",
    "Leden": "Members",
    "Voorverkoop (beperkt)": "Limited presale",
    "Ledenvoorverkoop": "Members' presale",
    "Verkoop start (volgens de club)": "Sale starts (according to the club)",
    "Alleen leden die al vóór 1 juli lid waren, mogen kopen.": "Only members who joined before 1 July may buy.",
    "Of er vrije verkoop komt, is nog niet bekend.": "It is not yet known whether there will be a general sale.",
    "Vrije verkoop (geverifieerd account)": "General sale (verified account)",
    "Club Card-houders": "Club Card holders",
    "Leden Supportersvereniging": "Supporters' Association members",
    "Seizoenkaarthouders": "Season ticket holders",
    "Plus-seizoenkaarthouders": "Plus season ticket holders",
    "Milan Club-leden": "Milan Club members",
    "Plus-seizoenkaarthouders en Inter Club Plus-leden": "Plus season ticket holders and Inter Club Plus members",
    "Base-seizoenkaarthouders en Inter Club Base-leden": "Base season ticket holders and Inter Club Base members",
    "Full-seizoenkaarthouders (extra tickets voor vrienden en familie)": "Full season ticket holders (extra tickets for friends and family)",
    "Inter Club Plus-leden": "Inter Club Plus members",
    "Inter Club Base-leden": "Inter Club Base members",
    "Kopers van eerdere thuiswedstrijden (promo)": "Buyers of earlier home matches (promo)",
    "INTERISTA-leden": "INTERISTA members",
    "Seizoenkaarthouders Tweede ring Groen": "Season ticket holders, Second Tier Green",
    "Vrije verkoop (alleen met Bancomat Pay)": "General sale (Bancomat Pay only)",
    "Vrije verkoop (alle betaalmethoden)": "General sale (all payment methods)",
    "Vrije verkoop (niet-leden)": "General sale (non-members)",
    "Seizoenkaarthouders en clubleden": "Season ticket holders and club members",
    "Het seizoen wordt in de zomer in één keer in de verkoop gebracht.": "The whole season goes on sale in one go in the summer.",
    "Mags Member-loting (inschrijving opent)": "Mags Member ballot (entry opens)",
    "Mags Member-verkoop": "Mags Member sale",
    "Alleen voor Mags Members; seizoenkaarthouders kunnen kaarten doorsturen of wederverkopen.": "Mags Members only; season ticket holders can forward or resell tickets.",
    "Verkoopmomenten staan in een nieuwsbericht per wedstrijd en worden hier (nog) niet getoond.": "Sale dates are published in a news item per match and are not shown here (yet).",
    "Losse kaarten zijn uitverkocht; via Resale komen soms kaarten vrij.": "Single tickets are sold out; tickets sometimes become available via Resale.",
    "Losse kaarten zijn uitverkocht; via Resale komen soms kaarten vrij. Voor deze wedstrijd is een Club Card verplicht.": "Single tickets are sold out; tickets sometimes become available via Resale. A Club Card is required for this match.",
    "Losse kaarten zijn nu te koop.": "Single tickets are on sale now.",
    "Losse kaarten zijn nu te koop. Voor deze wedstrijd is een Club Card verplicht.": "Single tickets are on sale now. A Club Card is required for this match.",
    "Verkoopmomenten niet getoond.": "Sale dates not shown.",
    "Verkoopmomenten niet getoond. Voor deze wedstrijd is een Club Card verplicht.": "Sale dates not shown. A Club Card is required for this match.",
    "Verkoop start binnenkort; datum nog niet bekend.": "Sales start soon; date not known yet.",
    "Kaartverkoop nog niet gestart.": "Ticket sales have not started yet.",
    "Verkoopstatus niet getoond op de clubpagina.": "Sale status is not shown on the club's page.",
    "Abonnees Sud en Aquilotti (voorrang)": "Sud and Aquilotti season ticket holders (priority)",
    "Voor Tribuna Tevere is een Fidelity Card (Eagle of Millenovecento) nodig.": "A Fidelity Card (Eagle or Millenovecento) is required for the Tribuna Tevere.",
    "Tussenfase voor abonnees 2025/26 en Fidelity Card-houders: tijden niet getoond. Voor Tribuna Tevere is een Fidelity Card (Eagle of Millenovecento) nodig.": "Intermediate phase for 2025/26 season ticket holders and Fidelity Card holders: times not shown. A Fidelity Card (Eagle or Millenovecento) is required for the Tribuna Tevere.",
    "Verkoop is open (startmoment niet getoond).": "On sale (start time not shown).",
    "Nu in de verkoop; startmoment onbekend.": "On sale now; start time unknown.",
    "Nog niet in de verkoop; je kunt je aanmelden voor een bericht.": "Not on sale yet; you can sign up for a notification.",
    "Kaarten zijn niet vrij beschikbaar (alleen hospitality).": "Tickets are not generally available (hospitality only).",
    "Voor de Curva-vakken is een Dea Card (clubkaart) nodig.": "A Dea Card (club card) is required for the Curva sections.",
    "Verkoop is open (startmoment niet getoond).": "Sales are open (the club does not show the start time).",
    "Nu in de verkoop; startmoment onbekend.": "On sale now; start time unknown.",
    "Nu in de verkoop (de shop toont geen startdatum).": "On sale now (the shop does not show a start date).",
    "Nog niet in de verkoop.": "Not on sale yet.",
    "Nog niet in de verkoop; je kunt je aanmelden voor een bericht.": "Not on sale yet; you can sign up for a notification.",
    "In de voorverkoop (startmoment en doelgroep niet getoond).": "In presale (start time and audience not shown).",
    "Verkoopmomenten nog niet bekendgemaakt.": "Sale dates not announced yet.",
    "Uitverkocht.": "Sold out.",
    "Alleen nog resale beschikbaar.": "Only resale tickets are still available.",
    "Daarna volgt vrije verkoop zolang er kaarten zijn.": "General sale follows afterwards, as long as tickets are available.",
    "De club vermeldt alleen de dag waarop de voorverkoop begint.": "The club only states the day on which the presale starts.",
    "De club noemt alleen de dagen, geen uren. Kaarten zijn er alleen voor leden.": "The club only gives the days, not the times. Tickets are for members only.",
    "Kaarten zijn er eerst alleen voor leden.": "Tickets are first available to members only.",
    "Kaarten zijn er alleen voor leden (My Leeds). Seizoenkaarthouders hebben hun eigen plek.": "Tickets are for members only (My Leeds). Season ticket holders have their own seats.",
    "Kaarten zijn er alleen voor MyForest-leden. De hoogste lidmaatschappen kunnen als eerste kopen.": "Tickets are for MyForest members only. The highest membership levels can buy first.",
    "Kaarten voor leden; zie de ticketsite van Chelsea voor het verkoopmoment.": "Tickets for members; see the Chelsea ticket site for the sale time.",
    "De verkoop gaat per niveau van thuispunten (loyaliteitspunten).": "Sales open per level of home points (loyalty points).",
    "Staat uitgelicht op de ticketpagina; de club toont niet alle wedstrijden.": "Featured on the ticket page; the club does not show all matches.",
    "Starttijd voor leden volgens de club: 10.00 uur UK-tijd.": "Start time for members according to the club: 10.00 UK time.",
    "Verkoopmomenten volgens de club (Italiaanse tijd is gelijk aan Nederlandse tijd).": "Sale times according to the club (Italian time is the same as Dutch time).",
    "Max. 6 kaarten per lid of fan, zolang er kaarten zijn.": "Max. 6 tickets per member or fan, as long as tickets are available.",
    "Clubkaart verplicht, 1 kaart per kaart. Kidsclub: 2 kaarten per lid.": "Club card required, 1 ticket per card. Kids club: 2 tickets per member.",
    "Clubkaart verplicht, 1 kaart per kaart.": "Club card required, 1 ticket per card.",
    "Seizoenkaart: 1 kaart per kaart, max. 2 per account. Leden: 2 kaarten.": "Season ticket: 1 ticket per card, max. 2 per account. Members: 2 tickets.",
    "Club Card verplicht (geen aparte vrije verkoop).": "Club Card required (no separate general sale).",
    "Geen vrije verkoop genoemd: ook de reguliere verkoop is voor (seizoen)clubkaarthouders.": "No general sale mentioned: regular sales are also for (season) club card holders.",
    "Voorverkoop via toewijzingsregeling; geen reguliere verkoop genoemd.": "Presale through an allocation scheme; no regular sale mentioned.",
    "Feyenoord verkoopt in blokken van meerdere wedstrijden tegelijk.": "Feyenoord sells in blocks of several matches at a time.",
    "Toewijzingsregeling.": "Allocation scheme.",
    "Alleen vrije verkoop": "General sale only",
    "Mitgliederverkauf (ledenverkoop).": "Mitgliederverkauf (members' sale).",
    "Seizoenkaarthouders (voorrang)": "Season ticket holders (priority)",
    "Supporter Card-houders (met korting)": "Supporter Card holders (discounted)",
    "Tardini Card-houders (geen seizoenkaart)": "Tardini Card holders (non-season ticket holders)",
    "Kaarten uit de voorverkoop zijn inclusief de waterbus naar Sant'Elena.": "Presale tickets include the water bus to Sant'Elena.",
    "Tijden in Nederlandse tijd (omgerekend uit Brits).": "Times are in Dutch time (converted from UK time).",
    "Leden (volwassenen en junioren)": "Members (adults and juniors)",
    "Seizoenkaarthouders: plaatsen reserveren": "Season ticket holders: seat reservation",
    "Gold-leden en Season Ticket+-houders (voorrang)": "Gold Members and Season Ticket+ holders (priority)",
    "Overige leden en seizoenkaarthouders": "Other members and season ticket holders",
    "Gasttickets voor leden en seizoenkaarthouders": "Guest tickets for members and season ticket holders",
    "Eerst alleen voor leden; de club verwacht dat de kaarten voor leden snel uitverkocht zijn.": "Members only at first; the club expects tickets to sell out to members quickly.",
    "Kaarten zijn er alleen voor leden en voor supporters die dit of vorig seizoen een Hull-kaartje kochten.": "Tickets are only for members and for supporters who bought a Hull ticket this or last season.",
    "Kaarten zijn er eerst alleen voor leden (loting).": "Tickets are first only for members (ballot).",
    "Kaarten zijn er alleen voor leden. Eerst is er een loting.": "Tickets are only for members. There is a ballot first.",
    "Voor alle kaarten is een lidmaatschap of seizoenkaart nodig. De aftraptijd is nog niet bekend.": "A membership or season ticket is needed for all tickets. The kick-off time is not known yet.",
}

ZINNEN.update({
    "Kaarten zijn te koop (startmoment niet vermeld).": "Tickets are on sale (start time not stated).",
    "Kaarten zijn te koop voor alle fans (startmoment niet vermeld).": "Tickets are on sale to all fans (start time not stated).",
    "Op de clubsite staan kaarten; dat kan ook alleen VIP/premium zijn. Het startmoment van de gewone verkoop is niet bekend.": "Tickets are listed on the club's site, but that may be VIP/premium only. The start of general sale is not known.",
    "Loting gesloten; kaarten nu alleen nog via de Ticket Exchange (doorverkoop tussen supporters).": "Ballot closed; tickets are now only available via the Ticket Exchange (resale between supporters).",
})
ZINNEN.update({
    'Early Lion: leden met korting (op volgorde van lidmaatschapsduur)': 'Early Lion: members with a discount (in order of membership length)',
    'Houders AC Monza Card': 'AC Monza Card holders',
    'Nog niet in de verkoop ("próximamente").': 'Not on sale yet ("próximamente").',
    'Nu te koop voor Hoops Members en seizoenkaarthouders. De vrije verkoop start vier weken voor de wedstrijd (tijd niet bekend gemaakt).': 'On sale now for Hoops Members and season ticket holders. General sale starts four weeks before the match (time not announced).',
    'Verkoop (vrije prijs; Tribuna Sud alleen met SassuoloCard)': 'Sale (general price; Tribuna Sud only with SassuoloCard)',
    'Verkoop voor MyForest-leden': 'Sale for MyForest members',
    'Voorverkoop voor leden is bezig; de vrije verkoop volgt.': "Members' presale is under way; general sale to follow.",
    'Vrije verkoop (InViola-kaart niet nodig)': 'General sale (InViola card not needed)',
    'Vrije verkoop volgt zodra de autoriteiten het vrijgeven.': 'General sale follows once the authorities approve it.',
    'Eerst een voorverkoop voor City Members; daarna de vrije verkoop.': 'First a presale for City Members; then general sale.',
    'Seizoenkaarthouders (abbonati)': 'Season ticket holders (abbonati)',
    'Klanten van Crédit Agricole (via de bank-app)': "Crédit Agricole customers (via the bank's app)",
})

# Losse woorden en delen van zinnen. Volgorde is belangrijk: lange eerst.
REGELS = [
    (r"^Leden vragen kaarten aan in een venster dat sluit op (\d{2}-\d{2}) om (\d{1,2}:\d{2}) uur \(NL-tijd\); je krijgt achteraf bericht of je kaarten hebt\.$", r"Members apply for tickets in a window that closes on \1 at \2 (Dutch time); you will be told afterwards whether you got tickets."),
    (r"^Getroffen UEFA-leden", "Affected UEFA members"),
    (r"^Leden zonder seizoenkaart", "Members without a season ticket"),
    (r"\((\d+)% korting\)", r"(\1% discount)"),
    (r"Alleen hospitality in de verkoop; gewone kaarten nog niet\.", "Only hospitality is on sale; regular tickets are not yet."),
    (r"Verkoop is open \(startmoment niet getoond\)\.", "Sales are open (the club does not show the start time)."),
    (r"Alleen voor leden die de afgelopen 2 seizoenen 3\+ Premier League-wedstrijden in het Etihad kochten; 1 ticket per lid\.", "Only for members who bought 3+ Premier League matches at the Etihad over the past 2 seasons; 1 ticket per member."),
    (r"Leden en seizoenkaarthouders; max\. 4 tickets \(seizoenkaarthouders \+3\)\.", "Members and season ticket holders; max. 4 tickets (season ticket holders +3)."),
    (r"Alle leden \(Premium, Matchday, Junior\); 1 ticket per lid\.", "All members (Premium, Matchday, Junior); 1 ticket per member."),
    (r"^Leden met tegoed (\d+) of meer$", r"Members with credit balance of \1 or more"),
    (r"^Leden \(All Red\)$", "Members (All Red)"),
    (r"^Leden met tegoed (\d+) \(niet gegarandeerd\)$", r"Members with credit balance \1 (not guaranteed)"),
    (r"^Geregistreerde seizoenkaarthouders en All Red-leden \(alleen als er kaarten over zijn\)$", "Registered season ticket holders and All Red members (only if tickets remain)"),
    (r"^Leden met tegoed (\d+) \(afhankelijk van beschikbaarheid\)$", r"Members with credit balance \1 (subject to availability)"),
    (r"Seizoenkaarthouders \(per wedstrijd\)", "Season ticket holders (match by match)"),
    (r"Seizoenkaarthouders \(extra kaarten\)", "Season ticket holders (extra tickets)"),
    (r"-leden\b", " members"),
    (r"\(Seizoen\)clubkaarthouders", "(Season) club card holders"),
    (r"\bSeizoenkaarthouders\b", "Season ticket holders"),
    (r"\bSeizoenkaarthouder\b", "Season ticket holder"),
    (r"\bClubkaarthouders\b", "Club card holders"),
    (r"\bClubkaarthouder\b", "Club card holder"),
    (r"\bKidsclubleden\b", "Kids club members"),
    (r"\bSupportersvereniging\b", "Supporters' association"),
    (r"\bVrije verkoop\b", "General sale"),
    (r"\bvrije verkoop\b", "general sale"),
    (r"\bgeverifieerd account\b", "verified account"),
    (r"\bStart verkoop\b", "Sale starts"),
    (r"\bVoorverkoop\b", "Presale"),
    (r"\bvoorverkoop\b", "presale"),
    (r"\bdoelgroep niet vermeld\b", "audience not stated"),
    (r"\bAanvraagvenster voor leden\b", "Application window for members"),
    (r"\bVerkoopvenster\b", "Sale window"),
    (r"\bFase (\d):", r"Phase \1:"),
    (r"loting opent voor leden die vorig seizoen (\d+)\+ thuiswedstrijden kochten", r"ballot opens for members who bought \1+ home games last season"),
    (r"loting opent voor alle leden", "ballot opens for all members"),
    (r"loting: aanvragen openen", "ballot: applications open"),
    (r"Loting voor leden: aanvragen openen", "Members' ballot: applications open"),
    (r"Loting: uitslag en aankoopvenster opent", "Ballot: results and purchase window open"),
    (r"Tweede verkoop \(leden\)", "Second sale (members)"),
    (r"Forever Blue\+ leden: loting", "Forever Blue+ members: ballot"),
    (r"Forever Blue leden: verkoopvenster", "Forever Blue members: sale window"),
    (r"wie het eerst komt, het eerst", "first come, first served"),
    (r"Leden met (\d+\+) thuispunten", r"Members with \1 home points"),
    (r"Leden met (\d+\+) thuispunt", r"Members with \1 home point"),
    (r"Leden met Cherry Tuesday \((\d+\+) thuispunten\)", r"Members: Cherry Tuesday (\1 home points)"),
    (r"Supporters met boekingsgeschiedenis", "Supporters with booking history"),
    (r"Leden en supporters met aankoopgeschiedenis", "Members and supporters with purchase history"),
    (r"Leden met eerdere aankoopgeschiedenis", "Members with a previous purchase history"),
    (r"Kopers van eerdere wedstrijden: tickets doorgeven aan nieuwe supporters", "Previous buyers: assign tickets to new supporters"),
    (r"\bLeden\b", "Members"),
    (r"\bleden\b", "members"),
    (r"\bLid\b", "Member"),
    (r"\bper houder\b", "per holder"),
    (r"\bper kaart\b", "per card"),
    (r"tussen (\d+) en (\d+) ([a-z]{3})\b", r"between \1 and \2 \3"),
    (r"\b(\d+) of (\d+) ([a-z]{3})\b", r"\1 or \2 \3"),
    (r"(\d+)\.(\d{2}) uur UK-tijd", r"\1.\2 UK time"),
    (r"\buur UK-tijd\b", "UK time"),
    (r"\bUK-tijd\b", "UK time"),
    (r"\bvoor leden\b", "for members"),
    (r"\bUitverkocht of bijna uitverkocht\.", "Sold out or almost sold out."),
    (r"\bUitverkocht\b", "Sold out"),
]

MAANDEN = {"okt": "Oct", "mrt": "Mar", "mei": "May", "jan": "Jan", "feb": "Feb", "apr": "Apr", "jun": "Jun", "jul": "Jul", "aug": "Aug",
           "sep": "Sep", "nov": "Nov", "dec": "Dec"}
NL_WOORDEN = re.compile(r"\b(het|een|voor|van|leden|lid|verkoop|kaart|kaarten|niet|alleen|geen|wordt|zijn|bij|houder|houders|uur)\b", re.I)


def vertaal(tekst):
    """Geef de Engelse versie van een Nederlandse tekst; onbekende tekst blijft staan en wordt onthouden."""
    if not tekst:
        return tekst
    kaal = tekst.strip()
    if kaal in ZINNEN:
        return ZINNEN[kaal]
    suffix = " Aanvangstijd nog niet bevestigd."
    if kaal.endswith(suffix) and len(kaal) > len(suffix):  # twee zinnen: eerst de status, dan de aftrap
        return vertaal(kaal[:-len(suffix)]) + " " + ZINNEN[suffix.strip()]
    uit = kaal
    for patroon, vervanging in REGELS:
        uit = re.sub(patroon, vervanging, uit)
    # maandafkortingen die nu in een Engelse zin staan (bijvoorbeeld "between 1 and 5 okt")
    uit = re.sub(r"\b(okt|mrt|mei)\b", lambda m: MAANDEN[m.group(1)], uit)
    if uit == kaal and NL_WOORDEN.search(kaal):
        ONBEKEND.add(kaal)
    elif NL_WOORDEN.search(uit) and uit != kaal:
        ONBEKEND.add(kaal)
    return uit


def vertaal_data(data, taal="en"):
    """Zet de labels en notities van data.json om naar een taal (en, es of de). Voor es en de vertalen we eerst naar het Engels en daarna verder."""
    import copy
    from vertaal_meer import naar

    def v(t):
        t = vertaal(t)
        return naar(taal, t) if taal in ("es", "de") else t

    nieuw = copy.deepcopy(data)
    for g in nieuw.get("GROEPEN", {}).values():
        g["l"] = v(g["l"])
    nieuw["TOEGANG"] = {k: v(x) for k, x in nieuw.get("TOEGANG", {}).items()}
    banden = {"en": {"very-limited": "Very hard", "limited": "Limited", "variable": "Varies per match", "often-available": "Often general sale"},
              "es": {"very-limited": "Muy difícil", "limited": "Limitado", "variable": "Varía según el partido", "often-available": "Suele haber venta general"},
              "de": {"very-limited": "Sehr schwer", "limited": "Begrenzt", "variable": "Je nach Spiel verschieden", "often-available": "Oft freier Verkauf"}}
    nieuw["BANDEN"] = banden[taal]
    for w in nieuw.get("WEDSTRIJDEN", []):
        if w.get("noot"):
            w["noot"] = v(w["noot"])
        for f in w.get("fases", []):
            if len(f) > 2:
                f[2] = v(f[2])
    return nieuw

ZINNEN.update({
    "Kaartverkoop is open (startmoment niet vermeld).": "Ticket sales are open (start time not stated).",
    "Nu in de verkoop (de shop toont geen startdatum). Datum en tijd zijn nog niet definitief.": "On sale now (the shop does not show a start date). Date and time are not final.",
})

ZINNEN.update({
    "Seizoenkaarthouders – online": "Season ticket holders – online",
    "Vrije verkoop – online": "General sale – online",
})

ZINNEN.update({
    "Milan Club-leden": "Milan Club members",
    "Islanders-leden": "Islanders members",
    "InViola Premium Card-houders": "InViola Premium Card holders",
    "Vroege vrije verkoop": "Early general sale",
    "Vroege vrije verkoop (Euro Pack-houders)": "Early general sale (Euro Pack holders)",
    "Vroege vrije verkoop (kopers van een eerdere wedstrijd)": "Early general sale (buyers of an earlier match)",
})

ZINNEN.update({
    "Supporter Card-houders": "Supporter Card holders",
    "Tot dat moment zijn alleen tickets met hospitality te koop.": "Until then, only tickets with hospitality are on sale.",
})

ZINNEN.update({
    "Early Bird (20+-leden)": "Early Bird (members aged 20+)",
    "Early Bird (leden)": "Early Bird (members)",
    "20+-leden": "Members aged 20+",
    "U25-leden": "Members under 25",
    "Leden (Mitglieder)": "Members (Mitglieder)",
    "Leden (Mitglieder) (max. 2 tickets)": "Members (Mitglieder) (max. 2 tickets)",
    "Vielfahrer (veel uitwedstrijden)": "Frequent attendees (Vielfahrer)",
    "Fans met 4+ thuiswedstrijden in 2 seizoenen": "Fans who attended 4+ different home matches in the last 2 seasons",
})

ZINNEN.update({
    "WII Kings-leden": "WII Kings members",
})

ZINNEN.update({
    "Nu in de verkoop: vrije verkoop, geen seizoenkaart of clubkaart nodig.": "On sale now: open sale, no season ticket or club card required.",
})
REGELS.append((r"^Nu in de verkoop: seizoenkaart of clubkaart verplicht \(max\. (\d+) kaarten per seizoenkaart, max\. (\d+) per clubkaart\)\.$",
               r"On sale now: season ticket or club card required (max. \1 tickets per season ticket, max. \2 per club card)."))

ZINNEN.update({
    "Alle leden": "All members",
    "Early Lion: Lion Seat-houders (zonder Gamebox)": "Early Lion: Lion Seat holders (without Gamebox)",
    "Early Lion: alle leden": "Early Lion: all members",
    "Supporters (normale prijs)": "Supporters (regular price)",
    "Normale prijs voor leden en supporters": "Regular price for members and supporters",
    "Alleen voor leden; verkoop in stappen op basis van het aantal bezochte wedstrijden.": "Members only; sale in steps based on the number of matches attended.",
})
REGELS[0:0] = [
    (r"^Early Lion: leden met (\d+)–(\d+) jaar lidmaatschap$", r"Early Lion: members of \1–\2 years"),
    (r"^Early Lion: leden met (\d+)\+ jaar lidmaatschap$", r"Early Lion: members of \1+ years"),
    (r"^Leden met minstens (\d+) bezochte wedstrijden$", r"Members who attended at least \1 matches"),
    (r"^Alleen voor leden; verkoop in stappen op basis van het aantal bezochte wedstrijden\. Gespeeld in (.+?) \((.+?)\)\.$", r"Members only; sale in steps based on the number of matches attended. Played in \1 (\2)."),
]

ZINNEN.update({
    "In de eerste verkoopfase zijn alleen plaatsen in niveau 0 beschikbaar.": "In the first sales phase only seats on level 0 are available.",
    "Max. 4 tickets per bestelling. In de tribunes Honneurs, Secondes A, B, E en Pesages alleen voor abonnees en eerdere kopers.": "Max. 4 tickets per order. In the Honneurs, Secondes A, B, E and Pesages stands only for season ticket holders and previous buyers.",
    "Vrije verkoop (geregistreerde supporters)": "General sale (registered supporters)",
    "Leden die ook een seizoenkaart hebben": "Members who also hold a season ticket",
    "Uitverkocht; kijk bij de officiele ticket exchange van de club.": "Sold out; check the club's official ticket exchange.",
    "Doorverkoop van seizoenkaarten": "Season ticket resale",
    "Geen vrije verkoop voor deze wedstrijd.": "No open sale for this match.",
})
