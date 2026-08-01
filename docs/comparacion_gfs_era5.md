# Evaluación GFS vs. ERA5 en simulaciones WRF — Región Niño 1+2

Pipeline completo de modelamiento atmosférico regional (WPS/WRF) para evaluar cuánto
influye la fuente de condiciones iniciales y de frontera — pronóstico **GFS 0.25°**
vs. reanálisis **ERA5** — en una simulación de una semana sobre la región Niño 1+2.

## Objetivo

Cuantificar la sensibilidad de variables termodinámicas y dinámicas a la elección
del forzante atmosférico, como paso metodológico previo a trabajo de modelamiento
relacionado con actividad de rayos y su modulación por el ENSO.

## Dominio

| Parámetro | Valor |
|---|---|
| Puntos de grilla | 130 × 100 |
| Resolución | 18 km |
| Proyección | Mercator |
| Centro | −5.0°, −85.0° |
| Extensión aprox. | 91.5°O–74.5°O, 13°S–3°N |
| Periodo | 2026-05-06 00Z → 2026-05-13 00Z (7 días) |

El dominio incluye un margen alrededor del recuadro estricto Niño 1+2
(0–10°S, 90–80°O) para que `metgrid` interpole bien los bordes.

## Estructura del pipeline

```
1. Descarga de datos             -> descargar_gfs_nino12.sh
                                    descarga_era5_nino12.py / descargar_era5_nino12.sh
2. Diagnóstico GRIB              -> separar_grib_era5.sh (si hay error de edición GRIB1/GRIB2)
3. Preprocesamiento (WPS)        -> namelist.wps / namelist.wps.era5
4. Simulación (real.exe/wrf.exe) -> namelist.input
5. Comparación cuantitativa      -> src/comparar_gfs_era5.py
6. Visualización de métricas     -> src/graficar_metricas_csv.py
```

## Metodología — notas del desarrollo

- **GFS**: descarga automatizada vía NOMADS (`filter_gfs_0p25.pl`), incluyendo
  niveles de presión, superficie y las 4 capas de suelo requeridas por Noah-MP.
- **ERA5**: descarga vía CDS API (`cdsapi`), leyendo fechas directamente del
  `namelist.wps` para evitar desincronización manual entre namelist y request.
- **Física WRF**: microfísica Thompson, cúmulo Kain-Fritsch, radiación RRTMG,
  capa límite YSU, superficie Noah-MP (4 capas de suelo).
- **Tiempo de cómputo**: ambas corridas (~30 min en MacBook Pro M3 Pro, 10 núcleos)
  tardaron lo mismo — el costo de `wrf.exe` depende del dominio/física, no de la
  fuente de datos de entrada.
- **Comparación**: 8 variables (precipitación, T2m, viento 850 hPa, MCAPE, MCIN,
  SLP, convergencia a 10 m, RH 500-700 hPa), con métricas de sesgo, MAE, RMSE,
  correlación espacial e índice de acuerdo de Willmott — calculadas tanto para el
  dominio completo como para el recuadro estricto Niño 1+2.

### Problemas encontrados y resueltos

| Problema | Causa | Solución |
|---|---|---|
| Descarga GFS vacía | Endpoint NOMADS deprecado (`filter_grib2.pl`) | Cambiar a `filter_gfs_0p25.pl` |
| `ungrib` error `grib1 message ignored` | Parecía mezcla GRIB1/GRIB2 | Diagnóstico con `eccodes` confirmó 100% GRIB1; el mensaje era informativo — el problema real era la falta del dataset de niveles de presión |
| Archivo ERA5 con fechas incorrectas | Año mal seleccionado en la web de Copernicus (2025 en vez de 2026) | Verificación directa del GRIB con `eccodes` antes de correr `ungrib` |
| `met_em` de GFS sobreescritos | `metgrid.exe` genera siempre el mismo nombre de archivo, sin importar la fuente | Usar carpetas de salida separadas por fuente (`met_em_GFS/`, `met_em_ERA5/`) |
| CAPE/CIN con valores físicamente imposibles (~3000–4500 J/kg) | Indexado incorrecto de `cape_2d` en wrf-python — la dimensión de producto (MCAPE/MCIN/LCL/LFC) va **primero**, no el tiempo | Identificado; **el fix aún no está aplicado en el CSV publicado** (ver Pendiente) |

## Resultados principales

- **Jerarquía de acuerdo según escala física**: SLP y T2m (gran escala, fuertemente
  restringidos por las condiciones de frontera) concuerdan casi perfectamente entre
  GFS y ERA5 (r > 0.99). El acuerdo se degrada hacia campos de mesoescala:
  convergencia (r≈0.91), viento 850 hPa (r≈0.86), precipitación (r≈0.75) —
  consistente con la naturaleza no lineal de la convección.

- **Sesgo sistemático**: GFS resultó consistentemente más seco y más frío que ERA5
  en todas las variables válidas (precipitación −7.5 mm/semana, T2m −0.47 °C,
  RH −0.35%, viento −0.25 m/s).

- **Mayor divergencia dentro de Niño 1+2 que en el dominio completo**: la
  correlación cae más fuerte en el recuadro estricto — convergencia (0.91 → 0.69),
  precipitación (0.75 → 0.63). La elección de forzante afecta más a la región de
  interés real que al dominio WRF en su conjunto.

- **Patrones espaciales**: la mayor discrepancia de precipitación se ubica en la
  banda de la ZCIT (~1-2°N); la humedad relativa muestra un dipolo tierra-océano
  (GFS más húmedo sobre los Andes, más seco sobre el Pacífico abierto).

### Tabla resumen (dominio completo)

| Variable | Sesgo (GFS−ERA5) | RMSE | Corr. | Willmott d |
|---|---:|---:|---:|---:|
| Precip. acumulada (mm) | −7.52 | 36.99 | 0.754 | 0.852 |
| T2m (°C) | −0.47 | 0.62 | 0.996 | 0.995 |
| Viento 850 hPa (m/s) | −0.25 | 0.82 | 0.862 | 0.921 |
| SLP (hPa) | −0.21 | 0.29 | 0.998 | 0.995 |
| Convergencia 10 m (×10⁻⁴ s⁻¹) | −0.0016 | 0.122 | 0.913 | 0.951 |
| RH 500-700 hPa (%) | −0.35 | 4.26 | 0.973 | 0.986 |
| MCAPE (J/kg) ⚠️ | −123.3 | 2918.3 | 0.674 | 0.832 |
| MCIN (J/kg) ⚠️ | +77.1 | 2785.0 | 0.639 | 0.805 |

⚠️ MCAPE y MCIN provienen del indexado erróneo de `cape_2d` y **no deben
interpretarse** hasta re-correr la comparación. Ver Pendiente.

Tabla completa (incluye el recuadro estricto Niño 1+2):
[`comparacion_gfs_era5/metricas_gfs_vs_era5.csv`](comparacion_gfs_era5/metricas_gfs_vs_era5.csv)

## Figuras

### Campos comparados (GFS | ERA5 | diferencia)

| Variable | Figura |
|---|---|
| Precipitación acumulada | [`precipitacion_comparacion.png`](comparacion_gfs_era5/precipitacion_comparacion.png) |
| Temperatura a 2 m | [`t2m_comparacion.png`](comparacion_gfs_era5/t2m_comparacion.png) |
| Viento 850 hPa | [`viento850_comparacion.png`](comparacion_gfs_era5/viento850_comparacion.png) |
| Presión a nivel del mar | [`slp_comparacion.png`](comparacion_gfs_era5/slp_comparacion.png) |
| Convergencia 10 m | [`convergencia_comparacion.png`](comparacion_gfs_era5/convergencia_comparacion.png) |
| RH 500-700 hPa | [`rh_medios_comparacion.png`](comparacion_gfs_era5/rh_medios_comparacion.png) |
| MCAPE ⚠️ | [`cape_comparacion.png`](comparacion_gfs_era5/cape_comparacion.png) |
| MCIN ⚠️ | [`cin_comparacion.png`](comparacion_gfs_era5/cin_comparacion.png) |

![Precipitación acumulada: GFS vs ERA5](comparacion_gfs_era5/precipitacion_comparacion.png)

### Métricas por variable

Una figura por variable, con paneles de valor medio, métricas de error y métricas
de acuerdo — en [`comparacion_gfs_era5/metricas_por_variable/`](comparacion_gfs_era5/metricas_por_variable/).

![Métricas — precipitación acumulada](comparacion_gfs_era5/metricas_por_variable/precip_acumulada_mm.png)

## Pendiente

- [ ] Re-correr `comparar_gfs_era5.py` con el fix de `cape_2d` aplicado, para
      obtener MCAPE/MCIN válidos (relevantes para conectar con actividad eléctrica).
- [ ] Revisar el patrón de franjas diagonales en convergencia a 10 m sobre el
      océano — podrían ser ondas de gravedad físicas o ruido de interpolación.

## Dependencias

```bash
pip install cdsapi xarray wrf-python netCDF4 pandas matplotlib cartopy numpy \
    --break-system-packages
```

Requiere además WPS/WRF compilados, `eccodes` (para diagnóstico GRIB) y
credenciales de Copernicus CDS (`~/.cdsapirc`).

## Uso rápido

```bash
# 1. Descargar datos
./descargar_gfs_nino12.sh
./descargar_era5_nino12.sh namelist.wps

# 2. Preprocesar y correr WRF (WPS -> real.exe -> wrf.exe)
#    ver namelist.wps / namelist.wps.era5 / namelist.input

# 3. Comparar resultados
python3 src/comparar_gfs_era5.py
python3 src/graficar_metricas_csv.py
```
