# Installeren vanuit Studio en herstellen

## 1. Begeleide installatie in Studio

Boven de installatieopties toont Studio de voortgang van vier stappen: actuele
Homey-gegevens ophalen, de benodigde update bepalen, het scherm installeren en
controleren, en de instellingen activeren. De knop **Volgende stap** verandert
mee met de actuele situatie. Als het TFT-bestand overeenkomt met de opgegeven
back-up, is een schermoverdracht niet nodig. Bij een onbekende back-up blijft de
schermstatus onbekend; Studio doet geen aannames over de fysieke installatie.

Een nieuwe grafische wijziging of een andere catalogus maakt een eerder
installatieplan ongeldig. Controleer het ontwerp dan opnieuw. Bij een geslaagde
overdracht controleer je eerst het echte scherm. Schakel daarna de Homey-app
weer in en vernieuw de Homey-gegevens voordat je instellingen publiceert.
Bij een wijziging van de klimaatvariant publiceert Studio rechtstreeks na de bevestigde overdracht van het passende TFT. Na een herstart van Studio of een externe TFT-installatie blijft handmatige import de terugvalroute; de bevestiging geldt alleen binnen dezelfde sessie en voor exact hetzelfde ontwerp.
Een gecontroleerd of overgeslagen scherm in deze wizard betekent niet dat
Studio de fysieke werking zelfstandig heeft geverifieerd.

## 2. TFT-overdracht vanuit Studio (experimenteel)

Na een gecontroleerde installatie-ZIP met een afwijkende TFT en een bevestigde
back-up verschijnt **Schermbestand installeren**. Gebruik het eerder gecontroleerde paneeladres uit Paneel voorbereiden of voer dit handmatig in. Vul ook het lokale IPv4-adres van de computer in. Bevestig de fysieke tests, de back-ups, het
uitschakelen van de NSPanel-app in Homey en de vereiste uptime. Herhaal het
paneeladres en start de overdracht.

Studio gebruikt de bestaande ESPHome-service en API-encryptiesleutel uit
`firmware/secrets.yaml`. Het bestand wordt via HTTP aangeboden op poort 8000,
gebonden aan het gekozen computeradres en alleen bereikbaar voor het
gekozen paneel. Sta lokale toegang toe in de firewall; gebruik geen
portforwarding. Houd Studio, de computer en het paneel ingeschakeld.

De voortgang toont de laatst opgevraagde bestandspositie, niet hoeveel bytes
fysiek op het scherm zijn geschreven. Een beëindigd uploadproces betekent
dat je het scherm en de ESPHome-logs moet controleren. Bevestig pas daarna
de fysieke schermcontrole. Bij een fout volg je de herstelhandleiding en
start je niet automatisch opnieuw. Het installeren van Homey-instellingen
blijft een aparte actie; de Homey-app moet eerst opnieuw worden ingeschakeld.
De experimentele Studio-uploader is nog niet fysiek getest.



## 3. Technische terugvalroute

De volgende instructies zijn alleen nodig voor offline gebruik, diagnose of herstel; niet voor de normale Studio-route.

### 1. Voorbereiden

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

### 2. Controleer de bestanden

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

### 3. Pas na geslaagde fysieke basistests installeren

Gebruik de bestaande handmatige TFT-upload uit de hardwarehandleiding en
het bestaande Homey-manifestimportscherm. Controleer dat de firmware en Homey-app
de gekozen manifestversie ondersteunen. Schakel de Homey-app uit tijdens de TFT-
upload en volg de bestaande herstelprocedure bij fouten. Activeer het nieuwe
manifest pas nadat het juiste TFT aantoonbaar werkt. Controleer de bediening met
onschadelijke testapparaten. Bij herstel: gebruik de eigen back-up van het
vorige TFT en de vorige Homey-configuratie.

Geen automatische flash, geen netwerkverkeer, geen API-sleutel of wachtwoord
nodig voor deze preflight. De offline preflight flasht niets. Studio heeft daarnaast een aparte, expliciet bevestigde uploader.
Bewaar de bestanden privé: manifests en rapport bevatten apparaat- en panel-ID's.

### 4. Bepaal of een TFT-update nodig is

Open bij **Installeren** de optie **Controleren of een schermupdate nodig is**.
Selecteer uitsluitend de TFT-back-up die daadwerkelijk op het gekozen paneel
is geïnstalleerd en bevestig dat deze bij dat paneel hoort. Studio berekent
de SHA-256-hash lokaal in de browser; alleen de hash gaat naar de lokale
server. Dezelfde installatie-ZIP bevat in `preflight.json` het updateplan.

| Resultaat | Vervolg |
| --- | --- |
| Geen verschil | Geen update voorgesteld |
| Alleen instellingen | Publiceer de instellingen als de app en TFT compatibel zijn |
| Alleen TFT | Installeer het TFT en controleer de werking |
| TFT en instellingen | Installeer en controleer eerst het TFT, activeer daarna de instellingen |
| Onbekend | Controleer welke TFT echt is geïnstalleerd; geen automatische beslissing |

De vergelijking is byte-exact. Een opnieuw gecompileerde maar functioneel
gelijke TFT kan afwijken van de oude TFT. Een gelijke hash is alleen bewijs
dat het opgegeven bestand gelijk is, niet dat het echt op het fysieke paneel
staat. Bij een veranderde klimaatvariant blijft de handmatige
installatieroute gelden. De bestaande fysieke tests en back-ups blijven
verplicht. Het plan start geen upload.

### 5. Gecontroleerde lokale uploader

De nieuwe helper controleert de installatie-ZIP, het paneel-ID, de SHA-256
van het TFT-bestand en de eigen TFT-back-up. Hij gebruikt het bestaande
upstream uploadscript. Hij schrijft geen configuratie naar Homey en
wijzigt ESPHome niet. Gebruik op Windows vanuit de repository, met de
werkelijke gegevens van je paneel en pc:

```powershell
.\.venv\Scripts\python.exe designer/tft_upload.py nspanel-install.zip --panel-id "jouw-panel-id" --panel-ip 192.168.1.152 --host-ip 192.168.1.100 --backup "vorig-scherm.tft"
```

Standaard is dit uitsluitend een lokale controle. Het paneel-ID vind je
in `preflight.json`. Voor een daadwerkelijke upload voeg je pas na geslaagde
fysieke basistests, bevestigde back-up, actuele firmware en uitgeschakelde
NSPanel-app `--execute` toe. De helper vraagt nogmaals om het IP-adres ter
bevestiging. Bun en de bestaande lokale `firmware/secrets.yaml` zijn nodig.
Bij een identiek TFT start geen upload.

De bestaande uploader serveert het bestand via HTTP op het lokale netwerk.
Volg de netwerk- en herstelvoorwaarden in de hardwarehandleiding; geen
portforwarding. Een gestopt uploadscript of exitcode 0 is geen bewijs dat
het display is bijgewerkt. Verifieer het fysieke scherm en ESPHome-logs,
schakel de Homey-app daarna opnieuw in en activeer pas dan het passende
manifest. Geen automatische retry bij een mislukte upload. De helper
is nog niet op fysiek hardware getest.


