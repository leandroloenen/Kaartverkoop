"""Vertaalt de (Engelse) labels en notities uit vertaal.py verder naar het Spaans en Duits.

Vaste zinnen en bouwstenen die vaak voorkomen zijn vertaald. Lange, clubspecifieke zinnen die hier nog niet in staan, blijven in het Engels staan
(nooit in het Nederlands); de lijst NIET_VERTAALD toont ze aan het eind van de bouw, zodat je ze hier kunt aanvullen.
"""
import re

NIET_VERTAALD = set()

# Hele zinnen: Engels -> (Spaans, Duits)
ZINNEN = {
    "General sale has started (start time not shown).": ("La venta general ha empezado (hora de inicio no indicada).", "Der freie Verkauf hat begonnen (Startzeit nicht angegeben)."),
    "Listed in the shop, but sales are not open yet.": ("Aparece en la tienda, pero la venta aún no está abierta.", "Im Shop gelistet, aber der Verkauf ist noch nicht geöffnet."),
    "Listed in the shop, but sales are not open yet. Date and time are not final.": ("Aparece en la tienda, pero la venta aún no está abierta. La fecha y la hora no son definitivas.", "Im Shop gelistet, aber der Verkauf ist noch nicht geöffnet. Datum und Uhrzeit stehen noch nicht fest."),
    "Sale moments not announced yet (TBA).": ("Momentos de venta aún no anunciados.", "Verkaufstermine noch nicht bekannt gegeben."),
    "Request period closes": ("Termina el plazo de solicitud", "Bewerbungsfrist endet"),
    "Request period not known yet.": ("El plazo de solicitud aún no se conoce.", "Die Bewerbungsfrist ist noch nicht bekannt."),
    "Ballot closes": ("Termina el sorteo", "Verlosung endet"),
    "Ballot not announced yet.": ("Sorteo aún no anunciado.", "Verlosung noch nicht bekannt gegeben."),
    "Tickets are for members only, via ballot.": ("Las entradas son solo para socios, mediante sorteo.", "Karten nur für Mitglieder, per Verlosung."),
    "Ticket requests are open now (ballot; no fixed sale date).": ("Ya se pueden solicitar entradas (sorteo; sin fecha de venta fija).", "Kartenanfragen sind jetzt möglich (Verlosung; kein fester Verkaufstermin)."),
    "Ticket info to follow: the club has not yet announced ticket sales for this match.": ("Información de entradas próximamente: el club aún no ha anunciado la venta de entradas de este partido.", "Ticketinfo folgt: Der Verein hat den Kartenverkauf für dieses Spiel noch nicht bekannt gegeben."),
    "Verkoopinfo volgt: de club heeft de kaartverkoop voor deze wedstrijd nog niet bekendgemaakt.": ("Información de venta próximamente: el club aún no ha anunciado la venta de entradas de este partido.", "Verkaufsinfo folgt: Der Verein hat den Kartenverkauf für dieses Spiel noch nicht bekannt gegeben."),
    "Ticket info to follow: the club has not yet announced ticket sales for this match. Kick-off time not yet confirmed.": ("Información de entradas próximamente: el club aún no ha anunciado la venta de entradas de este partido. Hora del partido aún sin confirmar.", "Ticketinfo folgt: Der Verein hat den Kartenverkauf für dieses Spiel noch nicht bekannt gegeben. Anstoßzeit noch nicht bestätigt."),
    "Sale times per group will follow.": ("Las horas de venta por grupo se anunciarán.", "Die Verkaufszeiten je Gruppe folgen."),
    "Kick-off time not yet confirmed.": ("Hora del partido aún sin confirmar.", "Anstoßzeit noch nicht bestätigt."),
    "Day and time of the match are not yet known.": ("El día y la hora del partido aún no se conocen.", "Tag und Uhrzeit des Spiels stehen noch nicht fest."),
    "Sales start (audience not stated)": ("Empieza la venta (público no indicado)", "Verkaufsstart (Zielgruppe nicht angegeben)"),
    "Sales start": ("Empieza la venta", "Verkaufsstart"),
    "Sale starts": ("Empieza la venta", "Verkaufsstart"),
    "Sale starts (according to the club)": ("Empieza la venta (según el club)", "Verkaufsstart (laut Verein)"),
    "Members' ordering period opens": ("Se abre el plazo de pedido para socios", "Bestellzeitraum für Mitglieder beginnt"),
    "Members' ordering period closes": ("Se cierra el plazo de pedido para socios", "Bestellzeitraum für Mitglieder endet"),
    "Tickets are on sale now for members and Club Card holders.": ("Las entradas están a la venta ahora para socios y titulares de la Club Card.", "Karten sind jetzt für Mitglieder und Inhaber der Club Card im Verkauf."),
    "The members' presale is open now.": ("La preventa para socios está abierta ahora.", "Der Vorverkauf für Mitglieder ist jetzt geöffnet."),
    "General sale is open now.": ("La venta general está abierta ahora.", "Der freie Verkauf ist jetzt geöffnet."),
    "According to the club, a members' presale comes first; the date will follow.": ("Según el club, primero habrá una preventa para socios; la fecha se anunciará.", "Laut Verein gibt es zuerst einen Mitglieder-Vorverkauf; das Datum folgt."),
    "Tickets are available in the ticket shop; possibly members only at first.": ("Las entradas están disponibles en la tienda de entradas; al principio quizá solo para socios.", "Karten gibt es im Ticketshop; anfangs möglicherweise nur für Mitglieder."),
    "Members' presale": ("Preventa para socios", "Mitglieder-Vorverkauf"),
    "Limited presale": ("Preventa limitada", "Eingeschränkter Vorverkauf"),
    "It is not yet known whether there will be a general sale.": ("Aún no se sabe si habrá venta general.", "Es ist noch nicht bekannt, ob es einen freien Verkauf gibt."),
    "General sale (verified account)": ("Venta general (cuenta verificada)", "Freier Verkauf (verifiziertes Konto)"),
    "General sale (non-members)": ("Venta general (no socios)", "Freier Verkauf (Nichtmitglieder)"),
    "General sale (all payment methods)": ("Venta general (todos los métodos de pago)", "Freier Verkauf (alle Zahlungsarten)"),
    "General sale only": ("Solo venta general", "Nur freier Verkauf"),
    "Regular ticket sale": ("Venta de entradas ordinaria", "Regulärer Kartenverkauf"),
    "Sale dates not shown.": ("Fechas de venta no indicadas.", "Verkaufstermine nicht angegeben."),
    "Sale dates not announced yet.": ("Fechas de venta aún no anunciadas.", "Verkaufstermine noch nicht bekannt gegeben."),
    "Sales start soon; date not known yet.": ("La venta empieza pronto; la fecha aún no se conoce.", "Der Verkauf startet bald; das Datum ist noch nicht bekannt."),
    "Ticket sales have not started yet.": ("La venta de entradas aún no ha empezado.", "Der Kartenverkauf hat noch nicht begonnen."),
    "Sale status is not shown on the club's page.": ("El estado de la venta no se muestra en la web del club.", "Der Verkaufsstatus wird auf der Vereinsseite nicht angezeigt."),
    "Sales are open (the club does not show the start time).": ("La venta está abierta (el club no muestra la hora de inicio).", "Der Verkauf ist geöffnet (der Verein zeigt die Startzeit nicht an)."),
    "On sale now; start time unknown.": ("A la venta ahora; hora de inicio desconocida.", "Jetzt im Verkauf; Startzeit unbekannt."),
    "Not on sale yet; you can sign up for a notification.": ("Aún no está a la venta; puedes apuntarte a un aviso.", "Noch nicht im Verkauf; du kannst dich für eine Benachrichtigung anmelden."),
    "On sale now (the shop does not show a start date).": ("A la venta ahora (la tienda no muestra una fecha de inicio).", "Jetzt im Verkauf (der Shop zeigt kein Startdatum an)."),
    "Not on sale yet.": ("Aún no está a la venta.", "Noch nicht im Verkauf."),
    "Sale dates not announced yet.": ("Fechas de venta aún no anunciadas.", "Verkaufstermine noch nicht bekannt gegeben."),
    "Sold out.": ("Agotado.", "Ausverkauft."),
    "Only resale tickets are still available.": ("Solo quedan entradas de reventa.", "Es sind nur noch Wiederverkaufskarten verfügbar."),
    "General sale follows afterwards, as long as tickets are available.": ("Después sigue la venta general, mientras queden entradas.", "Danach folgt der freie Verkauf, solange Karten verfügbar sind."),
    "Tickets are first available to members only.": ("Las entradas están disponibles primero solo para socios.", "Karten sind zunächst nur für Mitglieder erhältlich."),
    "The club only gives the days, not the times. Tickets are for members only.": ("El club solo indica los días, no las horas. Las entradas son solo para socios.", "Der Verein nennt nur die Tage, nicht die Uhrzeiten. Karten nur für Mitglieder."),
    "The club only states the day on which the presale starts.": ("El club solo indica el día en que empieza la preventa.", "Der Verein nennt nur den Tag, an dem der Vorverkauf beginnt."),
    "Members only.": ("Solo para socios.", "Nur für Mitglieder."),
    "Members only at first; the club expects tickets to sell out to members quickly.": ("Al principio solo para socios; el club espera que las entradas se agoten rápido entre los socios.", "Zunächst nur für Mitglieder; der Verein erwartet, dass die Karten bei den Mitgliedern schnell ausverkauft sind."),
    "Tickets are only for members. There is a ballot first.": ("Las entradas son solo para socios. Primero hay un sorteo.", "Karten nur für Mitglieder. Zuerst gibt es eine Verlosung."),
    "Tickets are first only for members (ballot).": ("Las entradas son primero solo para socios (sorteo).", "Karten zunächst nur für Mitglieder (Verlosung)."),
    "Tickets are for members only (All Red).": ("Las entradas son solo para socios (All Red).", "Karten nur für Mitglieder (All Red)."),
    "Tickets are not generally available (hospitality only).": ("Las entradas no están disponibles para el público general (solo hospitality).", "Karten sind nicht allgemein erhältlich (nur Hospitality)."),
    "Times are in Dutch time (converted from UK time).": ("Las horas están en hora neerlandesa (convertidas desde la hora del Reino Unido).", "Die Zeiten sind in niederländischer Zeit (aus der britischen Zeit umgerechnet)."),
    "Sale times according to the club (Italian time is the same as Dutch time).": ("Horas de venta según el club (la hora italiana es la misma que la neerlandesa).", "Verkaufszeiten laut Verein (die italienische Zeit entspricht der niederländischen)."),
    "Allocation scheme.": ("Sistema de asignación.", "Zuteilungsverfahren."),
    "Max. 4 tickets per person.": ("Máx. 4 entradas por persona.", "Max. 4 Karten pro Person."),
    "Max. 6 tickets per member or fan, as long as tickets are available.": ("Máx. 6 entradas por socio o aficionado, mientras queden entradas.", "Max. 6 Karten pro Mitglied oder Fan, solange Karten verfügbar sind."),
    "Club card required, 1 ticket per card.": ("Se necesita la tarjeta del club, 1 entrada por tarjeta.", "Vereinskarte erforderlich, 1 Karte pro Karte."),
    "Club card required, 1 ticket per card. Kids club: 2 tickets per member.": ("Se necesita la tarjeta del club, 1 entrada por tarjeta. Club infantil: 2 entradas por socio.", "Vereinskarte erforderlich, 1 Karte pro Karte. Kinderclub: 2 Karten pro Mitglied."),
    "Club Card required (no separate general sale).": ("Se necesita la Club Card (sin venta general aparte).", "Club Card erforderlich (kein separater freier Verkauf)."),
    "Season ticket: 1 ticket per card, max. 2 per account. Members: 2 tickets.": ("Abono: 1 entrada por tarjeta, máx. 2 por cuenta. Socios: 2 entradas.", "Dauerkarte: 1 Karte pro Karte, max. 2 pro Konto. Mitglieder: 2 Karten."),
    "No general sale mentioned: regular sales are also for (season) club card holders.": ("No se menciona venta general: la venta ordinaria también es para titulares de la tarjeta del club (de temporada).", "Kein freier Verkauf erwähnt: Der reguläre Verkauf gilt ebenfalls für Inhaber der (Dauer-)Vereinskarte."),
    "Presale through an allocation scheme; no regular sale mentioned.": ("Preventa mediante un sistema de asignación; no se menciona venta ordinaria.", "Vorverkauf über ein Zuteilungsverfahren; kein regulärer Verkauf erwähnt."),
    "Single tickets are on sale now.": ("Las entradas sueltas están a la venta ahora.", "Einzelkarten sind jetzt im Verkauf."),
    "Single tickets are on sale now. A Club Card is required for this match.": ("Las entradas sueltas están a la venta ahora. Para este partido se necesita una Club Card.", "Einzelkarten sind jetzt im Verkauf. Für dieses Spiel ist eine Club Card erforderlich."),
    "Single tickets are sold out; tickets sometimes become available via Resale.": ("Las entradas sueltas están agotadas; a veces hay entradas disponibles en la reventa.", "Einzelkarten sind ausverkauft; manchmal werden Karten über den Wiederverkauf frei."),
    "Single tickets are sold out; tickets sometimes become available via Resale. A Club Card is required for this match.": ("Las entradas sueltas están agotadas; a veces hay entradas disponibles en la reventa. Para este partido se necesita una Club Card.", "Einzelkarten sind ausverkauft; manchmal werden Karten über den Wiederverkauf frei. Für dieses Spiel ist eine Club Card erforderlich."),
    "Sale dates not shown. A Club Card is required for this match.": ("Fechas de venta no indicadas. Para este partido se necesita una Club Card.", "Verkaufstermine nicht angegeben. Für dieses Spiel ist eine Club Card erforderlich."),
    "Sale dates are published in a news item per match and are not shown here (yet).": ("Las fechas de venta se publican en una noticia por partido y (todavía) no se muestran aquí.", "Die Verkaufstermine werden pro Spiel in einer Meldung veröffentlicht und werden hier (noch) nicht angezeigt."),
    "Feyenoord sells in blocks of several matches at a time.": ("El Feyenoord vende por bloques de varios partidos a la vez.", "Feyenoord verkauft in Blöcken von mehreren Spielen gleichzeitig."),
    "Season ticket holders get free entry to their own seat.": ("Los abonados entran gratis a su propio asiento.", "Dauerkarteninhaber haben freien Eintritt auf ihren eigenen Platz."),
}

ZINNEN.update({
    "Ballot closed; tickets are now only available via the Ticket Exchange (resale between supporters).": ("Sorteo cerrado; ahora solo hay entradas en el Ticket Exchange (reventa entre aficionados).", "Auslosung beendet; Tickets gibt es jetzt nur noch über den Ticket Exchange (Weiterverkauf unter Fans)."),
    "Tickets are on sale (start time not stated).": ("Las entradas están a la venta (no se indica la hora de inicio).", "Die Tickets sind im Verkauf (die Startzeit wird nicht genannt)."),
    "Tickets are on sale to all fans (start time not stated).": ("Las entradas están a la venta para todos los aficionados (no se indica la hora de inicio).", "Die Tickets sind für alle Fans im Verkauf (die Startzeit wird nicht genannt)."),
    "Tickets are listed on the club's site, but that may be VIP/premium only. The start of general sale is not known.": ("Hay entradas en la web del club, pero puede ser solo VIP/premium. Se desconoce el inicio de la venta general.", "Auf der Vereinsseite sind Tickets gelistet, möglicherweise nur VIP/Premium. Der Beginn des freien Verkaufs ist nicht bekannt."),
})
ZINNEN.update({
    "A membership or season ticket is needed for all tickets. The kick-off time is not known yet.": ("Para todas las entradas se necesita ser socio o tener abono. La hora del partido aún no se conoce.", "Für alle Karten ist eine Mitgliedschaft oder Dauerkarte nötig. Die Anstoßzeit ist noch nicht bekannt."),
    "Day and time of the match are not yet known; this is the first day of the match weekend.": ("El día y la hora del partido aún no se conocen; este es el primer día del fin de semana del partido.", "Tag und Uhrzeit des Spiels stehen noch nicht fest; dies ist der erste Tag des Spielwochenendes."),
    "Featured on the ticket page; the club does not show all matches.": ("Aparece en la página de entradas; el club no muestra todos los partidos.", "Auf der Ticketseite aufgeführt; der Verein zeigt nicht alle Spiele."),
    "Guest tickets for members and season ticket holders": ("Entradas de invitado para socios y abonados", "Gästekarten für Mitglieder und Dauerkarteninhaber"),
    "Members apply for tickets in a window that closes on 29-10 at 13:00 (Dutch time); you will be told afterwards whether you got tickets.": ("Los socios solicitan entradas en un plazo que termina el 29-10 a las 13:00 (hora neerlandesa); después se te informará si has conseguido entradas.", "Mitglieder beantragen Karten in einem Zeitfenster, das am 29.10. um 13:00 Uhr (niederländische Zeit) endet; danach erfährst du, ob du Karten bekommen hast."),
    "Members, season ticket holders and fan clubs": ("Socios, abonados y peñas", "Mitglieder, Dauerkarteninhaber und Fanclubs"),
    "Only hospitality is on sale; regular tickets are not yet.": ("Solo está a la venta el hospitality; las entradas normales todavía no.", "Nur Hospitality ist im Verkauf; reguläre Karten noch nicht."),
    "Other members and season ticket holders": ("Otros socios y abonados", "Übrige Mitglieder und Dauerkarteninhaber"),
    "Presale tickets include the water bus to Sant'Elena.": ("Las entradas de preventa incluyen el vaporetto a Sant'Elena.", "Vorverkaufskarten beinhalten das Wasserbus-Ticket nach Sant'Elena."),
    "Priority for season ticket holders and members first.": ("Prioridad primero para abonados y socios.", "Zuerst Vorrang für Dauerkarteninhaber und Mitglieder."),
    "Season ticket and club card holders (extra tickets)": ("Abonados y titulares del carnet del club (entradas adicionales)", "Dauerkarten- und Vereinskarteninhaber (Zusatzkarten)"),
    "Start time for members according to the club: 10.00 UK time.": ("Hora de inicio para socios según el club: 10:00 hora del Reino Unido.", "Startzeit für Mitglieder laut Verein: 10:00 Uhr britischer Zeit."),
    "The whole season goes on sale in one go in the summer.": ("Toda la temporada sale a la venta de una vez en verano.", "Die ganze Saison geht im Sommer auf einmal in den Verkauf."),
    "Tickets for members; see the Chelsea ticket site for the sale time.": ("Entradas para socios; consulta la web de entradas del Chelsea para la hora de venta.", "Karten für Mitglieder; die Verkaufszeit steht auf der Ticketseite des FC Chelsea."),
    "Tickets are only for members and for supporters who bought a Hull ticket this or last season.": ("Las entradas son solo para socios y para aficionados que compraron una entrada del Hull esta temporada o la anterior.", "Karten nur für Mitglieder und für Fans, die in dieser oder der letzten Saison eine Hull-Karte gekauft haben."),
    "Tickets are for members only (My Leeds). Season ticket holders have their own seats.": ("Las entradas son solo para socios (My Leeds). Los abonados tienen sus propios asientos.", "Karten nur für Mitglieder (My Leeds). Dauerkarteninhaber haben ihre eigenen Plätze."),
    "Tickets are for MyForest members only. The highest membership levels can buy first.": ("Las entradas son solo para socios de MyForest. Los niveles de socio más altos pueden comprar primero.", "Karten nur für MyForest-Mitglieder. Die höchsten Mitgliedsstufen können zuerst kaufen."),
    "Mags Members only; season ticket holders can forward or resell tickets.": ("Solo para Mags Members; los abonados pueden transferir o revender entradas.", "Nur für Mags Members; Dauerkarteninhaber können Karten weitergeben oder weiterverkaufen."),
    "Tribuna Sud tickets are only for SassuoloCard holders.": ("Las entradas de la Tribuna Sud son solo para titulares de la SassuoloCard.", "Karten für die Tribuna Sud gibt es nur für Inhaber der SassuoloCard."),
    "Sale status not shown; tickets are for members only (All Red).": ("Estado de la venta no indicado; las entradas son solo para socios (All Red).", "Verkaufsstatus nicht angegeben; Karten nur für Mitglieder (All Red)."),
    "Sud and Aquilotti season ticket holders (priority)": ("Abonados de Sud y Aquilotti (prioridad)", "Dauerkarteninhaber Sud und Aquilotti (Vorrang)"),
    "Gold Members and Season Ticket+ holders (priority)": ("Gold Members y titulares de Season Ticket+ (prioridad)", "Gold Members und Season-Ticket+-Inhaber (Vorrang)"),
    "Base season ticket holders and Inter Club Base members": ("Abonados Base y socios Inter Club Base", "Base-Dauerkarteninhaber und Inter-Club-Base-Mitglieder"),
    "Plus season ticket holders and Inter Club Plus members": ("Abonados Plus y socios Inter Club Plus", "Plus-Dauerkarteninhaber und Inter-Club-Plus-Mitglieder"),
    "Plus season ticket holders": ("Abonados Plus", "Plus-Dauerkarteninhaber"),
    "Intermediate phase for 2025/26 season ticket holders and Fidelity Card holders: times not shown. A Fidelity Card (Eagle or Millenovecento) is required for the Tribuna Tevere.": ("Fase intermedia para abonados 2025/26 y titulares de la Fidelity Card: horas no indicadas. Para la Tribuna Tevere se necesita una Fidelity Card (Eagle o Millenovecento).", "Zwischenphase für Dauerkarteninhaber 2025/26 und Inhaber der Fidelity Card: Zeiten nicht angegeben. Für die Tribuna Tevere ist eine Fidelity Card (Eagle oder Millenovecento) erforderlich."),
    "All members (Premium, Matchday, Junior); 1 ticket per member.": ("Todos los socios (Premium, Matchday, Junior); 1 entrada por socio.", "Alle Mitglieder (Premium, Matchday, Junior); 1 Karte pro Mitglied."),
    "Members and season ticket holders; max. 4 tickets (season ticket holders +3).": ("Socios y abonados; máx. 4 entradas (abonados +3).", "Mitglieder und Dauerkarteninhaber; max. 4 Karten (Dauerkarteninhaber +3)."),
    "Only for members who bought 3+ Premier League matches at the Etihad over the past 2 seasons; 1 ticket per member.": ("Solo para socios que compraron 3 o más partidos de la Premier League en el Etihad en las últimas 2 temporadas; 1 entrada por socio.", "Nur für Mitglieder, die in den letzten 2 Saisons 3+ Premier-League-Spiele im Etihad gekauft haben; 1 Karte pro Mitglied."),
})

ZINNEN.update({
    'Season ticket holders, 1901 Club members and guests of MyAlbion+ members': ('Abonados, socios del 1901 Club e invitados de socios de MyAlbion+', 'Dauerkarteninhaber, 1901-Club-Mitglieder und Gäste von MyAlbion+-Mitgliedern'),
    'Early Lion: members with a discount (in order of membership length)': ('Early Lion: socios con descuento (por orden de antigüedad como socio)', 'Early Lion: Mitglieder mit Rabatt (nach Dauer der Mitgliedschaft)'),
    'AC Monza Card holders': ('Titulares de la AC Monza Card', 'Inhaber der AC Monza Card'),
    'Not on sale yet ("próximamente").': ('Aún no está a la venta ("próximamente").', 'Noch nicht im Verkauf ("próximamente").'),
    'On sale now for Hoops Members and season ticket holders. General sale starts four weeks before the match (time not announced).': ('A la venta ahora para los Hoops Members y los abonados. La venta general empieza cuatro semanas antes del partido (hora no anunciada).', 'Jetzt im Verkauf für Hoops Members und Dauerkarteninhaber. Der freie Verkauf beginnt vier Wochen vor dem Spiel (Uhrzeit nicht bekannt gegeben).'),
    'Sale (general price; Tribuna Sud only with SassuoloCard)': ('Venta (precio general; Tribuna Sud solo con SassuoloCard)', 'Verkauf (Normalpreis; Tribuna Sud nur mit SassuoloCard)'),
    'Sale for MyForest members': ('Venta para socios de MyForest', 'Verkauf für MyForest-Mitglieder'),
    "Members' presale is under way; general sale to follow.": ('La preventa para socios está en marcha; la venta general se anunciará.', 'Der Vorverkauf für Mitglieder läuft; der freie Verkauf folgt.'),
    'General sale (InViola card not needed)': ('Venta general (no hace falta la tarjeta InViola)', 'Freier Verkauf (InViola-Karte nicht nötig)'),
    'General sale follows once the authorities approve it.': ('La venta general empezará cuando las autoridades la autoricen.', 'Der freie Verkauf folgt, sobald die Behörden ihn freigeben.'),
    'First a presale for City Members; then general sale.': ('Primero una preventa para los City Members; después la venta general.', 'Zuerst ein Vorverkauf für City Members; danach der freie Verkauf.'),
    'Season ticket holders (abbonati)': ('Abonados (abbonati)', 'Dauerkarteninhaber (abbonati)'),
    "Crédit Agricole customers (via the bank's app)": ('Clientes de Crédit Agricole (a través de la app del banco)', 'Kunden von Crédit Agricole (über die Bank-App)'),
})

# Losse bouwstenen: (patroon, Spaans, Duits). Volgorde: lang eerst.
REGELS = [
    (r"^Members apply for tickets in a window that closes on (\d{2})-(\d{2}) at (\d{1,2}:\d{2}) \(Dutch time\); you will be told afterwards whether you got tickets\.$", r"Los socios solicitan entradas en un plazo que termina el \1-\2 a las \3 (hora neerlandesa); después se te informará si has conseguido entradas.", r"Mitglieder beantragen Karten in einem Zeitfenster, das am \1.\2. um \3 Uhr (niederländische Zeit) endet; danach erfährst du, ob du Karten bekommen hast."),
    (r"\(Season\) club card holders", "Titulares de carnet del club (de temporada)", "Inhaber der (Dauer-)Vereinskarte"),
    (r"\bSeason ticket holders\b", "Abonados", "Dauerkarteninhaber"),
    (r"\bSeason ticket holder\b", "Abonado", "Dauerkarteninhaber"),
    (r"\bseason ticket holders\b", "abonados", "Dauerkarteninhaber"),
    (r"\bfan clubs\b", "peñas", "Fanclubs"),
    (r"\bSeason Club Card holders\b", "Titulares de la Season Club Card", "Inhaber der Season Club Card"),
    (r"\bClub Card holders\b", "Titulares de la Club Card", "Inhaber der Club Card"),
    (r"\bClub card holders\b", "Titulares del carnet del club", "Inhaber der Vereinskarte"),
    (r"\bClub card holder\b", "Titular del carnet del club", "Inhaber der Vereinskarte"),
    (r"\bKids club members\b", "Socios del club infantil", "Mitglieder des Kinderclubs"),
    (r"\bSupporters' [Aa]ssociation members\b", "Socios de la asociación de aficionados", "Mitglieder des Fanverbands"),
    (r"\bSupporters' [Aa]ssociation\b", "Asociación de aficionados", "Fanverband"),
    (r"\bGeneral sale\b", "Venta general", "Freier Verkauf"),
    (r"\bgeneral sale\b", "venta general", "freier Verkauf"),
    (r"\bPresale\b", "Preventa", "Vorverkauf"),
    (r"\bpresale\b", "preventa", "Vorverkauf"),
    (r"\bSale starts\b", "Empieza la venta", "Verkaufsstart"),
    (r"\bSales start\b", "Empieza la venta", "Verkaufsstart"),
    (r"\(audience not stated\)", "(público no indicado)", "(Zielgruppe nicht angegeben)"),
    (r"\bverified account\b", "cuenta verificada", "verifiziertes Konto"),
    (r"\bbetween (\d+) and (\d+) ([A-Z][a-z]{2})\b", r"entre el \1 y el \2 \3", r"zwischen dem \1. und \2. \3"),
    (r"\b(\d+) or (\d+) ([A-Z][a-z]{2})\b", r"\1 o \2 \3", r"\1. oder \2. \3"),
    (r"\bMembers\b", "Socios", "Mitglieder"),
    (r"\bmembers\b", "socios", "Mitglieder"),
    (r"\bMember\b", "Socio", "Mitglied"),
    (r"\bper holder\b", "por titular", "pro Inhaber"),
    (r"\bper card\b", "por tarjeta", "pro Karte"),
    (r"\bper member\b", "por socio", "pro Mitglied"),
    (r"\bUK time\b", "hora del Reino Unido", "britische Zeit"),
    (r"\bSold out\b", "Agotado", "Ausverkauft"),
    (r"\bPhase (\d):", r"Fase \1:", r"Phase \1:"),
    (r"\b(\d+) tickets\b", r"\1 entradas", r"\1 Karten"),
    (r"\bmax\. (\d+) tickets\b", r"máx. \1 entradas", r"max. \1 Karten"),
    (r"\bMax\. (\d+) tickets\b", r"Máx. \1 entradas", r"Max. \1 Karten"),
    (r"\b1 ticket\b", "1 entrada", "1 Karte"),
]

ENGELS = re.compile(r"\b(the|for|and|are|is|not|only|tickets?|sale|holders?|will|from|with|club|on|to|of)\b", re.I)


def _stuk(kolom, kaal):
    if kaal in ZINNEN:
        return ZINNEN[kaal][kolom]
    uit = kaal
    for patroon, es, de in REGELS:
        uit = re.sub(patroon, (es, de)[kolom], uit)
    return uit


def naar(taal, tekst):
    """Engelse tekst -> Spaans (taal 'es') of Duits ('de'); wat we niet kennen blijft Engels."""
    if not tekst:
        return tekst
    kolom = 0 if taal == "es" else 1
    kaal = tekst.strip()
    if kaal in ZINNEN:
        return ZINNEN[kaal][kolom]
    delen = re.split(r"(?<=[.!?])\s+", kaal)
    uit = " ".join(_stuk(kolom, d) for d in delen) if len(delen) > 1 else _stuk(kolom, kaal)
    # nog Engelse woorden over? Dan melden we de zin, zodat je hem hier kunt toevoegen
    rest = ENGELS.findall(re.sub(r"\([^)]*\)", "", uit))
    if len(rest) >= 3:
        NIET_VERTAALD.add(kaal)
    return uit

ZINNEN.update({
    "Request period is over (oversubscribed); tickets are now only available via the Ticketmarket (resale between supporters).": ("El plazo de solicitud ha terminado (demanda superior a la oferta); ahora solo hay entradas en el Ticketmarket (reventa entre aficionados).", "Die Anfragephase ist beendet (überbucht); Tickets gibt es jetzt nur noch über den Ticketmarket (Weiterverkauf unter Fans)."),
    "Ticket sales are open (start time not stated).": ("La venta de entradas está abierta (no se indica la hora de inicio).", "Der Kartenverkauf ist geöffnet (die Startzeit wird nicht genannt)."),
    "On sale now (the shop does not show a start date). Date and time are not final.": ("A la venta ahora (la tienda no muestra una fecha de inicio). La fecha y la hora no son definitivas.", "Jetzt im Verkauf (der Shop zeigt kein Startdatum an). Datum und Uhrzeit stehen noch nicht fest."),
})

ZINNEN.update({
    "Season ticket holders – online": ("Abonados – solo online", "Dauerkarteninhaber – nur online"),
    "General sale – online": ("Venta general – solo online", "Freier Verkauf – nur online"),
})

ZINNEN.update({
    "Milan Club members": ("Socios del Milan Club", "Milan-Club-Mitglieder"),
    "Islanders members": ("Socios Islanders", "Islanders-Mitglieder"),
    "InViola Premium Card holders": ("Titulares de la InViola Premium Card", "Inhaber der InViola Premium Card"),
    "Early general sale": ("Venta general anticipada", "Vorgezogener freier Verkauf"),
    "Early general sale (Euro Pack holders)": ("Venta general anticipada (titulares del Euro Pack)", "Vorgezogener freier Verkauf (Euro-Pack-Inhaber)"),
    "Early general sale (buyers of an earlier match)": ("Venta general anticipada (compradores de un partido anterior)", "Vorgezogener freier Verkauf (Käufer eines früheren Spiels)"),
})

ZINNEN.update({
    "Supporter Card holders": ("Titulares de la Supporter Card", "Inhaber der Supporter Card"),
    "Until then, only tickets with hospitality are on sale.": ("Hasta entonces, solo hay entradas con hospitality a la venta.", "Bis dahin sind nur Tickets mit Hospitality im Verkauf."),
})

ZINNEN.update({
    "Early Bird (members aged 20+)": ("Early Bird (socios de 20 años o más)", "Early Bird (Mitglieder ab 20 Jahren)"),
    "Early Bird (members)": ("Early Bird (socios)", "Early Bird (Mitglieder)"),
    "Members aged 20+": ("Socios de 20 años o más", "Mitglieder ab 20 Jahren"),
    "Members under 25": ("Socios menores de 25 años", "Mitglieder unter 25 Jahren"),
    "Members (Mitglieder)": ("Socios (Mitglieder)", "Mitglieder"),
    "Members (Mitglieder) (max. 2 tickets)": ("Socios (Mitglieder) (máx. 2 entradas)", "Mitglieder (max. 2 Tickets)"),
    "Frequent attendees (Vielfahrer)": ("Aficionados con muchos desplazamientos (Vielfahrer)", "Vielfahrer"),
    "Fans who attended 4+ different home matches in the last 2 seasons": ("Aficionados que han asistido a 4 o más partidos en casa distintos en las últimas 2 temporadas", "Fans mit mindestens 4 verschiedenen Heimspielen in den letzten 2 Saisons"),
})

ZINNEN.update({
    "WII Kings members": ("Socios de WII Kings", "WII Kings-Mitglieder"),
})

ZINNEN.update({
    "On sale now: open sale, no season ticket or club card required.": ("A la venta ahora: venta libre, no hace falta abono ni carnet del club.", "Jetzt im Verkauf: freier Verkauf, keine Dauerkarte oder Vereinskarte nötig."),
})
REGELS.insert(0, (r"^On sale now: season ticket or club card required \(max\. (\d+) tickets per season ticket, max\. (\d+) per club card\)\.$",
                  r"A la venta ahora: se necesita abono o carnet del club (máx. \1 entradas por abono, máx. \2 por carnet).",
                  r"Jetzt im Verkauf: Dauerkarte oder Vereinskarte erforderlich (max. \1 Tickets pro Dauerkarte, max. \2 pro Vereinskarte)."))

ZINNEN.update({
    "All members": ("Todos los socios", "Alle Mitglieder"),
    "Early Lion: Lion Seat holders (without Gamebox)": ("Early Lion: titulares de Lion Seat (sin Gamebox)", "Early Lion: Lion-Seat-Inhaber (ohne Gamebox)"),
    "Early Lion: all members": ("Early Lion: todos los socios", "Early Lion: alle Mitglieder"),
    "Supporters (regular price)": ("Aficionados (precio normal)", "Fans (Normalpreis)"),
    "Regular price for members and supporters": ("Precio normal para socios y aficionados", "Normalpreis für Mitglieder und Fans"),
    "Members only; sale in steps based on the number of matches attended.": ("Solo para socios; venta por fases según el número de partidos a los que se ha asistido.", "Nur für Mitglieder; Verkauf in Stufen nach der Zahl der besuchten Spiele."),
})
REGELS[0:0] = [
    (r"^Members with credit balance of (\d+) or more$", r"Socios con saldo de créditos de \1 o más", r"Mitglieder mit einem Guthaben von \1 oder mehr"),
    (r"^Members with credit balance (\d+) \(not guaranteed\)$", r"Socios con saldo de créditos \1 (no garantizado)", r"Mitglieder mit Guthaben \1 (nicht garantiert)"),
    (r"^Members with credit balance (\d+) \(subject to availability\)$", r"Socios con saldo de créditos \1 (según disponibilidad)", r"Mitglieder mit Guthaben \1 (nach Verfügbarkeit)"),
    (r"^Priority Right Holders \(guaranteed\)$", "Titulares de derecho prioritario (garantizado)", "Inhaber von Vorrechten (garantiert)"),
    (r"^Members \(All Red\)$", "Socios (All Red)", "Mitglieder (All Red)"),
    (r"^Early Lion: members of (\d+)–(\d+) years$", r"Early Lion: socios de \1–\2 años", r"Early Lion: Mitglieder seit \1–\2 Jahren"),
    (r"^Early Lion: members of (\d+)\+ years$", r"Early Lion: socios de \1+ años", r"Early Lion: Mitglieder seit \1+ Jahren"),
    (r"^Members who attended at least (\d+) matches$", r"Socios que han asistido al menos a \1 partidos", r"Mitglieder mit mindestens \1 besuchten Spielen"),
    (r"^Members only; sale in steps based on the number of matches attended\. Played in (.+?) \((.+?)\)\.$", r"Solo para socios; venta por fases según el número de partidos a los que se ha asistido. Se juega en \1 (\2).", r"Nur für Mitglieder; Verkauf in Stufen nach der Zahl der besuchten Spiele. Gespielt in \1 (\2)."),
]

ZINNEN.update({
    "In the first sales phase only seats on level 0 are available.": ("En la primera fase de venta solo hay asientos en el nivel 0.", "In der ersten Verkaufsphase sind nur Plätze auf Ebene 0 erhältlich."),
    "Max. 4 tickets per order. In the Honneurs, Secondes A, B, E and Pesages stands only for season ticket holders and previous buyers.": ("Máx. 4 entradas por pedido. En las tribunas Honneurs, Secondes A, B, E y Pesages solo para abonados y compradores anteriores.", "Max. 4 Tickets pro Bestellung. In den Tribünen Honneurs, Secondes A, B, E und Pesages nur für Dauerkarteninhaber und frühere Käufer."),
    "General sale (registered supporters)": ("Venta general (aficionados registrados)", "Freier Verkauf (registrierte Fans)"),
    "Sold out; check the club's official ticket exchange.": ("Agotado; consulta el intercambio oficial de entradas del club.", "Ausverkauft; schau bei der offiziellen Ticketbörse des Vereins."),
    "No open sale for this match.": ("No hay venta libre para este partido.", "Für dieses Spiel gibt es keinen freien Verkauf."),
    "Registered season ticket holders and All Red members (only if tickets remain)": ("Abonados y socios All Red registrados (solo si quedan entradas)", "Registrierte Dauerkarteninhaber und All-Red-Mitglieder (nur falls Karten übrig bleiben)"),
    "Season ticket resale": ("Reventa de abonos (cesión)", "Weiterverkauf von Dauerkarten"),
    "Members who also hold a season ticket": ("Socios que también tienen abono", "Mitglieder, die auch eine Dauerkarte haben"),
})
