# Installatiehulp en eerste configuratie

Deze assistent is onderdeel van de lokale Studio. Aan de slag begeleidt ontwerpen; Paneel voorbereiden begeleidt firmware-installatie; Installeren begeleidt het TFT en de Homey-instellingen. De oorspronkelijke firmwarebron en het upstream uploadscript blijven ongewijzigd.

## 1. Studio installeren op Windows

1. Download of clone deze repository. Installeer Git, Python 3.13 (64-bit)
   (inclusief Python Launcher) en Bun via de officiële distributies.
2. Open `designer/setup-windows.cmd`. Lees de melding en bevestig met J
   wanneer je de lokale Python-omgeving, designerpakketten en Chromium
   wilt installeren of bijwerken. Voor downloads is internet vereist.
   De Windows-starter gebruikt expliciet Python 3.13; nieuwere versies kunnen op Windows ontbrekende binaire ESPHome-afhankelijkheden hebben. De starter biedt ESPHome en pyserial optioneel aan, installeert geen Homey-app en gebruikt geen paneelgegevens.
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
Catalogusgegevens worden niet naar een externe dienst verzonden. De ontwerpassistent bewaart geen sleutels. Alleen de aparte firmwarewizard kan op uitdrukkelijk verzoek een nieuw lokaal secrets.yaml maken.

## 3. Paneel voorbereiden

1. Kies nieuw paneel (USB) of bestaande ESPHome-firmware (OTA).
2. Controleer de lokale software. Kies bij USB de adapterpoort, uitsluitend met het paneel veilig losgekoppeld van netspanning. Volg de hardwarehandleiding.
3. Maak bij een nieuw paneel een lokale wifi-configuratie voor 2,4 GHz. Studio genereert de API- en OTA-sleutels. Een bestaand secrets.yaml wordt nooit overschreven. Voor bestaande panelen gebruik je de oorspronkelijke configuratie.
4. Compileer de firmware. Bevestig daarna pas de installatiebestemming, back-ups en veiligheidsvoorwaarden. Zoek bij OTA eventueel lokale ESPHome-apparaten; bereikbaarheid bewijst geen identiteit.
5. Controleer het paneel na de installatie. Wacht minstens 60 seconden voordat je TFT-overdracht start. Bij fouten volg je de herstelhandleiding; start niet blind opnieuw.
6. Installeer de bijgewerkte Homey-app afzonderlijk. Toon de ESPHome API-sleutel alleen wanneer je deze voor de koppeling nodig hebt. Verwar deze sleutel niet met de Homey API-sleutel voor Studio.
7. Kies Installeren voor een actuele catalogus, updateplan en eventuele TFT-overdracht. Bevestig na het flashen de fysieke schermwerking voordat je Homey-instellingen activeert.

De wizard is experimenteel. Een afzonderlijke configuratie per paneel is nog niet automatisch geregeld; de firmwarebron heeft een vaste apparaatnaam. Bewaar bestaande configuraties privé en voorkom dat twee panelen dezelfde naam of sleutels gebruiken. Gebruik voor de eerste alpha-test één paneel.

## 4. Installeren en herstel

**Installeren** opent eerst de handmatige fysieke tests en back-upcontrole.
Haal daarna de actuele catalogus rechtstreeks uit Homey op. Handmatige JSON-import is alleen een terugvalroute. De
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
geselecteerd. De preflight bouwt en valideert installatiebestanden. Volg daarna Volgende stap voor de eventueel benodigde TFT-overdracht en activering. De afzonderlijke overdracht vereist expliciete bevestiging. Andere bestaande editorfuncties blijven zelfstandig
beschikbaar; de checklist is geen afdwingbare releasebeveiliging.

Zie [offline installatie en herstel](install-preflight-nl.md) voor de begeleide uploadvolgorde, technische terugvalroute en rollback. De oorspronkelijke referentie-TFT
is niet noodzakelijk het bestand dat eerder werkelijk geïnstalleerd was.
Na installatie volgen de overige fysieke tests voor tegels, thermostaten,
generieke acties en screensaver.

