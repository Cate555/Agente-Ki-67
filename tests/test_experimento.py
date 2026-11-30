"""Pruebas del ajuste de kappa, la evaluación y los archivos de salida, con pacientes inventados"""

import csv
import importlib.util
from pathlib import Path

import numpy as np

from agente_ki67 import experimento as ex
from agente_ki67.entorno import Episodio, Isla

RUTA = Path(__file__).resolve().parent.parent / "scripts" / "run_experiments.py"


def _paciente(k: int, lado: int = 8) -> tuple[str, Episodio]:
    rng = np.random.default_rng(k)
    islas = [Isla(j, rng.uniform(0.0, 0.3, (lado, lado)), np.full((lado, lado), 1000.0)) for j in range(2)]
    return f"Patient_{k}_{900000 + k}.csv", Episodio(f"p{k}", islas)


def test_elegir_kappa_menor_error_y_desempate():
    assert ex.elegir_kappa({0.5: 0.03, 1.0: 0.02, 2.0: 0.04}) == 1.0
    assert ex.elegir_kappa({3.0: 0.02, 1.0: 0.02}) == 1.0


def test_ajuste_usa_solo_los_pacientes_entregados_y_semillas_de_desarrollo():
    eps = [_paciente(k) for k in range(2)]
    kappa, filas = ex.ajustar_kappa(eps, presupuestos=(3,), n_semillas=2)
    assert kappa in ex.KAPPAS and len(filas) == len(ex.KAPPAS) * 2 * 2
    assert {f["paciente"] for f in filas} == {n for n, _ in eps}
    assert all(f["semilla"] < ex.SEMILLA_EVALUACION for f in filas)


def test_semillas_de_desarrollo_y_evaluacion_no_se_cruzan():
    dev = {ex.semilla(ex.SEMILLA_DESARROLLO, i, s) for i in range(16) for s in range(5)}
    ev = {ex.semilla(ex.SEMILLA_EVALUACION, i, s) for i in range(8) for s in range(5)}
    assert len(dev) == 80 and len(ev) == 40 and not dev & ev


def test_evaluar_parea_los_metodos_y_respeta_el_presupuesto():
    filas, trazas = ex.evaluar([_paciente(k) for k in range(2)], 2.0, presupuestos=(3, 5), n_semillas=2)
    assert len(filas) == 2 * 2 * 2 * 4 and len(trazas) == 8
    assert all(f["observaciones"] <= f["presupuesto"] for f in filas)
    episodios = {m: {(f["paciente"], f["presupuesto"], f["semilla"]) for f in filas if f["metodo"] == m}
                 for m in ("agente", *ex.RIVALES)}
    assert all(e == episodios["agente"] for e in episodios.values())


def test_prueba_principal_usa_al_paciente_como_unidad():
    filas = [{"metodo": m, "presupuesto": B, "paciente": f"p{k}", "semilla": s,
              "err_hotspot_idx": (0.01 if m == "agente" else 0.02) * (k + 1)}
             for m in ("agente", "grilla") for B in (20, 40, 60) for k in range(8) for s in range(5)]
    c = ex.contrastar(filas, "grilla", (20, 40, 60), True)
    assert c["n_pares"] == 8 and c["gana_agente"] == 8 and abs(c["p_value"] - 1 / 2 ** 8) < 1e-9
    assert ex.contrastar(filas, "grilla", (40,), False)["n_pares"] == 40


def test_comando_genera_120_trazas_y_es_reproducible(tmp_path):
    spec = importlib.util.spec_from_file_location("run_experiments", RUTA)
    run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run)
    res = [_paciente(k) for k in range(8)]
    borde = [_paciente(20, lado=3), _paciente(21, lado=4)]
    for sub in ("a", "b"):
        run.generar(res, res, borde, 2.0, tmp_path / sub)
    a = {p.relative_to(tmp_path / "a"): p.read_bytes() for p in (tmp_path / "a").rglob("*") if p.is_file()}
    b = {p.relative_to(tmp_path / "b"): p.read_bytes() for p in (tmp_path / "b").rglob("*") if p.is_file()}
    assert a == b
    assert len(list((tmp_path / "a" / "traces" / "episodios").glob("B*/*.json"))) == 120
    seg = list(csv.DictReader(open(tmp_path / "a" / "results" / "seguridad.csv", encoding="utf-8")))
    assert len(seg) == 10 and all(f["n_incumplimientos"] == "0" for f in seg)
    assert sum(f["tipo"] == "borde" for f in seg) == 2
