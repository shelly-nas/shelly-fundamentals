---
description: Zet een nieuwe shelly-nas app op (React + Postgres + Node, of Python voor lokaal ML, Docker, Traefik, acc per PR, deploy naar de NAS)
argument-hint: "[app-naam] [subdomein]"
---

Zet in de huidige repo een nieuwe app op volgens de shelly-nas standaarden. Argumenten: $ARGUMENTS

## 1. Gegevens verzamelen

Vraag wat nog ontbreekt in één keer, met voorstellen als standaard:
- **App-naam** (`__APP__`, kebab-case, bijvoorbeeld `finance-app`). Daarmee worden de images, containers en de deploymap `/volume1/docker/__APP__` benoemd.
- **Subdomein** (`__SUBDOMAIN__`, bijvoorbeeld `finance` voor `finance.shelly-nas.nl`). Dit moet uniek zijn op de NAS.
- **Draait de app lokaal ML** (eigen modellen, PyTorch, lokale embeddings, zware data-analyse)? Ja → Python/FastAPI-backend, nee → Node/Fastify-backend, ook als de app de Claude API gebruikt (zie de skill `stack-voorkeuren`).
- **Databasegebruiker en -naam** (`__DB_USER__`, `__DB_NAME__`).
- Een zin over wat de app doet.

## 2. Bestanden aanmaken

Kopieer de templates uit de plugin en vervang overal de placeholders. Laad eerst de skills
`stack-voorkeuren`, `docker-traefik`, `release-deploy`, `database-migraties`, `design-richtlijnen`, `logo-stijl` en `web-app`.

| Bron (`${CLAUDE_PLUGIN_ROOT}/...`) | Doel |
|---|---|
| `skills/docker-traefik/templates/docker-compose.yml` | `docker-compose.yml` |
| `skills/docker-traefik/templates/docker-compose.prod.yml` | `docker-compose.prod.yml` (bij Python: de Python-healthcheck aanzetten en `NODE_ENV` weghalen) |
| `skills/docker-traefik/templates/docker-compose.acc.yml` | `docker-compose.acc.yml` (zelfde aanpassingen als prod) |
| `skills/docker-traefik/templates/.env.example` | `.env.example` |
| `skills/docker-traefik/templates/.gitignore` | `.gitignore` |
| `skills/docker-traefik/templates/client/*` | `client/Dockerfile`, `client/nginx.conf` |
| `skills/docker-traefik/templates/server-node/Dockerfile` of `server-python/Dockerfile` | `server/Dockerfile` |
| `skills/docker-traefik/templates/database/Dockerfile` | `database/Dockerfile` |
| `skills/release-deploy/templates/deploy.yml` | `.github/workflows/deploy.yml` |
| `skills/release-deploy/templates/acc.yml` | `.github/workflows/acc.yml` |
| `skills/release-deploy/templates/ci.yml` | `.github/workflows/ci.yml` (Node; bij Python `ci-python.yml` met de server-stappen vervangen, zie `release-deploy`) |
| `skills/design-richtlijnen/tokens.css` | `client/src/tokens.css` |
| `skills/web-app/templates/manifest.webmanifest` | `client/public/manifest.webmanifest` (`__APP__`, `__DESCRIPTION__`) |
| `skills/web-app/templates/head.html` | de `<head>` van `client/index.html` (`__APP__`) |
| `skills/web-app/templates/newBuild.ts`, `UpdatePrompt.tsx`, `web-app.css` | `client/src/` (`UpdatePrompt` buiten de routes, `AppVersion` onderaan het menu) |
| `app-template/CLAUDE.md` | `CLAUDE.md` (`__BACKEND__` = "Node 22 + Fastify + TypeScript" of "Python 3.12 + FastAPI") |
| `app-template/.claude/settings.json` | `.claude/settings.json` |

Bouw daarna een minimale, werkende basis:
- `client/`: Vite + React + TypeScript met gewone CSS (`tokens.css` plus een stylesheet volgens `components.css`, zie `design-richtlijnen`), light/dark-wissel (systeemvoorkeur + keuze in localStorage), de app-shell uit `design-richtlijnen/patterns.md`, één startpagina die
  `/api/health` aanroept, en Vitest met één test. Figtree via `@fontsource/figtree` (400/500/600/700).
  Een favicon volgens de skill `logo-stijl` (eerste letter van de appnaam, standaardvorm `square`),
  geëxporteerd naar `client/public/` en gekoppeld in `index.html`. Bied daarna rondes van drie
  varianten aan als de gebruiker het logo wil verfijnen.
  De app is vanaf het begin een web-app voor het beginscherm van een telefoon: manifest, meta-tags,
  de melding bij een nieuwe versie en versie plus herlaadknop in het menu, volgens de skill `web-app`.
- `server/`: `GET /api/health` (geeft `{ status: "ok", version }`, met `version` uit `APP_VERSION` en anders `package.json`; de eerste release `1.0.0` start de gebruiker later met *Run workflow*, zie `release-deploy`), databaseverbinding via de
  `DB_*`-variabelen, een migratierunner (`runMigrations`, zie `database-migraties`) die vóór het luisteren draait,
  een lege `migrations/` met een README, en één test.
- `database/`: `init.sql` (met een eerste tabel als de app er al een nodig heeft), een idempotente
  `seed.sql` en een `seed-demo.sql`.
- `README.md`: wat de app doet, `cp .env.example .env && docker compose up --build`, en de URL's
  `http://localhost:5173`, `http://__SUBDOMAIN__-acc.shelly-nas.nl` (acc) en `http://__SUBDOMAIN__.shelly-nas.nl`.

Gebruik `npm install` om de lockfiles te genereren. Schrijf ze niet met de hand.

## 3. Controleren

- `docker compose config` op alle drie de compose-bestanden (met een tijdelijke `.env` waarin `DB_PASSWORD` en `IMAGE_TAG` staan).
- Als Docker beschikbaar is: `docker compose up --build -d`, wacht tot alles healthy is, controleer
  `curl localhost:5173/api/health`, en ruim daarna op met `docker compose down -v`.
- Zoek met grep naar overgebleven `__APP__`, `__SUBDOMAIN__`, `__DB_USER__`, `__DB_NAME__` en `__BACKEND__`.

## 4. Afronden

Commit als `feat: scaffold __APP__`. Geef de gebruiker daarna deze checklist voor wat alleen zij zelf kunnen doen:
1. GitHub-repo → *Settings → Secrets and variables → Actions*: variables `REGISTRY_URL`, `REGISTRY_USERNAME`,
   `DB_USER`, `DB_NAME`; secrets `REGISTRY_PASSWORD` en `DB_PASSWORD` (plus bijvoorbeeld `ANTHROPIC_API_KEY` voor AI-apps).
2. GitHub-repo → *Settings → General*: zet *Automatically delete head branches* aan, zodat elke branch na de merge verdwijnt.
3. Werk voortaan via PR's: elke PR komt eerst op `__SUBDOMAIN__-acc.shelly-nas.nl`, en gaat bij het
   mergen direct naar `__SUBDOMAIN__.shelly-nas.nl`. De mappen op de NAS maken de workflows zelf aan,
   net als het volume `__APP__-db-data` voor de productiedata.
