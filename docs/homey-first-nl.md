# Homey-first ontwerpprincipes

NSPanel Designer is een visuele schil voor Homey. De Homey-app is een generieke
adapter voor de bestaande Homey-apparaten, capabilities en Flows; het paneel
is geen extra automatiseringsplatform.

## Technische afspraken

- Homey blijft de bron van waarheid voor waarden, apparaatstatus, limieten,
  thermostaatregeling, Zigbee, automatiseringen en Flow-uitvoering.
- Gebruik Homey's bestaande API en capability subscriptions. Geen eigen
  polling, apparaatprotocollen, merkdrivers, schedules, PID-regelaar of
  Flow-engine toevoegen aan de designer of firmware.
- Gebruik capability-ID en metadata, niet de merknaam of een aangenomen
  apparaatklasse. Ook custom capabilities en subcapabilities zijn mogelijk
  als het bestaande displaycontract hun type ondersteunt.
- Een uitleesbare waarde vereist een ondersteund primitief type en mag
  niet expliciet `getable: false` zijn. Een toggle vereist daarnaast
  `setable: true`, een boolean `onoff` en een bekende actuele toestand.
  Afwezig `getable` blijft ondersteund voor oudere catalogi.
- Niet-uitleesbare capabilities zijn geen gewone switches of sensoren.
  Manifest v3 ondersteunt expliciet gevalideerde stateless Homey-knoppen.
  Gebruik een Flow voor overige niet-ondersteunde acties.
- Een schrijfbare numerieke capability is niet automatisch een veilige
  slider. Gebruik Homey-grenzen, stapgrootte en overige toepasselijke
  metadata; verzin geen apparaatlimieten. Enum-keuzes moeten uiteindelijk
  de exacte door Homey aangeboden IDs gebruiken. Geen willekeurige scripts.
- Homey voert acties uit. Lokale touchfeedback is alleen presentatie;
  geen optimistische waarde als bevestigde apparaatstatus behandelen.
- Wijzig firmware of Nextion-events uitsluitend wanneer een nieuwe
  visuele bediening dat vereist. Houd de bestaande vaste schermen, IDs,
  statische achtergronden, lokale feedback en bounded update-queue in stand.
- De lokale simulator gebruikt fictieve waarden, geen echte acties.
  Geen live Homey-data, tokens of volledige catalogi in projectkopieën.

Referentie: [Homey Apps SDK: capabilities](https://apps.developer.homey.app/the-basics/devices/capabilities)
en [Homey Web API](https://api.developer.homey.app/).

## Huidige ondersteuning en vervolgstappen

| Homey-functie | Huidig ontwerpcontract |
| --- | --- |
| Numerieke sensor / tekst / boolean / enum | Read-only via bestaande Sferen-posities; enum toont de waarde-ID |
| Stateful onoff | Toggle via bestaande Sferen-posities |
| Normal / Advanced Flow | Expliciete Flow-knop |
| Thermostaat | Standaard measure_temperature en target_temperature, optioneel maximaal acht ruimtes; Homey regelt de warmte |
| Dimmer | Read-only of vaste waarde via v3; sleepbare slider nog niet beschikbaar |
| Andere schrijfbare getallen, enum-pickers, stateless knoppen | V3 ondersteunt vaste waarden, gekozen enum-ID's en stateless boolean-knoppen op bestaande tegels |
| Media en timer | Bestaande upstream-bediening; geen nieuwe generieke componenten |

Manifest v3 breidt de acties uit zonder het eventprotocol te wijzigen. V1/v2 blijven ondersteund. Nieuwe imports worden gecontroleerd met de geëxporteerde capability-
metadata en bij een gewijzigde configuratie controleert Homey de actuele
targets opnieuw. Bestaande opgeslagen configuraties worden niet automatisch
gemigreerd of per touch opnieuw op metadata bevraagd. Ontbrekende metadata
of wijzigingen in een echte app moeten tijdens hardwarevalidatie worden getest.

Zie [generieke bediening](generic-controls-nl.md). Volgende uitbreiding: installatie voorbereiden en fysieke baseline valideren voordat nieuwe touchinteracties worden toegevoegd.
