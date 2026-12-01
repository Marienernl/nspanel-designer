# Schermbeveiliging in Studio (manifest v4)

Open Screensaver in de Studio. Gebruik de bestaande grafische editor om
de klokpagina te wijzigen. Het nieuwe instellingenpaneel bepaalt hoe de
schermbeveiliging zich gedraagt, met een afzonderlijke voorbeeldweergave.

| Keuze | Homey-instelling |
| --- | --- |
| Homey-instellingen behouden | Geen override in het ontwerp |
| Klok en datum | 1–240 minuten, helderheid 1–100% |
| Donker scherm | 1–240 minuten, helderheid 0% |
| Schermbeveiliging uitgeschakeld | 0 minuten |

Laad een actuele Homey-ontwerpcatalogus. Die bevat vanaf deze versie
ook de oorspronkelijke scherminstellingen, naast het optionele actieve
ontwerp. Oudere catalogi zonder screen zijn nog bruikbaar; de oorspronkelijke
instellingen zijn dan niet bekend in de Studio. Kies een instelling,
klik Schermbeveiliging toepassen en exporteer het manifest. Importeer
het in Homey en klik Opslaan. Voor uitsluitend deze instellingen hoeft
geen nieuw TFT te worden gebouwd of geüpload. Grafische wijzigingen
aan de klokpagina vereisen wel een nieuw TFT volgens de hardwarehandleiding.

Wanneer het ontwerp een override bevat, tonen de bestaande Screen-velden
in Homey de effectieve ontwerpwaarden. Wijzigingen daar worden opgeslagen
in het actieve ontwerp. De oorspronkelijke Homey-configuratie blijft
bewaard. Kies Homey-instellingen behouden in Studio en importeer het
aangepaste manifest om uitsluitend de schermoverride te verwijderen.
Origineel dashboard herstellen verwijdert het gehele ontwerp.

## Techniek en compatibiliteit

Manifest v4 bevat alleen de bestaande twee schermparameters:
screensaverMinutes (integer 0–240) en screensaverBrightness (integer 0–100).
Geen scripts, willekeurige Nextion-commando's, nieuwe timer of polling.
Manifest v1/v2/v3 blijven ondersteund. V4 kan samen met bestaande
thermostaten en capability-acties worden gebruikt. De TFT-variant
wordt nog steeds alleen door de klimaatuitbreiding bepaald.
De huidige Homey-app moet v4 ondersteunen.

Homey geeft de effectieve waarden via de bestaande ss_min en ss_dim door.
De oorspronkelijke Nextion-code schakelt na inactiviteit naar de
screensaver, past dim=ss_dim toe en verwerkt WAKE lokaal op de
touchzone. WAKE herstelt brightness en gaat naar home; zie
[tft/BUILD.md](../tft/BUILD.md#screensaver). Er is geen extra Homey-actie
nodig voor het aanraken van de screensaver. De wijziging geldt voor de
volgende screensaveractivatie. Tik indien nodig eerst terug naar home.

De voorbeeldweergave toont fictieve tijd en datum en benadert de helderheid.
0% is een verzoek aan de bestaande Nextion-code om de achtergrondverlichting
te dimmen; het schakelt niet het hele NSPanel uit. Of 0% fysiek volledig
donker is en de eerste aanraking betrouwbaar ontwaakt, is nog niet getest.
Ook de bestaande Homey Flow-kaart voor wakker maken is behouden.

## Fysiek testen

Test na de oorspronkelijke A/B/C-baseline met onschadelijke apparaten:
klok en datum, inactiviteit, 0% helderheid, eerste aanraking en terugkeer
naar home, uitschakelen van de screensaver en herstel van de onderliggende
instellingen. Herhaal met de lokale designer gesloten. Controleer ook
ontwaken bij tijdelijk onbeschikbare Homey-verbinding. Start niet met een
zwart scherm als herstel niet mogelijk is; begin met een zichtbare klok.
Geen automatische hardwarecompatibiliteitsclaim.
