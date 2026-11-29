# Agente de muestreo activo para estimar el índice Ki-67

Agente racional, decisión-teórico, que decide secuencialmente qué campos observar en una lámina de inmunohistoquímica Ki-67 para localizar el hotspot (zona de mayor proliferación) y estimar su índice con la menor incertidumbre posible bajo un presupuesto máximo de observaciones. La deliberación usa el valor de la información (VoI) sobre una creencia Beta-Binomial espacial.

El aporte es el agente con la política de decisión de dónde mirar, la percepción que sería el conteo de núcleos positivos/negativos, ocurre a partir de las etiquetas del conjunto de datos.

## Instalación

```bash
python -m venv .venv
. .venv/Scripts/activate      # Windows (PowerShell: .venv\Scripts\Activate.ps1)
pip install -r requirements.txt
pip install -e .
```
Requiere **Python 3.13**. Las dependencias están fijadas en `requirements.txt`. El `pip install -e .` instala el paquete `agente_ki67` para que los scripts y las pruebas lo puedan importar.

## Datos
El entorno se construye desde **IHC4BC** (Akbarnejad et al., 2023), usando **solo Ki-67**.
Los datos (CC BY-NC-SA 4.0) no se redistribuyen en este repositorio. Para descargarlos:
```bash
git clone https://gitlab.com/ihc4bc-dataset/labels.git <RUTA>/IHC4BC_Ki67/labels
```
El agente solo usa las etiquetas (CSV con número de núcleos e intensidad DAB por campo), no las imágenes. El argumento `--data` acepta la carpeta `Labels/Labels_Ki67` o un `.zip` con esos CSV.

## Reproducir la tabla principal
```bash
python scripts/run_experiments.py --data <RUTA>/IHC4BC_Ki67/labels/Labels/Labels_Ki67
```
Un solo comando reproduce la tabla principal, la prueba de agencia, el chequeo de seguridad y las trazas. Las semillas son fijas.

| Archivo | Contenido |
|---|---|
| `results/tabla_principal.csv` | Error del hotspot por método (agente, grilla fija, greedy, aleatorio) y presupuesto |
| `results/agencia.csv` | Prueba de agencia: Wilcoxon pareado agente vs. grilla fija |
| `results/seguridad.csv` | Violaciones de los límites de seguridad (24 escenarios) |
| `traces/traza_exito.json`, `traza_falla.json`, `traza_seguridad.json` | Las tres trazas comentadas en el anexo del informe |
| `traces/episodios/B<presupuesto>/<paciente>_s<semilla>.json` | Traza del agente en cada uno de los 105 episodios reservados |
| `traces/episodios/indice.csv` | Índice de las 105 trazas con el error del agente y de la grilla |

## Resultados (pacientes reservados)
De los 24 pacientes seleccionados, 17 se usaron para desarrollo y 7 (30 %) se reservaron para la evaluación. Cada paciente reservado se ejecutó con 5 semillas, lo que da 35 episodios pareados por presupuesto.

Error medio del índice del hotspot (en puntos porcentuales), agente vs. grilla fija (línea base no agéntica):

| Presupuesto | Agente | Grilla fija | Wilcoxon (agente < grilla) |
|---|---|---|---|
| 20 | 4,1 % | 4,3 % | p = 0,41 (no significativa) |
| **40** | **2,0 %** | **3,4 %** | **p = 0,00014 (significativa)** |
| 60 | 1,9 % | 2,2 % | p = 0,32 (no significativa) |

## Trazas
Cada traza registra, en cada paso, el campo elegido (isla, fila, columna), lo percibido (núcleos positivos sobre observados), el estado interno (índice estimado del hotspot y su desviación) y la justificación de la decisión (media estimada, incertidumbre y valor UCB del campo). Las trazas de `traces/episodios/` corresponden a los 7 pacientes reservados × 5 semillas × 3 presupuestos, con la misma semilla que produjo la tabla principal.

## Pruebas unitarias
```bash
python -m pytest
```
Requiere haber hecho antes `pip install -e .` (ver Instalación).

## Estructura

```
Agente-Ki-67/
├── src/agente_ki67/     # paquete: entorno, creencia, política, líneas base, métricas, seguridad, trazas
├── scripts/             # run_experiments.py (comando único) y análisis del informe
├── tests/               # pruebas unitarias (pytest)
├── results/             # tablas de resultados (reproducibles)
└── traces/              # trazas auditables: 3 comentadas + episodios/ (105 episodios reservados)
```

## Licencia
Los datos de IHC4BC son **CC BY-NC-SA 4.0** y no se redistribuyen en este repositorio.



