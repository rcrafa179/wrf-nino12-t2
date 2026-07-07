"""
Animación de la temperatura a 2 m (T2) a partir de una salida de WRF,
con la región Niño 1+2 resaltada.

Genera un frame PNG por cada paso de tiempo del wrfout y los compila
en un GIF animado.

Uso:
    python src/plot_t2_evolution.py --wrfout /ruta/al/wrfout_d01_2026-05-06_00:00:00

Autor: Arturo Rafael Ruales Correa (UNMSM)
"""

import argparse
from pathlib import Path

import imageio.v2 as imageio
import matplotlib.pyplot as plt
import numpy as np
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from netCDF4 import Dataset
from wrf import ALL_TIMES, getvar, latlon_coords

# ------------------------- Configuración -------------------------

# Caja de la región Niño 1+2 (90°W–80°W, 10°S–0°)
NINO12_LON = [-90, -80, -80, -90, -90]
NINO12_LAT = [-10, -10, 0, 0, -10]

# Escala de color fija para que el GIF sea comparable entre frames
VMIN, VMAX, STEP = 18, 32, 0.5
CMAP = "turbo"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--wrfout",
        type=Path,
        required=True,
        help="Ruta al archivo wrfout de WRF (NetCDF).",
    )
    parser.add_argument(
        "--outdir",
        type=Path,
        default=Path("output"),
        help="Carpeta de salida (default: output/).",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=0.7,
        help="Frames por segundo del GIF (default: 0.7).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    frames_dir = args.outdir / "frames_t2"
    frames_dir.mkdir(parents=True, exist_ok=True)
    gif_path = args.outdir / "evolucion_t2_wrf.gif"

    print("Leyendo:", args.wrfout)
    wrf_file = Dataset(str(args.wrfout))

    # Temperatura a 2 m para todos los tiempos, en °C
    t2 = getvar(wrf_file, "T2", timeidx=ALL_TIMES) - 273.15
    lats, lons = latlon_coords(t2[0])

    levels = np.arange(VMIN, VMAX + STEP, STEP)
    frames = []

    n_times = t2.sizes["Time"]
    for i in range(n_times):
        print(f"Generando frame {i + 1}/{n_times}")

        fig = plt.figure(figsize=(9, 7))
        ax = plt.axes(projection=ccrs.PlateCarree())

        p = ax.contourf(
            lons,
            lats,
            t2.isel(Time=i),
            levels=levels,
            cmap=CMAP,
            transform=ccrs.PlateCarree(),
            extend="both",
        )

        ax.coastlines(resolution="50m")
        ax.add_feature(cfeature.BORDERS, linewidth=0.5)
        ax.gridlines(draw_labels=True)
        ax.plot(
            NINO12_LON,
            NINO12_LAT,
            linewidth=2.5,
            transform=ccrs.PlateCarree(),
            label="Niño 1+2",
        )

        time_label = (
            str(t2.Time.values[i]) if "Time" in t2.coords else f"Time index {i}"
        )
        plt.colorbar(p, ax=ax, label="Temperatura 2 m (°C)")
        ax.set_title(f"WRF - T2\n{time_label}")
        ax.legend()

        frame_path = frames_dir / f"t2_frame_{i:03d}.png"
        plt.savefig(frame_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        frames.append(imageio.imread(frame_path))

    imageio.mimsave(gif_path, frames, fps=args.fps)
    print("GIF guardado en:", gif_path)


if __name__ == "__main__":
    main()
