"""German, Spanish and French for the posters. The key is the English text; {} stands for a figure or a name
that is already in place. Order: de, es, fr. A text without an entry stays English and build.py names it."""
WORDS = {
# hero
"Linda Mosep: games, bots, apps and AI agents. First commit on {}. The character has 24 rods of hair, one for each hour of the day.": (
 "Linda Mosep: Spiele, Bots, Apps und KI-Agenten. Erster Commit am {}. Das Haar der Figur besteht aus 24 Stäben, einem pro Stunde des Tages.",
 "Linda Mosep: juegos, bots, apps y agentes de IA. Primer commit el {}. El pelo del personaje son 24 varillas, una por cada hora del día.",
 "Linda Mosep\u00a0: jeux, bots, applis et agents IA. Premier commit le {}. Les cheveux du personnage sont 24 tiges, une par heure de la journée."),
"GAMES": ("SPIELE", "JUEGOS", "JEUX"), "BOTS": ("BOTS", "BOTS", "BOTS"), "APPS": ("APPS", "APPS", "APPLIS"), "AI AGENTS": ("KI-AGENTEN", "AGENTES IA", "AGENTS IA"),
"The hair is a clock: 24 rods, one per hour. The longer the rod, the more I typed to my agents in that hour. Lime is the busiest, 15:00 {}. Set on {}.": (
 "Das Haar ist eine Uhr: 24 Stäbe, einer pro Stunde. Je länger der Stab, desto mehr habe ich in dieser Stunde an meine Agenten geschrieben. Limette ist die stärkste, 15:00 {}. Stand {}.",
 "El pelo es un reloj: 24 varillas, una por hora. Cuanto más larga, más escribí a mis agentes en esa hora. La lima es la más activa, las 15:00 {}. Medido el {}.",
 "Les cheveux sont une horloge\u00a0: 24 tiges, une par heure. Plus la tige est longue, plus j'ai écrit à mes agents à cette heure. La verte est la plus chargée, 15:00 {}. Mesuré le {}."),
"First commit on {}": ("Erster Commit am {}", "Primer commit el {}", "Premier commit le {}"),
"Lintech Studio": ("Lintech Studio",) * 3,
# story
"SCHOOL": ("SCHULE", "INSTITUTO", "LYCÉE"), "FIRST BOTS": ("ERSTE BOTS", "PRIMEROS BOTS", "PREMIERS BOTS"), "BY HAND": ("VON HAND", "A MANO", "À LA MAIN"), "AI": ("KI", "IA", "IA"),
"IT STARTED WITH GAMES": ("ES BEGANN MIT SPIELEN", "EMPEZÓ CON JUEGOS", "TOUT A COMMENCÉ PAR LES JEUX"),
"JUST A BOT, FOR FUN": ("NUR EIN BOT, ZUM SPASS", "SOLO UN BOT, POR DIVERSIÓN", "JUSTE UN BOT, POUR S'AMUSER"),
"EVERY LINE BY HAND": ("JEDE ZEILE VON HAND", "CADA LÍNEA A MANO", "CHAQUE LIGNE À LA MAIN"),
"BYBIT, WITH MY OWN HANDS": ("BYBIT, MIT EIGENEN HÄNDEN", "BYBIT, CON MIS MANOS", "BYBIT, DE MES PROPRES MAINS"),
"NOW WE ARE {}": ("JETZT SIND WIR {}", "AHORA SOMOS {}", "MAINTENANT, NOUS SOMMES {}"),
"Still in high school, I learned C# in Unity to make games. Six months later I put the games down and went all in on the code.": (
 "Noch in der Schule lernte ich C# in Unity, um Spiele zu bauen. Sechs Monate später legte ich die Spiele weg und stürzte mich ganz auf den Code.",
 "Todavía en el instituto aprendí C# en Unity para hacer juegos. Seis meses después dejé los juegos y me dediqué por completo al código.",
 "Encore au lycée, j'ai appris le C# dans Unity pour créer des jeux. Six mois plus tard, j'ai laissé les jeux pour me consacrer entièrement au code."),
"Friends told me I could build a Discord bot for fun. Bots taught me APIs, and by August 2022 this was my full-time job.": (
 "Freunde meinten, ich könnte zum Spaß einen Discord-Bot bauen. Die Bots brachten mir APIs bei, und im August 2022 war das mein Vollzeitjob.",
 "Unos amigos me dijeron que podía hacer un bot de Discord por diversión. Los bots me enseñaron las API, y en agosto de 2022 ya era mi trabajo a tiempo completo.",
 "Des amis m'ont dit que je pouvais faire un bot Discord pour m'amuser. Les bots m'ont appris les API, et en août 2022 c'était mon travail à plein temps."),
"No AI yet. Bots, APIs and automation in C#, Python and Node.js, key by key. More than 400 projects by October 2024.": (
 "Noch ohne KI. Bots, APIs und Automatisierung in C#, Python und Node.js, Taste für Taste. Über 400 Projekte bis Oktober 2024.",
 "Aún sin IA. Bots, API y automatización en C#, Python y Node.js, tecla a tecla. Más de 400 proyectos en octubre de 2024.",
 "Pas encore d'IA. Des bots, des API et de l'automatisation en C#, Python et Node.js, touche par touche. Plus de 400 projets en octobre 2024."),
"Bot lead, November 2022 to December 2025. I coded the official UID verification bot: 50K+ UIDs in 500+ servers and channels.": (
 "Bot-Leitung von November 2022 bis Dezember 2025. Ich habe den offiziellen UID-Prüfbot programmiert: über 50.000 UIDs in mehr als 500 Servern und Kanälen.",
 "Responsable de bots de noviembre de 2022 a diciembre de 2025. Programé el bot oficial de verificación de UID: más de 50.000 UID en más de 500 servidores y canales.",
 "Responsable des bots de novembre 2022 à décembre 2025. J'ai codé le bot officiel de vérification d'UID\u00a0: plus de 50\u00a0000 UID sur plus de 500 serveurs et canaux."),
"Counted since {}: {} tokens, and {} AI sessions at the same moment at the peak. I still decide what ships.": (
 "Gezählt seit {}: {} Tokens und in der Spitze {} KI-Sitzungen gleichzeitig. Was live geht, entscheide weiterhin ich.",
 "Contado desde el {}: {} de tokens y, en el pico, {} sesiones de IA a la vez. Lo que se publica lo sigo decidiendo yo.",
 "Compté depuis le {}\u00a0: {} de tokens et, au plus fort, {} sessions d'IA en même temps. C'est toujours moi qui décide de ce qui sort."),
"How it started, in five scenes. ": ("Wie alles anfing, in fünf Szenen. ", "Cómo empezó todo, en cinco escenas. ", "Comment tout a commencé, en cinq scènes. "),
# keyboard
"Technologies: ": ("Technologien: ", "Tecnologías: ", "Technologies\u00a0: "),
"{} KEYS, ALL WORN": ("{} TASTEN, ALLE BENUTZT", "{} TECLAS, TODAS GASTADAS", "{} TOUCHES, TOUTES USÉES"),
# products
"Fryway: party kitchen game for 1 to 8 players, phones are the controllers. Play at fryway.gomm.bot": (
 "Fryway: Küchen-Partyspiel für 1 bis 8 Personen, gesteuert mit dem Handy. Spielbar auf fryway.gomm.bot",
 "Fryway: juego de cocina para 1 a 8 personas, los móviles son los mandos. Se juega en fryway.gomm.bot",
 "Fryway\u00a0: jeu de cuisine festif pour 1 à 8 personnes, les téléphones servent de manettes. À jouer sur fryway.gomm.bot"),
"Kitchen party game, played by phone.": ("Küchen-Partyspiel, per Handy gespielt.", "Juego de cocina que se juega con el móvil.", "Jeu de cuisine qui se joue au téléphone."),
"Play now": ("Spielen", "Jugar", "Jouer"),
"Vantis: hero shooter stats tracker and companion site. Open rivals.gomm.bot": (
 "Vantis: Statistiken und Begleitseite für Marvel Rivals. rivals.gomm.bot", "Vantis: estadísticas y web de apoyo para Marvel Rivals. rivals.gomm.bot", "Vantis\u00a0: statistiques et site compagnon pour Marvel Rivals. rivals.gomm.bot"),
"Marvel Rivals stats and companion.": ("Statistiken und Hilfe für Marvel Rivals.", "Estadísticas y ayuda para Marvel Rivals.", "Statistiques et aide pour Marvel Rivals."),
"Live": ("Live", "En línea", "En ligne"),
"AdPilot: ads and SEO control panel where every spend waits for approval. Open adpilot.gomm.bot": (
 "AdPilot: Steuerung für Anzeigen und SEO, jede Ausgabe wartet auf Freigabe. adpilot.gomm.bot", "AdPilot: panel de anuncios y SEO donde cada gasto espera aprobación. adpilot.gomm.bot", "AdPilot\u00a0: tableau de bord publicité et SEO, chaque dépense attend un accord. adpilot.gomm.bot"),
"No ad spends without your approval.": ("Keine Anzeige kostet ohne deine Freigabe.", "Ningún anuncio gasta sin tu aprobación.", "Aucune annonce ne dépense sans votre accord."),
"Lintech Studio: apps, sites, bots and playable demos. Open lintechdev.com": (
 "Lintech Studio: Apps, Websites, Bots und spielbare Demos. lintechdev.com", "Lintech Studio: apps, webs, bots y demos jugables. lintechdev.com", "Lintech Studio\u00a0: applis, sites, bots et démos jouables. lintechdev.com"),
"My studio, with demos you can play.": ("Mein Studio, mit spielbaren Demos.", "Mi estudio, con demos jugables.", "Mon studio, avec des démos jouables."),
"Studio": ("Studio", "Estudio", "Studio"),
# writer
"ONE WRITES CODE": ("EINER SCHREIBT CODE", "UNO ESCRIBE CÓDIGO", "L'UN ÉCRIT DU CODE"), "ONE WRITES POEMS": ("EINER GEDICHTE", "OTRO ESCRIBE POEMAS", "L'AUTRE DES POÈMES"),
"Same head, different hair. The developer has keys for hair, the writer has pens. ": (
 "Gleicher Kopf, anderes Haar. Beim Entwickler wachsen Tasten, beim Autor Stifte. ", "La misma cabeza, otro pelo. El programador tiene teclas; el escritor, plumas. ", "Même tête, autres cheveux. Le développeur a des touches, l'auteur a des stylos. "),
"The poems and stories are one click away.": ("Gedichte und Geschichten sind einen Klick entfernt.", "Los poemas y relatos están a un clic.", "Les poèmes et les récits sont à un clic."),
"The writer's site is being built, and this picture will open it.": ("Die Seite des Autors entsteht gerade, dieses Bild wird sie öffnen.", "La web del escritor está en construcción y esta imagen la abrirá.", "Le site de l'auteur est en construction, cette image l'ouvrira."),
# ticker, exchange
"Stack: ": ("Technologien: ", "Tecnologías: ", "Technologies\u00a0: "),
"One message in, {} tool calls out. On average I type {} characters and get {} tokens and {} lines of code back.": (
 "Eine Nachricht rein, {} Werkzeugaufrufe raus. Im Schnitt tippe ich {} Zeichen und bekomme {} Tokens und {} Zeilen Code zurück.",
 "Entra un mensaje, salen {} llamadas a herramientas. De media escribo {} caracteres y recibo {} tokens y {} líneas de código.",
 "Un message entre, {} appels d'outils sortent. En moyenne, je tape {} caractères et je reçois {} tokens et {} lignes de code."),
"characters I type": ("Zeichen tippe ich", "caracteres que escribo", "caractères que je tape"),
"tokens they write": ("Tokens schreiben sie", "tokens que escriben", "tokens qu'ils écrivent"),
"lines of code they write": ("Zeilen Code schreiben sie", "líneas de código que escriben", "lignes de code qu'ils écrivent"),
"tokens per token typed": ("Tokens je getipptem Token", "tokens por token escrito", "tokens par token tapé"),
"ONE": ("EINE NACHRICHT", "UN MENSAJE", "UN MESSAGE"), "MESSAGE IN,": ("REIN,", "ENTRA,", "ENTRE,"), "{} TOOL": ("{} AUFRUFE", "{} LLAMADAS", "{} APPELS"), "CALLS OUT.": ("RAUS.", "SALEN.", "SORTENT."),
"{} TOOL CALLS": ("{} AUFRUFE", "{} LLAMADAS", "{} APPELS"), "OUT.": ("RAUS.", "SALEN.", "SORTENT."),
# numbers
"Last {} days and all time: ": ("Letzte {} Tage und insgesamt: ", "Últimos {} días y total: ", "{} derniers jours et total\u00a0: "),
"THE NUMBERS": ("DIE ZAHLEN", "LAS CIFRAS", "LES CHIFFRES"),
"bars: {} to {}, one per day": ("Balken: {} bis {}, einer pro Tag", "barras: del {} al {}, una por día", "barres\u00a0: du {} au {}, une par jour"),
"Big figure: all time.": ("Große Zahl: insgesamt.", "Cifra grande: total.", "Grand chiffre\u00a0: total."),
"{} in {} days, {} on {}": ("{} in {} Tagen, {} am {}", "{} en {} días, {} el {}", "{} en {} jours, {} le {}"),
"{} in {} days": ("{} in {} Tagen", "{} en {} días", "{} en {} jours"), "{} on {}": ("{} am {}", "{} el {}", "{} le {}"),
"commits": ("Commits", "commits", "commits"), "lines of code added": ("Codezeilen hinzugefügt", "líneas de código añadidas", "lignes de code ajoutées"),
"messages typed to AI": ("Nachrichten an KI getippt", "mensajes escritos a la IA", "messages tapés à l'IA"), "tool calls by agents": ("Werkzeugaufrufe der Agenten", "llamadas a herramientas", "appels d'outils par les agents"),
"lines written by Claude Code": ("Zeilen von Claude Code", "líneas escritas por Claude Code", "lignes écrites par Claude Code"), "tokens processed": ("verarbeitete Tokens", "tokens procesados", "tokens traités"),
# parallel
"{} AI sessions running at the same moment, the 30-day peak. {} sessions a day on average, {} on the busiest day, {} sub-agents in 30 days.": (
 "{} KI-Sitzungen liefen im selben Moment, der Spitzenwert aus 30 Tagen. Im Schnitt {} Sitzungen am Tag, {} am stärksten Tag, {} Unteragenten in 30 Tagen.",
 "{} sesiones de IA en marcha a la vez, el pico de 30 días. {} sesiones al día de media, {} en el día más activo, {} subagentes en 30 días.",
 "{} sessions d'IA en même temps, le pic sur 30 jours. {} sessions par jour en moyenne, {} le jour le plus chargé, {} sous-agents en 30 jours."),
"sessions a day on average": ("Sitzungen am Tag im Schnitt", "sesiones al día de media", "sessions par jour en moyenne"), "on the busiest day": ("am stärksten Tag", "en el día más activo", "le jour le plus chargé"),
"sub-agents in 30 days": ("Unteragenten in 30 Tagen", "subagentes en 30 días", "sous-agents en 30 jours"),
"AT ONCE": ("ZUGLEICH", "A LA VEZ", "À LA FOIS"),
"AI sessions running at the same moment, my peak in the last 30 days. One lane is one session.": (
 "KI-Sitzungen im selben Moment, mein Spitzenwert der letzten 30 Tage. Eine Spur ist eine Sitzung.", "Sesiones de IA en marcha a la vez, mi pico de los últimos 30 días. Cada carril es una sesión.", "Sessions d'IA en même temps, mon pic des 30 derniers jours. Une ligne, une session."),
# tokens
"{} tokens processed. ": ("{} Tokens verarbeitet. ", "{} de tokens procesados. ", "{} de tokens traités. "), " TOKENS": (" TOKENS", " DE TOKENS", " DE TOKENS"),
"Circle area is the size of the month. {}% of the total is saved context that agents read again from cache. {} is still running.": (
 "Die Kreisfläche zeigt die Größe des Monats. {}\u00a0% der Summe sind gespeicherter Kontext, den die Agenten erneut aus dem Cache lesen. {} läuft noch.",
 "El área del círculo es el tamaño del mes. El {}\u00a0% del total es contexto guardado que los agentes releen de la caché. {} aún no ha terminado.",
 "L'aire du cercle est la taille du mois. {}\u00a0% du total est du contexte enregistré que les agents relisent depuis le cache. {} n'est pas encore terminé."),
# languages
"Languages by share of code: ": ("Sprachen nach Codeanteil: ", "Lenguajes por cuota de código: ", "Langages par part de code\u00a0: "), " lines": (" Zeilen", " líneas", " lignes"),
"Letter height is each language's share of the code in my repositories. Lines are estimated from bytes.": (
 "Die Buchstabenhöhe zeigt den Anteil jeder Sprache am Code meiner Repositories. Zeilen sind aus Bytes geschätzt.", "La altura de las letras es la cuota de cada lenguaje en el código de mis repositorios. Las líneas se estiman a partir de los bytes.", "La hauteur des lettres est la part de chaque langage dans le code de mes dépôts. Les lignes sont estimées à partir des octets."),
# project index
"repositories": ("Repositories", "repositorios", "dépôts"), "EVERY REPOSITORY": ("ALLE REPOSITORIES", "TODOS LOS REPOSITORIOS", "TOUS LES DÉPÔTS"), "Search and filter the whole list": ("Die ganze Liste durchsuchen und filtern", "Busca y filtra en la lista completa", "Chercher et filtrer dans toute la liste"),
"public": ("öffentlich", "públicos", "publics"), "private": ("privat", "privados", "privés"), "forks": ("Forks", "forks", "forks"), "other": ("andere", "otros", "autres"),
"live": ("live", "en línea", "en ligne"), "beta": ("Beta", "beta", "bêta"), "in development": ("in Arbeit", "en desarrollo", "en développement"), "open source": ("Open Source", "código abierto", "open source"),
"More systems: ": ("Weitere Systeme: ", "Más sistemas: ", "D'autres systèmes\u00a0: "), "MORE SYSTEMS": ("WEITERE SYSTEME", "MÁS SISTEMAS", "D'AUTRES SYSTÈMES"),
"Fryway Tycoon": ("Fryway Tycoon",) * 3, "Lintech OS": ("Lintech OS",) * 3, "Chaoly": ("Chaoly",) * 3, "relaymsg": ("relaymsg",) * 3, "Seyir / Akis": ("Seyir / Akis",) * 3,
"Discord bots": ("Discord-Bots", "Bots de Discord", "Bots Discord"), "Voice service": ("Sprachdienst", "Servicio de voz", "Service vocal"), "QR generator": ("QR-Generator", "Generador QR", "Générateur QR"),
"Build mode: from one kitchen to a chain": ("Aufbaumodus: von einer Küche zur Kette", "Modo construcción: de una cocina a una cadena", "Mode construction\u00a0: d'une cuisine à une chaîne"),
"Tycoon game on top of Fryway": ("Wirtschaftsspiel auf Basis von Fryway", "Juego de gestión basado en Fryway", "Jeu de gestion construit sur Fryway"),
"Runs a team of AI agents: tasks, audit gates, usage": ("Führt ein Team von KI-Agenten: Aufgaben, Prüfung, Verbrauch", "Dirige un equipo de agentes de IA: tareas, control, consumo", "Dirige une équipe d'agents IA\u00a0: tâches, contrôle, usage"),
"No agent's work lands without passing the gate": ("Keine Arbeit eines Agenten kommt ungeprüft durch", "Ningún trabajo entra sin pasar el control", "Aucun travail d'agent ne passe sans contrôle"),
"Motorbike, scooter and monitor rentals with live map": ("Motorräder, Roller und Monitore mieten, mit Live-Karte", "Alquiler de motos, scooters y monitores con mapa en vivo", "Location de motos, scooters et écrans, avec carte"),
"Listings, booking requests and a live map": ("Angebote, Mietanfragen und eine Live-Karte", "Anuncios, solicitudes de reserva y mapa en vivo", "Annonces, demandes de réservation et carte en direct"),
"Discord message relay: bot, API, admin panel": ("Discord-Nachrichtenweiterleitung: Bot, API, Verwaltung", "Reenvío de mensajes de Discord: bot, API, panel", "Relais de messages Discord\u00a0: bot, API, administration"),
"Listener to delivery bot, watchdog that restarts it": ("Vom Zuhörer zum Zustellbot, ein Wächter startet neu", "Del oyente al bot de entrega, con un vigilante que lo reinicia", "De l'écoute à la livraison, un gardien relance le tout"),
"Home media hub: movies, series, YouTube, music": ("Medienzentrale für zu Hause: Filme, Serien, YouTube, Musik", "Centro multimedia para casa: películas, series, YouTube, música", "Centre multimédia pour la maison\u00a0: films, séries, YouTube, musique"),
"One screen for everything watched at home": ("Ein Bildschirm für alles, was zu Hause läuft", "Una pantalla para todo lo que se ve en casa", "Un seul écran pour tout ce qu'on regarde à la maison"),
"The early bots, written by hand in C#": ("Die frühen Bots, von Hand in C# geschrieben", "Los primeros bots, escritos a mano en C#", "Les premiers bots, écrits à la main en C#"),
"Open source, the code is as it was": ("Open Source, der Code ist unverändert", "Código abierto, el código sigue igual", "Open source, le code n'a pas bougé"),
"Text to speech as an API, in Python": ("Text zu Sprache als API, in Python", "Texto a voz como API, en Python", "Synthèse vocale sous forme d'API, en Python"),
"QR codes in C#": ("QR-Codes in C#", "Códigos QR en C#", "Des codes QR en C#"), "Open source": ("Open Source", "Código abierto", "Open source"),
# bybit
"Bot lead for Bybit, November 2022 to December 2025. The official UID Verification Bot on Telegram and Discord, coded by hand: 50K+ UIDs registered across 500+ servers and channels": (
 "Bot-Leitung für Bybit, November 2022 bis Dezember 2025. Der offizielle UID-Prüfbot auf Telegram und Discord, von Hand programmiert: über 50.000 UIDs in mehr als 500 Servern und Kanälen",
 "Responsable de bots para Bybit, de noviembre de 2022 a diciembre de 2025. El bot oficial de verificación de UID en Telegram y Discord, programado a mano: más de 50.000 UID en más de 500 servidores y canales",
 "Responsable des bots pour Bybit, de novembre 2022 à décembre 2025. Le bot officiel de vérification d'UID sur Telegram et Discord, codé à la main\u00a0: plus de 50\u00a0000 UID sur plus de 500 serveurs et canaux"),
"BOT LEAD": ("BOT-LEITUNG", "LÍDER DE BOTS", "CHEF DES BOTS"), "FOR BYBIT": ("FÜR BYBIT", "EN BYBIT", "CHEZ BYBIT"),
"Coded by hand, with my own two hands. The official Bybit UID Verification Bot on Telegram and Discord, November 2022 to December 2025. It registered 50K+ UIDs across 500+ servers and channels.": (
 "Von Hand programmiert, mit meinen eigenen zwei Händen. Der offizielle UID-Prüfbot von Bybit auf Telegram und Discord, November 2022 bis Dezember 2025. Über 50.000 UIDs in mehr als 500 Servern und Kanälen.",
 "Programado a mano, con mis propias manos. El bot oficial de verificación de UID de Bybit en Telegram y Discord, de noviembre de 2022 a diciembre de 2025. Registró más de 50.000 UID en más de 500 servidores y canales.",
 "Codé à la main, de mes propres mains. Le bot officiel de vérification d'UID de Bybit sur Telegram et Discord, de novembre 2022 à décembre 2025. Plus de 50\u00a0000 UID enregistrés sur plus de 500 serveurs et canaux."),
"500 dots, one for each server or channel": ("500 Punkte, einer pro Server oder Kanal", "500 puntos, uno por servidor o canal", "500 points, un par serveur ou canal"),
# hire
"{} from {} reviews, {} of them five stars": ("{} aus {} Bewertungen, {} davon mit fünf Sternen", "{} en {} reseñas, {} de ellas de cinco estrellas", "{} sur {} avis, dont {} à cinq étoiles"),
"Hire me on Fiverr: ": ("Arbeite mit mir auf Fiverr: ", "Trabaja conmigo en Fiverr: ", "Travaillez avec moi sur Fiverr\u00a0: "),
" More than 400 orders by my own count.": (" Mehr als 400 Aufträge nach eigener Zählung.", " Más de 400 pedidos según mi propia cuenta.", " Plus de 400 commandes selon mon propre décompte."),
"HIRE ME": ("ARBEITE MIT MIR", "TRABAJEMOS", "TRAVAILLONS"), "ON FIVERR": ("AUF FIVERR", "EN FIVERR", "SUR FIVERR"),
"One stroke per review on my public Fiverr page, read {}. Orders ({}) are my own count. Client work outside Fiverr comes on top and is not counted here.": (
 "Ein Strich pro Bewertung auf meiner öffentlichen Fiverr-Seite, gelesen am {}. Die Aufträge ({}) sind meine eigene Zählung. Kundenarbeit außerhalb von Fiverr kommt dazu und ist hier nicht gezählt.",
 "Un trazo por cada reseña de mi página pública de Fiverr, leída el {}. Los pedidos ({}) son mi propia cuenta. El trabajo fuera de Fiverr va aparte y no se cuenta aquí.",
 "Un trait par avis sur ma page Fiverr publique, lue le {}. Les commandes ({}) sont mon propre décompte. Les projets hors Fiverr s'ajoutent et ne sont pas comptés ici."),
}
