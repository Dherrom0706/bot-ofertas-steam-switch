# Bot de ofertas Steam / Switch 2

Bot personal para preparar un digest diario de máximo 5 ofertas de videojuegos
de los géneros que le interesan a Dionisio: roguelike/roguelite, survival,
shooters, cozy y extraction shooters. No compra nada ni modifica ninguna
wishlist.

## Estado

Primer corte (28-12-2026): parser de ofertas con el esquema de
IsThereAnyDeal y datos de ejemplo en euros.

Segundo corte (28-12-2026): las ofertas se guardan en SQLite
(`data/deals.db`, fuera de Git) y se filtran por géneros. Los géneros de
ejemplo viven en `data/sample_genres.json`, separados de la respuesta de
IsThereAnyDeal porque su API no los trae en las ofertas.

La CI de GitHub Actions (`.github/workflows/ci.yml`) ejecuta las pruebas y
la demo con Python 3.12 y 3.13 en cada push a `main` y en cada pull
request hacia `main`.

Tercer corte (28-12-2026): scoring TF-IDF explicable por géneros
(`src/deals_bot/scoring.py`, sin librerías) mezclado con el descuento y la
cercanía al mínimo histórico. El digest se queda con máximo 5 ofertas con
encaje de géneros y descuento mínimo del 30 %, cada una con su explicación.

Cuarto corte (28-12-2026): los juegos ya poseídos se excluyen antes de
puntuar (`src/deals_bot/library.py`). La lista real irá en
`data/owned_games.json`, fuera de Git por ser un dato personal; en el repo
solo va la de ejemplo, `data/sample_owned.json`. Si existe la lista real,
manda ella.

Quinto corte (28-12-2026): conexión automática con Steam. Si el `.env`
local tiene `STEAM_API_KEY` y `STEAM_ID64`, cada ejecución sincroniza la
biblioteca con `GetOwnedGames` y la fusiona con la lista local sin borrar
entradas manuales (Switch 2). Sin credenciales o sin respuesta de Steam,
avisa y sigue con la lista local.

IsThereAnyDeal ha pausado el registro de nuevas apps y espera reabrirlo en el
primer trimestre de 2027, así que todavía no hay clave real ni llamadas a la
API. Cuando se pueda registrar la app, la clave irá en la variable de entorno
`ITAD_API_KEY` (ver `.env.example`) y el cliente pedirá ofertas con país `ES`.

Los precios de `data/sample_deals.json` son inventados para probar el parser:
no son ofertas reales.

## Ejecutar la demo

```powershell
python main.py
```

## Ejecutar las pruebas

```powershell
python -m unittest discover -s tests -v
```

## Siguiente paso

Preparar la tarea diaria de Windows. Docker vendrá en un corte posterior,
otro día.
