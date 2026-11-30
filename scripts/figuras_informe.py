"""Figuras del informe IEEE"""

from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

# Paleta categórica de orden fijo + marcador distinto por método (identidad no solo por color)
ESTILO = {
    "agente":    {"color": "#257de0", "marker": "o", "label": "Agente VoI"},
    "grilla":    {"color": "#f47230", "marker": "s", "label": "Grilla fija"},
    "greedy":    {"color": "#00b894", "marker": "^", "label": "Greedy reactivo"},
    "aleatorio": {"color": "#f2a600", "marker": "D", "label": "Aleatorio"},
}
TINTA = "#333333"
GRIS = "#9c9c9c"
ALFA = 0.05                                          # nivel de significancia declarado en el informe

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.edgecolor": GRIS, "axes.labelcolor": TINTA,
    "xtick.color": TINTA, "ytick.color": TINTA, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42,
})


def fig_barrido(out: Path) -> None:
    filas = list(csv.DictReader(open(BASE / "results" / "tabla_principal.csv", encoding="utf-8")))
    fig, ax = plt.subplots(figsize=(3.4, 2.7))
    desplaz = {"agente": -3.6, "grilla": -1.2, "greedy": 1.2, "aleatorio": 3.6}
    tope = {}                                        # extremo superior de las barras por presupuesto
    for f in filas:
        alto = 100 * (float(f["err_hotspot_idx_media"]) + float(f["err_hotspot_idx_std"]))
        B = int(f["presupuesto"])
        tope[B] = max(tope.get(B, 0.0), alto)
    for m, st in ESTILO.items():
        sub = [f for f in filas if f["metodo"] == m]
        B = [int(f["presupuesto"]) + desplaz[m] for f in sub]
        mu = [100 * float(f["err_hotspot_idx_media"]) for f in sub]
        sd = [100 * float(f["err_hotspot_idx_std"]) for f in sub]
        ax.errorbar(B, mu, yerr=sd, color=st["color"], marker=st["marker"], markersize=4,
                    linewidth=2 if m == "agente" else 1.2, capsize=2, elinewidth=0.8,
                    label=st["label"], zorder=3 if m == "agente" else 2)
    # Corchetes: solo las diferencias significativas (p < 0,05) del agente frente a cada línea base
    for rival, archivo in (("grilla", "agencia.csv"), ("greedy", "agencia_greedy.csv")):
        for f in csv.DictReader(open(BASE / "results" / archivo, encoding="utf-8")):
            B, p = int(f["presupuesto"]), float(f["p_value"])
            if p >= ALFA:
                continue
            x1, x2, y = B + desplaz["agente"], B + desplaz[rival], tope[B] + 0.4
            ax.plot([x1, x1, x2, x2], [y, y + 0.2, y + 0.2, y], color=TINTA, linewidth=0.8)
            texto = f"p = {p:.5f}" if p < 0.001 else f"p = {p:.3f}"
            ax.text((x1 + x2) / 2, y + 0.3, texto.replace(".", ","), ha="center", va="bottom",
                    fontsize=6.5, color=TINTA)
            tope[B] = y + 1.0                        # el siguiente corchete va más arriba
    ax.set_xticks([20, 40, 60])
    ax.set_xlabel("Presupuesto de observaciones (B)")
    ax.set_ylabel("Error del índice del hotspot (pp)")
    ax.set_ylim(0, 10)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(ncol=2, fontsize=7, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    fig.savefig(out / "fig_barrido_presupuesto.pdf")
    plt.close(fig)


def fig_trazas(out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(3.4, 1.9), sharey=True)
    for ax, tipo, titulo in zip(axes, ("exito", "falla"), ("Éxito", "Falla")):
        d = json.load(open(BASE / "traces" / f"traza_{tipo}.json", encoding="utf-8"))
        pasos = [p["paso"] + 1 for p in d["pasos"]]
        est = [100 * p["estado_interno"]["indice_hotspot_estimado"] for p in d["pasos"]]
        ax.plot(pasos, est, color=ESTILO["agente"]["color"], linewidth=2, label="Estimado")
        ax.axhline(100 * d["hotspot_verdadero"], color=TINTA, linestyle="--", linewidth=1,
                   label="Verdadero")
        ax.set_title(f"{titulo} ({d['episodio'].replace('.csv', '').replace('_', ' ')})",
                     fontsize=7, color=TINTA)
        ax.set_xlabel("Paso")
        ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
    axes[0].set_ylabel("Índice del hotspot (%)")
    axes[0].legend(fontsize=6.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(out / "fig_trazas.pdf")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description="Figuras del informe.")
    ap.add_argument("--out", default=str(BASE / "results" / "figuras"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fig_barrido(out)
    fig_trazas(out)
    print(f"Figuras escritas en {out}")


if __name__ == "__main__":
    main()
