# Ontwerpbundel (offline, versie 1)

De designer bouwt een ZIP met precies drie bestanden:

- `manifest.json`: het bestaande Homey Design Manifest v1, v2 of v3.
- `display.tft`: vers gecompileerd TFT voor de opgeslagen werkruimte. Manifest v1 kiest de standaardvariant, v2 de kameruitbreiding. Bij v3 bepaalt de aanwezigheid van climate de TFT-variant.
- `bundle.json`: formaat, bundelversie, template, variant, bronfingerprint, hash van het referentie-TFT, SHA-256 en grootte van beide payloads.

Open de bestaande editor, sla de grafische wijzigingen op, ga naar /runtime,
laad de echte Homey-ontwerpcatalogus en configureer het ontwerp.
Kies **Bouw ontwerp-ZIP**. Demo's kunnen niet worden geëxporteerd.
De compilatie is expliciet en kost tijd op de ontwikkelcomputer; er is geen extra
verkeer of verwerking op Homey of NSPanel. Bun of Node.js is nodig voor de gedeelde
manifestvalidator, naast de bestaande Python/nxwright-installatie.

Via de terminal, met de bestaande virtuele Python-omgeving:

```powershell
.\.venv\Scripts\python.exe designer/design_bundle.py build manifest.json mijn-ontwerp.zip
.\.venv\Scripts\python.exe designer/design_bundle.py inspect mijn-ontwerp.zip
```

Gebruik bij een andere designerwerkruimte de optie `--work` met dezelfde map
als de editor. Het bestaande JSON-exportpad blijft intact. De ZIP bouwt vanuit
een tijdelijke kopie, controleert de bron opnieuw en hergebruikt geen oude TFT.
Een mislukte of verouderde build publiceert geen nieuwe bundel. De originele
HMI/TFT en de opgeslagen bron worden niet overschreven.

Inspectie leest uitsluitend drie toegestane bestanden binnen vaste groottelimieten,
weigert extra of dubbele paden, links en versleutelde leden en controleert het
manifest met dezelfde validator als Homey. Er wordt niets uitgepakt of uitgevoerd.
Checksums bewijzen samenhang van de bestanden, niet de herkomst, authenticiteit,
of dat een willekeurig extern TFT werkelijk het aangegeven type is. Accepteer
alleen een zelfgebouwde of vertrouwde bundel. Het manifest bevat apparaat- en
Flow-ID's en labels; deel dit niet openbaar. De catalogus, tokens en credentials
worden niet als afzonderlijke bestanden opgenomen.

**Nog geen installer:** de Homey-app importeert nog steeds het bestaande
manifest-JSON. Het TFT moet later apart via de bestaande procedure worden
geïnstalleerd. ZIP-inspectie schrijft niets naar Homey of naar het paneel en
bevestigt geen fysieke installatie. Geen automatische flash, rollback of
nieuwe firmware. Bewaar de originele bestanden en volg eerst de fysieke
baseline-test uit [hardware-test-nl.md](hardware-test-nl.md).
