# lolData

Extractor personal de League of Legends para LAN. Riot API es la fuente principal; OP.GG y LeagueOfGraphs/Notte son fuentes auxiliares opcionales.

## Requisitos

- Python 3.11 o superior.
- API key de Riot.
- Conexión a Internet.
- Windows PowerShell, CMD, Linux o macOS.

**Compatibilidad OP.GG:** la versión actual de opgg.py (3.1.0) requiere Python 3.12+. En Python 3.11 el extractor sigue funcionando con Riot API y omite OP.GG automáticamente. Para usar OP.GG instala Python 3.12+ y ejecuta de nuevo la instalación de dependencias.

## Instalación

1. Clona el repositorio:
   git clone https://github.com/JEEM244/lolData.git
   cd lolData

2. Crea un entorno virtual:
   py -3.11 -m venv .venv

3. Actívalo en PowerShell:
   .\.venv\Scripts\Activate.ps1

4. Instala:
   python -m pip install --upgrade pip
   pip install -r requirements.txt

5. Copia .env.example a .env y completa las variables:
   Copy-Item .env.example .env

## Obtener la Riot API Key

1. Entra a https://developer.riotgames.com/.
2. Inicia sesión con tu cuenta Riot.
3. Abre el dashboard y copia tu Development API Key.
4. Pega la clave en RIOT_API_KEY dentro de .env.

Las Development API Keys expiran aproximadamente cada 24 horas y deben regenerarse desde el portal. No publiques .env ni compartas tu clave.

## Configuración

RIOT_API_KEY=RGAPI-...
NOTTE_API_KEY=
RIOT_ID=Nombre#TAG
NOTTE_PROFILE_URL=

Región fija:
- Routing regional account-v1 y match-v5: americas.
- Plataforma de la cuenta: LA1 (LAN).

NOTTE_PROFILE_URL es opcional. Debe apuntar al endpoint/flujo Notte que tú hayas configurado para ejecutar get_summoner_profile. No se inventa una URL pública universal. Si no existe esa configuración, la fuente se omite sin detener Riot API.

## Ejecución

   python main.py

Para una comprobación rápida de una sola partida, sin descargar timeline ni recorrer todo el historial:

   python smoke_test.py

El smoke test requiere `RIOT_API_KEY` y `RIOT_ID` en `.env`; devuelve código de salida 1 si no puede recuperar una partida o si la línea compactada supera 2048 bytes.

El proceso resuelve Riot ID a PUUID, pagina todos los IDs disponibles, omite detalles ya guardados, descarga detalle y timeline de partidas nuevas, compacta resultados e intenta consultar las fuentes externas.

## Archivos generados

Todos se guardan en exports/:
- partidas_indice.json: matriz compacta con cols y rows, una fila por partida.
- partidas_detalle.jsonl: una línea JSON compacta por partida. Los diez jugadores se guardan como arrays; pc describe sus columnas y tc las columnas de objetivos. Se recorta primero el timeline para acercarse al objetivo de 1.9 KB por línea.
- perfil_externo.json: datos que se pudieron recuperar de OP.GG y LeagueOfGraphs.

### Ejemplos de salida

Los exports reales se generan en tu computadora y no se guardan en Git. Por eso, los valores siguientes son **ilustrativos**: muestran el formato del compactador, pero no representan partidas reales de tu cuenta.

Ejemplo de `partidas_indice.json` con dos filas:

```json
{
  "riot_id": "Jugador#LAN",
  "region": "LAN",
  "cols": ["id", "fecha", "champ", "rol", "win", "k", "d", "a", "cs", "oro", "dmg", "vision", "dur", "modo"],
  "rows": [
    ["LA1_000000001", "2026-11-20", "Olaf", "JUNGLE", 1, 8, 4, 7, 151, 11342, 19800, 19, 1240, "CLASSIC"],
    ["LA1_000000002", "2026-11-19", "Gwen", "TOP", 0, 5, 6, 3, 184, 10820, 17400, 14, 1680, "CLASSIC"]
  ]
}
```

Una línea representativa de `partidas_detalle.jsonl` (se acortó `p` para que quepa en el ejemplo):

```json
{"id":"LA1_000000001","fecha":"2026-11-20","champ":"Olaf","rol":"JUNGLE","win":1,"k":8,"d":4,"a":7,"cs":151,"oro":11342,"dmg":19800,"vision":19,"dur":1240,"modo":"CLASSIC","queue":480,"pc":["n","team","champ","role","k","d","a","cs","oro","dmg","vision","items"],"p":[["Jugador1",100,"Olaf","JUNGLE",8,4,7,151,11342,19800,19,[0,6631,3047,3071,3091,0,0]],["Jugador2",100,"Ahri","MID",6,5,8,132,10200,16500,23,[0,3157,3020,3135,0,0,0]]],"tc":["team","win","tower","dragon","baron","herald","inhib"],"t":[[100,1,8,2,1,1,1],[200,0,3,1,0,0,0]],"tl":[[480000,"K",2,7,[1,3]],[720000,"O",4,"DRAGON","EARTH_DRAGON"]]}
```

En esta estructura, `p` contiene participantes, `t` contiene objetivos por equipo (`tc` describe sus columnas) y `tl` contiene los eventos resumidos del timeline. No deben confundirse `t` y `tl`.

Para unas 300 partidas, el índice normalmente queda por debajo de 150 KB. El detalle intenta mantenerse cerca de 1.9 KB por línea (menos de 2 KB como objetivo); si los datos fijos de participantes ya superan ese tamaño, la línea puede quedar por encima incluso después de recortar el timeline. En ese caso se registra una advertencia en `extractor.log`.

extractor.log contiene registros con timestamps. Conserva exports/partidas_detalle.jsonl para reanudar sin descargar de nuevo. La carpeta exports/ está excluida de Git para no subir datos personales de partidas.

## Rate limits y errores

El cliente espera 1.2 segundos entre llamadas Riot (aprox. 8.3 solicitudes cada 10 segundos), por debajo del límite conservador de 10 llamadas cada 10 segundos indicado en los términos de Development Key y también por debajo de 100 solicitudes cada 2 minutos descrito en el portal. Ante HTTP 429 respeta Retry-After y aplica backoff exponencial. Los errores de una partida se registran y no cancelan las demás.

- HTTP 404: cuenta, partida o recurso no encontrado; revisa Riot ID y región.
- HTTP 401/403: clave inválida, expirada o sin permisos.
- HTTP 429: límite alcanzado; el cliente espera antes de reintentar.

Los límites pueden variar por tipo de clave, endpoint y políticas vigentes. Respeta siempre la cabecera Retry-After.

## OP.GG y LeagueOfGraphs

opgg.py es una librería comunitaria no oficial que consulta servicios no documentados de OP.GG. Sus modelos pueden cambiar. El extractor solo exporta campos que logra reconocer; MMR o winrate pueden quedar nulos si la biblioteca no los proporciona.

La integración Notte depende del endpoint/flujo configurado por el usuario. Se envían riot_id, region=lan y match_limit=50. Se espera JSON con campos como current_rank, peak_ranks y recent_matches.

## Términos y uso responsable

- Riot API: https://developer.riotgames.com/docs/portal
- Riot API Terms: https://developer.riotgames.com/terms
- OP.GG.py: https://github.com/ShoobyDoo/OPGG.py

OP.GG.py, LeagueOfGraphs y Notte son servicios de terceros. Respeta sus términos, límites y políticas. Proyecto personal no afiliado ni respaldado por Riot Games, OP.GG, LeagueOfGraphs o Notte.

## Límites de los datos

Riot Match-V5 no expone literalmente todo lo que existe en el cliente. Los datos dependen de la retención de partidas y de los campos disponibles en el payload. Los roles se infieren principalmente de teamPosition y pueden aparecer como UNKNOWN. La compactación conserva datos analíticos y descarta runas, perks, challenges completos y datos redundantes.


## Dashboard web local

Se agregó una interfaz de análisis en `web/`. Ejecuta `py -m http.server 5500` desde la raíz y abre `http://localhost:5500/web/`. Importa `exports/partidas_indice.json` y `exports/partidas_detalle.jsonl` desde el navegador. Consulta `web/README.md` para más detalles. Los exports siguen excluidos de Git y se procesan localmente.
