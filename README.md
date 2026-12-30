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
la demo con Python 3.10, 3.12 y 3.13 en cada push a `main` y en cada pull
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

Sexto corte (30-12-2026): envío del digest por Telegram con
`python main.py --enviar` (`src/deals_bot/telegram.py`, sin librerías). Si
ninguna oferta pasa el filtro, llega un aviso breve.

Séptimo corte (30-12-2026): las ofertas caducadas salen de la base de datos y
del digest. Cada ejecución guarda la caducidad (`expiry`) y purga las ofertas
caducadas y las que no ha vuelto a ver. Si una sincronización llega vacía, se
conservan las de la anterior que sigan vigentes.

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

## Recibir el digest por Telegram

1. En Telegram, abre un chat con [@BotFather](https://t.me/BotFather), envía
   `/newbot` y sigue los pasos. Te dará el token del bot.
2. Guarda el token en el `.env` local, en `TELEGRAM_BOT_TOKEN`.
3. Abre el chat con tu bot nuevo y envíale cualquier mensaje: un bot no puede
   escribirte primero.
4. Abre en el navegador `https://api.telegram.org/bot<TOKEN>/getUpdates`,
   cambiando `<TOKEN>` por el tuyo. Tu chat ID es el número de
   `message.chat.id`. Si `result` sale vacío, envía otro mensaje al bot y
   recarga la página.
5. Guarda ese número en el `.env`, en `TELEGRAM_CHAT_ID`.

> **Aviso:** esa URL contiene el token, y quien lo tenga controla tu bot. No
> la pegues nunca en chats, capturas, issues ni logs, y bórrala del historial
> del navegador al terminar. Si se filtra, genera un token nuevo con `/revoke`
> en BotFather y actualiza el `.env`.

Después, envía el digest:

```powershell
python main.py --enviar
```

Sin `--enviar` solo se muestra en la consola. Si el envío falla, el programa
muestra el motivo y termina con código 1.

## Ejecutar las pruebas

```powershell
python -m unittest discover -s tests -v
```

## Siguiente paso

Cuando reabra el registro, conectar IsThereAnyDeal. La tarea diaria de
Windows, a las 19:00, se activará cuando haya precios reales. Docker vendrá en
un corte posterior.
