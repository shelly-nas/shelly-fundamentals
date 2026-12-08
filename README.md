# shelly-fundamentals

Centrale standaarden voor apps die op de Shelly NAS draaien, als
[Claude Code-plugin](https://code.claude.com/docs/en/plugins). De repo is tegelijk een plugin-marketplace
(`shelly-nas`) met één plugin (`shelly-fundamentals`).

Waarom skills in plaats van één grote CLAUDE.md: Claude ziet van elke skill alleen de korte
beschrijving en laadt de inhoud pas als die relevant is. De Docker-regels komen er dus bij zodra je
iets met Docker doet, maar niet als je een kleur aanpast.

## Inhoud

```
.claude-plugin/marketplace.json        marketplace "shelly-nas"
plugins/shelly-fundamentals/
├── .claude-plugin/plugin.json
├── skills/
│   ├── stack-voorkeuren/              React/Vite, Node/Fastify (Python voor lokaal ML), Postgres, npm
│   ├── docker-traefik/                compose lokaal + prod, Dockerfiles, nginx, Traefik-labels
│   │   └── templates/
│   ├── release-deploy/                CI, deploy bij elke push naar main, productiedata-volume
│   │   └── templates/
│   ├── database-migraties/            init.sql, seed, genummerde migraties
│   ├── conventional-commits/          commitformaat voor main
│   ├── backend-patronen/              Fastify-routes, validatie, foutformaat, queries
│   ├── testen/                        test-first, 80% coverage (Vitest, node --test, pytest)
│   ├── verificatie/                   typecheck, lint, tests en build voor "klaar"
│   ├── shelly-review/                 review op beveiliging, correctheid en de shelly-afspraken
│   ├── design-richtlijnen/            Web App Template: tokens, componenten (CSS), patronen, optioneel MUI-thema
│   └── logo-stijl/                    logo/favicon: wit object, zwarte rand en 3D-rand, beitelstift-letter
│       └── scripts/logo.py            maakt SVG, vergelijkingsplaten en de complete faviconset
├── commands/nieuwe-app.md             /nieuwe-app: zet een complete app op
├── commands/klaar.md                  /klaar: verificatie, review, commit en push naar main
└── app-template/                      CLAUDE.md en .claude/settings.json voor app-repo's
```

## Installeren (eenmalig per machine)

In Claude Code:

```
/plugin marketplace add shelly-nas/shelly-fundamentals
/plugin install shelly-fundamentals@shelly-nas
```

## Koppelen aan een app-repo

Zet [`plugins/shelly-fundamentals/app-template/.claude/settings.json`](plugins/shelly-fundamentals/app-template/.claude/settings.json)
in de app-repo als `.claude/settings.json`. Wie de repo opent, krijgt de marketplace en de plugin
dan voorgesteld. Als vangnet, voor het geval de plugin niet laadt (bijvoorbeeld in een
cloudsessie), staat de kern van de regels ook in
[`app-template/CLAUDE.md`](plugins/shelly-fundamentals/app-template/CLAUDE.md). `/nieuwe-app` zet beide bestanden automatisch neer.

## Nieuwe app

In een lege repo:

```
/nieuwe-app boodschappen-app boodschappen
```

## Wijzigen

Pas een skill of template aan, verhoog `version` in `plugins/shelly-fundamentals/.claude-plugin/plugin.json`
en in `.claude-plugin/marketplace.json`, en push. Haal de wijziging lokaal binnen met
`/plugin marketplace update shelly-nas`.

Bron van de huidige standaarden: `shelly-nas/FinanceApp` (compose, workflows), het Web App Template uit Claude Design (design) en
`shelly-nas/shared-workflows`. `backend-patronen`, `testen`, `verificatie`, `shelly-review` en `/klaar` zijn een
bewerking van een selectie uit [everything-claude-code](https://github.com/affaan-m/everything-claude-code)
(MIT, © Affaan Mustafa), herschreven voor deze stack. Niet overgenomen: de rest van die repo (andere talen,
agents en hooks), omdat die in elke sessie context kost of al in Claude Code zit.
