# NSPanel Designer v0.3.0-alpha

**Prerelease voor lokale softwaretests en begeleide fysieke praktijktests.**
Geen stabiele release, geen Homey App Store-publicatie en geen bevestigde
compatibiliteit met een werkelijk NSPanel.

## Inhoud

- Lokale Studio met oorspronkelijke Nextion-componenten, ontwerplagen,
  zoekbare lagen, preview en oorspronkelijke Homey-iconen.
- Bestaande acht Sferen-tegels: waardes, schakelaars, Flows, stateless
  knoppen, vaste numerieke waarden en enum-keuzes, op basis van Homey-metadata.
- Optioneel tot acht thermostaten op het bestaande klimaatscherm
  (bijbehorende kamer-TFT nodig).
- Screensaverinstellingen: klok/datum, donker scherm, wachttijd en
  helderheid, uitschakelen of oorspronkelijke Homey-instellingen behouden.
- Projectkopieën, offline simulatie, versiegebonden JSON-manifesten (v1–v4),
  ontwerp-ZIP en installatiepreflight.
- Windows-installatiestarter, Studio-starter, installatie-assistent en
  fysiek testverslag.

## Nieuw sinds v0.2.0-alpha

- Rechtstreekse publicatie van klimaatwissels na begeleide TFT-overdracht en fysieke schermcontrole; handmatige import blijft een terugvalroute.
- Directe selectie van Homey-tegels vanuit het grafische ontwerp.
- Functionele koppelingen kopiëren naar een vrije bestaande tegel.
- Tegels omkeerbaar verbergen, inclusief de bijbehorende touchzones in het gegenereerde TFT.
- Feature freeze: acht bestaande functionele tegels blijven de grens. De experimentele generator uit PR38 is niet opgenomen.

## Eerdere verbeteringen sinds v0.1.0-alpha

- Visuele editor blijft actief bij het bekijken van het beschermde opstartscherm; geen verlies van de demosessie.
- Eigen decoratieve kaarten en labels dupliceren, verwijderen en wijzigingen ongedaan maken.
- Voorbeeldmodus genereert de achtergrond uit het actuele ontwerp zonder wijzigingen op te slaan. Gesimuleerde Homey-waarden blijven zichtbaar; technische Nextion-opties staan apart.

- Rechtstreekse Homey-koppeling met revisiecontrole bij publicatie.
- Installatieplan met vergelijking van TFT en manifest.
- Lokale TFT-overdracht met expliciete bevestiging en herstelcontrole.
- Firmwarewizard voor lokale compilatie en USB/OTA-installatie.
- Wifi-configuratie met nieuwe API- en OTA-sleutels zonder overschrijven van bestaande geheimen.
- Lokale ESPHome-detectie, TCP-controle en expliciete overdracht van IP-adres naar TFT-installatie.

## Installatie

Volg [de snelstart](quickstart-nl.md). De bron-ZIP bevat de bestaande Homey-app,
firmware en TFT plus de lokale desktopsoftware. Git, Python en Bun worden
niet gebundeld. De Studio ondersteunt begeleide firmware- en TFT-installatie; de Homey-app moet apart worden geïnstalleerd. De Windows-starter biedt ESPHome optioneel aan. Internet is nodig om afhankelijkheden
te installeren. De app-ID en appversie van upstream zijn bewust behouden.

## Bekende beperkingen

- Alleen de originele EU-variant valt binnen de scope.
- Werkelijke Homey Pro, Pro mini, Self-Hosted, apparaatmetadata en webview
  zijn nog niet fysiek gevalideerd. Geen compatibiliteitsbelofte.
- De compiler heeft een softwarematig geteste roundtrip; het nieuwe TFT
  is niet byte-identiek aan het origineel.
- Geen gemeten hardwareprestaties. De originele communicatie en
  gebeurtenisgestuurde Homey-abonnementen blijven leidend.
- Donker scherm op 0% en eerste aanraking moeten fysiek worden getest.
- Geen willekeurige nieuwe functionele schermen, sleepbare sliders,
  onbeheerde firmware/TFT-installatie of volledige automatische back-up.
- Projectwisseling gebruikt één actieve werkruimte per lokale server.
- Previewgegevens zijn fictief; de grafische voorbeeldmodus is geen
  live of pixel-exacte render. De opgeslagen nxwright-preview is apart.
- De Windows-starter is eerder door een gebruiker geprobeerd; de bijgewerkte Python 3.13-installatie en volledige installatieketen zijn nog niet bevestigd.
- Directe desktopafhankelijkheden zijn vastgelegd; geen volledig
  reproduceerbare lock van alle transitive afhankelijkheden en tools.

De automatische controles en fysieke teststatus staan los van elkaar.
De eerste fysieke test begint altijd met de originele implementatie,
dan de ongewijzigde compilatie en dan een kleine wijziging.
Zie [hardwarehandleiding](hardware-test-nl.md).

## Openstaande validatie

Geen echte ESPHome-compilatie, USB/OTA-flash, TFT-overdracht, mDNS-detectie of Homey-verbinding op fysieke hardware is bevestigd. Windows-installatie, schermreactiesnelheid en herstel moeten praktisch worden getest. De eerste test is beperkt tot één paneel; firmwareconfiguraties en unieke apparaatnamen per paneel worden nog niet automatisch beheerd. ESPHome en zijn transitive dependencies zijn niet volledig vastgezet.

## Credits

Gebaseerd op [Tim Broddins NSPanel for Homey](https://github.com/TimBroddin/be.titansofindustry.nspanel),
met behoud van de oorspronkelijke architectuur en GPL-3.0-licentie.
