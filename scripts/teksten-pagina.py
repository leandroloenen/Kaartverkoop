"""Over- en privacypagina in het Spaans en Duits. De Nederlandse en Engelse versie staan in bouw_site.py."""
import re


def bewaar(taal, nl_tekst):
    """'2 maanden' -> '2 meses' / '2 Monate'."""
    t = nl_tekst or "2 maanden"
    if taal == "es":
        return re.sub(r"\bmaanden\b", "meses", re.sub(r"\bmaand\b", "mes", re.sub(r"\bjaar\b", "año", t)))
    return re.sub(r"\bmaanden\b", "Monate", re.sub(r"\bmaand\b", "Monat", re.sub(r"\bjaar\b", "Jahr", t)))


def over(taal, nm, aantal_clubs, aantal_wedstrijden, bijgewerkt, waarom_html, tips_aan, contact):
    if taal == "es":
        tips = '<p>¿Necesitas ayuda para comprar entradas? Lee nuestros <a href="../tips/">consejos para comprar entradas de fútbol</a>.</p>' if tips_aan else ""
        return f"""<h1>Acerca de {nm}</h1>
<p>{nm} muestra cuándo empieza la venta de entradas de los partidos de fútbol y para quién: abonados, socios o venta general. Así no tienes que visitar decenas de webs de clubes para saber cuándo hay que estar atento.</p>
{waarom_html}{tips}
<h2>¿Qué encontrarás aquí?</h2>
<ul><li>Ahora mismo el resumen contiene {aantal_clubs} clubes y {aantal_wedstrijden} próximos partidos en casa. El resumen se actualiza cada día; última actualización: {bijgewerkt}.</li>
<li>Cuando un club no anuncia el momento de inicio, mostramos si la venta ya está abierta o aún tiene que empezar. A veces se muestra una estimación; en ese caso se indica claramente.</li></ul>
<h2>Ten en cuenta</h2>
<ul><li>Los momentos de venta pueden cambiar. Comprúebalos siempre en la web oficial de entradas del club antes de contar con ellos.</li>
<li>No vendemos entradas ni tenemos ninguna relación con los clubes o competiciones mencionados. Usamos los nombres de los clubes únicamente para describir su venta de entradas.</li>
<li>Los textos sobre clubes, ciudades y estadios son una introducción general. Los aforos, los nombres de los estadios y las normas de las entradas cambian con frecuencia.</li></ul>
<h2>¿Has encontrado un error o echas en falta un club?</h2>
<p>Cuéntanoslo en {contact}. Lo revisaremos con gusto.</p>
<p><a href="../privacy/">Lee nuestra política de privacidad</a>.</p>"""
    tips = '<p>Brauchst du Hilfe beim Kartenkauf? Lies unsere <a href="../tips/">Tipps zum Kauf von Spielkarten</a>.</p>' if tips_aan else ""
    return f"""<h1>Über {nm}</h1>
<p>{nm} zeigt, wann der Kartenverkauf für Fußballspiele beginnt und für wen: Dauerkarteninhaber, Mitglieder oder freier Verkauf. So musst du nicht Dutzende Vereinswebsites durchsuchen, um zu wissen, wann du aufpassen musst.</p>
{waarom_html}{tips}
<h2>Was findest du hier?</h2>
<ul><li>Zurzeit enthält die Übersicht {aantal_clubs} Vereine und {aantal_wedstrijden} kommende Heimspiele. Die Übersicht wird täglich aktualisiert; zuletzt aktualisiert am {bijgewerkt}.</li>
<li>Wenn ein Verein keinen Starttermin bekannt gibt, zeigen wir, ob der Verkauf schon geöffnet ist oder noch beginnen muss. Manchmal steht eine Schätzung dabei; sie ist dann deutlich als solche gekennzeichnet.</li></ul>
<h2>Bitte beachten</h2>
<ul><li>Verkaufstermine können sich ändern. Prüfe sie immer auf der offiziellen Ticketseite des Vereins, bevor du dich darauf verlässt.</li>
<li>Wir verkaufen selbst keine Karten und stehen in keiner Verbindung zu den genannten Vereinen oder Wettbewerben. Vereinsnamen verwenden wir ausschließlich, um über deren Kartenverkauf zu informieren.</li>
<li>Die Texte über Vereine, Städte und Stadien sind eine allgemeine Einführung. Kapazitäten, Stadionnamen und Kartenregeln ändern sich regelmäßig.</li></ul>
<h2>Fehler gefunden oder einen Verein vermisst?</h2>
<p>Sag uns Bescheid unter {contact}. Wir schauen es uns gern an.</p>
<p><a href="../privacy/">Lies unsere Datenschutzerklärung</a>.</p>"""


def privacy(taal, nm, wie, contact, bijgewerkt, bewaartermijn, cookies_link, meldingen, p1):
    es = taal == "es"
    wie = wie or ("el responsable de esta web" if es else "der Betreiber dieser Seite")
    if es:
        intro_gegevens = ("En esta web puedes crear una cuenta: no." if False else
                          ("En esta web no puedes crear una cuenta. Solo si te apuntas a un aviso por correo electrónico te pedimos tu dirección de correo." if meldingen
                           else "En esta web no puedes crear una cuenta ni rellenar formularios. Por eso no te pedimos datos personales."))
        melding_li = ("<li><strong>Avisos por correo electrónico (solo si te apuntas).</strong> Si te apuntas, guardamos tu correo electrónico, el club o partido elegido y tu idioma. Justo después de apuntarte te enviamos un breve correo de confirmación con un enlace para darte de baja. Solo te escribimos sobre el momento de venta para el que te apuntaste, y cada correo incluye un enlace de baja. Tras darte de baja eliminamos tu registro. Un registro para un solo partido se elimina después del aviso o, como muy tarde, una semana después del partido. Tus datos se guardan en Cloudflare y los correos se envían a través de Brevo (Francia).</li>\n" if meldingen else "")
        melding_basis = "<li>Avisos por correo electrónico: para enviarte el mensaje que has pedido. Base jurídica: tu consentimiento (tu registro).</li>\n" if meldingen else ""
        rechten_extra = "Puedes pedir que se elimine tu correo electrónico en cualquier momento mediante el enlace de baja de cada correo o escribiéndonos. En Analytics, Google ejecuta la solicitud." if meldingen else "Como nosotros mismos no guardamos datos personales, Google ejecuta la solicitud en el caso de Analytics."
        doorgifte_extra = "Cloudflare (almacenamiento de avisos) y Brevo (envío de correos) tratan tu correo electrónico por encargo nuestro. " if meldingen else ""
        affiliate = ("<h2>Enlaces de afiliado</h2>\n<p>En algunas páginas de partidos hay un enlace a P1 Travel, marcado como publicidad. Si haces clic y compras algo allí, recibimos una comisión a través de la red de afiliación Partnerize. Para ti el precio no cambia. Cuando haces clic en el enlace, transmitimos la página de la que vienes a Partnerize y P1 Travel, para que puedan atribuirnos la compra. Partnerize y P1 Travel pueden colocar para ello sus propias cookies; se aplica su política de privacidad. Solo medimos los clics en el enlace si has aceptado Google Analytics.</p>\n" if p1 else "")
        return f"""<h1>Política de privacidad</h1>
<p class="mute">Última actualización: {bijgewerkt}</p>
<h2>¿Quiénes somos?</h2>
<p>{nm} está gestionada por {wie}. Para preguntas sobre privacidad puedes ponerte en contacto en {contact}.</p>
<h2>¿Qué datos tratamos?</h2>
<p>{intro_gegevens}</p>
<ul>
{melding_li}<li><strong>Ajustes en tu propio dispositivo.</strong> Tu navegador guarda en tu propio dispositivo tu elección sobre las cookies y, si lo usas, tus clubes favoritos («Mis clubes»). Esto no se nos envía.</li>
<li><strong>Estadísticas de visitas (solo con consentimiento).</strong> Si haces clic en «Aceptar», usamos Google Analytics para ver qué páginas se visitan. Google coloca para ello cookies (<code>_ga</code> y <code>_ga_…</code>) y trata datos como tu dirección IP, datos del dispositivo y del navegador, una ubicación aproximada y las páginas que ves. En nuestros informes solo vemos cifras agregadas y ninguna dirección IP. Si haces clic en «Rechazar», Google Analytics no se carga y no medimos nada.</li>
<li><strong>Alojamiento.</strong> Esta web se ofrece a través de GitHub Pages. Para mostrar la web, GitHub trata datos técnicos, como tu dirección IP, en sus registros de servidor. Nuestro dominio se gestiona en Cloudflare.</li>
</ul>
<h2>¿Con qué finalidad y sobre qué base jurídica?</h2>
<ul><li>Estadísticas de visitas: para entender cómo se usa la web y mejorarla. Base jurídica: tu consentimiento.</li>
{melding_basis}<li>Mostrar la web (alojamiento): la base jurídica es nuestro interés legítimo en poder ofrecer la web.</li></ul>
<h2>¿Cuánto tiempo conservamos los datos?</h2>
<p>Conservamos los datos de Google Analytics como máximo {bewaartermijn}. Después se eliminan automáticamente.</p>
<h2>Cesión y transferencias</h2>
<p>{doorgifte_extra}Google y GitHub tienen su sede en los Estados Unidos. Por ello, los datos pueden tratarse fuera del Espacio Económico Europeo. Esto ocurre sobre la base de garantías reconocidas por la Comisión Europea, como el Marco de Privacidad de Datos UE-EE. UU. o las cláusulas contractuales tipo. No vendemos datos ni los compartimos con nadie distinto de los mencionados aquí.</p>
<h2>Tus derechos</h2>
<p>Puedes pedir acceso, rectificación o supresión de los datos que tengamos sobre ti, y oponerte al tratamiento. {rechten_extra} Puedes retirar tu consentimiento en cualquier momento en {cookies_link.format("Configuración de cookies")}. ¿Tienes una queja? Ponte en contacto con nosotros o presenta una reclamación ante la autoridad neerlandesa de protección de datos (Autoriteit Persoonsgegevens).</p>
{affiliate}<h2>Enlaces a otras webs</h2>
<p>Enlazamos a las webs de entradas de los clubes. En esas webs se aplica la política de privacidad del club correspondiente.</p>"""
    intro_gegevens = ("Auf dieser Seite kannst du kein Konto anlegen. Nur wenn du dich für eine E-Mail-Benachrichtigung anmeldest, fragen wir nach deiner E-Mail-Adresse." if meldingen
                      else "Auf dieser Seite kannst du kein Konto anlegen und keine Formulare ausfüllen. Wir fragen dich daher nicht nach personenbezogenen Daten.")
    melding_li = ("<li><strong>E-Mail-Benachrichtigungen (nur wenn du dich anmeldest).</strong> Wenn du dich anmeldest, speichern wir deine E-Mail-Adresse, den gewählten Verein oder das gewählte Spiel und deine Sprache. Direkt nach der Anmeldung senden wir dir eine kurze Bestätigungs-E-Mail mit einem Abmeldelink. Wir schreiben dir nur zu dem Verkaufstermin, für den du dich angemeldet hast, und jede E-Mail enthält einen Abmeldelink. Nach der Abmeldung löschen wir deine Anmeldung. Eine Anmeldung für ein einzelnes Spiel löschen wir nach der Benachrichtigung, spätestens eine Woche nach dem Spiel. Deine Daten liegen bei Cloudflare (Speicherung) und die E-Mails werden über Brevo (Frankreich) versendet.</li>\n" if meldingen else "")
    melding_basis = "<li>E-Mail-Benachrichtigungen: um dir die gewünschte Nachricht zu senden. Rechtsgrundlage: deine Einwilligung (deine Anmeldung).</li>\n" if meldingen else ""
    rechten_extra = "Deine E-Mail-Adresse kannst du jederzeit über den Abmeldelink in jeder E-Mail oder per E-Mail an uns löschen lassen. Bei Analytics führt Google die Anfrage aus." if meldingen else "Da wir selbst keine personenbezogenen Daten speichern, führt Google die Anfrage bei Analytics aus."
    doorgifte_extra = "Cloudflare (Speicherung der Benachrichtigungen) und Brevo (E-Mail-Versand) verarbeiten deine E-Mail-Adresse in unserem Auftrag. " if meldingen else ""
    affiliate = ("<h2>Affiliate-Links</h2>\n<p>Auf einigen Spielseiten steht ein Link zu P1 Travel, als Werbung gekennzeichnet. Wenn du darauf klickst und dort etwas kaufst, erhalten wir über das Affiliate-Netzwerk Partnerize eine Provision. Für dich ändert sich der Preis nicht. Wenn du auf den Link klickst, geben wir die Seite, von der du kommst, an Partnerize und P1 Travel weiter, damit sie den Kauf uns zuordnen können. Partnerize und P1 Travel können dafür eigene Cookies setzen; es gelten deren Datenschutzerklärungen. Klicks auf den Link messen wir nur, wenn du Google Analytics akzeptiert hast.</p>\n" if p1 else "")
    return f"""<h1>Datenschutzerklärung</h1>
<p class="mute">Zuletzt aktualisiert am {bijgewerkt}</p>
<h2>Wer sind wir?</h2>
<p>{nm} wird betrieben von {wie}. Bei Fragen zum Datenschutz kannst du uns unter {contact} erreichen.</p>
<h2>Welche Daten verarbeiten wir?</h2>
<p>{intro_gegevens}</p>
<ul>
{melding_li}<li><strong>Einstellungen auf deinem eigenen Gerät.</strong> Dein Browser speichert deine Cookie-Auswahl und, falls du sie nutzt, deine Lieblingsvereine („Meine Vereine“) auf deinem eigenen Gerät. Das wird nicht an uns gesendet.</li>
<li><strong>Besucherstatistiken (nur mit Einwilligung).</strong> Wenn du auf „Akzeptieren“ klickst, nutzen wir Google Analytics, um zu sehen, welche Seiten besucht werden. Google setzt dafür Cookies (<code>_ga</code> und <code>_ga_…</code>) und verarbeitet Daten wie deine IP-Adresse, Geräte- und Browserdaten, einen ungefähren Standort und die angesehenen Seiten. In unseren Berichten sehen wir nur zusammengefasste Zahlen und keine IP-Adressen. Wenn du auf „Ablehnen“ klickst, wird Google Analytics nicht geladen und wir messen nichts.</li>
<li><strong>Hosting.</strong> Diese Seite wird über GitHub Pages bereitgestellt. Um die Seite anzuzeigen, verarbeitet GitHub technische Daten, etwa deine IP-Adresse, in seinen Server-Logs. Unsere Domain wird bei Cloudflare verwaltet.</li>
</ul>
<h2>Wofür und auf welcher Rechtsgrundlage?</h2>
<ul><li>Besucherstatistik: um zu verstehen, wie die Seite genutzt wird, und sie zu verbessern. Rechtsgrundlage: deine Einwilligung.</li>
{melding_basis}<li>Anzeige der Seite (Hosting): Rechtsgrundlage ist unser berechtigtes Interesse, die Seite anbieten zu können.</li></ul>
<h2>Wie lange speichern wir Daten?</h2>
<p>Daten aus Google Analytics speichern wir höchstens {bewaartermijn}. Danach werden sie automatisch gelöscht.</p>
<h2>Weitergabe und Übermittlung</h2>
<p>{doorgifte_extra}Google und GitHub haben ihren Sitz in den Vereinigten Staaten. Daten können daher außerhalb des Europäischen Wirtschaftsraums verarbeitet werden. Das geschieht auf Grundlage von Garantien, die die Europäische Kommission anerkennt, etwa des EU-US Data Privacy Framework oder von Standardvertragsklauseln. Wir verkaufen keine Daten und geben sie nicht an andere als die hier genannten Stellen weiter.</p>
<h2>Deine Rechte</h2>
<p>Du kannst Auskunft über die von uns gespeicherten Daten sowie deren Berichtigung oder Löschung verlangen und der Verarbeitung widersprechen. {rechten_extra} Deine Einwilligung kannst du jederzeit über {cookies_link.format("Cookie-Einstellungen")} widerrufen. Hast du eine Beschwerde? Wende dich an uns oder reiche eine Beschwerde bei der niederländischen Datenschutzbehörde (Autoriteit Persoonsgegevens) ein.</p>
{affiliate}<h2>Links zu anderen Seiten</h2>
<p>Wir verlinken auf die Ticketseiten der Vereine. Für diese Seiten gilt die Datenschutzerklärung des jeweiligen Vereins.</p>"""
