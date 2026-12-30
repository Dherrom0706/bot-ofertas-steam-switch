# CLAUDE.md

Este archivo orienta a Claude Code (claude.ai/code) cuando trabaja con el código de este repositorio. Las reglas de trabajo están en `.claude/rules/`.

## Proyecto

Bot personal que prepara un digest diario de máximo 5 ofertas de juegos (Steam / Switch 2) según los géneros favoritos del usuario. No compra nada ni modifica ninguna wishlist.

## Estado actual

- El digest funciona con ofertas y géneros de ejemplo; los precios son inventados. La sincronización con Steam es real si hay credenciales.
- `python main.py --enviar` manda el digest por Telegram. Todavía no hay tarea diaria: se activará a las 19:00 en Windows cuando haya precios reales.
- IsThereAnyDeal no está conectado: el registro de apps está pausado y se espera que reabra en el primer trimestre de 2027. `build_deals_request` solo construye la petición; nada la envía ni lee `ITAD_API_KEY`.
- Cada ejecución purga de la base de datos las ofertas caducadas y las no vistas en ella, antes de puntuar.

## Comandos

No hay dependencias de terceros ni paso de build o lint. Todo se ejecuta desde la raíz del repositorio.

```powershell
# Todos los tests
python -m unittest discover -s tests -v

# Un archivo
python -m unittest tests.test_scoring -v

# Un solo test
python -m unittest tests.test_scoring.ScoreDealsTest.test_minimum_cut_and_limit_apply

# Demo
python main.py

# Demo y envío por Telegram
python main.py --enviar
```

La demo escribe `data/deals.db` y, si `STEAM_API_KEY` y `STEAM_ID64` están definidas (en el entorno o en `.env`), llama a la API de Steam y reescribe `data/owned_games.json`. Solo con `--enviar` contacta con Telegram; necesita `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`, y si el envío falla termina con código 1.

La CI ejecuta los tests y después `main.py` como prueba de humo con Python 3.10, 3.12 y 3.13, sin credenciales. `pyproject.toml` declara `>=3.10`.

El paquete no se instala: `main.py` y cada archivo de tests añaden `src/` a `sys.path` antes de importar `deals_bot`.

En Claude Code, `/estado` resume el proyecto, la rama actual, el trabajo en curso, el último corte y las issues abiertas.

## Arquitectura

`main.py` conecta todo el flujo: sincronizar Steam → interpretar ofertas → guardar en SQLite → purgar → releer → excluir juegos poseídos → puntuar → componer el digest → imprimir → enviar (opcional).

- **Dos tipos de oferta.** `itad.Deal` es la oferta interpretada de la API. `storage.StoredDeal` envuelve un `Deal` con sus géneros y es lo que consumen `library.py` y `scoring.py`. Los géneros van aparte porque la respuesta de ofertas de IsThereAnyDeal no los trae; se unen por slug en `save_deals` (de momento, desde `data/sample_genres.json`).
- **Dos normalizaciones.** `library.normalize_title` hace comparables los slugs de ITAD y los títulos de Steam (minúsculas, sin acentos y con los signos convertidos en espacios). `storage.normalize_genre` deja los géneros en minúsculas y con guiones. Compara títulos y géneros solo a través de ellas.
- **Juegos poseídos.** `data/owned_games.json` (personal, fuera de Git) sustituye a `data/sample_owned.json` cuando existe. La sincronización con Steam solo reemplaza las entradas con `"source": "steam"`; las manuales, como los juegos de Switch 2, deben conservarse. Los fallos de Steam lanzan `SteamError`; `main.py` avisa y sigue con la lista local.
- **Scoring.** Los juegos poseídos se quitan antes de calcular el TF-IDF para que no influyan en la rareza de los géneros. Las ofertas sin géneros coincidentes o con menos de un 30 % de descuento se descartan, pero sí cuentan para esa rareza. Los pesos y límites son constantes al principio de `scoring.py`. `ScoredDeal` guarda cada componente de la puntuación porque cada línea del digest debe explicar por qué entra.
- **Digest y envío.** `digest.build_digest` compone un único texto plano para consola y Telegram. La API de Telegram lleva el token en la URL: `TelegramError` nunca debe incluir la URL ni la excepción original.
- **Almacenamiento.** Las ofertas son únicas por `(game_id, shop_name)` y se actualizan si ya existen; el dinero se guarda en céntimos enteros y las fechas, en UTC. `purge_stale_deals` borra siempre las caducadas, y las no vistas solo si en esa sincronización se guardó alguna; necesita el mismo `now` que `save_deals`.
