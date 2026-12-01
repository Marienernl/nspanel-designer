# Installatie voorbereiden (offline preflight)

De designer installeert nog niets automatisch. Deze stap gebruikt de bestaande
ontwerp-ZIP en een **zojuist uit Homey geëxporteerde** ontwerpcatalogus. De
catalogus is een momentopname; de tool kan de actualiteit ervan, de identiteit
van het fysieke paneel of de geïnstalleerde firmware/app niet verifiëren.

## 1. Voorbereiden

- Gebruik de originele Sonoff NSPanel EU en de bestaande Homey-integratie.
- Volg eerst test A, B en C uit [de hardwarehandleiding](hardware-test-nl.md).
- Bewaar het werkelijk geïnstalleerde TFT, de volledige Homey-configuratie
  en firmwareconfiguratie afzonderlijk. Een manifest alleen is geen volledige
  configuratieback-up.
- Exporteer in Homey een nieuwe ontwerpcatalogus voor het bedoelde paneel.
  Sla de JSON lokaal op als catalog.json.
- Sla de vertrouwde, zelfgebouwde ontwerp-ZIP op als design.zip.

Vanuit de repository, in PowerShell met de bestaande virtuele omgeving:

```powershell
.\.venv\Scripts\python.exe designer/install_preflight.py design.zip catalog.json .designer/install-01
```

De uitvoermap moet nieuw zijn; de bovenliggende map moet al bestaan.
De opdracht weigert afwijkende panel-ID's, ontbrekende targets, ongeldige
capability-acties, corrupte bundels en een afwijkende originele TFT-hash.
Het is geen live controle. Homey valideert de import opnieuw bij opslaan.

## 2. Controleer de bestanden

| Bestand | Doel |
| --- | --- |
| display.tft | Gecontroleerde bundelpayload |
| manifest.json | Bijbehorende Homey-configuratie voor het ontwerp |
| reference-original.tft | Originele TFT-referentie uit deze repository |
| previous-manifest.json | Vorig ontwerp uit de catalogus, indien aanwezig |
| preflight.json | Controleverslag, hashes en waarschuwingen |

Het verslag noemt de tegels waarop een bestaande configuratie tijdelijk door
het nieuwe ontwerp wordt overdekt (occupied), de bestaande ontwerptegels die
opnieuw worden ingesteld (replacedDesignSlots), en de tegels waarop de
onderliggende configuratie weer zichtbaar wordt (restoredLegacySlots).
De onderliggende Homey-configuratie wordt niet door de preflight gewijzigd.
De referentie-TFT is **niet noodzakelijk** het bestand dat nu op het paneel
staat. Checksums bewijzen bestandintegriteit, niet authenticiteit of werkelijke
hardwarecompatibiliteit.

## 3. Pas na geslaagde fysieke basistests installeren

Gebruik de bestaande handmatige TFT-upload uit de hardwarehandleiding en
het bestaande Homey-manifestimportscherm. Controleer dat de firmware en Homey-app
de gekozen manifestversie ondersteunen. Schakel de Homey-app uit tijdens de TFT-
upload en volg de bestaande herstelprocedure bij fouten. Activeer het nieuwe
manifest pas nadat het juiste TFT aantoonbaar werkt. Controleer de bediening met
onschadelijke testapparaten. Bij herstel: gebruik de eigen back-up van het
vorige TFT en de vorige Homey-configuratie.

Geen automatische flash, geen netwerkverkeer, geen API-sleutel of wachtwoord
nodig voor deze preflight. De [installatiehulp](setup-assistant-nl.md) begeleidt deze voorbereiding, maar verifieert geen fysieke resultaten en installeert niets.
Bewaar de bestanden privé: manifests en rapport bevatten apparaat- en panel-ID's.
