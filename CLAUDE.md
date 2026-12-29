# CLAUDE.md

Este archivo orienta a Claude Code (claude.ai/code) cuando trabaja con el código de este repositorio. Se mantiene en castellano de España.

## Proyecto

Bot personal que prepara un digest diario de máximo 5 ofertas de juegos (Steam / Switch 2) según los géneros favoritos del usuario. No compra nada ni modifica ninguna wishlist. El README, los docstrings, los comentarios, la salida del programa y los mensajes de commit van en castellano; los identificadores, en inglés.

## Reglas de trabajo

- No ejecutes `main.py` sin que el usuario te lo pida: escribe en disco y puede llamar a la API de Steam.
- No toques ni leas el `.env` ni los datos reales de `data/` (`owned_games.json`, `deals.db`); nunca deben entrar en Git.
- Trabajamos en cortes pequeños: una rama por corte, un commit, pull request y CI en verde antes de fusionar.
- Los tests no llaman a la red; usan datos de ejemplo.

## Comandos

No hay dependencias de terceros ni paso de build o lint. Todo se ejecuta desde la raíz del repositorio.

```powershell
# Todos los tests
python -m unittest discover -s tests -v

# Un archivo
python -m unittest tests.test_scoring -v

# Un solo test
python -m unittest tests.test_scoring.ScoreDealsTest.test_minimum_cut_and_limit_apply

# Demo (solo si el usuario la pide)
python main.py
```

La demo escribe `data/deals.db` y, si `STEAM_API_KEY` y `STEAM_ID64` están definidas (en el entorno o en `.env`), llama a la API de Steam y reescribe `data/owned_games.json`.

La CI ejecuta los tests y después `main.py` como prueba de humo con Python 3.12 y 3.13, sin credenciales, así que la demo debe seguir funcionando solo con los datos de ejemplo. `pyproject.toml` declara `>=3.10`.

El paquete no se instala: `main.py` y cada archivo de tests añaden `src/` a `sys.path` antes de importar `deals_bot`. Los tests nuevos necesitan esas mismas líneas.

## Arquitectura

`main.py` conecta todo el flujo: sincronizar Steam → interpretar ofertas → guardar en SQLite → releer → excluir juegos poseídos → puntuar → imprimir.

- **Dos tipos de oferta.** `itad.Deal` es la oferta interpretada de la API. `storage.StoredDeal` envuelve un `Deal` con sus géneros y es lo que consumen `library.py` y `scoring.py`. Los géneros van aparte porque la respuesta de ofertas de IsThereAnyDeal no los trae; se unen por slug en `save_deals` (de momento, desde `data/sample_genres.json`).
- **IsThereAnyDeal aún no está conectado.** El registro de nuevas apps está pausado y se espera que reabra en el primer trimestre de 2027. `build_deals_request` solo construye la petición; nada la envía ni lee `ITAD_API_KEY`. Los precios de `data/sample_deals.json` son inventados.
- **Dos normalizaciones.** `library.normalize_title` hace comparables los slugs de ITAD y los títulos de Steam (minúsculas, sin acentos y con los signos convertidos en espacios). `storage.normalize_genre` deja los géneros en minúsculas y con guiones. Compara títulos y géneros solo a través de ellas.
- **Juegos poseídos.** `data/owned_games.json` (personal, fuera de Git) sustituye a `data/sample_owned.json` cuando existe. La sincronización con Steam solo reemplaza las entradas con `"source": "steam"`; las manuales, como los juegos de Switch 2, deben conservarse. Los fallos de Steam lanzan `SteamError`; `main.py` avisa y sigue con la lista local.
- **Scoring.** Los juegos poseídos se quitan antes de calcular el TF-IDF para que no influyan en la rareza de los géneros. Las ofertas sin géneros coincidentes o con menos de un 30 % de descuento se descartan, pero sí cuentan para esa rareza. Los pesos y límites son constantes al principio de `scoring.py`. `ScoredDeal` guarda cada componente de la puntuación porque cada línea del digest debe explicar por qué entra.
- **Almacenamiento.** Las ofertas son únicas por `(game_id, shop_name)` y se actualizan si ya existen; el dinero se guarda en céntimos enteros. Nada borra las ofertas caducadas y el digest puntúa todo lo guardado: hay que resolverlo antes de usar datos reales de la API.
