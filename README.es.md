# Modelamiento WRF sobre la región Niño 1+2

*Read this in [English](README.md).*

Simulaciones numéricas con el modelo **WRF (Weather Research and Forecasting)** sobre la región **Niño 1+2** (90°W–80°W, 10°S–0°), frente a la costa de Perú y Ecuador, para el periodo 6–13 de mayo de 2026.

El repositorio contiene dos trabajos:

1. **Visualización de T2** — evolución temporal de la temperatura del aire a 2 m a partir de la salida del modelo (`wrfout`), compilada en un GIF animado.
2. **Evaluación GFS vs. ERA5** — cuánto cambia la simulación según la fuente de condiciones iniciales y de frontera (pronóstico GFS 0.25° vs. reanálisis ERA5), medido sobre 8 variables termodinámicas y dinámicas.

---

## 1. Evolución de la temperatura a 2 m

![Evolución de T2 - WRF](docs/evolucion_t2_wrf.gif)

### ¿Qué hace el script?

`src/plot_t2_evolution.py`:

1. Lee la salida NetCDF de WRF con [`wrf-python`](https://wrf-python.readthedocs.io/).
2. Extrae la variable **T2** (temperatura a 2 m) para todos los pasos de tiempo y la convierte a °C.
3. Grafica cada paso de tiempo con **Matplotlib + Cartopy** (proyección PlateCarree, líneas de costa, fronteras y grilla), resaltando la caja de la región Niño 1+2.
4. Guarda un frame PNG por paso de tiempo y genera un GIF animado con escala de color fija (18–32 °C) para que los frames sean comparables entre sí.

### Uso

```bash
python src/plot_t2_evolution.py --wrfout /ruta/a/wrfout_d01_2026-05-06_00:00:00
```

| Argumento  | Descripción                              | Default   |
|------------|------------------------------------------|-----------|
| `--wrfout` | Ruta al archivo `wrfout` (obligatorio)   | —         |
| `--outdir` | Carpeta de salida                        | `output/` |
| `--fps`    | Velocidad del GIF (frames por segundo)   | `0.7`     |

---

## 2. Evaluación GFS vs. ERA5

¿Cuánto depende la simulación de la fuente de condiciones iniciales y de frontera? Se corrió el mismo dominio (130 × 100 puntos, 18 km, Mercator) y la misma física dos veces, forzando una corrida con **GFS 0.25°** y otra con **ERA5**, y se compararon 8 variables con métricas de sesgo, MAE, RMSE, correlación espacial e índice de acuerdo de Willmott.

![Precipitación acumulada: GFS vs ERA5](docs/comparacion_gfs_era5/precipitacion_comparacion.png)

**Resultados principales:**

- El acuerdo entre forzantes sigue una jerarquía por escala física: SLP y T2m (gran escala, restringidos por las fronteras) concuerdan casi perfectamente (r > 0.99), y el acuerdo se degrada hacia mesoescala — convergencia (r ≈ 0.91), viento 850 hPa (r ≈ 0.86), precipitación (r ≈ 0.75).
- GFS resultó sistemáticamente **más seco y más frío** que ERA5: −7.5 mm/semana de precipitación, −0.47 °C en T2m, −0.35% en RH, −0.25 m/s en viento.
- La divergencia es **mayor dentro del recuadro estricto Niño 1+2** que en el dominio completo (convergencia 0.91 → 0.69; precipitación 0.75 → 0.63): la elección de forzante afecta más a la región de interés que al dominio en su conjunto.

Metodología detallada, tabla completa de métricas, problemas encontrados durante el desarrollo y trabajo pendiente: **[docs/comparacion_gfs_era5.md](docs/comparacion_gfs_era5.md)**.

> ⚠️ Los valores de MCAPE y MCIN publicados provienen de un indexado erróneo de `cape_2d` en wrf-python y no deben interpretarse hasta re-correr la comparación. El resto de variables no está afectado.

### Uso

```bash
python src/comparar_gfs_era5.py        # métricas + figuras de campos
python src/graficar_metricas_csv.py    # una figura de métricas por variable
```

---

## Estructura del repositorio

```
.
├── src/
│   ├── plot_t2_evolution.py       # Animación de T2 a partir de wrfout
│   ├── comparar_gfs_era5.py       # Métricas y figuras GFS vs ERA5
│   └── graficar_metricas_csv.py   # Figuras de métricas por variable
├── docs/
│   ├── evolucion_t2_wrf.gif       # Resultado: animación de T2
│   ├── sample_frame.png           # Frame de ejemplo
│   ├── comparacion_gfs_era5.md    # Informe completo de la evaluación
│   └── comparacion_gfs_era5/
│       ├── *_comparacion.png      # Campos: GFS | ERA5 | diferencia
│       ├── metricas_gfs_vs_era5.csv
│       └── metricas_por_variable/ # Una figura de métricas por variable
├── output/                        # Salidas generadas (ignoradas por git)
├── requirements.txt
├── .gitignore
└── LICENSE
```

## Requisitos

- Python ≥ 3.10
- Salidas de WRF (`wrfout_d01_*`). Los archivos `wrfout`, `wrfbdy` y `wrfrst` **no** se incluyen en el repositorio: pesan del orden de GB cada uno y son regenerables corriendo el modelo con los namelists documentados.
- Para la comparación GFS vs ERA5: WPS/WRF compilados, `eccodes` y credenciales de Copernicus CDS (`~/.cdsapirc`).

Instalación de dependencias (se recomienda conda por Cartopy y wrf-python):

```bash
conda create -n wrf-viz python=3.11
conda activate wrf-viz
conda install -c conda-forge wrf-python cartopy netcdf4 matplotlib imageio numpy pandas xarray
```

o con pip:

```bash
pip install -r requirements.txt
```

## Contexto

Este trabajo forma parte de mi formación en física atmosférica en la Universidad Nacional Mayor de San Marcos (UNMSM, Lima, Perú), orientada al estudio de la variabilidad climática en la región Niño 1+2 y su relación con ENSO.

## Autor

**Arturo Rafael Ruales Correa** — Facultad de Ciencias Físicas, UNMSM.

## Licencia

Distribuido bajo licencia MIT. Ver [LICENSE](LICENSE).
