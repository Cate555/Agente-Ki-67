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
python scripts/run_experiments.py --data <RUTA>/IHC4BC_Ki67/labels/Labels/Labels_Ki67 --out reproduccion
```
Un solo comando reproduce las tablas, las pruebas estadísticas, el chequeo de seguridad y las trazas. Usa la partición y el kappa guardados en `config/`, y las semillas son fijas. Los resultados quedan en la carpeta indicada en `--out`, porque el comando **no sobrescribe** los que ya están en el repositorio. Para comprobar que son iguales, se comparan con `results/` y `traces/`.

| Archivo | Contenido |
|---|---|
| `results/tabla_principal.csv` | Error del hotspot y otras métricas por método (agente, grilla fija, greedy, aleatorio) y presupuesto |
| `results/agencia.csv` | Prueba principal: Wilcoxon pareado por paciente del agente vs. la grilla (prueba de agencia) y el greedy. También incluye al aleatorio, como contraste secundario |
| `results/pruebas_secundarias.csv` | La misma prueba en cada presupuesto, por paciente y por episodio |
| `results/por_paciente.csv` | Error de cada método en cada paciente reservado |
| `results/episodios.csv` | Resultado de cada método en cada episodio |
| `results/diagnostico_fallas.csv` | Diagnóstico del comportamiento del agente |
| `results/seguridad.csv` | Incumplimientos de los límites de seguridad (30 escenarios, 6 de ellos casos de borde) |
| `traces/traza_exito.json`, `traza_falla.json`, `traza_seguridad.json` | Las tres trazas comentadas en el anexo del informe |
| `traces/episodios/B<presupuesto>/<paciente>_s<número>.json` | Traza del agente en cada uno de los 120 episodios de la evaluación |
| `traces/episodios/indice.csv` | Índice de las 120 trazas con el error de los cuatro métodos |

Las figuras del informe se generan con `python scripts/figuras_informe.py --out figuras`, que solo lee `results/` y `traces/`.

## Protocolo
Las reglas, los antecedentes y las limitaciones del experimento están en [`PROTOCOLO.md`](PROTOCOLO.md). El experimento tiene tres pasos:

1. **Partición** (`scripts/particionar.py`): un solo sorteo, guardado en `config/particion.json`. El script no permite repetirlo.
2. **Ajuste de kappa** (`scripts/ajustar_kappa.py`): usa solo los 16 pacientes de desarrollo. El valor elegido está en `config/parametros.json` y los errores, en `results/ajuste_kappa.csv`. Para reproducirlo, se usa `--data` con la ruta de los datos y `--out` con otra carpeta.
3. **Evaluación** (`scripts/run_experiments.py`): usa los 8 pacientes reservados, con los parámetros y el código congelados. Las huellas SHA-256 que se registraron antes de evaluar están en `config/congelado.json`.

## Resultados (pacientes reservados)
De los 24 pacientes seleccionados, 16 se usaron para desarrollo y 8 (33,3 %) se reservaron para la evaluación. Los ocho pacientes de las pruebas de diseño, que tienen los hotspots más altos, se asignaron a desarrollo. Los otros 16 se dividieron al azar: ocho completaron ese grupo y ocho quedaron reservados. Cada paciente reservado se ejecutó con 5 semillas y 3 presupuestos (40 episodios por presupuesto y método). Los 8 reservados tienen hotspots de entre 10,5 y 21,7 %, por lo que los resultados no se pueden extender a valores mayores.

**Prueba principal:** error medio del índice del hotspot (en puntos porcentuales), promediando las semillas y los presupuestos de cada paciente. Wilcoxon pareado unilateral (agente < línea base), n = 8 pacientes:

| Línea base | Agente | Línea base | Pacientes en que gana el agente | Wilcoxon |
|---|---|---|---|---|
| **Grilla fija (prueba de agencia)** | 2,67 | 2,78 | 4 de 8 | p = 0,53 (no significativa) |
| **Greedy reactivo** | 2,67 | 3,11 | 3 de 8 | p = 0,42 (no significativa) |
| Aleatorio (secundario) | 2,67 | 2,94 | 4 de 8 | p = 0,37 (no significativa) |

La hipótesis no se confirmó y la prueba de agencia no quedó demostrada. Esto no demuestra que los métodos sean equivalentes, porque con 8 pacientes la prueba tiene poca potencia.

Error medio por presupuesto (en puntos porcentuales):

| Presupuesto | Agente | Grilla fija | Greedy | Aleatorio |
|---|---|---|---|---|
| 20 | 3,50 | 3,86 | 4,07 | 3,84 |
| 40 | 2,31 | 2,50 | 3,04 | 2,80 |
| 60 | 2,19 | 1,97 | 2,23 | 2,17 |

Las pruebas por presupuesto son secundarias y no están corregidas por comparaciones múltiples. Con el paciente como unidad, ninguna fue significativa.

## Trazas
Cada traza registra, en cada paso, el campo elegido (isla, fila, columna), lo percibido (núcleos positivos sobre observados), el estado interno (índice estimado del hotspot y su desviación) y la justificación de la decisión (media estimada, incertidumbre y valor UCB del campo). Las trazas de `traces/episodios/` corresponden a los 8 pacientes reservados × 5 semillas × 3 presupuestos, con la misma semilla que produjo la tabla principal. Las de éxito y falla son las de menor y mayor error entre los episodios con B = 40, y la de seguridad es un caso de borde.

## Pruebas unitarias
```bash
python -m pytest
```
Son 33 pruebas. Requiere haber hecho antes la instalación.

## Estructura

```
Agente-Ki-67/
├── PROTOCOLO.md         # reglas, antecedentes y limitaciones del experimento
├── config/              # partición, kappa y huellas SHA-256 del código congelado
├── src/agente_ki67/     # paquete: entorno, creencia, política, líneas base, métricas, partición, experimento, seguridad, trazas
├── scripts/             # partición, ajuste de kappa, run_experiments.py (comando único) y figuras
├── tests/               # pruebas unitarias (pytest)
├── results/             # tablas de resultados (reproducibles)
└── traces/              # trazas auditables: 3 comentadas + episodios/ (120 episodios)
```

## Licencia
Los datos de IHC4BC son **CC BY-NC-SA 4.0** y no se redistribuyen en este repositorio.



