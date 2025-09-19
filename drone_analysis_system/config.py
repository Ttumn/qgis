# config.py - Global configuration for the Drone Analysis System
# This file contains all the global constants, thresholds, and parameters.

# --- Application Thresholds ---
UMBRAL_APLICACION_MIN = 0.1  # (L/ha) Minimum application rate to be considered 'applying'
TASA_OBJETIVO = 10.0         # (L/ha) Target application rate for the mission

# --- Optimal Weather Parameters ---
DELTA_T_MIN = 2.0           # (°C) Minimum optimal Delta T
DELTA_T_MAX = 8.0           # (°C) Maximum optimal Delta T
VIENTO_MAX = 10.0           # (km/h) Maximum optimal wind speed
TEMP_MIN = 10.0             # (°C) Minimum optimal temperature
TEMP_MAX = 30.0             # (°C) Maximum optimal temperature
HUMEDAD_MIN = 40.0          # (%) Minimum optimal relative humidity
HUMEDAD_MAX = 80.0          # (%) Maximum optimal relative humidity

# --- Operational Parameters ---
VELOCIDAD_MIN = 15.0        # (km/h) Minimum ideal flight speed
VELOCIDAD_MAX = 25.0        # (km/h) Maximum ideal flight speed
ALTURA_OBJETIVO = 3.0       # (m) Target flight height above ground
ALTURA_TOLERANCIA = 0.5     # (m) Tolerance for flight height variations
ANCHO_APLICACION = 9.3      # (m) Effective application width (swath)

# --- Analysis Grid ---
GRID_SIZE = 25              # (m) Side length or diameter of the grid cells
GRID_TYPE = 'hexagonal'     # Analysis grid type: 'hexagonal' or 'rectangular'

# --- Map Generation ---
HEATMAP_RADIUS = 15         # (m) Radius for kernel density heatmaps
RASTER_RESOLUTION = 2       # (m) Resolution for generated raster maps

# --- Quality Control ---
CV_OBJETIVO = 15.0          # (%) Target Coefficient of Variation for application uniformity
SUPERPOSICION_MAX = 20.0    # (%) Maximum acceptable overlap between swaths
GAP_MAX = 5.0               # (m) Maximum acceptable gap without application
