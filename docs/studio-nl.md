# NSPanel Designer Studio

Open de bestaande lokale designer en kies **Studio**, of open
http://127.0.0.1:8765/studio. De oorspronkelijke losse editors blijven beschikbaar.

- Kies het bestaande scherm bovenaan. Componenten en Ontwerplagen gebruiken
  dezelfde opgeslagen Nextion-bron. Het opstartscherm blijft beschermd in
  Ontwerplagen.
- Bewerk bestaande componenten of grafische lagen met de vertrouwde functies.
  Sla grafische wijzigingen op voordat je van modus of scherm wisselt.
- Laad rechts de Homey-ontwerpcatalogus. Bij Sferen kun je een bestaande
  icoon- of tekstcomponent selecteren, gevolgd door **Koppel geselecteerde
  tegel**. Selecteer in Ontwerplagen een gekoppelde kaart; alleen een
  eenduidige koppeling wordt aangeboden.
- Pas de apparaatwaarde en actie toe. Voor Klimaat beheer je de ruimtes
  in hetzelfde rechterpaneel.
- De voorbeeldtekst op de grafische canvas volgt de lokale simulator.
  Dit is geen live Homey-data en geen pixel-exacte Nextion-weergave.
  Echte preview blijft de opgeslagen bron zonder simulatie. Voor actieve
  achtergrondvarianten gebruik je de bestaande grafische variantkeuze.
- Exporteer rechts het bestaande manifest of de ontwerp-ZIP. De Studio
  blokkeert export bij niet-opgeslagen grafische wijzigingen of niet-toegepaste
  invoer in de bindingsformulieren. Demo's blijven uitgesloten.

De Studio gebruikt lokale, same-origin editorframes en een kleine expliciete
selectie/preview-koppeling. Er is geen nieuwe rendering engine en geen nieuwe
Homey- of ESPHome-code. De oude endpoints behouden hun bestaande gedrag en
blijven buiten de Studio beschermd tegen framing. Alleen expliciete Studio-
editorroutes mogen in een frame van dezelfde origin worden gebruikt.

Deze eerste integratiestap beperkt functionele koppelingen tot de bestaande
Sferen-slots en klimaatschermuitbreiding. De andere schermen blijven op de
oorspronkelijke Homey-configuratie werken. De losse editors hebben nog hun eigen
bewerkmodellen; de Studio herlaadt de opgeslagen bron bij moduswissel.
Projectopslag/heropenen van één volledige werkruimte (inclusief catalogus en
manifest) is nog niet gebouwd. Bewaar manifest en bron afzonderlijk zoals in
de bestaande documentatie. Geen automatische installatie of live acties.
