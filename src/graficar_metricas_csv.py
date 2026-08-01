"""
Grafica las métricas del CSV generado por comparar_gfs_era5.py
UNA IMAGEN POR VARIABLE — evita mezclar unidades distintas en un mismo eje.

Cada figura tiene 3 paneles:
  (a) Valores medios de cada fuente: GFS vs ERA5  [unidades de la variable]
  (b) Métricas de error: sesgo, MAE, RMSE          [unidades de la variable]
  (c) Métricas de acuerdo: correlación, Willmott d [adimensional, 0-1]

Requiere: pandas, matplotlib
pip install pandas matplotlib --break-system-packages
"""
import os
import re
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# ============ CONFIGURACIÓN ============
CSV_PATH = "./comparacion_gfs_era5/metricas_gfs_vs_era5.csv"
OUTDIR   = "./comparacion_gfs_era5/metricas_por_variable"
os.makedirs(OUTDIR, exist_ok=True)

df = pd.read_csv(CSV_PATH)

COL_GFS   = "#4C72B0"
COL_ERA5  = "#DD8452"
COL_DOM   = "#55A868"
COL_N12   = "#C44E52"

def slug(texto):
    """Nombre de archivo seguro a partir del nombre de la variable."""
    s = re.sub(r"[^\w\s-]", "", texto).strip().lower()
    return re.sub(r"[-\s]+", "_", s)

def unidad(nombre_var):
    """Extrae la unidad entre paréntesis del nombre de la variable, si existe."""
    m = re.search(r"\(([^)]+)\)", nombre_var)
    return m.group(1) if m else ""

for variable in df["variable"].unique():
    sub = df[df["variable"] == variable]
    recuadros = list(sub["recuadro"])
    u = unidad(variable)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
    x = np.arange(len(recuadros))
    w = 0.35

    # --- Panel (a): valores medios GFS vs ERA5 ---
    # Los bigotes = +/- 1 desviacion estandar ESPACIAL (variabilidad entre puntos de
    # grilla), NO son barras de error ni intervalos de confianza.
    # Para variables fisicamente no negativas se recorta el bigote inferior en 0.
    NO_NEGATIVAS = ("precip", "cape", "rh", "humedad", "viento", "wspd")
    es_no_negativa = any(k in variable.lower() for k in NO_NEGATIVAS)

    ax = axes[0]
    if "media_gfs" in sub.columns:
        for i, (src, color, lbl) in enumerate([("gfs", COL_GFS, "GFS"),
                                                ("era5", COL_ERA5, "ERA5")]):
            medias = sub[f"media_{src}"].to_numpy(dtype=float)
            stds   = sub[f"std_{src}"].to_numpy(dtype=float)

            # Recorta el bigote inferior para que no cruce cero en variables no negativas
            err_bajo = np.minimum(stds, medias) if es_no_negativa else stds
            yerr = np.vstack([err_bajo, stds])

            off = (i - 0.5) * w
            ax.bar(x + off, medias, w, label=lbl, color=color,
                   yerr=yerr, capsize=4,
                   error_kw={"alpha": 0.55, "ecolor": "#333333", "lw": 1.2})

            # Etiqueta el valor DENTRO de la barra, no encima del bigote
            for xi, mv in zip(x + off, medias):
                ax.text(xi, mv * 0.5, f"{mv:.2f}", ha="center", va="center",
                        fontsize=8, color="white", fontweight="bold")

        ax.legend(fontsize=9, loc="upper left")
        recorte = " (recortado en 0)" if es_no_negativa else ""
        ax.text(0.5, -0.28, f"bigotes = ±1 desv. estándar espacial{recorte}",
                ha="center", va="top", transform=ax.transAxes,
                fontsize=8, color="gray", style="italic")
    else:
        ax.text(0.5, 0.5, "Vuelve a correr comparar_gfs_era5.py\npara obtener medias por fuente",
                ha="center", va="center", transform=ax.transAxes, fontsize=9, color="gray")
    ax.set_title("(a) Valor medio por fuente", fontsize=11)
    ax.set_ylabel(u if u else "valor", fontsize=10)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_xticks(x); ax.set_xticklabels([r.replace("_"," ") for r in recuadros], fontsize=9)
    ax.grid(axis="y", alpha=0.3)

    # --- Panel (b): métricas de error (mismas unidades que la variable) ---
    ax = axes[1]
    err_metricas = ["bias", "mae", "rmse"]
    err_labels   = ["Sesgo\n(GFS-ERA5)", "MAE", "RMSE"]
    xe = np.arange(len(err_metricas))
    for i, (rec, color) in enumerate(zip(recuadros, [COL_DOM, COL_N12])):
        fila = sub[sub["recuadro"] == rec].iloc[0]
        vals = [fila[m] for m in err_metricas]
        off = (i - (len(recuadros)-1)/2) * w
        bb = ax.bar(xe + off, vals, w, label=rec.replace("_"," "), color=color)
        ax.bar_label(bb, fmt="%.2f", fontsize=8, padding=2)
    ax.set_title("(b) Métricas de error", fontsize=11)
    ax.set_ylabel(u if u else "valor", fontsize=10)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_xticks(xe); ax.set_xticklabels(err_labels, fontsize=9)
    ax.legend(fontsize=9); ax.grid(axis="y", alpha=0.3)

    # --- Panel (c): métricas adimensionales de acuerdo ---
    ax = axes[2]
    agr_metricas = ["corr", "willmott_d"]
    agr_labels   = ["Correlación", "Willmott d"]
    xa = np.arange(len(agr_metricas))
    for i, (rec, color) in enumerate(zip(recuadros, [COL_DOM, COL_N12])):
        fila = sub[sub["recuadro"] == rec].iloc[0]
        vals = [fila[m] for m in agr_metricas]
        off = (i - (len(recuadros)-1)/2) * w
        bb = ax.bar(xa + off, vals, w, label=rec.replace("_"," "), color=color)
        ax.bar_label(bb, fmt="%.3f", fontsize=8, padding=2)
    ax.set_title("(c) Métricas de acuerdo (adimensional)", fontsize=11)
    ax.set_ylabel("índice (0-1)", fontsize=10)
    ax.set_ylim(-0.05, 1.15)
    ax.axhline(1.0, color="gray", ls="--", lw=0.7, alpha=0.7)
    ax.set_xticks(xa); ax.set_xticklabels(agr_labels, fontsize=9)
    ax.legend(fontsize=9); ax.grid(axis="y", alpha=0.3)

    fig.suptitle(f"GFS vs ERA5 — {variable}", fontsize=14, y=1.03)
    fig.tight_layout()
    out = f"{OUTDIR}/{slug(variable)}.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Guardado: {out}")

print(f"\nListo. {len(df['variable'].unique())} figuras en: {OUTDIR}/")
