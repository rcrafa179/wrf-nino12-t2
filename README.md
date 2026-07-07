# Pronóstico WRF sobre la región Niño 1+2: evolución de la temperatura a 2 m

Visualización de un pronóstico numérico realizado con el modelo **WRF (Weather Research and Forecasting)** sobre la región **Niño 1+2** (90°W–80°W, 10°S–0°), frente a la costa de Perú y Ecuador. A partir de la salida del modelo (`wrfout`), el script genera la evolución temporal de la temperatura del aire a 2 m (T2) del 6 al 13 de mayo de 2026 y la compila en un GIF animado.

![Evolución de T2 - WRF](docs/evolucion_t2_wrf.gif)

## ¿Qué hace el script?

`src/plot_t2_evolution.py`:

1. Lee la salida NetCDF de WRF con [`wrf-python`](https://wrf-python.readthedocs.io/).
2. Extrae la variable **T2** (temperatura a 2 m) para todos los pasos de tiempo y la convierte a °C.
3. Grafica cada paso de tiempo con **Matplotlib + Cartopy** (proyección PlateCarree, líneas de costa, fronteras y grilla), resaltando la caja de la región Niño 1+2.
4. Guarda un frame PNG por paso de tiempo y genera un GIF animado con escala de color fija (18–32 °C) para que los frames sean comparables entre sí.

## Estructura del repositorio

```
.
├── src/
│   └── plot_t2_evolution.py   # Script principal
├── docs/
│   ├── evolucion_t2_wrf.gif   # Resultado: animación de T2
│   └── sample_frame.png       # Frame de ejemplo
├── output/                    # Salidas generadas (ignoradas por git)
├── requirements.txt
├── .gitignore
└── LICENSE
```

## Requisitos

- Python ≥ 3.10
- Una salida de WRF (`wrfout_d01_*`). Los archivos `wrfout` **no** se incluyen en el repositorio por su tamaño.

Instalación de dependencias (se recomienda conda por Cartopy y wrf-python):

```bash
conda create -n wrf-viz python=3.11
conda activate wrf-viz
conda install -c conda-forge wrf-python cartopy netcdf4 matplotlib imageio numpy
```

o con pip:

```bash
pip install -r requirements.txt
```

## Uso

```bash
python src/plot_t2_evolution.py --wrfout /ruta/a/wrfout_d01_2026-05-06_00:00:00
```

Opciones:

| Argumento  | Descripción                              | Default   |
|------------|------------------------------------------|-----------|
| `--wrfout` | Ruta al archivo `wrfout` (obligatorio)   | —         |
| `--outdir` | Carpeta de salida                        | `output/` |
| `--fps`    | Velocidad del GIF (frames por segundo)   | `0.7`     |

## Contexto

Este trabajo forma parte de mi formación en física atmosférica en la Universidad Nacional Mayor de San Marcos (UNMSM, Lima, Perú), orientada al estudio de la variabilidad climática en la región Niño 1+2 y su relación con ENSO.

## Autor

**Arturo Rafael Ruales Correa** — Facultad de Ciencias Físicas, UNMSM.

## Licencia

Distribuido bajo licencia MIT. Ver [LICENSE](LICENSE).
