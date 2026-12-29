---
name: estado
description: Resume el estado del proyecto, la rama actual, el trabajo en curso, el último corte y las issues abiertas.
disable-model-invocation: true
allowed-tools: Bash(git fetch --prune --quiet origin), Bash(git status *), Bash(git for-each-ref *), Bash(gh pr list *), Bash(gh issue list *), Bash(echo *)
---

# Estado del proyecto

## Datos

Rama actual, cambios locales y ramas remotas:

!`git fetch --prune --quiet origin || echo "AVISO: sin conexión con origin; datos remotos posiblemente antiguos"; git status --short --branch; git for-each-ref --sort=-committerdate --format="%(refname) | %(committerdate:short) | %(subject)" refs/remotes/origin`

Pull requests abiertas:

!`gh pr list --state open --limit 50 --json number,title,headRefName,isDraft || echo "AVISO: no se pudieron consultar las pull requests abiertas"`

Pull requests fusionadas recientes:

!`gh pr list --state merged --limit 10 --json number,title,headRefName,mergedAt || echo "AVISO: no se pudieron consultar las pull requests fusionadas"`

Issues abiertas:

!`gh issue list --state open --limit 50 --json number,title,labels || echo "AVISO: no se pudieron consultar las issues"`

## Respuesta

Resume los datos en castellano de España, en este orden:

1. **Proyecto**: una o dos frases a partir de «Estado actual» de `CLAUDE.md`.
2. **Rama actual**: nombre, cambios sin confirmar y commits por subir o bajar.
3. **En curso**: ramas remotas que existan, sin contar `main` ni `HEAD`, y pull requests abiertas. Une cada rama con su PR; si ya se fusionó, indícalo. Si no hay ramas ni PR, responde «No hay ninguna rama remota aparte de main ni pull requests abiertas».
4. **Último corte**: la PR con el `mergedAt` más reciente: número, título y fecha.
5. **Issues abiertas**: total y lista con número y título; si no hay, dilo.

Si aparece un AVISO, indica qué dato falta o puede estar anticuado; no lo inventes.
Si «Estado actual» contradice a Git o GitHub, señálalo en una línea.
Solo informa: no modifiques archivos, no cambies de rama y no ejecutes `main.py`.
