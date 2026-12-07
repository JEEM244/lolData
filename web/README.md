# lolData Web

Dashboard local para analizar el historial exportado por el extractor.

## Ejecutar

Desde la raíz del repositorio:

```powershell
py -m http.server 5500
```

Abre http://localhost:5500/web/

## Cargar datos

1. Ejecuta primero `python main.py` para actualizar los archivos.
2. En el dashboard, pulsa **Importar datos**.
3. Selecciona `exports/partidas_indice.json`.
4. Después selecciona `exports/partidas_detalle.jsonl` cuando el navegador lo solicite.

El índice contiene los resultados personales y el JSONL aporta datos adicionales como el queue ID. El dashboard no carga estadísticas de demostración: los números aparecen únicamente cuando importas tus archivos.

## Privacidad

Los archivos se leen localmente con el navegador File API. No se suben a un servidor. Las imágenes de campeones se cargan desde Data Dragon de Riot cuando hay conexión; el resto de los datos permanece en el navegador.

## Funciones actuales

- Resumen de partidas, win rate y KDA.
- Filtros por cola y periodo.
- Distribución de partidas por rol.
- Champion pool ordenado por frecuencia y win rate.
- Análisis automático: resultados por rol, campeón destacado, ritmo de partida y cambios entre la mitad antigua y reciente del historial.
- Data Lab: CS/min, daño/min, visión/min y días activos.
- Las comparaciones por campeón o rol requieren al menos 5 partidas; las tendencias generales requieren al menos 10.
- Las conclusiones son descriptivas y no atribuyen causalidad ni predicen resultados.
- Historial reciente con búsqueda por campeón.
- Interfaz adaptable a móvil y escritorio.

## Notas

La versión inicial usa HTML, CSS y JavaScript sin dependencias ni base de datos. Los datos de cola requieren el archivo JSONL. Las partidas cuyo rol Riot no pudo identificar se muestran como "SIN ROL".
