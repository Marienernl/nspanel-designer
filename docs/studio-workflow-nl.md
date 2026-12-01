# Studio: gebruiksvriendelijk werken

Na de eenmalige installatie uit [de designerhandleiding](../designer/README.md)
start je in Windows met `designer/start-windows.cmd`. De starter controleert
de bestaande Python-omgeving, meldt wanneer Bun ontbreekt en opent de lokale
Studio in de standaardbrowser. Sluit het servervenster wanneer je klaar bent.
De starter installeert niets en heeft geen verbinding met Homey nodig.

## Projecten en ontwerpen

De projectbalk toont de basiswerkruimte en lokaal opgeslagen projectkopieën.
Gebruik **Bewaar projectkopie** om een nieuwe, onafhankelijke kopie te maken.
Grafische wijzigingen moeten eerst zijn opgeslagen en bindingsformulieren
moeten zijn toegepast. Kies daarna de kopie in de projectbalk en klik
**Open project**. Je hoeft de server niet opnieuw te starten.

Er is één actieve werkruimte per lokale server. Sluit andere editortabbladen
voordat je wisselt. De server maakt oude schrijfsessies ongeldig; herlaad een
oud tabblad voordat je verder werkt. Andere tabbladen kunnen nog oude inhoud
tonen. Projecten buiten de vaste projectmap van deze server zijn niet zichtbaar.
Gebruik daarvoor de bestaande werkruimteoptie bij het starten van de server.
Opslaan blijft een nieuwe projectkopie maken, niet het overschrijven van een
eerder manifest. Grafische wijzigingen in een geopende werkruimte worden wel
direct in de bron opgeslagen zoals voorheen.

## Homey en bestanden

1. Open in Homey de NSPanel-instellingen en kies onder Sferen
   **Catalogus downloaden**. Deze bevat metadata en privé-ID's, geen
   live status of API-sleutels.
2. Open dit JSON-bestand in Studio met **Open Homey-catalogusbestand**.
   Bij een geopend project kies je vervolgens **Laad projectkoppelingen**.
   De opgeslagen koppelingen worden opnieuw gevalideerd tegen die catalogus.
3. Zoek een apparaat op naam of ruimte. Selecteer een beschikbare capability.
   De bestaande manifestregels bepalen welke bediening mogelijk is.
4. Bewaar een projectkopie, of exporteer en download het manifest als JSON.
   Kies dat bestand in Homey, klik **Ontwerp importeren** en controleer
   de acties. Klik daarna expliciet op Opslaan in Homey.

Kopiëren en plakken van JSON blijft als alternatief beschikbaar. Een demo
kan niet worden geëxporteerd of geïnstalleerd.

## Eerste configuratie

Gebruik Installatiehulp voor de lokale vereisten, catalogusimport, projectkopie, fysieke checklist en herstelvoorbereiding. Zie [installatiehulp](setup-assistant-nl.md).

## Schermbeveiliging

Selecteer Screensaver om klok, donker scherm, wachttijd en helderheid in het ontwerp te regelen. De bestaande Homey-instellingen kunnen worden behouden. Zie [schermbeveiliging](screensaver-nl.md). Bij alleen instellingen is manifestimport voldoende; grafische wijzigingen vereisen een passend TFT.

## Visueel ontwerpen

De Studio heeft een vaste schermnavigatie, zoekbare lagen, componentkeuzekaarten en een voorbeeldmodus die niets opslaat. Zie [visuele workflow](studio-visual-nl.md).

## Installatie voorbereiden vanuit Studio

Sla de grafische wijzigingen op en pas de koppelingen toe. Download een
nieuwe catalogus in Homey en kies die onder **Installatie voorbereiden**.
Klik **Controleer en download installatie-ZIP**. De bestaande compiler
bouwt een verse bundel; de preflight controleert het paneel-ID, targets,
manifest, bestandschecksums en originele TFT-referentie. Het resultaat
bevat de bestanden uit [de installatiehandleiding](install-preflight-nl.md).
De desktopserver bewaart geen catalogus in een project.

Dit is een grafische voorbereiding, geen automatische installatie.
De catalogusactualiteit, fysieke identiteit, geïnstalleerde firmware
en werkelijke hardwarewerking zijn niet door de tool bevestigd.
Maak eigen back-ups en voltooi de fysieke basistests voor installatie.
Er zijn geen firmwarewijzigingen, nieuwe schermen of nieuwe touchacties.

## Grenzen

Dit is een lokale editor, geen live Homey- of hardwareverbinding.
Projectwisselen is bedoeld voor één actieve Studio-sessie. De gebruikte
Homey-webview en Windows-starter moeten nog op een echte Windows/Homey-
installatie worden gecontroleerd. De browserintegratietests gebruiken
Chromium en gesimuleerde Homey-catalogi, niet het fysieke NSPanel.
