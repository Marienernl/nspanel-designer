# Mijn NSPanel: vaste woningindeling (concept)

Status: eerste implementatiestap, nog geen flashbaar TFT of nieuwe live bediening.

## Openen
Op deze ontwikkelbranch opent `designer/start-windows.cmd` de vereenvoudigde conceptwerkruimte. De oorspronkelijke Studio is bereikbaar via de link bovenaan of `designer/start-windows.cmd --studio`. Op de gepubliceerde v0.3.0-alpha blijft de oorspronkelijke Studio het startpunt. Open eventueel http://127.0.0.1:8765/personal op de ontwikkelbranch.
De voorbeeldwaarden zijn fictief. De ontwerpinterface verstuurt geen commando's en slaat geen Homey-instellingen op.
Kies een scherm, verander achtergrond, tegelkleur, accent en afronding voor alle schermen of alleen het geselecteerde scherm. Bewaar een concept-JSON. Het JSON is geen ondersteund designmanifest of installatiebestand.
Optioneel: exporteer de bestaande Homey-catalogus en open deze in het concept voor een overzicht van mogelijke apparaten per scherm.

In Homey verschijnt **Mijn paneel (concept)** bij de bestaande paneelinstellingen. De thermostaat- en centrale muziekkeuze wijzigen de bestaande configuratie pas na Opslaan. Andere kandidaten worden uitsluitend getoond. De oude tabs blijven voor de herstelbare alpha beschikbaar.

## Hardware en protocol
Het 480 × 320 ontwerp houdt de rechter 26 pixels vrij (zichtbaar gebied 0..453). Gebruik bij uitwerking de bestaande transportarchitectuur, app-ID en renderer. Het concept introduceert geen nieuwe Homey-acties of firmware.
De oorspronkelijke pagina's zijn home (1), moods (2), climate (3), calendar, notification, screensaver, media en timer. Bestaande climate target- en room-componenten en de media-pagina kunnen worden hergebruikt. Een nieuwe navigatiestructuur, selecteerbare zone- en rolluiklijsten, detailpagina's en herbruikbare lichtpagina's vereisen een gecompileerde, gematchte TFT/runtime-variant; een grafische kaart alleen is niet voldoende.
Geen onbedoelde actie bij schermwisseling of ontwaken; geen warmteclaim op basis van alleen setpoint; geen rolluikpositie zonder terugmelding.
Behoud de oorspronkelijke pagina's voor legacy en rollback totdat de firmware- en TFT-variant bewezen is.

## Eerste fysieke test
Gebruik eerst de gepubliceerde v0.3.0-alpha en de bestaande **Paneel voorbereiden**-assistent. Deze kan firmware configureren, bouwen en begeleid installeren via ESPHome; bevestig de fysieke veiligheid en het herstelpad. Installeer de Homey-app met de bestaande instructies en koppel het paneel. Gebruik daarna de bestaande TFT-installatiecontrole. Zie [hardwaretest](hardware-test-nl.md).
Er is nog geen bewezen one-click-installatie vanuit een ongeopend paneel. Geen automatische flash vanaf het concept.

## Nog nodig voor de woningversie
- Homey als enige bron van live status, device IDs en acties, inclusief betrouwbare capability-metadata en zone-ID's.
- Native TFT-pagina's en touch-protocol met passende runtime handlers; selectie per zone/apparaat, geen stale actions na paginaovergang.
- Stijl-export koppelen aan daadwerkelijk artwork, componentgeometrie, touchzones en bundle-validatie.
- MHI: officiële Smart M-Air fabrikant-app is niet vanzelf een Homey-koppeling. De Homey Store toont een MHI infrarood-app; een lokale Airco Bridge vereist aparte installatie. Geen nieuwe MHI-client. Kies pas na verificatie van de bedoelde officiële Homey-integratie en echte capabilities.
- Spotify via bestaande Homey media-koppeling en Somfy via de gebruikte Homey-integratie; exacte functies en stand terugmelding testen.
- Live hardware, Windows, Homey, roundtrip, veilige hersteltest en CI/review. PR38 blijft buiten scope.
