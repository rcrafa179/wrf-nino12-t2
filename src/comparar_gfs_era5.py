"""
Comparación WRF: corrida forzada con GFS vs corrida forzada con ERA5
Región Niño 1+2 — 8 variables termodinámicas y dinámicas

Calcula métricas (sesgo, MAE, RMSE, correlación espacial, razón de desviaciones
estándar e índice de acuerdo de Willmott) para el dominio completo y para el
recuadro estricto Niño 1+2, y genera figuras de 3 paneles (GFS | ERA5 | diferencia).

Requiere: xarray, wrf-python, netCDF4, matplotlib, cartopy, numpy
pip install xarray wrf-python netCDF4 matplotlib cartopy numpy --break-system-packages

NOTA CONOCIDA: el indexado de `cape_2d` en extraer_cape_cin_promedio() asume que la
dimensión de tiempo va primero, pero en wrf-python la dimensión de producto
(MCAPE/MCIN/LCL/LFC) va primero. Los valores de MCAPE/MCIN del CSV actual NO son
válidos hasta re-correr con el indexado corregido. Ver README.
"""
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from netCDF4 import Dataset
from wrf import getvar, interplevel, to_np, latlon_coords, ALL_TIMES

# ============ CONFIGURACIÓN — AJUSTA LAS RUTAS ============
GFS_FILE   = "./wrf.out_gfs/wrfout_d01_2026-05-06_00:00:00"
ERA5_FILE  = "./wrf.out_era5/wrfout_d01_2026-05-06_00:00:00"
OUTDIR     = "./comparacion_gfs_era5"

import os
os.makedirs(OUTDIR, exist_ok=True)

print("Abriendo archivos wrfout...")
gfs_nc  = Dataset(GFS_FILE)
era5_nc = Dataset(ERA5_FILE)


def extraer_precip_acumulada(nc):
    """Precipitación total acumulada al final de la corrida (RAINC + RAINNC, último timestep)."""
    rainc  = getvar(nc, "RAINC",  timeidx=-1)
    rainnc = getvar(nc, "RAINNC", timeidx=-1)
    return rainc + rainnc


def extraer_t2m_promedio(nc):
    """Temperatura a 2m promediada en toda la corrida."""
    t2 = getvar(nc, "T2", timeidx=ALL_TIMES)   # (time, sn, we)
    return (t2 - 273.15).mean(dim="Time")       # a °C


def extraer_viento850_promedio(nc):
    """Magnitud del viento en 850 hPa, promediado en toda la corrida."""
    ua_all = getvar(nc, "ua", timeidx=ALL_TIMES)
    va_all = getvar(nc, "va", timeidx=ALL_TIMES)
    p_all  = getvar(nc, "pressure", timeidx=ALL_TIMES)

    u850_list, v850_list = [], []
    for t in range(ua_all.shape[0]):
        u850_list.append(to_np(interplevel(ua_all[t], p_all[t], 850)))
        v850_list.append(to_np(interplevel(va_all[t], p_all[t], 850)))
    u850 = np.nanmean(np.stack(u850_list), axis=0)
    v850 = np.nanmean(np.stack(v850_list), axis=0)
    wspd850 = np.sqrt(u850**2 + v850**2)
    return wspd850, u850, v850


def extraer_cape_cin_promedio(nc):
    """MCAPE y MCIN (cape_2d) promediados en toda la corrida."""
    cape2d_all = getvar(nc, "cape_2d", timeidx=ALL_TIMES)   # (Time, mcape_mcin_lcl_lfc, sn, we)
    mcape = to_np(cape2d_all[:, 0, :, :])
    mcin  = to_np(cape2d_all[:, 1, :, :])
    return np.nanmean(mcape, axis=0), np.nanmean(mcin, axis=0)


def extraer_slp_promedio(nc):
    """Presión a nivel del mar promediada en toda la corrida."""
    slp_all = getvar(nc, "slp", timeidx=ALL_TIMES)
    return to_np(slp_all.mean(dim="Time"))


def extraer_convergencia_10m(nc, dx=18000, dy=18000):
    """Convergencia del viento a 10m promediada — proxy de ITCZ / línea de convergencia costera.
    Positivo = convergencia (favorable a convección), negativo = divergencia."""
    u10_all = getvar(nc, "U10", timeidx=ALL_TIMES)
    v10_all = getvar(nc, "V10", timeidx=ALL_TIMES)
    conv_list = []
    for t in range(u10_all.shape[0]):
        u = to_np(u10_all[t])
        v = to_np(v10_all[t])
        dudx = np.gradient(u, dx, axis=1)
        dvdy = np.gradient(v, dy, axis=0)
        conv_list.append(-(dudx + dvdy))     # convergencia = -divergencia, en s^-1
    return np.nanmean(np.stack(conv_list), axis=0) * 1e4   # escalado x10^4 para legibilidad


def extraer_rh_niveles_medios(nc):
    """Humedad relativa promedio entre 700 y 500 hPa — controla si la convección se sostiene."""
    rh_all = getvar(nc, "rh", timeidx=ALL_TIMES)
    p_all  = getvar(nc, "pressure", timeidx=ALL_TIMES)
    rh_list = []
    for t in range(rh_all.shape[0]):
        rh700 = to_np(interplevel(rh_all[t], p_all[t], 700))
        rh500 = to_np(interplevel(rh_all[t], p_all[t], 500))
        rh_list.append(np.nanmean(np.stack([rh700, rh500]), axis=0))
    return np.nanmean(np.stack(rh_list), axis=0)


print("Calculando variables — GFS...")
precip_gfs = extraer_precip_acumulada(gfs_nc)
t2_gfs     = extraer_t2m_promedio(gfs_nc)
wspd_gfs, u_gfs, v_gfs = extraer_viento850_promedio(gfs_nc)
mcape_gfs, mcin_gfs = extraer_cape_cin_promedio(gfs_nc)
slp_gfs    = extraer_slp_promedio(gfs_nc)
conv_gfs   = extraer_convergencia_10m(gfs_nc)
rh_gfs     = extraer_rh_niveles_medios(gfs_nc)

print("Calculando variables — ERA5...")
precip_era5 = extraer_precip_acumulada(era5_nc)
t2_era5     = extraer_t2m_promedio(era5_nc)
wspd_era5, u_era5, v_era5 = extraer_viento850_promedio(era5_nc)
mcape_era5, mcin_era5 = extraer_cape_cin_promedio(era5_nc)
slp_era5    = extraer_slp_promedio(era5_nc)
conv_era5   = extraer_convergencia_10m(era5_nc)
rh_era5     = extraer_rh_niveles_medios(era5_nc)

lats, lons = latlon_coords(precip_gfs)
lats, lons = to_np(lats), to_np(lons)

# ============ ESTADÍSTICAS RESUMEN ============
def resumen(nombre, a, b):
    diff = to_np(a) - to_np(b)
    print(f"\n--- {nombre} (GFS - ERA5) ---")
    print(f"  Sesgo medio:          {np.nanmean(diff):+.3f}")
    print(f"  RMSE:                 {np.sqrt(np.nanmean(diff**2)):.3f}")
    print(f"  Correlacion espacial: {np.corrcoef(to_np(a).flatten(), to_np(b).flatten())[0,1]:.3f}")

resumen("Precipitacion acumulada (mm)", precip_gfs, precip_era5)
resumen("T2m promedio (C)", t2_gfs, t2_era5)
resumen("Viento 850hPa (m/s)", wspd_gfs, wspd_era5)
resumen("MCAPE (J/kg)", mcape_gfs, mcape_era5)
resumen("MCIN (J/kg)", mcin_gfs, mcin_era5)
resumen("SLP (hPa)", slp_gfs, slp_era5)
resumen("Convergencia 10m (x1e-4 /s)", conv_gfs, conv_era5)
resumen("RH 500-700hPa (%)", rh_gfs, rh_era5)


# ============ MÉTRICAS EXTENDIDAS (dominio completo + recuadro Niño 1+2) ============
import csv

def mascara_nino12(lats, lons):
    """Recuadro estricto Niño 1+2: 0-10°S, 90-80°W (no todo el dominio WRF)."""
    return (lats <= 0) & (lats >= -10) & (lons >= -90) & (lons <= -80)

def calcular_metricas(nombre, a, b, mask=None):
    a = np.asarray(to_np(a)); b = np.asarray(to_np(b))
    if mask is not None:
        a, b = a[mask], b[mask]
    a, b = a.flatten(), b.flatten()
    valido = ~np.isnan(a) & ~np.isnan(b)
    a, b = a[valido], b[valido]
    if len(a) < 2:
        return {"variable": nombre, "n": len(a)}

    bias = float(np.mean(a - b))
    mae  = float(np.mean(np.abs(a - b)))
    rmse = float(np.sqrt(np.mean((a - b) ** 2)))
    corr = float(np.corrcoef(a, b)[0, 1])
    std_ratio = float(np.std(a) / np.std(b)) if np.std(b) != 0 else np.nan
    b_mean = np.mean(b)
    denom = np.sum((np.abs(a - b_mean) + np.abs(b - b_mean)) ** 2)
    willmott_d = float(1 - np.sum((a - b) ** 2) / denom) if denom != 0 else np.nan

    return {"variable": nombre,
            "media_gfs": float(np.mean(a)), "media_era5": float(np.mean(b)),
            "std_gfs": float(np.std(a)),    "std_era5": float(np.std(b)),
            "bias": bias, "mae": mae, "rmse": rmse,
            "corr": corr, "std_ratio": std_ratio, "willmott_d": willmott_d, "n": len(a)}

mask_n12 = mascara_nino12(lats, lons)
pares = [
    ("Precip. acumulada (mm)", precip_gfs, precip_era5),
    ("T2m (C)",                t2_gfs,     t2_era5),
    ("Viento 850hPa (m/s)",    wspd_gfs,   wspd_era5),
    ("MCAPE (J/kg)",           mcape_gfs,  mcape_era5),
    ("MCIN (J/kg)",            mcin_gfs,   mcin_era5),
    ("SLP (hPa)",              slp_gfs,    slp_era5),
    ("Convergencia 10m",       conv_gfs,   conv_era5),
    ("RH 500-700hPa (%)",      rh_gfs,     rh_era5),
]

filas = []
for nombre, a, b in pares:
    filas.append({"recuadro": "dominio_completo", **calcular_metricas(nombre, a, b)})
    filas.append({"recuadro": "nino_1+2",         **calcular_metricas(nombre, a, b, mask=mask_n12)})

print("\n" + "=" * 78)
print(f"{'Variable':<24}{'Recuadro':<18}{'Sesgo':>9}{'MAE':>9}{'RMSE':>9}{'Corr':>8}{'d(Will)':>9}")
print("=" * 78)
for f in filas:
    print(f"{f['variable']:<24}{f['recuadro']:<18}{f.get('bias',float('nan')):>9.3f}"
          f"{f.get('mae',float('nan')):>9.3f}{f.get('rmse',float('nan')):>9.3f}"
          f"{f.get('corr',float('nan')):>8.3f}{f.get('willmott_d',float('nan')):>9.3f}")

csv_path = f"{OUTDIR}/metricas_gfs_vs_era5.csv"
with open(csv_path, "w", newline="") as fcsv:
    writer = csv.DictWriter(fcsv, fieldnames=["variable","recuadro","media_gfs","media_era5",
                                               "std_gfs","std_era5","bias","mae","rmse",
                                               "corr","std_ratio","willmott_d","n"])
    writer.writeheader()
    writer.writerows(filas)
print(f"\nTabla de métricas guardada en: {csv_path}")


# ============ FIGURAS: 3 PANELES POR VARIABLE (GFS | ERA5 | Diferencia) ============
def plot_comparacion(var_gfs, var_era5, titulo, unidades, cmap, archivo, cmap_diff="RdBu_r"):
    fig, axes = plt.subplots(1, 3, figsize=(16, 5),
                              subplot_kw={"projection": ccrs.PlateCarree()})

    vmin = min(np.nanmin(to_np(var_gfs)), np.nanmin(to_np(var_era5)))
    vmax = max(np.nanmax(to_np(var_gfs)), np.nanmax(to_np(var_era5)))
    diff = to_np(var_gfs) - to_np(var_era5)
    dmax = np.nanmax(np.abs(diff))

    paneles = [
        (axes[0], var_gfs,  "GFS",                    cmap,      vmin, vmax),
        (axes[1], var_era5, "ERA5",                   cmap,      vmin, vmax),
        (axes[2], diff,     "Diferencia (GFS-ERA5)",  cmap_diff, -dmax, dmax),
    ]
    for ax, data, subtitulo, cm, vm_min, vm_max in paneles:
        ax.add_feature(cfeature.COASTLINE, linewidth=0.8)
        ax.add_feature(cfeature.BORDERS, linewidth=0.5)
        cf = ax.contourf(lons, lats, to_np(data), 20, cmap=cm, vmin=vm_min, vmax=vm_max,
                          transform=ccrs.PlateCarree())
        ax.set_title(subtitulo, fontsize=11)
        gl = ax.gridlines(draw_labels=True, linewidth=0.3, alpha=0.5)
        gl.top_labels = False
        gl.right_labels = False
        plt.colorbar(cf, ax=ax, orientation="horizontal", pad=0.05, shrink=0.85, label=unidades)

    fig.suptitle(titulo, fontsize=14, y=1.02)
    fig.tight_layout()
    fig.savefig(f"{OUTDIR}/{archivo}", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Guardado: {OUTDIR}/{archivo}")


plot_comparacion(precip_gfs, precip_era5,
                  "Precipitación acumulada — 7 días", "mm",
                  "YlGnBu", "precipitacion_comparacion.png")

plot_comparacion(t2_gfs, t2_era5,
                  "Temperatura a 2m — promedio semanal", "°C",
                  "RdYlBu_r", "t2m_comparacion.png")

plot_comparacion(wspd_gfs, wspd_era5,
                  "Viento en 850 hPa — magnitud promedio", "m/s",
                  "viridis", "viento850_comparacion.png")

plot_comparacion(mcape_gfs, mcape_era5,
                  "CAPE máximo (MCAPE) — promedio semanal", "J/kg",
                  "hot_r", "cape_comparacion.png")

plot_comparacion(mcin_gfs, mcin_era5,
                  "CIN (inhibición convectiva) — promedio semanal", "J/kg",
                  "Blues", "cin_comparacion.png")

plot_comparacion(slp_gfs, slp_era5,
                  "Presión a nivel del mar — promedio semanal", "hPa",
                  "cividis", "slp_comparacion.png")

plot_comparacion(conv_gfs, conv_era5,
                  "Convergencia viento 10m — promedio semanal", "1e-4 /s",
                  "PuOr_r", "convergencia_comparacion.png", cmap_diff="RdBu_r")

plot_comparacion(rh_gfs, rh_era5,
                  "Humedad relativa 500-700 hPa — promedio semanal", "%",
                  "BuGn", "rh_medios_comparacion.png")

print(f"\nListo. Figuras guardadas en: {OUTDIR}/")
gfs_nc.close()
era5_nc.close()
