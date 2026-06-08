# Analisis de Datos enviados por empresa mandante

## Instalacion
Este documento contempla solo `cruzar_mayo_pasajeros.py`.

1. Crear el entorno virtual:
```bash
python -m venv .venv
```

2. Instalar la dependencia necesaria:
```bash
.venv/bin/pip install python-calamine
```

3. Crear el directorio requerido:
```bash
mkdir -p data
```

4. Colocar los archivos de entrada .csv (son 2 archivos) en:
```text
data/
archivo1.csv
archivo2.csv
```

## Descripcion
Se nos ha entregado un conjunto de datos en formato CSV y Excel para analizarlos y cruzarlos con videos del recorrido del bus.

## Requisitos
- Python 3.12 o superior
- Entorno virtual `.venv`
- Dependencia `python-calamine` instalada en `.venv`

## Insumos (ejemplo)
- `data/Número total de pasajeros cargados por vehículos.xlsx`
- `data/ventas-por-bus.xlsx`

## Como ejecutar el cruce de pasajeros

1. Ejecutar el cruce:
```bash
./cruzar_mayo_pasajeros.py
```

2. Se genera el archivo:
```text
mayo_cruce_pasajeros.csv
```

## Que hace el script
- Usa `mayo.csv` como base de coordenadas y momentos
- Cruza cada momento con el bloque anterior de 10 minutos del archivo de pasajeros
- Genera un CSV final con `momento`, `dia`, `hora`, `coordenada`, `bloque_pasajeros` y `total_pasajeros`
