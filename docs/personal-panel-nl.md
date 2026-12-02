# Mijn NSPanel: vaste woninginterface

Status: software-geteste ontwikkelvariant. De Homey-runtime, echte HMI/TFT-build en vaste schermnavigatie zijn geïmplementeerd. Een fysiek NSPanel, echte Homey-apparaten, Windows-installatie en herstelroute moeten nog worden getest.

![Overzicht van de vaste NSPanel-schermen](mockups/personal-panel-overview.png)

## Schermen

- **Screensaver**: de bestaande klok met datum, of een donker scherm via de bestaande screensaverinstellingen.
- **Woonkamer**: centrale woningthermostaat met gemeten en ingestelde temperatuur. Onderaan staan vaste knoppen voor Klimaat, Licht, Rolluiken en Muziek.
- **Klimaat**: Sonoff TRV-radiatorknoppen, andere thermostaten en airco's staan samen in één lijst, geordend op Homey-ruimte. De kaart vermeldt altijd of het om een radiator of airco gaat.
- **Verlichting**: geselecteerde lampen en lichtgroepen, met aan/uit en dimmen wanneer de Homey-capabilities dit ondersteunen. Apparaten in de gekozen woonkamerzone staan vooraan.
- **Rolluiken**: geselecteerde Somfy TaHoma-rolluiken of andere compatibele Homey-rolluiken. De runtime gebruikt `windowcoverings_state` en ondersteunt als alternatief een schrijfbare `windowcoverings_set`-positie.
- **Muziek**: de bestaande Homey-mediapagina en geselecteerde centrale speler, waaronder Spotify via een compatibele Homey-mediaspeler.

De persoonlijke TFT gebruikt de bestaande pagina-ID's. `moods` is intern de lichtpagina en `calendar` de rolluikpagina. De oorspronkelijke HMI, firmware en herstel-TFT worden niet overschreven.

## Oranje bij actieve verwarming

Kies in Homey onder **Mijn paneel > Verwarming actief** een expliciet leesbaar boolean-signaal, bijvoorbeeld de warmtevraag van de ketel of een passend virtueel apparaat. Alleen de waarde `true` maakt het volledige hoofdscherm oranje. De runtime leidt actieve verwarming niet af uit het temperatuurverschil of de ingestelde temperatuur.

Zonder gekozen of beschikbaar signaal blijft het normale donkere scherm zichtbaar. Dit voorkomt dat de interface ten onrechte verwarming toont terwijl alleen een hogere doeltemperatuur is ingesteld.

## Homey-configuratie

De configuratie wordt per NSPanel opgeslagen:

1. Kies de centrale woningthermostaat en het verwarmingssignaal.
2. Kies de Homey-zone die als woonkamer geldt.
3. Selecteer thermostaten en Sonoff TRV's onder Klimaat.
4. Selecteer de Mitsubishi Heavy Industries-airco's onder Klimaat > airco's. De koppeling is capability-gestuurd en gebruikt alleen functies die het gekozen Homey-apparaat werkelijk aanbiedt.
5. Selecteer lampen, lichtgroepen en Somfy TaHoma-rolluiken.
6. Kies één centrale mediaspeler.

Nieuwe keuzes worden tegen actuele Homey-metadata gecontroleerd. Verwijderde of tijdelijk onbereikbare bestaande apparaten worden niet stilzwijgend aan een ander apparaat gekoppeld.

## Veiligheid van bediening

Elke pagina gebruikt een wisselende sessietoken. Een aanraking van een vorig scherm of een oude configuratie kan daardoor geen ander apparaat bedienen. Numerieke waarden worden gecontroleerd op minimum, maximum en stapgrootte. Enumcommando's worden alleen verstuurd wanneer het apparaat die exacte waarde aanbiedt.

Rolluikpositie wordt alleen getoond wanneer Homey een actuele waarde teruggeeft. Het scherm claimt geen bekende positie op basis van alleen een eerder verstuurd commando.

## Bouwen en testen

Na de lokale software-installatie:

```text
.venv\Scripts\python.exe designer\build_personal_home.py
```

Uitvoer staat in `.designer/personal-home-build/` en bevat:

- `nspanel_personal_home.HMI`
- `nspanel_personal_home.tft`
- SHA256-manifest met variant `personal-home-v2`
- mockups van alle vaste schermen

De builder compileert de echte HMI en TFT en verandert de bronbestanden niet. De variant is nog niet opgenomen in de normale Studio-installatiebundel. Installeer hem pas na de bestaande A/B/C-baseline, een fysieke veiligheidscontrole en een getest herstelpad.

## Nog fysiek controleren

- Eerste flash, koppeling en herstel op een echt Sonoff NSPanel EU.
- Aanraakzones, leesbaarheid en snelheid van alle vaste pagina's.
- Oranje achtergrond, tekstcrops en terugschakelen wanneer de warmtevraag stopt.
- Werkelijke capabilities van de gekozen Sonoff TRV's, MHI-app en Somfy TaHoma-apparaten.
- Screensaver op 0% helderheid en betrouwbaar ontwaken bij de eerste aanraking.
- Installatie en update op Windows zonder ontwikkelcommando's.
