# NSPanel Designer v0.2.0-alpha: snelstart

**Testversie voor de originele Sonoff NSPanel EU (480 × 320).**
De lokale software kan zonder paneel worden gebruikt. Fysieke compatibiliteit,
reactiesnelheid en de Windows-installatie zijn nog niet bevestigd.
Niet bedoeld voor productiegebruik of onbeheerde installatie.

## 1. Download en start

Gebruik na publicatie de bron-ZIP van de GitHub-prerelease v0.2.0-alpha.
Een CI-bronpakket is een testmomentopname; controleer SOURCE-COMMIT.txt
en SHA256SUMS.txt als deze bij het pakket zijn geleverd. Het pakket bevat
broncode en bestaande beeldbestanden, geen voorgeconfigureerde app,
geïnstalleerde Python-omgeving of persoonlijke gegevens.

Pak het ZIP-bestand uit in een eigen map. Installeer eerst Git, Python
3.13 (64-bit, met Windows Launcher) en Bun via de officiële distributies.
Open in de uitgepakte map:

1. `designer/setup-windows.cmd`: bevestig met J om de lokale
   designerpakketten en Chromium te installeren. Kies ook ESPHome als je firmware wilt installeren. Internet is nodig. De starter kiest Python 3.13, ook als je een nieuwere versie hebt. Een incompatibele bestaande .venv kan na bevestiging worden bewaard als .venv-backup. Als ESPHome niet installeert, blijft de Studio beschikbaar voor ontwerpen.
2. `designer/start-windows.cmd`: start de lokale Studio.
3. Als de browser niet automatisch opent, ga naar http://127.0.0.1:8765/studio.

De titelbalk toont v0.2.0-alpha. Klik op Aan de slag voor de lokale softwarecontrole. Kies Paneel voorbereiden voor firmware en wifi. Bij een installatieprobleem: raadpleeg de [technische handleiding](../designer/README.md).

## 2. Ontwerpen zonder fysieke hardware

Kies Aan de slag en Probeer met demo. Selecteer Sferen, Klimaat
of Screensaver. Verplaats bestaande componenten, probeer voorbeeldwaarden
en gebruik Voorbeeldmodus. Sla grafische wijzigingen expliciet op.
De originele HMI en TFT in de repository blijven onaangetast.
Een demo kan niet als installeerbaar project worden geëxporteerd.

Met een actuele echte Homey-catalogus kun je een manifest exporteren
en een projectkopie bewaren. In de Studio is de preview fictief: de
designer stuurt geen commando's naar Homey of NSPanel.

## 3. Voor het eerste fysieke gebruik

Volg [de fysieke testhandleiding](hardware-test-nl.md), in deze volgorde:

| Fase | Test |
| --- | --- |
| A | Tims originele firmware, TFT en Homey-dashboard |
| B | Ongewijzigde nxwright-compilatie |
| C | Kleine grafische wijziging en bestaande touchzones |
| D | Ontwerptegels, waardes, Flows en herstel |
| E | Optionele kamer-TFT en meerdere thermostaten |
| F | Generieke capability-acties |
| Aanvullend | Klok, donker scherm en lokaal ontwaken bij aanraking |

Rond A, B en C af voordat je uitbreidingen op het paneel gebruikt.
Bewaar de werkelijk geïnstalleerde TFT, volledige Homey-configuratie en
firmware/herstelgegevens. Werk nooit aan een geopende behuizing op
netspanning. Gebruik veilige testapparaten zonder risicovolle lasten.

De Homey-app moet apart worden geïnstalleerd volgens de handleiding,
met dezelfde app-ID als upstream. Maak eerst een back-up; ga er niet van
uit dat een afzonderlijke tweede app ontstaat. Verifieer de actuele
metadata in Homey. De Studio moet tijdens normaal paneelgebruik niet draaien.

Open Paneel voorbereiden voor firmware en wifi, Homey en projecten voor de rechtstreekse Homey-koppeling, Ontwerpen om wijzigingen te bewaren en Installeren voor het updateplan. Studio begeleidt de eventuele TFT-overdracht en publicatie naar Homey. Alleen gewijzigde instellingen vereisen niet altijd een nieuw TFT. Controleer het scherm fysiek voordat je instellingen activeert. Zie [installatie en herstel](install-preflight-nl.md).

## 4. Rapporteer wat echt werkt

Download een leeg fysiek testverslag via Installatiehulp, of maak er
een via de CLI:

    .\.venv\Scripts\python.exe designer/hardware_checks.py new .designer/hardware-report.json

Vul de werkelijke observaties, versies, TFT-hashes en eventuele timings in.
Het verslag bevat geen bewijs van fysieke tests totdat je die uitvoert.
Noteer screensaverresultaten apart bij fase F.
De tool verklaart een paneel niet veilig of gecertificeerd.

Lees de [release notes](release-notes-alpha.md) voor de beperkingen.
