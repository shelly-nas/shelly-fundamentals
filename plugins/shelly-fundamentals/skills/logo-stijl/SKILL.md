---
name: logo-stijl
description: Huisstijl voor het logo en favicon van shelly-nas apps: een wit object met dikke zwarte rand, massieve zwarte 3D-rand rechtsonder, doorkijkgat en één handgeletterde letter (beitelstift), met een script dat de SVG, PNG's en .ico maakt. Gebruik bij het maken of aanpassen van een logo, favicon, app-icoon, apple-touch-icon of tabbladicoon.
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
- **Letter**: één hoofdletter van de appnaam, zwart, gecentreerd op het vlak, met de hand
  geletterd als met een **beitelstift** (platte punt, zoals op oude handgeschreven
  aanbiedingsborden): dikke neerhalen, dunne dwarshalen, iets schuin (7°) en de lijnen schieten
  een fractie door.
- **Kleuren**: alleen zwart en wit, transparante achtergrond. Een accentkleur alleen als de
  gebruiker erom vraagt (`--ink` / `--paper`).
- **Leesbaar op 16 px**: controleer altijd de echte tabbladgrootte, niet alleen de grote versie.

## Stappenplan

Werk in **rondes van drie keuzes**: maak drie varianten, laat ze zien op één vergelijkingsplaat,
laat de gebruiker kiezen (of iets anders vragen) en maak op basis daarvan de volgende drie.
Ga door tot de gebruiker tevreden is. Vraag niet om goedkeuring vóór de eerste ronde: begin
gewoon met drie voorstellen.

1. **Letter en vorm kiezen.** De letter is de eerste letter van de appnaam. De vorm komt uit wat
   de app doet: `tag` (aanbiedingen, prijzen), `bag` (boodschappen, winkelen), `square`
   (algemeen, Notion-achtig), `circle` (geld, munten, status). Past geen van deze, gebruik dan
   `square`, of voeg een nieuwe vorm toe in `make_shape()` in `scripts/logo.py` (een simpel,
   gevuld silhouet uit Font Awesome Free of Material Symbols werkt goed).
2. **Ronde 1 – drie vormen.** Render dezelfde letter op drie passende vormen en maak een
   vergelijkingsplaat:
   ```bash
   S=${CLAUDE_PLUGIN_ROOT}/skills/logo-stijl/scripts/logo.py
   pip install --break-system-packages shapely cairosvg pillow fonttools Hershey-Fonts
   python3 $S render --letter F --shape tag    -o r1-1.svg
   python3 $S render --letter F --shape square -o r1-2.svg
   python3 $S render --letter F --shape circle -o r1-3.svg
   python3 $S sheet r1-1.svg r1-2.svg r1-3.svg --labels "1 Kaartje" "2 Vierkant" "3 Cirkel" -o ronde1.png
   ```
   Bekijk de plaat zelf voordat je hem laat zien (staat de letter mooi midden, valt niets weg op 16 px?).
3. **Ronde 2 en verder – de letter verfijnen.** Varieer per ronde één ding tegelijk:
   - stiftpunt: `--nib` (0.26 dun … 0.34 dik), `--angle` (20–30°)
   - schuinstand: `--tilt` (0 rechtop, 7 standaard, 12 vlot)
   - grootte: `--letter-size` (0.6–0.72)
   - diepte en rand: `--depth` (16–32), `--outline` (14–22)
   - een lettertype in plaats van de beitelstift: `--font pad/naar/font.woff` (bijvoorbeeld via
     `npm i @fontsource/<naam>`; alleen fonts met een vrije licentie zoals OFL).
4. **Exporteren** als de gebruiker tevreden is:
   ```bash
   python3 $S export gekozen.svg -o client/public/
   ```
   Dit maakt `favicon.svg`, `favicon.ico` (16/32/48), `favicon-16/32/48/180/192/512.png` en
   `favicon.zip`. Haal `favicon.zip` daarna weg uit `client/public/`; die is alleen om te delen.
5. **Inbouwen** in `client/index.html`:
   ```html
   <link rel="icon" href="/favicon.ico" sizes="any">
   <link rel="icon" href="/favicon.svg" type="image/svg+xml">
   <link rel="apple-touch-icon" href="/favicon-180.png">
   ```
   Een PWA-manifest gebruikt `favicon-192.png` en `favicon-512.png`.

## Lessen uit baskit

Dit is wat in de rondes voor baskit níet werkte, zodat je het niet opnieuw hoeft te proberen:

- Getekende winkelwagentjes met een %-teken: te veel details voor 16 px.
- Zachte schaduwen en verlopen: wazig en minder professioneel dan een massieve 3D-rand.
- Sierlijke scriptletters (Great Vibes, Pinyon): verdwijnen op 16 px.
- Een B met verticale streepjes (dollarstijl): lijkt op het Bitcoin-teken ₿.
- Een massieve zwarte stip als ponsgat: oogt plat; een doorkijkgat past bij de 3D-rand.

## Licenties

- De vorm `tag` is het 'tag'-icoon van Font Awesome Free 7 (CC BY 4.0). Vermeld Font Awesome op
  een creditspagina of in de README van de app.
- De beitelstift-letter is getekend uit de Hershey-lijnfonts (vrij te gebruiken) en dus eigen werk.
- Een letter uit een lettertype wordt een vorm in de SVG; gebruik alleen fonts die dat toestaan
  (OFL of Apache, zoals alles op Google Fonts / Fontsource). Times New Roman en andere
  commerciële fonts niet.
