# Lokale projectkopieën

Open Studio via http://127.0.0.1:8765/studio. Laad de actuele ontwerpcatalogus
van jouw Homey, pas je koppelingen toe en sla grafische wijzigingen op.
Klik rechts op **Bewaar projectkopie**.

De designer maakt een nieuwe map onder `.designer/projects/` (of onder de
actieve werkruimte), met een unieke naam. De map bevat:

- `source/`: kopie van de bewerkbare Nextion-bron;
- `artwork/`: de opgeslagen ontwerplagen, als die aanwezig zijn;
- `project-manifest.json`: de gevalideerde Homey-koppelingen en ontwerpnaam;
- `project.json`: versie en fingerprints van de momentopname.

De originele werkruimte en eerdere kopieën blijven ongewijzigd. Geen
Homey-catalogus, live apparaatstatus, tokens, credentials of oude builds
worden als projectbestand meegenomen. De manifest-ID's en labels blijven
privégegevens; deel de kopie niet openbaar. De gebruiker is verantwoordelijk
voor eventuele privétekst in het eigen grafische ontwerp.

## Heropenen

Stop de bestaande lokale server. Start de designer vanuit de repository
opnieuw met het pad dat bij het opslaan is getoond:

```powershell
.\.venv\Scripts\python.exe designer/server.py --work ".designer/projects/project-<id>"
```

Open Studio opnieuw, importeer een actuele Homey-ontwerpcatalogus voor hetzelfde
paneel en kies **Laad projectkoppelingen**. Het opgeslagen manifest wordt
gecontroleerd tegen de geladen catalogus en weigert een ander paneel, ontbrekende
apparaten of ongeschikte capabilities. Het project kan daarna worden bewerkt,
opnieuw gekopieerd of geëxporteerd naar de bestaande ontwerp-ZIP.
De manifestchecksum wordt gecontroleerd bij heropenen. De grafische bron
mag na de momentopname worden bewerkt; de oorspronkelijke fingerprints zijn
daarom geen verplichte actuele bronhash.

Dit is een eerste projectbeheerfunctie: er is nog geen projectbrowser met
in-place wisselen, automatische live catalogus, herbinding naar een ander
paneel of installatie. Geen nieuwe Homey-intelligentie of firmware.
