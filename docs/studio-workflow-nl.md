# Studio: gebruiksvriendelijk werken

Na de eenmalige installatie uit [de designerhandleiding](../designer/README.md)
start je in Windows met `designer/start-windows.cmd`. De starter controleert
de bestaande Python-omgeving, meldt wanneer Bun ontbreekt en opent de lokale
Studio in de standaardbrowser. Sluit het servervenster wanneer je klaar bent.
De starter installeert niets en heeft geen verbinding met Homey nodig.

## Projecten en ontwerpen

De Studio toont bij wijzigingen boven het werkgebied de eerstvolgende stap.
**Tegel toepassen** en **Ruimte toepassen** verwerken de instellingen in het
huidige ontwerp. **Ontwerp opslaan** bewaart grafische wijzigingen. Bewaar
daarna via **Homey en projecten** een projectkopie of werk het geopende
project bij.
In **Homey en projecten** gebruik je bij voorkeur de rechtstreekse Homey-verbinding.
Open **Technische opties** alleen wanneer je de JSON wilt bekijken of een
losse ontwerp-ZIP zonder installatiecontrole nodig hebt. Voor installatie
gebruik je **Installeren**; de actuele catalogus en veiligheidscontroles
blijven daar verplicht.

Open **Homey en projecten**. De projectbalk toont het standaardontwerp en
lokaal opgeslagen projectkopieën. Gebruik **Opslaan als nieuw project** om
een nieuwe, onafhankelijke kopie te maken.
Grafische wijzigingen moeten eerst zijn opgeslagen en bindingsformulieren
moeten zijn toegepast. Kies daarna de kopie in de projectbalk en klik
**Open project**. Je hoeft de server niet opnieuw te starten.

Er is één actieve werkruimte per lokale server. Sluit andere editortabbladen
voordat je wisselt. De server maakt oude schrijfsessies ongeldig; herlaad een
oud tabblad voordat je verder werkt. Andere tabbladen kunnen nog oude inhoud
tonen. Projecten buiten de vaste projectmap van deze server zijn niet zichtbaar.
Gebruik daarvoor de bestaande werkruimteoptie bij het starten van de server.
In het standaardontwerp maakt **Opslaan als nieuw project** een onafhankelijke
kopie. In een geopend project werkt **Project bijwerken** het gevalideerde
manifest bij, na het opnieuw laden van de opgeslagen koppelingen. Een
revisiecontrole voorkomt dat een oudere sessie nieuwe instellingen overschrijft.
Grafische wijzigingen in een geopende werkruimte worden direct in de bron
opgeslagen zoals voorheen.

## Homey en bestanden

### Rechtstreeks ophalen

1. Maak in de Homey Web App onder **Instellingen → API-sleutels** een sleutel met de benodigde toegang tot de NSPanel-app.
2. Open **Homey en projecten** in Studio. Vul het lokale IPv4-adres (bijvoorbeeld 192.168.1.20) en de API-sleutel in. Klik **Verbinden met Homey**.
3. Kies je NSPanel en klik **Homey-gegevens ophalen**. Via **Gegevens vernieuwen** haal je een nieuwe momentopname van apparaten en Flows op, zonder het lokale ontwerp te vervangen. Niet-toegepaste formulieren moeten eerst worden verwerkt. Ongeldige koppelingen blokkeren vernieuwing.
4. De verbinding gebruikt de officiële Homey-HTTPS-hostnaam met het gekozen LAN-adres en controleert het certificaat. De sleutel blijft alleen in de actieve browsersessie en wordt niet opgeslagen in projecten of bestanden. Verbreek de verbinding als je klaar bent. Ook de installatiecontrole kan met **Haal actuele Homey-gegevens op** de benodigde verse catalogus ophalen. Met de bijgewerkte NSPanel-app kun je instellingen ook rechtstreeks publiceren; TFT-overdracht is beschikbaar via Installeren, met aparte bevestigingen en fysieke verificatie. Bij een verbindingsfout blijft het bestandspad beschikbaar.

### Instellingen publiceren

Pas gewijzigde tegels, ruimtes en schermbeveiliging eerst toe en bewaar eventuele grafische wijzigingen. Kies in **Homey en projecten** voor **Instellingen publiceren naar Homey**. Controleer het geselecteerde paneel en bevestig alleen als de fysieke basistests zijn afgerond en het passende TFT-bestand op het paneel staat.

Homey controleert de revisie van de volledige bestaande configuratie en valideert de koppelingen opnieuw. Alleen het ontwerpmanifest wordt vervangen; onderliggende tegels, agenda, fysieke knoppen en overige instellingen blijven behouden. Een gelijktijdige wijziging wordt geweigerd. Als het ontwerp intussen in Homey is aangepast, bewaar het lokale project en laad in een nieuwe sessie eerst het actuele ontwerp.

Voor wijzigingen aan de grafische indeling of het toevoegen/verwijderen van de klimaatuitbreiding gebruik je **Installeren**. Na de bevestigde TFT-overdracht kun je ook de gewijzigde klimaatvariant rechtstreeks publiceren. De bevestiging geldt voor het exacte ontwerp in dezelfde Studio-sessie.  Studio kan niet zelfstandig controleren welk TFT-bestand daadwerkelijk op het paneel staat. Publicatie bevestigt opslag in Homey, niet de werking op een fysiek paneel. De handmatige import blijft beschikbaar.

### Terugvalroute: handmatige uitwisseling (alleen indien nodig)

1. Open in Homey de NSPanel-instellingen en kies onder Sferen
   **Catalogus downloaden**. Deze bevat metadata en privé-ID's, geen
   live status of API-sleutels.
2. Open **Homey en projecten** en laad dit JSON-bestand met
   **Open Homey-catalogusbestand**. Bij een geopend project kies je vervolgens
   **Opgeslagen koppelingen laden**.
   De opgeslagen koppelingen worden opnieuw gevalideerd tegen die catalogus.
3. Zoek een apparaat op naam of ruimte. Selecteer een beschikbare apparaatfunctie.
   De bestaande manifestregels bepalen welke bediening mogelijk is.
4. Bewaar een nieuwe projectkopie, of kies **Homey-instellingen downloaden**.
   Kies dat bestand in Homey, klik **Ontwerp importeren** en controleer
   de acties. Klik daarna expliciet op Opslaan in Homey.

Kopiëren en plakken van JSON blijft als alternatief beschikbaar. Een demo
kan niet worden geëxporteerd of geïnstalleerd.

## Eerste configuratie

Gebruik **Aan de slag** voor de lokale controle, de keuze tussen Homey en demo,
en het starten met ontwerpen. **Paneel voorbereiden** begeleidt lokale firmwareconfiguratie, compilatie, USB/OTA en netwerkdetectie. **Installeren** opent de fysieke checklist en back-upcontrole. Zie [de installatiehulp](setup-assistant-nl.md).

## Schermbeveiliging

Selecteer Screensaver om klok, donker scherm, wachttijd en helderheid in het ontwerp te regelen. De bestaande Homey-instellingen kunnen worden behouden. Zie [schermbeveiliging](screensaver-nl.md). Bij alleen instellingen is manifestimport voldoende; grafische wijzigingen vereisen een passend TFT.

## Visueel ontwerpen

De Studio opent waar mogelijk in **Visueel ontwerpen**; als die editor niet kan
laden, opent de geavanceerde editor. De vaste schermnavigatie, zoekbare lagen
en **Voorbeeld** blijven beschikbaar. Rechts staan alleen instellingen voor
het gekozen scherm of de gekozen tegel. Zie [visuele workflow](studio-visual-nl.md).

## Installatie voorbereiden vanuit Studio

Sla grafische wijzigingen op en pas de koppelingen toe. Open **Installeren** en gebruik **Haal actuele Homey-gegevens op**. Volg **Volgende stap** voor de updatecontrole, eventuele TFT-overdracht en activering. Een handmatig catalogusbestand is alleen een terugvalroute.
Klik **Controleer en download installatie-ZIP**. De bestaande compiler
bouwt een verse bundel; de preflight controleert het paneel-ID, targets,
manifest, bestandschecksums en originele TFT-referentie. Het resultaat
bevat de bestanden uit [de installatiehandleiding](install-preflight-nl.md).
De desktopserver bewaart geen catalogus in een project. Onder **Controleren of een schermupdate nodig is** kun je de werkelijk geïnstalleerde TFT-back-up selecteren. Het installatiepakket en de Studio tonen vervolgens of alleen de instellingen, alleen het schermbestand, beide of niets verschillen. Zonder bekende back-up blijft de schermstatus onbekend. Zie [de gecontroleerde uploader](install-preflight-nl.md) voor de begeleide overdracht en eventuele terugvalroute.

De preflight bouwt de bestanden; de afzonderlijke bevestigde overdracht installeert het TFT.
De catalogusactualiteit, fysieke identiteit, geïnstalleerde firmware
en werkelijke hardwarewerking zijn niet door de tool bevestigd.
Maak eigen back-ups en voltooi de fysieke basistests voor installatie.
Er zijn geen firmwarewijzigingen, nieuwe schermen of nieuwe touchacties.

## Grenzen

Dit is een lokale editor met optionele Homey-API-verbinding en expliciet gestarte ESPHome- en TFT-installatie. De preview is geen live verbinding met het fysieke scherm.
Projectwisselen is bedoeld voor één actieve Studio-sessie. De gebruikte
Homey-webview en Windows-starter moeten nog op een echte Windows/Homey-
installatie worden gecontroleerd. De browserintegratietests gebruiken
Chromium en gesimuleerde Homey-catalogi, niet het fysieke NSPanel.
