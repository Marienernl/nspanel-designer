# Generieke Homey-bediening (manifest v3)

De bestaande acht Sferen-tegels kunnen een Homey-capability bedienen.
Dit is geen nieuwe pagina of firmwareprotocol. Homey voert de actie uit
via zijn bestaande API. De designer gebruikt uitsluitend de metadata van
Homey en de simulator stuurt niets naar een echt apparaat.

## Bediening

| Metadata | Tegelactie |
| --- | --- |
| Leesbare en schrijfbare boolean | Wissel de bevestigde status |
| Stateless schrijfbare boolean (knop) | Verstuur true bij aanraking |
| Leesbaar en schrijfbaar getal met expliciete min, max en step | Stel een vaste waarde in |
| Leesbare en schrijfbare enum met geldige values | Kies een bestaande waarde-ID |

In Studio of Ontwerp-runtime selecteer je **Homey-capability bedienen**,
daarna het apparaat, de capability en eventueel de vaste waarde. De
beschikbare opties komen uit de catalogus. Een dimwaarde van 0,5 betekent
50% als Homey een schaal van 0 tot 1 gebruikt. De displaybinding mag die
waarde als percentage weergeven.

De tegel kan bijvoorbeeld een vaste dimstand of een Homey-keuze aanbieden.
Een sleepbare slider, pop-up picker, kleurkiezer en volledig generieke
thermostaatbediening zijn niet inbegrepen. Gespecialiseerde componenten
zoals thermostaat en kleur blijven bij hun bestaande bediening of Homey.
Voor niet-ondersteunde acties blijft een expliciete Flow mogelijk.

## Veiligheid en snelheid

- Alleen de expliciet ondersteunde data-acties worden geaccepteerd.
- Geen scripts, willekeurige API-aanroepen of eigen apparaatdrivers.
- Numerieke limieten en stapgrootte, beschikbare enum-ID's en lees-/
  schrijfrechten worden gecontroleerd. Waarden binnen een uitgesloten
  vermogensbereik worden geweigerd in plaats van stil aangepast.
- De app controleert nieuwe imports tegen Homey en haalt de metadata
  van gebruikte actiedoelen op bij verbinding en configuratiewijzigingen.
  Geen extra periodieke polling en geen extra metadata-aanvraag per touch.
  Homey zelf blijft de uiteindelijke autoriteit bij het schrijven.
- De runtime luistert naar bestaande capability-updates; een stateless
  knop heeft geen aparte statusabonnement nodig. Actieve waarden zijn
  gebaseerd op bevestigde Homey-status. Dubbele gelijktijdige opdrachten
  aan hetzelfde doel worden binnen een runtime geweigerd.
- Apparaatmetadata kan veranderen terwijl een sessie actief is. Zonder
  herverbinding of configuratiewijziging kan de lokale metadata verouderd
  zijn. Homey kan de opdracht dan weigeren; er is geen fallback naar een
  andere capability of Flow.
- Een onbekende toggle-status of ontbrekende metadata blokkeert de actie.

## Compatibiliteit

Manifest v1/v2 blijven bruikbaar. V3 is alleen nodig als het ontwerp
generieke capability-acties bevat. Met klimaatuitbreiding gebruikt v3
de bestaande kamer-TFT; zonder klimaatuitbreiding de standaard-TFT.
Er is geen nieuwe TFT-variant nodig voor generieke acties op zich.
Gebruik wel een Homey-appversie die v3 ondersteunt.

De catalogus bevat capability-definities en opties, geen live waarden,
tokens of credentials. De echte Homey Web API en het fysieke NSPanel
moeten nog worden getest; incomplete metadata betekent dat sommige
standaard Homey-controls voorlopig niet geselecteerd kunnen worden.

Referentie: [Homey Apps SDK: capabilities en UI components](https://apps.developer.homey.app/the-basics/devices/capabilities).
