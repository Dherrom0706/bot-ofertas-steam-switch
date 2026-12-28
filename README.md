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

Scoring TF-IDF explicable por géneros y reglas de aviso para construir el
digest de máximo 5 ofertas. Docker y la tarea diaria de Windows vendrán en
cortes posteriores.
