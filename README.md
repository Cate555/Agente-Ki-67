# Agente de muestreo activo para estimar el índice Ki-67

Agente racional, decisión-teórico, que decide secuencialmente que campos observar en una lámina de inmunohistoquímica Ki-67 para localizar el hotspot (zona de mayor proliferación) y estimar su índice con la menor incertidumbre posible bajo un presupuesto máximo de observaciones. La deliberación usa el valor de la información (VoI) sobre una creencia Beta-Binomial espacial.

El aporte es el agente con la política de decisión de dónde mirar, la percepción que sería el conteo de núcleos positivos/negativos) ocurre a partir de las etiquetas del conjunto de datos.

## Estado

En construcción. Ver hoja de ruta por etapas al final.

## Instalación

```bash
python -m venv .venv
. .venv/Scripts/activate      # Windows (PowerShell: .venv\Scripts\Activate.ps1)
pip install -r requirements.txt
```
Requiere **Python 3.13**

## Datos
El entorno se construye desde **IHC4BC** (Akbarnejad et al., 2023), usando **solo Ki-67**.
Los datos (CC BY-NC-SA 4.0) no se redistribuyen en este repositorio. Para descargarlos:
```bash
git clone https://gitlab.com/ihc4bc-dataset/labels.git <RUTA>/IHC4BC_Ki67/labels
```

## Reproducir la tabla principal
```bash
pip install -r requirements.txt
pip install -e .
python scripts/run_experiments.py --data <RUTA>/IHC4BC_Ki67/labels/Labels/Labels_Ki67
```

## Pruebas unitarias
```bash
python -m pytest
```

## Estructura

```
agente-ki67-muestreo-activo/
├── src/agente_ki67/     # paquete: entorno, creencia, política, líneas base, métricas, trazas
├── scripts/             # run_experiments.py (comando único de reproducción)
├── tests/               # pruebas unitarias (pytest)
├── results/             # tabla_principal.csv (reproducible)
├── traces/              # trazas auditables de los episodios reportados
└── data/                # solo instrucciones (los datos se almacenan en el SSD)
```

## Fuentes y uso de IA

## Licencia
Los datos de IHC4BC son **CC BY-NC-SA 4.0**.



