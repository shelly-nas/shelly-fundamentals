---
description: Rond een wijziging af - verificatie, review, Conventional Commit en direct naar main (en dus productie)
argument-hint: "[optioneel: korte omschrijving voor het commitbericht]"
---

Rond de huidige wijziging af volgens de shelly-nas standaarden. Extra context: $ARGUMENTS

Er is geen acceptatieomgeving en geen PR-review: een push naar `main` gaat direct naar productie.
Stap 1 en 2 zijn dus de laatste controle.

## 1. Verificatie

Volg de skill `verificatie` voor elk gewijzigd project: typecheck, lint, tests met coverage (minimaal 80%,
skill `testen`) en build. Faalt er iets, los het op en begin opnieuw bij deze stap. Lukt dat niet, stop
dan en meld wat er faalt; push niets met falende checks.

## 2. Review

Review de diff met de skill `shelly-review`. Los alle kritieke en hoge bevindingen op en draai daarna
stap 1 opnieuw. Noem bevindingen die je bewust laat staan, met de reden, in de body van het commitbericht.

## 3. Commit

Commit volgens de skill `conventional-commits`: één logische wijziging per commit, schemawijziging en
migratie samen. Het commitbericht op `main` bepaalt de volgende versie (skill `release-deploy`), dus
gebruik `feat:`, `fix:` of `feat!:` bewust. Zet bij een migratie of breaking change het migratiepad in
de body.

## 4. Naar main

Werk je op een branch, zet de commits dan op `main` (rebase of fast-forward, geen merge commit) en push
met `git push origin main`. Ben je al op `main`, push dan direct. Mislukt de push omdat `main` verder is,
doe dan `git pull --rebase` en draai stap 1 opnieuw voordat je weer pusht.

Meld daarna de commit, dat de deploy loopt (*Actions → deploy.yml*) en dat de wijziging na de deploy
live staat op `<subdomein>.shelly-nas.nl`.
