---
name: logo-stijl
description: Huisstijl voor het logo en favicon van shelly-nas apps: een wit object met dikke zwarte rand, massieve zwarte 3D-rand rechtsonder, doorkijkgat en een onderscheidend element (bijvoorbeeld één handgeletterde letter met een beitelstift), met een script dat de SVG, PNG's en .ico maakt. Gebruik bij het maken of aanpassen van een logo, favicon, app-icoon, apple-touch-icon of tabbladicoon.
---

# Logostijl

Elke shelly-nas app krijgt een logo in dezelfde stijl, zodat de apps als familie herkenbaar zijn
in de tabbalk en op een telefoon. Het voorbeeld is baskit: `reference/baskit-favicon.svg`.
`reference/voorbeelden.png` laat zien hoe andere letters en vormen eruitzien.

## De stijl

- **Object**: een simpel silhouet dat bij de app past (prijskaartje, vierkant, cirkel, tas). Wit
  vlak, géén verloop.
- **Rand**: dikke zwarte omtrek (`#111`) rondom, zoals het Notion-logo.
- **Diepte**: een massieve zwarte 3D-rand naar rechtsonder (45°). Geen zachte of vage schaduwen:
  die zien er op 16 px vies uit en voelen minder professioneel.
- **Gaten** (bijvoorbeeld het ponsgat van een prijskaartje) zijn echte doorkijkgaten: de achtergrond
  is zichtbaar, met linksboven een zwart sikkeltje van de binnenwand.
- **Onderscheidend element**: iets dat het icoon van deze app maakt, zwart, op het vlak. Meestal
  één hoofdletter van de appnaam, maar een klein symbool (een munt, een pijl, een €) of een detail
  aan het icoon zelf kan ook. Een letter is met de hand geletterd als met een **beitelstift** (platte punt, zoals op oude handgeschreven
  aanbiedingsborden): dikke neerhalen, dunne dwarshalen, iets schuin (7°) en de lijnen schieten
  een fractie door.
- **Kleuren**: alleen zwart en wit. Een accentkleur alleen als de gebruiker erom vraagt
  (`--ink` / `--paper`).
- **Achtergrond**: het tabbladicoon (`favicon.svg`, `.ico`, 16/32/48 px) is transparant. Een
  **app-icoon** (apple-touch-icon, manifest-iconen) heeft altijd een **ondoorzichtige witte
  achtergrond** met het zwarte logo erop, zoals Baskit. iOS vult een transparant icoon met zwart,
  waardoor het logo als wit object op een zwart vlak op het beginscherm staat.
- **Leesbaar op 16 px**: controleer altijd de echte tabbladgrootte, niet alleen de grote versie.

## Stappenplan

Werk in **twee fases**: kies eerst het icoon, en pas daarna wat het onderscheidend maakt. Zo
beoordeelt de gebruiker de vorm zonder dat een letter de keuze stuurt.

Werk in elke fase in **rondes van drie keuzes**: maak drie varianten, laat ze zien op één
vergelijkingsplaat, laat de gebruiker kiezen (of iets anders vragen) en maak op basis daarvan de
volgende drie. Ga door tot de gebruiker tevreden is. Vraag niet om goedkeuring vóór de eerste
ronde: begin gewoon met drie voorstellen.

```bash
S=${CLAUDE_PLUGIN_ROOT}/skills/logo-stijl/scripts/logo.py
pip install --break-system-packages shapely cairosvg pillow fonttools Hershey-Fonts
```

1. **Fase 1 – het icoon.** Render drie vormen die passen bij wat de app doet, **zonder letter**
   (`--letter ""`):
   ```bash
   python3 $S render --letter "" --shape piggy  -o i1-1.svg
   python3 $S render --letter "" --shape wallet -o i1-2.svg
   python3 $S render --letter "" --shape safe   -o i1-3.svg
   python3 $S sheet i1-1.svg i1-2.svg i1-3.svg --labels "1 Spaarvarken" "2 Portemonnee" "3 Kluis" -o icoon-ronde1.png
   ```
   Beschikbare vormen: `tag` (aanbiedingen, prijzen), `bag` (boodschappen, winkelen), `square`
   (algemeen, Notion-achtig), `circle` (munten, status), `piggy` (sparen; details met `--detail eye,slot,ear,coin`), `wallet` (uitgaven,
   betalen), `card` (bankpas met chip, kaartnummer en logo), `cards` (waaier van passen; schik ze met `--fan` en `--pivot`), `money` (pas met daarachter een biljet en munten: `--note wavy|folded`, `--coins 0-3`, `--stack`), `safe` (bewaren, beveiliging). Heeft de app al een icoon (bijvoorbeeld uit MUI),
   begin dan daarmee en voeg het als vorm toe. Past geen van deze, voeg dan een nieuwe vorm toe in
   `make_shape()` in `scripts/logo.py`: een simpel, gevuld silhouet uit Font Awesome Free of
   Material Symbols (een SVG-pad werkt direct via `_subpaths_to_polygons`), of een paar
   afgeronde rechthoeken en cirkels met shapely. Een doorkijkgat is optioneel: gebruik het alleen
   als het iets betekent (ponsgat, muntsleuf, drukknop, chip) of als de vorm zonder gat een kaal
   blok wordt. Laat in de eerste ronde zo nodig ook een versie zonder gat zien (`--no-hole`).
   Bekijk de plaat zelf voordat je hem laat zien: is de vorm op 16 px nog herkenbaar, en is het
   gat groot genoeg (een gat kleiner dan een straal van ongeveer 40 op 512 verdwijnt)?
   Verfijn in de volgende rondes de gekozen vorm: details, verhoudingen, `--depth` (16–32) en
   `--outline` (14–22).
2. **Fase 2 – het onderscheidende element.** Zet op het gekozen icoon drie verschillende
   elementen, bijvoorbeeld:
   - de eerste letter van de appnaam (`--letter F`);
   - een getekend symbool: `--letter €` (euro) of `--letter ↗` (stijgende lijn); voeg een nieuw
     symbool toe in `symbol()` in `scripts/logo.py`;
   - een detail aan het icoon zelf (een munt boven de sleuf, een extra gat), zonder letter.
   Verfijn daarna het gekozen element, één ding per ronde. Voor een letter:
   - stiftpunt: `--nib` (0.26 dun … 0.34 dik), `--angle` (20–30°)
   - schuinstand: `--tilt` (0 rechtop, 7 standaard, 12 vlot)
   - grootte: `--letter-size` (0.6–0.72)
   - een lettertype in plaats van de beitelstift: `--font pad/naar/font.woff` (bijvoorbeeld via
     `npm i @fontsource/<naam>`; alleen fonts met een vrije licentie zoals OFL).
3. **Vervangen.** Heeft de app al een logo in de interface (bijvoorbeeld een MUI-icoon in de
   zijbalk), vervang dat dan door het nieuwe logo, zodat favicon en app hetzelfde laten zien.
4. **Exporteren** als de gebruiker tevreden is:
   ```bash
   python3 $S export gekozen.svg -o client/public/
   ```
   Dit maakt `favicon.svg`, `favicon.ico` (16/32/48), `favicon-16/32/48.png` (transparant),
   de app-iconen `favicon-180/192/512.png` (logo op 80% midden op wit),
   `favicon-maskable-192/512.png` (logo op 60% op wit, binnen de veilige zone van Android) en
   `favicon.zip`. Haal `favicon.zip` daarna weg uit `client/public/`; die is alleen om te delen.
   Controleer dat de hoeken van de app-iconen wit en ondoorzichtig zijn.
5. **Inbouwen** in `client/index.html`:
   ```html
   <link rel="icon" href="/favicon.ico" sizes="any">
   <link rel="icon" href="/favicon.svg" type="image/svg+xml">
   <link rel="apple-touch-icon" href="/favicon-180.png">
   ```
   Een PWA-manifest gebruikt `favicon-192.png` en `favicon-512.png` (`"purpose": "any"`) en
   `favicon-maskable-192/512.png` (`"purpose": "maskable"`), met `"background_color": "#ffffff"`.

## Lessen uit baskit

Dit is wat in de rondes voor baskit níet werkte, zodat je het niet opnieuw hoeft te proberen:

- Getekende winkelwagentjes met een %-teken: te veel details voor 16 px.
- Zachte schaduwen en verlopen: wazig en minder professioneel dan een massieve 3D-rand.
- Sierlijke scriptletters (Great Vibes, Pinyon): verdwijnen op 16 px.
- Een B met verticale streepjes (dollarstijl): lijkt op het Bitcoin-teken ₿.
- Een massieve zwarte stip als ponsgat: oogt plat; een doorkijkgat past bij de 3D-rand.
- Een transparant apple-touch-icon: iOS maakt de achtergrond zwart en snijdt de hoeken van het
  logo af. Het logo op 80% op een wit vlak lost beide op.

Lessen uit FinanceApp:

- Een kaal silhouet (een bankpas zonder details) lijkt nergens op. Zwarte details op het vlak
  (chip, kaartnummer, logo) maken het herkenbaar; geef ze in `make_layers()` mee als derde
  element.
- Meerdere objecten (een waaier van passen) zijn lagen van achter naar voor, elk met een eigen
  rand en 3D-rand, zodat de objecten los van elkaar blijven.

## Licenties

- De vorm `tag` is het 'tag'-icoon van Font Awesome Free 7 (CC BY 4.0). Vermeld Font Awesome op
  een creditspagina of in de README van de app.
- De vorm `piggy` is het 'savings'-icoon van Material Icons (Apache 2.0). Vermeld Material Icons
  in de README van de app.
- De beitelstift-letter is getekend uit de Hershey-lijnfonts (vrij te gebruiken) en dus eigen werk.
- Een letter uit een lettertype wordt een vorm in de SVG; gebruik alleen fonts die dat toestaan
  (OFL of Apache, zoals alles op Google Fonts / Fontsource). Times New Roman en andere
  commerciële fonts niet.
