---
name: release-deploy
description: Build- en deploypijplijn van shelly-nas apps: elke push naar main gaat direct naar productie (geen acceptatieomgeving, geen PR-review), de persistente productiedatabase in een extern Docker-volume en de herbruikbare workflows uit shelly-nas/shared-workflows. Gebruik bij het opzetten of aanpassen van .github/workflows (CI, deploy), rollbacks, GitHub-variabelen en -secrets, of de deploy naar de NAS.
---

# Build en deploy

## De flow

1. **Commit en push direct naar `main`.** Er is geen acceptatieomgeving en een PR of goedkeuring is
   niet nodig.
2. **Een push naar `main` is releasen.** Elke push naar `main` bouwt de images, getagd met de commit
   (en `latest`), draait tegelijk de CI, en deployt pas naar productie met `IMAGE_TAG=<commit>` als de
   CI geslaagd is. Faalt een test, dan blijft de vorige versie draaien.
3. **Controleer vóór de push** (skill `verificatie`): typecheck, lint, tests en build. Wat op `main`
   komt, staat een paar minuten later live.

Een feature-branch met een PR mag nog, bijvoorbeeld voor groot werk dat je in stappen wilt bekijken,
maar is niet verplicht en heeft geen review nodig: mergen is dan de release. Zet in elke repo
*Settings → General → Automatically delete head branches* aan, dan verwijdert GitHub zo'n branch na de merge.

Er is geen release-PR: wat in productie draait is altijd een commit op `main`. Elke productiedeploy
krijgt wel een versienummer (zie *Versies*).

## Versies

Elke deploy van `main` is een release met een versienummer `X.Y.Z`, afgeleid uit de
Conventional Commits (skill `conventional-commits`) sinds de vorige release-tag `vX.Y.Z`: de
commitberichten op `main` (bij een squash-merge de PR-titel).

| Sinds de vorige release | Voorbeeld |
|---|---|
| een breaking change (`feat!:`, `fix(api)!:`, of `BREAKING CHANGE:` in de body) | `1.4.2` → `2.0.0` |
| een `feat:` | `1.4.2` → `1.5.0` |
| al het andere (`fix:`, `chore:`, `docs:`, ...) | `1.4.2` → `1.4.3` |

- **Alle apps gebruiken deze flow** (`templates/deploy.yml`), behalve `boekhouding` (die deployt per
  commit zonder versie, op verzoek van de eigenaar). Geen release-please of eigen
  versiebeheer. Er is dus geen release-PR: `CHANGELOG.md` wordt niet meer bijgehouden, de
  GitHub-releases met gegenereerde notes nemen dat over.
- `deploy.yml` roept eerst `shared-workflows/release-version.yml` aan; `deploy-production.yml`
  zet de versie als `APP_VERSION` in de `.env` en maakt **pas na een geslaagde deploy** de tag `vX.Y.Z`
  en een GitHub-release met gegenereerde release notes. Een mislukte deploy laat dus geen
  release achter. Daarvoor heeft `deploy.yml` `contents: write` nodig.
- **Elke app toont zijn versie**: `GET /api/health` geeft `{ status, version }`
  met `version` uit `APP_VERSION` (een volledige commit ingekort tot 7 tekens, lokaal de versie uit
  `package.json`), en de app toont hem onderaan het menu met een herlaadknop (`AppVersion`, skill
  `web-app`): "Version 1.5.0". Een app zonder menu (één pagina) zet hem onderaan de pagina. In
  `docker-compose.prod.yml` krijgt de server `APP_VERSION: ${APP_VERSION:-${IMAGE_TAG}}`.
- **De eerste release is een bewuste stap.** Zolang er geen tag is, krijgt een deploy geen versie
  en meldt de app zijn commit. Start de eerste release met *Actions → deploy.yml → Run workflow*,
  versie `1.0.0`. Daarna telt elke push naar `main` vanzelf door. Een bestaande app neemt de workflow over en
  wacht met die eerste release tot hij er klaar voor is.
- *Run workflow* met een versie forceert ook een bewuste sprong (bijvoorbeeld `2.0.0` bij een grote
  herbouw); die moet hoger zijn dan de vorige release.
- Een redeploy of rollback naar een commit met een release-tag houdt die versie. Een rollback naar een
  andere branch meldt de vorige release plus de commit (`1.4.2+abc1234`) en maakt geen release.

**Opnieuw deployen of terugrollen:** *Actions → deploy.yml → Run workflow*, zonder versie. Kies als ref
`main` voor een redeploy, of een release-tag (`v1.4.2`) of branch op een eerdere commit voor een rollback (of revert de commit en
push die revert naar `main`: dat is ook een gewone deploy). Een re-run van mislukte jobs gebruikt de oude versie
van de gedeelde workflows; start na een fix daarin dus een nieuwe run.

Migraties worden bij een rollback **niet** teruggedraaid (zie `database-migraties`). Dat gaat goed
zolang ze additief zijn. `shared-workflows/deploy-production.yml` verwijdert de `.env` op de NAS na elke deploy. Draaiende
containers houden hun environment, en dankzij `restart: always` komen ze na een reboot vanzelf terug.
Alleen een handmatige `docker compose up` op de NAS heeft de `.env` nodig.

**De eerste deploy van een bestaande app:** controleer of `init.sql` sinds de database in productie is
aangemaakt veranderd is zonder migratie. CI bouwt zijn database uit `init.sql` en ziet dat
niet. Test een nieuwe migratie tegen een database met het vorige schema.

## Productiedata

De productiedatabase staat in een **extern Docker-volume met een vaste naam**, `__APP__-db-data`
(zie `docker-traefik`). Daardoor:

- maakt de eerste deploy het volume aan (`persistent_volumes` van `deploy-production.yml`), en
  hergebruikt elke volgende deploy, ook elke push naar `main`, hetzelfde volume met dezelfde data;
- verwijdert `docker compose down -v` het niet, want compose beheert een extern volume niet;
- laten de opschoonstappen het staan: die verwijderen alleen anonieme volumes;
- hangt de naam niet af van de map of de compose-projectnaam. Weggooien is altijd een bewuste
  `docker volume rm __APP__-db-data`.

Zet dezelfde naam in `docker-compose.prod.yml` (`volumes: db_data: name:`) en in `deploy.yml`
(`persistent_volumes`). Draaide de app al met een named volume, gebruik dan de naam van **dat**
volume (`docker volume ls`), dan gaat de bestaande data zonder kopiëren mee.

## Templates in deze skillmap

| Template | Doel in de app-repo |
|---|---|
| `templates/deploy.yml` | `.github/workflows/deploy.yml` |
| `templates/ci.yml` | `.github/workflows/ci.yml` (Node-backend; roept `shared-workflows/ci-node-postgres.yml` aan) |
| `templates/ci-python.yml` | `.github/workflows/ci.yml` bij een Python-backend (zelfstandig; server-stappen vervangen, zie hieronder) |

Vervang `__APP__`, `__SUBDOMAIN__`, `__DB_USER__` en `__DB_NAME__` net als bij `docker-traefik`.

### Afwijkende repo's

**App in een submap** (bijvoorbeeld `app/`, naast andere inhoud in dezelfde repo). Workflows staan
altijd in `.github/workflows/` in de root van de repo, dus alle paden krijgen de submap erbij:
- `context: ./app/server` (en `./app/client`, `./app/database`) bij `build-push-image.yml`
- `compose_file: app/docker-compose.prod.yml`: `deploy-production.yml` leest hem relatief aan de
  root van de checkout
- `cache-dependency-path` en `working-directory` in de CI
- een `paths:`-filter (`'app/**'` plus het workflowbestand zelf) op `push` in `deploy.yml` en op
  `push`/`pull_request` in `ci.yml`. Zo deployt een commit die alleen de rest van de repo raakt niets.


## Herbruikbare workflows (`shelly-nas/shared-workflows`)

Gebruik altijd deze workflows. Kopieer hun stappen niet naar de app. De README van die repo
beschrijft ze volledig. In het kort:

**`build-push-image.yml`**: één image per aanroep, dus één job per service.
- inputs: `registry`, `image_tag` (volledige tag; meerdere tags gescheiden door een komma),
  `context` (map met de Dockerfile), `runner` (standaard `shelly`)
- secrets: `registry_password`

**`deploy-production.yml`**
- inputs: `registry`, `deploy_directory` (altijd `/volume1/docker/__APP__`), `compose_file`
  (`docker-compose.prod.yml`), `image_tag` (de commit), `persistent_volumes` (altijd
  `__APP__-db-data`, zie *Productiedata*), `version` en `release` (uit `release-version.yml`), plus de
  optionele `runner`, `health_check_delay`, `prune_images` en `prune_age`
- stopt en start de stack met `--remove-orphans`: containers van services die niet meer in de
  compose staan (bijvoorbeeld een oudere opzet met één app-container) verdwijnen mee
- secrets: `registry_username`, `registry_password`, `env_file_content` (regels in de vorm `KEY=VALUE`, worden de `.env` op de NAS)

**`ci-node-postgres.yml`**: de CI hieronder, voor een Node-backend.
- inputs: `db_user`, `db_name`, `seed_check_table` (tabel waarvan het aantal rijen gelijk moet blijven
  als de seed opnieuw draait), `migrate_command` (draait `runMigrations()`), plus de optionele
  `node_version`, `typecheck_projects`, `client_directory`, `server_directory`, `init_sql`, `seed_sql`
  en `migrations_directory`

`build-push-image` en `deploy-production` draaien op de self-hosted runner **`shelly`** op de NAS.
CI en de release-stap van `deploy-production.yml` draaien op `ubuntu-latest`.

**Opschonen.** `deploy-production.yml` ruimt na elke run de NAS op, ook als de deploy mislukt:
images die geen enkele container gebruikt, losse anonieme volumes en losse build-cache. Images van
draaiende **en** gestopte containers blijven staan, en named volumes worden nooit geprunet. Alles wat
weg is, staat nog in de registry. Een rollback werkt dus gewoon. De productiedatabase staat in een
extern volume; dat raakt geen prune. Met `prune_age` (bijv. `168h`) houd je recente images
nog even vast; `prune_images: false` zet het opschonen uit.

## Instellingen in de GitHub-repo

| Soort | Naam | Inhoud |
|---|---|---|
| Variable | `REGISTRY_URL` | registry-host |
| Variable | `REGISTRY_USERNAME` | registry-gebruiker |
| Variable | `DB_USER`, `DB_NAME` | databasegebruiker en -naam |
| Variable | `TZ` (optioneel) | standaard `Europe/Amsterdam` |
| Secret | `REGISTRY_PASSWORD` | registry-wachtwoord |
| Secret | `DB_PASSWORD` | databasewachtwoord productie |
| Secret | overige app-geheimen | bijvoorbeeld `ANTHROPIC_API_KEY` voor AI-apps |

Komt er een nieuwe omgevingsvariabele bij de server? Voeg hem dan op **alle** plekken toe:
`environment:` in `docker-compose.prod.yml`, `env_file_content` in `deploy.yml`, en `.env.example`.

## CI

CI draait op elke push en elke PR (met `concurrency`, zodat een nieuwere push de lopende run annuleert).
Op `main` draait hij niet zelfstandig: `deploy.yml` roept `ci.yml` aan (`workflow_call`) en de
`deploy`-job heeft `needs: [ci, ...]`, dus de deploy wacht op de tests. De images bouwen intussen al.
Zet daarom in `ci.yml` `branches-ignore: [main]` op `push` en `workflow_call:` erbij, en gebruik
`group: ci-${{ github.workflow }}-${{ github.ref }}` als concurrency-groep (zie `templates/ci.yml`).
Werkt de CI met secrets, geef die dan door met `secrets: inherit` op de `ci`-job.
Bij een Node-backend doet `shared-workflows/ci-node-postgres.yml` dit allemaal; de app geeft alleen de
inputs mee (`templates/ci.yml`). Minimaal:
- typecheck en tests van client en server
- een Postgres-servicecontainer waarop `init.sql` en `seed.sql` worden toegepast, en de seed
  nog een keer (dat moet een no-op zijn)
- een controle op dubbele migratienummers, en alle migraties twee keer toepassen
- coverage van client en server met een minimum (`client_coverage_threshold`, `server_coverage_threshold`,
  standaard 80% voor een nieuwe app; skill `testen`)

**Node-backend in JavaScript, zonder build.** `ci-node-postgres.yml` draait altijd `tsc --noEmit` per
project in `typecheck_projects` (een lege lijst kan niet: een matrix moet minstens één waarde hebben) en
`npm run build` in de server. Een JS-server zonder build-script faalt daarop. Schrijf dan een eigen
`ci.yml` met dezelfde stappen (zie de jobs in `ci-node-postgres.yml`): een clientbuild in plaats van
de typecheck, en geen serverbuild. Een ESM-server roept zijn migraties aan via een dynamische import,
bijvoorbeeld:

```yaml
      - name: Apply pending migrations twice
        working-directory: server
        run: |
          for run in 1 2; do
            node -e "import('./src/db.js').then(async (db) => { await db.migreer(); await db.pool.end(); }).catch((e) => { console.error(e); process.exit(1); })"
          done
```

Gebruik voor de Postgres-service dezelfde major als `database/Dockerfile`, via
`mirror.gcr.io/library/postgres:<versie>-alpine` (de runners van GitHub lopen tegen de pull-limiet van
Docker Hub aan). Wordt een JS-backend de norm, maak dan de typecheck en de build optioneel in
`ci-node-postgres.yml` in plaats van dit per app te kopiëren.

Voor een **Python-backend** is er nog geen gedeelde workflow. Neem `templates/ci-python.yml` en
vervang daarin de server-stappen door:

```yaml
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
          cache-dependency-path: server/requirements.txt
      - run: pip install -r requirements.txt pytest
        working-directory: server
      - run: pytest
        working-directory: server
```
