# Meerdere thermostaten (ontwerpformaat v2)

Optionele uitbreiding voor één bestaand klimaatscherm met maximaal acht
thermostaten. Het startscherm behoudt de oorspronkelijke hoofdthermostaat.
De bestaande HMI/TFT-bestanden en ESPHome-firmware worden niet gewijzigd.

## Zonder hardware testen

Start de lokale designer volgens [de handleiding](../designer/README.md).
Open http://127.0.0.1:8765/runtime en klik Demo. Voeg onder Klimaat de
fictieve Adaptive Thermostat en Sonoff TRV toe. Pas de doeltemperatuur aan,
wissel van ruimte en controleer de afzonderlijke waarden. Een boolean
warmtevraagsignaal is optioneel. De simulator gebruikt uitsluitend
voorbeeldgegevens; de werkelijke capabilities van deze apps zijn niet bevestigd.

## Met Homey configureren

1. Test eerst het oorspronkelijke dashboard volgens
   [de hardwarehandleiding](hardware-test-nl.md). Installeer daarna de
   Homey-app van deze branch met de bestaande CLI-installatie.
2. Exporteer in Homey bij Sferen de ontwerpcatalogus. Laad die in de lokale
   runtime-editor. Voeg thermostaten toe, kies ruimtenamen en volgorde,
   en selecteer desgewenst een expliciet boolean warmtevraagsignaal.
3. De thermostaat moet standaard measure_temperature (number) en
   target_temperature (writable number) aanbieden. De runtime vereist ook
   actuele doelwaarden en geldige min/max/step metadata. Deze variant
   ondersteunt 0 tot 50 graden en stappen in tienden van een graad.
   Ontbrekende metadata blokkeert temperatuurbediening.
4. Genereer de optionele TFT-variant vanuit de bestaande workspace:

       .\.venv\Scripts\python.exe designer/build_rooms.py

   Uitvoer: .designer/rooms-build/nspanel_rooms.HMI en
   .designer/rooms-build/nspanel_rooms.tft. Het script bouwt vanuit een
   tijdelijke kopie, bewaart de originele component-ID's en voegt twee
   componenten toe. Het origineel en de workspace blijven intact.
5. Upload de variant via de hardwarehandleiding, met de Homey-app
   tijdelijk uitgeschakeld. Gebruik expliciet het nieuwe bestand:

       bun scripts/upload-tft.ts --panel <panel-ip> --file .designer/rooms-build/nspanel_rooms.tft

   Herstart daarna de bijgewerkte Homey-app.
6. Importeer het v2-ontwerp in Homey en klik Opslaan. Tik op de onderste
   kamerkaart om naar de volgende ruimte te gaan. De teller toont de
   positie. De plus/min-knoppen gebruiken de grenzen van de gekozen
   thermostaat. Een gemeten warmtevraagsignaal wordt alleen getoond als
   je daarvoor een passende boolean capability hebt geselecteerd.
   Anders is de status een indicatie op basis van het temperatuurverschil.

## Protocol en snelheid

De lokale plus/min-feedback en 700 ms debounce blijven behouden. Een
kamerwissel verstuurt een nog wachtende temperatuurwijziging met het oude
kamertoken, wist dat token en stopt de timer. De nieuwe ruimte wordt pas
bedienbaar na ontvangst van een nieuw token en geldige grenzen. Vertraagde
commando's met een ongeldig token worden geweigerd. Homey bewaart de
apparaat-ID bij het begin van de write; een late reactie wisselt de ruimte
niet. Herhaalde writes naar dezelfde thermostaat worden geweigerd zolang
een write loopt. Na reconnect kan het nodig zijn het klimaatscherm opnieuw
te openen. De softwaretest bewijst geen fysieke seriële eventvolgorde.

Het bestaande ESPHome-eventformaat blijft hetzelfde. Er worden drie nieuwe
climate-eventnamen gebruikt (rooms_ready, room_next, target_room) en een
token in de slotwaarde. De twee nieuwe Nextion-componenten heten zz_room
en next_room. De runtime stuurt de nieuwe eigenschap pas na de handshake.
Met een v2-ontwerp en het originele TFT wordt temperatuurbediening
geblokkeerd en verschijnt een TFT-waarschuwing.

## Terug naar origineel

Kies Origineel dashboard herstellen in Homey, klik Opslaan en herstel
desgewenst het oorspronkelijke TFT volgens de hardwarehandleiding.
Herstart de app na het vervangen van het TFT. Verwijder alle extra ruimtes
in de designer om weer een v1-manifest te exporteren. De oorspronkelijke
Homey-configuratie blijft bewaard.

## Grenzen

Dit is nog geen fysieke validatie. Controleer later de Nextion-touchzones,
eventtiming, caching, snelheidsdoelen, werkelijke Homey-capabilitymetadata
en bediening van de thermostaten. De optionele variant moet met de
bijbehorende Homey-app worden gebruikt. De grafische simulator is geen
exacte TFT-render. Een verwarmingsstatus is niet hetzelfde als een
gevalideerd signaal dat de cv-ketel werkelijk draait.
