# NSPanel Designer for Homey: fysieke praktijktest (Windows)

Status: de softwaretests van de editor, ontwerplagen, HMI-import en TFT-compilatie zijn geslaagd. De werking van een door nxwright gecompileerde TFT op het echte scherm is nog niet bevestigd. Volg daarom test A, B en C in die volgorde. Stop zodra een test niet slaagt. Dit is een testhandleiding, geen bevestiging van hardwarecompatibiliteit.

## 1. Benodigdheden en veiligheid

- De originele Sonoff NSPanel EU met 480 × 320 Nextion-display, **niet** de NSPanel Pro of de US-versie.
- Windows met Git, Python 3.11 of nieuwer, Bun en Chrome of Edge. De actuele ESPHome-versie moet minimaal 2026.6 zijn, zoals in de oorspronkelijke projecthandleiding.
- Een testpaneel op hetzelfde lokale netwerk als je pc en Homey. De upstream README noemt Homey Pro (2023 of nieuwer); Homey Pro mini en Self-Hosted zijn nog niet op fysieke hardware geverifieerd.
- Alleen voor een eerste flash: een geschikte USB-naar-serieel-adapter met 3,3 V logica en de juiste aansluitingen voor het originele NSPanel. Volg de [Blackymas-installatiehandleiding](https://github.com/Blackymas/NSPanel_HA_Blueprint/blob/main/docs/install.md) voor de exacte hardwareversie, voeding, pinout en bootmodus.

**Netspanning:** het NSPanel is een 230 V apparaat. Maak het spanningsloos, controleer dat het daadwerkelijk spanningsloos is en koppel de netspanning volledig los voordat je het opent of een programmeeradapter aansluit. Sluit USB/serieel nooit aan terwijl het paneel aan netspanning is verbonden. Gebruik de gedocumenteerde programmeervoeding; improviseer niet met voedingspinnen of gelijktijdige voedingen. Sluit de behuizing en verwijder de programmeeradapter voordat het paneel weer onder netspanning komt. Laat werkzaamheden aan netspanning uitvoeren door een vakbekwaam persoon. Test bij voorkeur zonder aangesloten lasten: de fysieke knoppen kunnen standaard de relais schakelen.

Bewaar je bestaande firmwareconfiguratie, eventuele herstelbestanden en de huidige OTA-instellingen. Ga er niet van uit dat een oude Sonoff-firmware automatisch teruggezet kan worden. Werk alleen aan een paneel waarvan herstel mogelijk is.

## 2. Repository en software voorbereiden

Open PowerShell in de map waarin je het project wilt bewaren:

```powershell
git clone https://github.com/Marienernl/nspanel-designer.git
cd nspanel-designer
```

Heb je het project al lokaal? Ga naar de bestaande repository, controleer met Git of je lokale wijzigingen hebt en haal de gemergde main op:

```powershell
git status
git switch main
git pull
```

Los lokale wijzigingen of conflicten op voordat je verdergaat. Installeer [Bun](https://bun.sh) als dat nog niet gebeurd is en open PowerShell opnieuw. Voer de volgende opdrachten uit vanuit de repository:

```powershell
bun install
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r designer/requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

ESPHome is alleen nodig voor de firmware-installatie en diagnose. Gebruik desgewenst een aparte virtuele omgeving om afhankelijkheidsconflicten te voorkomen:

```powershell
py -3 -m venv .designer/esphome-venv
.\.designer\esphome-venv\Scripts\python.exe -m pip install "esphome>=2026.6"
```

Deze ESPHome-omgeving staat in de door Git genegeerde .designer-map. Commit nooit secrets of lokale buildbestanden.

## 3. Test A: originele firmware en TFT als referentie

Sla de firmware-installatie over als het paneel al aantoonbaar Tims compatibele firmware draait. Zorg ook dan dat firmware/secrets.yaml de juiste bestaande API-sleutel bevat.

Kopieer alleen als er nog geen secrets-bestand bestaat:

```powershell
if (!(Test-Path firmware/secrets.yaml)) {
    Copy-Item firmware/secrets.example.yaml firmware/secrets.yaml
}
notepad firmware/secrets.yaml
```

Vul wifi_ssid, wifi_password, api_encryption_key en ota_password in. De API-sleutel is een base64-gecodeerde sleutel van 32 willekeurige bytes. Voor een nieuw paneel genereer je hem bijvoorbeeld met:

```powershell
.\.venv\Scripts\python.exe -c "import secrets,base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"
```

Kies een sterk OTA-wachtwoord voor een nieuwe installatie. Bij een OTA-update moet ota_password overeenkomen met het wachtwoord van de huidige firmware. Hergebruik de API-sleutel als het paneel al in Homey is gekoppeld. Bewaar deze gegevens lokaal; firmware/secrets.yaml is genegeerd door Git. Zet eventueel een unieke naam in firmware/nspanel.yaml onder substitutions.

Compileer eerst:

```powershell
.\.designer\esphome-venv\Scripts\esphome.exe compile firmware/nspanel.yaml
```

**Originele Sonoff-firmware:** volg de hierboven gelinkte Blackymas-hardwarehandleiding voor een veilige seriële installatie. Gebruik vervolgens Tims firmware in plaats van de Blackymas-firmware:

```powershell
.\.designer\esphome-venv\Scripts\esphome.exe run firmware/nspanel.yaml
```

Selecteer de juiste seriële poort. De eerste seriële installatie vereist de juiste bootmodus en programmeervoeding. Herstel de veilige, gesloten installatie na het flashen.

**Bestaande ESPHome-firmware:** als het OTA-wachtwoord bekend is, kan de firmware via wifi worden bijgewerkt. Vervang het voorbeeld-IP door het echte IP van je paneel:

```powershell
$panel = "192.168.1.152"
.\.designer\esphome-venv\Scripts\esphome.exe upload firmware/nspanel.yaml --device $panel
```

### Upload Tims originele TFT

Zoek het werkelijke IP-adres van het paneel op in je router of ESPHome-log. Wacht na de firmware-upload minimaal 60 seconden voordat je het schermbestand uploadt. Schakel de NSPanel-app in Homey tijdelijk uit als deze al actief is.

```powershell
$panel = "192.168.1.152"   # vervang door het werkelijke IP
bun scripts/upload-tft.ts --panel $panel --file tft/nextion/nspanel_soft_dark.tft
```

Het script serveert het TFT-bestand via HTTP en laat het paneel het bestand ophalen. De ESPHome API gebruikt poort 6053; de pc serveert het bestand standaard op poort 8000. Sta indien nodig uitsluitend toegang vanaf je vertrouwde lokale netwerk toe in de firewall. Geen portforwarding of publieke toegang.

Als de pc meerdere netwerkadapters heeft, gebruik dan ipconfig om het juiste lokale IPv4-adres te vinden. Geef dat mee met de optie host, bijvoorbeeld:

```powershell
bun scripts/upload-tft.ts --panel $panel --host 192.168.1.100 --file tft/nextion/nspanel_soft_dark.tft
```

De upload duurt volgens de upstream handleiding ongeveer 12 minuten bij 115200 baud. Laat de pc, het paneel en het netwerk ingeschakeld tijdens de upload. Het paneel herstart na voltooiing. Een gestopt uploadscript is op zichzelf geen bewijs dat de upload geslaagd is. Controleer het scherm en, in een tweede PowerShell-venster, de logs:

```powershell
.\.designer\esphome-venv\Scripts\esphome.exe logs firmware/nspanel.yaml --device 192.168.1.152
```

### Homey koppelen

Installeer de originele Homey-app vanuit dezelfde repository als deze nog niet geïnstalleerd is:

```powershell
bunx homey login
bunx homey app install
```

Voeg in Homey een NSPanel-device toe. Vul het paneel-IP en dezelfde API-encryptiesleutel in de device-instellingen in. Configureer Home, Moods, Media, Calendar en Screen. Schakel de app weer in als je hem eerder had uitgeschakeld. Gebruik bij voorkeur een virtuele testthermostaat en onschadelijke testflows. Test geen relais met aangesloten risicovolle lasten.

Loop de checklist onderaan door. Ga alleen verder als de originele TFT en de Homey-verbinding betrouwbaar werken.

## 4. Test B: ongewijzigde nxwright-compilatie

Dit is de beslissende test voor de compiler. Gebruik een nieuwe, lege werkmap zodat eerdere ontwerpwijzigingen niet in het referentiebestand belanden. Als .designer/hardware-roundtrip al bestaat, hernoem die map eerst of kies een andere nieuwe mapnaam.

```powershell
.\.venv\Scripts\python.exe designer/server.py --work .designer/hardware-roundtrip
```

Open http://127.0.0.1:8765. Laat de originele import intact. Klik direct op **Valideer & bouw TFT** zonder wijzigingen aan te brengen. Het bestand staat na een geslaagde build op:

```text
.designer/hardware-roundtrip/build/nspanel_soft_dark.tft
```

Dit is een nieuwe compilatie van het ongewijzigde HMI-project met de firmware uit Tims originele TFT. Het bestand hoeft binair niet identiek te zijn. Controleer desgewenst de hashes:

```powershell
Get-FileHash tft/nextion/nspanel_soft_dark.tft
Get-FileHash .designer/hardware-roundtrip/build/nspanel_soft_dark.tft
```

Bewaar de referentie apart voordat je een volgend ontwerp bouwt:

```powershell
Copy-Item .designer/hardware-roundtrip/build/nspanel_soft_dark.tft .designer/hardware-roundtrip/roundtrip.tft
```

Gebruik een tweede PowerShell-venster in de repository. Schakel de Homey-app uit. Upload expliciet het nieuw gecompileerde bestand, zonder de originele TFT te vervangen:

```powershell
$panel = "192.168.1.152"   # eigen IP
bun scripts/upload-tft.ts --panel $panel --file .designer/hardware-roundtrip/roundtrip.tft
```

Controleer na de herstart of het scherm opstart, schakel Homey weer in en herhaal de volledige checklist. Als iets afwijkt ten opzichte van test A, stop dan en herstel de originele TFT. Bewaar de logs en noteer welke functie niet werkt.

## 5. Test C: wijziging vanuit de lageneditor

Pas nadat test B is geslaagd:

1. Open http://127.0.0.1:8765/artwork vanuit dezelfde werkmap.
2. Selecteer climate en de knop plus.
3. Verhoog X met 5 pixels. Dit is de kleine verplaatsing die ook in de automatische integratietest wordt getest. Zet desgewenst de stijl van amber naar normaal voor een extra zichtbare wijziging.
4. Controleer in de editor dat de bijbehorende touchzone meebeweegt. Laat alle andere componenten, pagina's, fonts en resource-ID's intact.
5. Klik Opslaan, bevestig het opnieuw renderen en controleer de succesvolle nxwright-validatie.
6. Bekijk Echte preview en kies Bouw TFT. Het nieuwe TFT-bestand komt in dezelfde buildmap; roundtrip.tft blijft apart bewaard.
7. Schakel de Homey-app uit. Upload de aangepaste TFT:

```powershell
$panel = "192.168.1.152"   # eigen IP
bun scripts/upload-tft.ts --panel $panel --file .designer/hardware-roundtrip/build/nspanel_soft_dark.tft
```

8. Schakel na een succesvolle herstart Homey weer in. Controleer de nieuwe positie, bediening van plus en min en terugkoppeling naar je testthermostaat. Loop daarna de rest van de checklist door.

Voor deze test hoeft ESPHome niet opnieuw geflasht te worden en hoeft de Homey-app niet opnieuw geïnstalleerd te worden. Dit geldt uitsluitend zolang de wijzigingen binnen de bestaande componenten en events blijven. De nieuwe visuele editor draait lokaal op je pc; na het flashen hoeft die pc niet aan te blijven.

## 6. Checklist voor A, B en C

Noteer per test geslaagd, mislukt of niet van toepassing. Vergelijk test B met A en C met B.

| Controle | A | B | C |
|---|---|---|---|
| Opstarten naar home, geen herstartlus | | | |
| Homey herkent paneel; verbinding blijft stabiel | | | |
| Klok, datum, temperatuur en andere live gegevens | | | |
| Navigatie naar alle bestaande schermen en terug | | | |
| Moods: testflow, actieve/inactieve weergave | | | |
| Klimaat: plus/min en juiste doeltemperatuur in Homey | | | |
| Media: bediening, albumhoes, normale/verborgen knoppen | | | |
| Agenda: regels en tekstweergave (indien geconfigureerd) | | | |
| Timer: starten, pauzeren, resetten en alarm | | | |
| Notificatie tonen en sluiten | | | |
| Screensaver en ontwaken | | | |
| Fysieke knoppen in veilige flowmodus (geen risicovolle lasten) | | | |
| Herstart en opnieuw verbinden | | | |
| Lettertypen, iconen, kleuren, uitlijning en geen beeldartefacten | | | |
| Gewijzigde plusknop en gekoppelde touchzone | n.v.t. | n.v.t. | |

Noteer het paneelmodel, ESPHome-versie, Homey-model/versie, Git-commit, TFT SHA256, tijdstip en testresultaten. Voeg bij een afwijking een foto en relevante logregels toe. Verwijder wifi-wachtwoorden, API-sleutels en OTA-wachtwoorden uit gedeelde logs.

## 7. Terugzetten of herstellen

Als de aangepaste TFT een afwijking geeft maar ESPHome nog bereikbaar is: schakel Homey uit en upload het originele TFT-bestand opnieuw.

```powershell
$panel = "192.168.1.152"   # eigen IP
bun scripts/upload-tft.ts --panel $panel --file tft/nextion/nspanel_soft_dark.tft
```

Schakel Homey na een succesvolle herstart weer in. Als de upload zelf mislukt: onderbreek een nog actieve upload niet; bevestig eerst dat deze echt is gestopt. Volg daarna de herstelstappen in [firmware/README.md](../firmware/README.md#tft-upload-lessons-learned). De upstream documentatie noemt een ESP-herstart vóór de retry (eventueel dezelfde firmware opnieuw OTA uploaden), opnieuw minimaal 60 seconden wachten, het display power-cyclen via de gedocumenteerde ESPHome-actie en daarna opnieuw uploaden. Het huidige uploadscript voert die displayactie niet automatisch uit. Gebruik geen hogere uploadbaudrate om een fout te omzeilen. Als de ESP niet meer bereikbaar is, volg de veilige seriële herstelprocedure uit de hardwarehandleiding; open nooit een paneel onder spanning.

Herstel voor het oorspronkelijke ontwerp altijd met de originele TFT uit de repository, niet met de nxwright-roundtrip. Stop met nieuwe ontwerpwijzigingen totdat de referentietest betrouwbaar slaagt.

## 8. Test D: bestaande tegels met Homey-manifest v1

Ga alleen verder als A, B en C zijn geslaagd. Gebruik het gecontroleerde
standaard-TFT uit test C, dezelfde firmware en de bijgewerkte Homey-app.
Exporteer een nieuwe catalogus en controleer de werkelijke capabilities
van de testapparaten. Gebruik geen fictieve demo-catalogus voor installatie.

- Maak een manifest met een uitleesbare sensor, een schakelaar en een
  onschadelijke normale of Advanced Flow. Kies bestaande tegels.
- Importeer, controleer en sla op in Homey. Controleer de oorspronkelijke
  configuratie van niet-overgenomen tegels.
- Wijzig een apparaat in Homey en controleer de terugkoppeling op het scherm.
  Tik op een uitleestegel: geen apparaatwrite of Flow mag volgen.
- Verander de schakelaar op het scherm en controleer de werkelijk bevestigde
  Homey-status. Test ook een onbeschikbaar apparaat.
- Sluit de lokale designer volledig. Herhaal de bediening en sensorupdate.
- Herstel het oorspronkelijke dashboard in Homey. Controleer dat de oude
  tegels weer werken. Bewaar het werkende TFT en de configuratie.

## 9. Test E: optionele kamer-TFT met manifest v2

Volg [meerdere thermostaten](multi-thermostat-nl.md). Bouw en controleer de
kamerbundel via [installatievoorbereiding](install-preflight-nl.md).
Gebruik eerst twee onschadelijke testthermostaten met bekende actuele
waarden en verschillende limieten. Gebruik pas daarna echte verwarming.
De werkelijke capabilities van Adaptive Thermostat en Sonoff TRV kunnen
afwijken van de simulator; controleer de metadata, niet de merknaam.

- Selecteer ruimte 1, wijzig de doeltemperatuur en controleer in Homey
  dat uitsluitend die thermostaat gewijzigd is. Herhaal voor ruimte 2.
- Controleer de werkelijke min/max/step-grenzen en de bijbehorende labels.
  Test ook een ontbrekende actuele waarde of ongeschikte metadata.
- Tik snel op plus/min, wissel onmiddellijk van ruimte en controleer
  beide Homey-doelwaarden. Een nog wachtende opdracht mag nooit bij
  de nieuwe ruimte terechtkomen. Herhaal minstens vijf keer.
- Onderbreek de lokale netwerkverbinding kort terwijl het systeem niet
  aan het uploaden is. Herstel de verbinding, open Klimaat opnieuw,
  controleer actuele waarden en wijzig één doeltemperatuur.
- Test de gemeten warmtevraag alleen met een passende expliciet gekozen
  boolean capability. Een temperatuurverschil is geen ketelstatus.
- Herstel het vorige manifest en het bekende werkende standaard-TFT.
  Controleer opnieuw navigatie en klimaat. Test een v2-manifest op het
  standaard-TFT alleen met onschadelijke virtuele apparaten: bediening
  moet geblokkeerd zijn totdat de juiste TFT-handshake ontvangen is.

## 10. Test F: generieke Homey-acties met manifest v3

Gebruik de standaard-TFT voor een ontwerp zonder klimaatuitbreiding.
Met klimaatuitbreiding blijft de kamer-TFT vereist. Zie
[generieke Homey-bediening](generic-controls-nl.md).

- Controleer een leesbare schrijfbare boolean, een stateless knop,
  een vaste numerieke waarde en een bestaande enum-keuze. Gebruik
  hiervoor virtuele of onschadelijke testapparaten.
- Controleer de echte Homey-status na iedere opdracht. Een stateless knop
  mag geen blijvende aan-status krijgen of statusabonnement vereisen.
- Test twee tegels voor dezelfde capability. Controleer dat gelijktijdige
  opdrachten niet door elkaar heen lopen; noteer eventuele afwijkingen.
- Test onbeschikbaarheid en gewijzigde metadata via herverbinding of
  opnieuw opslaan. Een fout mag nooit een andere Flow of actie activeren.
- Verwijder het manifest en herstel de vorige bewezen configuratie.
  Controleer alle oorspronkelijke tegels.

### Aanvullende test: schermbeveiliging (v4)

Volg [schermbeveiliging](screensaver-nl.md). Begin met een zichtbare klok, controleer de wachttijd en helderheid en tik terug naar home. Test daarna pas 0% helderheid en controleer de eerste aanraking, ook als Homey tijdelijk niet verbonden is. Controleer uitschakelen, herstel van de oorspronkelijke waarden en werking met de designer gesloten. Noteer afzonderlijk bij fase F of elke controle werkelijk is geslaagd. De bestaande JSON-kernchecklist is ongewijzigd.

## 11. Snelheid en reproduceerbaar verslag

Gebruik voor vergelijkingen dezelfde hardware, netwerkverbinding, appversie,
testapparaten en omstandigheden. Neem bijvoorbeeld een video met bekende
framerate van het paneel en het Homey-scherm. Meet afzonderlijk:

| Meting | Start | Eind |
| --- | --- | --- |
| Navigatie | Aanraking | Nieuwe pagina zichtbaar |
| Lokale touchfeedback | Aanraking | Eerste visuele reactie |
| Homey-bevestiging | Aanraking | Bevestigde waarde in Homey zichtbaar |

Herhaal dezelfde actie minstens tien keer per fase als die beschikbaar is.
Noteer mediaan en maximum; vermeld meetmethode en framerate. Een browser-
simulatie, succesvolle API-call of verzonden rendererbatch bewijst geen
fysieke schermlatency. Vergelijk met A en beschrijf merkbare regressies.
Er is nog geen gemeten latencydoel of bewezen prestatiewinst.

Maak desgewenst een lokaal JSON-verslag met het nieuwe offline hulpmiddel:

```powershell
.\.venv\Scripts\python.exe designer/hardware_checks.py new .designer/hardware-report.json
notepad .designer/hardware-report.json
.\.venv\Scripts\python.exe designer/hardware_checks.py check .designer/hardware-report.json
```

Vul de werkelijke omgeving, TFT-hashes, resultaten (pass, fail, not_run,
not_applicable) en notities in. Gebruik de volledige checklist van sectie 6
naast de kernpunten in het JSON-verslag. De helper vereist een reden voor
falen of toegestane uitzonderingen, en houdt latere fasen geblokkeerd zolang
een eerdere fase niet volledig is vastgelegd. De timinglijsten zijn optioneel
en uitsluitend beschrijvend. De helper test zelf geen hardware, controleert
geen bewijs en geeft geen releasegoedkeuring. Bewaar logs en video's lokaal.
Deel alleen geschoonde gegevens zonder sleutels, wachtwoorden of privé-ID's.

## 12. Release-gate en vervolgstap

De fysieke test blijft open totdat er daadwerkelijk resultaten van het
paneel zijn. Stop bij een mislukte fase, herstel de laatste bewezen
combinatie van TFT en Homey-configuratie en rapporteer de afwijking.
Voeg pas daarna nieuwe touchinteracties, sleepbare sliders, pickers,
vrije pagina's of automatische wifi-deploy toe. Houd Homey verantwoordelijk
voor apparaatfunctionaliteit en automatisering.
