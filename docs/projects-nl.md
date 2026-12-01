# Lokale projectkopieën

Open Studio via http://127.0.0.1:8765/studio. Kies **Homey en projecten**,
laad de actuele ontwerpcatalogus van jouw Homey, pas je koppelingen toe en
sla grafische wijzigingen op. Kies **Opslaan als nieuw project**.

De designer maakt een nieuwe map onder `.designer/projects/` (of onder de
actieve werkruimte), met een unieke naam. De map bevat:

- `source/`: kopie van de bewerkbare Nextion-bron;
- `artwork/`: de opgeslagen ontwerplagen, als die aanwezig zijn;
- `project-manifest.json`: de gevalideerde Homey-koppelingen en ontwerpnaam;
- `project.json`: versie en fingerprints van de momentopname.

De originele werkruimte en eerdere kopieën blijven ongewijzigd. Een geopend
project kun je na **Opgeslagen koppelingen laden** met **Project bijwerken**
opnieuw bewaren. Dit maakt geen nieuwe projectmap. De designer bewaart het
nieuwe manifest apart en schakelt de projectmetadata pas na een volledige
schrijfhandeling om. Een oudere editorsessie wordt met een revisiecontrole
geweigerd; laad dan de koppelingen opnieuw. Oudere manifestbestanden blijven
in de projectmap voor herstel beschikbaar.

Geen
Homey-catalogus, live apparaatstatus, tokens, credentials of oude builds
worden als projectbestand meegenomen. De manifest-ID's en labels blijven
privégegevens; deel de kopie niet openbaar. De gebruiker is verantwoordelijk
voor eventuele privétekst in het eigen grafische ontwerp.

## Heropenen

Kies de kopie in de projectkiezer onder **Homey en projecten** en klik
**Open project**. Dit wisselt de werkruimte voor de hele lokale server en
maakt oude schrijfsessies ongeldig. Sluit daarom andere editortabbladen.

Je kunt een kopie ook rechtstreeks openen door de server met het opgeslagen
pad te starten:

```powershell
.\.venv\Scripts\python.exe designer/server.py --work ".designer/projects/project-<id>"
```

Open Studio opnieuw, importeer een actuele Homey-ontwerpcatalogus voor hetzelfde
paneel en kies **Opgeslagen koppelingen laden**. Het opgeslagen manifest wordt
gecontroleerd tegen de geladen catalogus en weigert een ander paneel, ontbrekende
apparaten of ongeschikte capabilities. Het project kan daarna worden bewerkt,
opnieuw gekopieerd of geëxporteerd naar de bestaande ontwerp-ZIP.
De manifestchecksum wordt gecontroleerd bij heropenen. De grafische bron
mag na de momentopname worden bewerkt; de oorspronkelijke fingerprints zijn
daarom geen verplichte actuele bronhash.

Grafische wijzigingen worden al in de actieve projectbron opgeslagen en moeten
vóór **Project bijwerken** zijn afgerond. Er is nog geen automatische live
catalogus of herbinding naar een ander paneel. Geen
nieuwe Homey-intelligentie of firmware.
