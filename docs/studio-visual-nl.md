# Studio: visuele afwerking

De Studio heeft een gedeelde donkere desktopstijl, een vaste schermnavigatie
met iconen, compacte werkbalken en een statusbalk voor grafische wijzigingen,
Homey-koppelingen en actieve projecten. Bij een smalle browser worden de
panelen onder elkaar geplaatst. De originele zelfstandige editors blijven
beschikbaar.

## Ontwerpen

- Kies links een bestaand scherm. De oorspronkelijke schermnamen en
  component-ID's blijven ongewijzigd.
- **Visueel ontwerpen** opent standaard wanneer de benodigde onderdelen
  beschikbaar zijn. Het opstartscherm blijft een beschermd voorbeeld binnen dezelfde editor. Alleen voor diagnose open je **Technische editoropties** en **Nextion-broneditor**; losse Nextion-posities aanpassen kan de grafische achtergrond en bediening uit elkaar laten lopen.
- Zoek in de component- of lagenlijst op naam, type of label.
- Voeg een decoratieve kaart of een statisch label toe. Selecteer een eigen onderdeel om in de werkbalk **Dupliceren** of **Verwijderen** te gebruiken. Delete verwijdert de selectie wanneer je niet in een invoerveld typt; Ongedaan herstelt de wijziging. Oorspronkelijke functionele onderdelen zijn beschermd.
- Gebruik **Apparaat koppelen** om de bestaande Sferen-tegel in de
  instellingen te openen.
- De grafische statusbalk toont laden, bezig, opgeslagen of wijzigingen.
  De Homey-status toont catalogus, demo, niet-toegepaste instellingen of
  gewijzigde ontwerpgegevens. Opslag van het grafische ontwerp is iets
  anders dan bewaren van de Homey-configuratie.

## Homey-componentenbibliotheek

Bij Sferen toont de inspector keuzekaarten voor Actuele waarde, Schakelaar,
Flow, Apparaatfunctie en Vaste tekst. Dit zijn formulierpresets voor de bestaande
acht tegels, geen nieuwe Nextion-objecten. Kies vervolgens het echte
apparaat en de beschikbare apparaatfunctie. De bestaande validatie blijft
verplicht en **Tegel toepassen** legt de koppeling in het huidige ontwerp vast.
De meestgebruikte velden staan direct in beeld. Open **Extra instellingen**
voor een optioneel icoon, eenheid, decimalen en schaal. Bij een tegel met
aangepaste waarden staat dit onderdeel automatisch open.

De icoonkiezer laadt bij openen de bestaande Homey-glyphlijst en het
meegeleverde Homey-lettertype. Zoek op de oorspronkelijke icoonsleutel.
Er worden maximaal 32 resultaten tegelijk getoond. De keuze gebruikt
de oorspronkelijke glyph, niet een nieuw iconenbestand op het NSPanel.
De previews zijn benaderingen van het bestaande scherm, geen exacte
weergave van de live Homey-status.

## Voorbeeldmodus

Klik **Voorbeeld** om de grafische weergave te vergroten. De
Homey-inspector, lagenlijst, touchzones, selectiehandvatten, raster en
EU-hulplijn verdwijnen. De achtergrond wordt door de bestaande renderer uit het actuele ontwerp opgebouwd, ook met niet-opgeslagen wijzigingen. De gesimuleerde Homey-waarden blijven daarboven zichtbaar. Tijdens het renderen zie je direct het conceptvoorbeeld. Het canvas
is niet interactief en de voorbeeldmodus slaat niets op, ook niet
wanneer een ontwerp nog gewijzigde grafische eigenschappen bevat.
Klik **Terug naar ontwerpen** of druk Escape in de Studio om verder te werken.
De selectie en niet-opgeslagen wijzigingen blijven behouden.
Schermwisselen blijft geblokkeerd zolang er niet-opgeslagen of
niet-toegepaste wijzigingen zijn. De bestaande Echte preview in de lageneditor blijft beschikbaar als technische controle van het opgeslagen nxwright-resultaat. Bij opslaan genereert Studio de benodigde normale, actieve en verborgen schermbeelden en verplaatst de gekoppelde Nextion-velden en touchzones. Je hoeft geen presetafbeeldingen te kiezen. De gerenderde achtergrond met voorbeeldwaarden is geen bewijs van een fysiek werkend TFT.

## Grenzen

Deze verbetering betreft de lokale editor en renderer. Geen wijzigingen aan het manifest, Homey-runtime, originele firmware, TFT-bron, timer of netwerkprotocol. Er zijn geen
nieuwe aanraakfuncties, geen willekeurige schermen en geen sleepbare sliders
toegevoegd. De Studio-browserworkflow controleert de nieuwe navigatie,
componentkeuze, iconen, niet-muterende preview en smalle vensterbreedte.
De CI-workflow bewaart screenshots van de echte Studio en voorbeeldmodus.
Een fysieke test blijft noodzakelijk; de browserpreview bewijst geen
hardwarecompatibiliteit of paneelprestaties.
