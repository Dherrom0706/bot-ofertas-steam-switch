# Bot de ofertas Steam / Switch 2

Bot personal para preparar un digest diario de máximo 5 ofertas de videojuegos
de los géneros que le interesan a Dionisio: roguelike/roguelite, survival,
shooters, cozy y extraction shooters. No compra nada ni modifica ninguna
wishlist.

## Estado

Primer corte (28-12-2026): parser de ofertas con el esquema de
IsThereAnyDeal y datos de ejemplo en euros.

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

Guardar las ofertas en SQLite y filtrarlas por géneros antes de construir el
digest. Docker y la tarea diaria de Windows vendrán en cortes posteriores.
