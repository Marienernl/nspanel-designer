# Installatiehulp en eerste configuratie

Deze assistent is onderdeel van de lokale Studio. Hij voert geen installatie
op Homey of NSPanel uit. De bestaande firmware en het uploadscript blijven
ongewijzigd.

## 1. Studio installeren op Windows

1. Download of clone deze repository. Installeer Git, Python 3.11 of hoger
   (inclusief Python Launcher) en Bun via de officiële distributies.
2. Open `designer/setup-windows.cmd`. Lees de melding en bevestig met J
   wanneer je de lokale Python-omgeving, designerpakketten en Chromium
   wilt installeren of bijwerken. Voor downloads is internet vereist.
   De starter installeert geen ESPHome of Homey-app en gebruikt geen
   paneelgegevens.
3. Open daarna `designer/start-windows.cmd` om Studio te starten.
   Deze starter installeert zelf niets. De Studio draait op de lokale
   computer; sluit het servervenster na gebruik.

Handmatig installeren blijft mogelijk. Zie [designer/README.md](../designer/README.md).
De lokale controle is ook beschikbaar voordat de Studio is geïnstalleerd:

    py -3 designer/setup_check.py
    .\.venv\Scripts\python.exe designer/setup_check.py --json

De controle toont aanwezigheid en versies van Python, lokale pakketten,
Chromium, Bun en de originele schermbestanden. Git en Homey-projectpakketten
zijn informatief. De controle bewijst geen werkende Chromium-launch,
compilercompatibiliteit of verbonden hardware. De versies uit de bestaande
requirements blijven leidend. De Windows-starter moet nog op een echte
Windows-installatie worden getest.

## 2. Aan de slag in Studio

Klik bovenin op **Aan de slag**. Deze route helpt alleen om met ontwerpen te
beginnen.

| Stap | Wat gebeurt er |
| --- | --- |
| Computer | Lokale vereisten controleren; ontbrekende onderdelen benoemen |
| Homey of demo | De demo proberen of **Homey en projecten** openen om een catalogus te laden |
| Ontwerpen | De visuele editor openen en een scherm kiezen |

Een demo is geen echte Homey-catalogus en kan niet als installeerbaar project
worden bewaard. Via **Homey en projecten** maak je een projectkopie van de opgeslagen grafische
werkruimte en het gevalideerde manifest; het maakt niet automatisch een lege
of originele werkruimte aan. Sla grafische wijzigingen op en pas de
Homey-instellingen toe voordat je het project bewaart. Open de kopie via de
bestaande projectselector.

De assistent gebruikt dezelfde lokale editor en manifestvalidatie.
Catalogusgegevens worden niet naar een externe dienst verzonden. Er worden
geen extra bestanden met API-sleutels of wachtwoorden aangemaakt.

## 3. Installeren en herstel

**Installeren** opent eerst de handmatige fysieke tests en back-upcontrole.
Pas daarna verschijnt de voorbereiding met de actuele Homey-catalogus. De
checklist is een eigen verklaring; de preflight blijft de bestanden apart
valideren.

Volg [de hardwarehandleiding](hardware-test-nl.md) om Tims originele
implementatie te testen (A), de ongewijzigde nxwright-compilatie te testen (B)
en daarna een kleine wijziging te proberen (C). Werk nooit met een geopende
NSPanel-behuizing die op netspanning is aangesloten. Bewaar eerst de
werkelijk geïnstalleerde TFT, de volledige Homey-configuratie en de
firmwareconfiguratie en herstelgegevens.

Vink in de assistent uitsluitend af wat je zelf hebt gecontroleerd.
Vinkjes blijven alleen in het geopende Studio-document bewaard.
Het gedownloade testverslag is altijd leeg en moet apart worden ingevuld
met de echte testobservaties. De assistent verifieert geen testresultaten
of back-ups en geeft geen vrijgave voor installatie.

Na de eigen A/B/C-controles, eigen back-ups, gevonden Studio-afhankelijkheden
en een echte catalogus kun je vanuit de assistent naar de bestaande
installatievoorbereiding gaan. Ook daar moet een actuele catalogus worden
geselecteerd. De offline preflight bouwt en valideert installatiebestanden,
maar flasht niets. Andere bestaande editorfuncties blijven zelfstandig
beschikbaar; de checklist is geen afdwingbare releasebeveiliging.

Zie [offline installatie en herstel](install-preflight-nl.md) voor de
handmatige uploadvolgorde en rollback. De oorspronkelijke referentie-TFT
is niet noodzakelijk het bestand dat eerder werkelijk geïnstalleerd was.
Na installatie volgen de overige fysieke tests voor tegels, thermostaten,
generieke acties en screensaver.
