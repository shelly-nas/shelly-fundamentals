---
name: web-app
description: shelly-nas apps worden vooral gebruikt als web-app op het beginscherm van een telefoon (Chrome of Safari, "Zet op beginscherm"). Regels en templates daarvoor - manifest en meta-tags, cache-headers, een melding "nieuwe versie beschikbaar" met bijwerken, versie plus herlaadknop in het menu, en waarom er (nog) geen service worker is. Gebruik bij een nieuwe app, bij index.html, het manifest of nginx-cache, bij caching- of updateproblemen op een telefoon, of bij mobiele UI.
---

# Web-app op het beginscherm

Een shelly-nas app wordt vooral op een telefoon gebruikt, opgeslagen op het beginscherm als web-app.
Ontwerp en bouw daar eerst voor; desktop volgt. De schermpatronen voor mobiel staan in
`design-richtlijnen/patterns.md`.

## Wat er anders is op het beginscherm

- De app opent in een **eigen venster zonder browserbalk**: geen adresbalk, geen terugknop, geen
  **pull-to-refresh**. De app moet zelf voor herladen en navigatie zorgen.
- De telefoon **houdt de app in het geheugen** en hervat hem zoals hij was. Hij vraagt `index.html`
  dan niet opnieuw op, dus een nieuwe release blijft onzichtbaar tot het systeem de app afsluit. Cache-
  headers alleen lossen dat niet op.
- De app heeft een **eigen opslag**, los van de browser: wie in Safari of Chrome inlogt, is in de
  web-app nog niet ingelogd, en andersom.

## Geen service worker (zolang er geen https is)

De standaardoplossing voor offline gebruik en updates is een service worker. Browsers staan die alleen
toe op `https://`, en de apps draaien op `http://*.shelly-nas.nl`, een naam die alleen in de eigen DNS
bestaat. Gebruik daarom **geen** service worker (en geen `vite-plugin-pwa`): hij registreert niet en
voegt alleen complexiteit toe. Komt er https, heroverweeg dit dan.

## Checklist voor elke app

1. **Manifest** `client/public/manifest.webmanifest` uit `templates/manifest.webmanifest`:
   `display: standalone`, naam, `start_url`/`scope` `/`, kleuren uit `tokens.css` (`background_color` =
   `--bg` licht, `theme_color` = `--surface` licht) en de app-iconen uit `logo-stijl` (witte
   achtergrond; maskable alleen als `export` ze gemaakt heeft).
2. **`index.html`**: de `<head>`-regels uit `templates/head.html` (manifest, `apple-mobile-web-app-*`,
   `theme-color` voor licht en donker, gelijk aan `--surface`, zodat de statusbalk één kleur is met de
   topbalk).
3. **nginx** (`docker-traefik/templates/client/nginx.conf`): `index.html` en het manifest
   `no-cache`, `/assets/` een jaar `immutable` (Vite zet een hash in de bestandsnaam). Zonder header
   bewaart een telefoon `index.html` naar eigen inzicht en blijft hij een oude release tonen.
4. **Nieuwe versie melden** met `templates/newBuild.ts` en `UpdatePrompt` uit
   `templates/UpdatePrompt.tsx` (stijl in `templates/web-app.css`): controleert bij terugkomen op de
   voorgrond en elk kwartier of `index.html` een ander entry-script laadt, en toont dan
   "A new version is available · Update". **Vraag, herlaad niet zelf**: een herlaad midden in een
   bewerking gooit weg wat er getypt was. Monteer `UpdatePrompt` één keer, buiten de routes.
5. **Versie en herladen in het menu** met `AppVersion` (zelfde template), onderaan de sidebar/drawer:
   de draaiende versie uit `/api/health` en een knop "Reload". Dat is de harde refresh die een
   beginscherm-app niet heeft, en zo is te zien welke release er draait.
6. **Inloggen blijft staan**: `reloadApp()` leegt alleen de browsercaches (`caches`) en laadt opnieuw.
   Sessies horen in cookies of `localStorage`; die raakt het niet. Bewaar nooit een sessie in een cache.
7. **Mobiel eerst** (zie `design-richtlijnen`): tikdoelen van 44px, filters en bulkacties op een
   telefoon in een sheet van onderen (`BottomSheet`) in plaats van boven de inhoud, en vaste
   elementen onderaan met `env(safe-area-inset-bottom)` zodat ze vrij blijven van de home-indicator.

## Testen

- `newBuild.ts` is te testen zonder DOM: `entryScript`/`isNewBuild` zijn pure functies, en
  `watchForNewBuild` met `vi.stubGlobal` voor `document`, `window` en `fetch` (zie FinanceApp
  `client/src/__tests__/newBuild.test.ts`).
- Controleer na een deploy op een telefoon: app op het beginscherm, opent zonder browserbalk, de
  statusbalk heeft de kleur van de topbalk, en na een volgende release verschijnt de melding.

## Voorbeeld

FinanceApp is de referentie: `client/public/manifest.webmanifest`, `client/index.html`,
`client/src/utils/newBuild.ts`, `client/src/components/UpdatePrompt.tsx` en `AppVersion.tsx`
(MUI-variant), `client/nginx.conf`.
