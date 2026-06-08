# Analisis de Datos enviados por empresa mandante

## Descripcion
Se nos ha entregado un conjunto de datos en formato CSV y Excel para analizarlos y cruzarlos con videos del recorrido del bus.

## Requisitos
- Python 3.12 o superior
- Entorno virtual `.venv`
- Dependencia `python-calamine` instalada en `.venv`
- Los videos deben estar en `./video/mayo/`

## Insumos
- `data/Número total de pasajeros cargados por vehículos_2026-05-04_2026-05-05.xlsx`
- `video/mayo/`
- `mayo.csv`

## Como ejecutar el cruce de pasajeros

1. Crear el entorno virtual:
```bash
python -m venv .venv
```

2. Instalar la dependencia necesaria:
```bash
.venv/bin/pip install python-calamine
```

3. Colocar los videos en:
```text
./video/mayo/
```

4. Ejecutar el cruce:
```bash
./cruzar_mayo_pasajeros.py
```

5. Se genera el archivo:
```text
mayo_cruce_pasajeros.csv
```

## Que hace el script
- Lee la secuencia de videos en `./video/mayo/`
- Usa `mayo.csv` como base de coordenadas y momentos
- Cruza cada momento con el bloque anterior de 10 minutos del archivo de pasajeros
- Genera un CSV final con `momento`, `dia`, `hora`, `coordenada`, `bloque_pasajeros` y `total_pasajeros`

## Ejemplo de ejecucion de video individual
```bash
.venv/bin/python track_bus_users.py "video/mayo/00000817(24092603020)-260504-134624-140124-01.mp4" --display
```
