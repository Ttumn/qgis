# statistical_analysis.py - Performs statistical analysis and calculates KPIs.
import pandas as pd
import numpy as np

from . import config
from . import utils

class StatisticalAnalyzer:
    """
    Analyzes the prepared flight data to compute global statistics,
    key performance indicators (KPIs), and temporal trends.
    """
    def __init__(self, points_gdf):
        """
        Initializes the analyzer with the prepared flight data.

        Args:
            points_gdf (geopandas.GeoDataFrame): The output from DataPreparator.
        """
        if not isinstance(points_gdf, pd.DataFrame):
            raise TypeError("Input must be a Pandas/GeoPandas DataFrame.")

        self.points = points_gdf
        self.applying_points = self.points[self.points['Estado_Operacion'] == 'APLICANDO'].copy()
        self.results = {}

    def run(self):
        """
        Executes the full statistical analysis pipeline.

        Returns:
            dict: A dictionary containing all the calculated statistics and KPIs.
        """
        print("Running statistical analysis...")
        self._calculate_global_stats()
        self._calculate_key_indicators()
        # self._perform_temporal_analysis() # This can be expanded later

        print("Statistical analysis complete.")
        return self.results

    def _calculate_global_stats(self):
        """Calculates high-level summary statistics for the entire flight."""
        print("Calculating global statistics...")

        total_time_sec = self.points['Tiempo_Aplicacion'].sum()
        applying_time_sec = self.applying_points['Tiempo_Aplicacion'].sum()

        # Calculate effective area and product applied
        # Area per point (m^2) = swath width * distance traveled
        self.applying_points['area_m2'] = config.ANCHO_APLICACION * self.applying_points['Distancia_Punto']
        total_area_m2 = self.applying_points['area_m2'].sum()

        # Product per point (L) = rate (L/ha) * area (ha)
        self.applying_points['producto_L'] = self.applying_points['ProductoHec'] * (self.applying_points['area_m2'] / 10000)
        total_product_L = self.applying_points['producto_L'].sum()

        self.results['global_stats'] = {
            'total_puntos': len(self.points),
            'puntos_aplicando': len(self.applying_points),
            'tiempo_total_min': total_time_sec / 60,
            'tiempo_aplicando_min': applying_time_sec / 60,
            'distancia_total_km': self.points['Distancia_Punto'].sum() / 1000,
            'area_efectiva_ha': total_area_m2 / 10000,
            'producto_total_L': total_product_L,
            'velocidad_promedio_kmh': self.applying_points['Velocidad'].mean(),
            'altura_promedio_m': self.applying_points['Altura'].mean(),
            'tasa_promedio_L_ha': self.applying_points['ProductoHec'].mean()
        }

    def _calculate_key_indicators(self):
        """Calculates the three main Key Performance Indicators from the README."""
        print("Calculating Key Performance Indicators (KPIs)...")

        # 1. IEO (Índice de Eficiencia Operacional)
        total_time = self.results['global_stats']['tiempo_total_min']
        applying_time = self.results['global_stats']['tiempo_aplicando_min']
        ieo = (applying_time / total_time) * 100 if total_time > 0 else 0

        # 2. ICO (Índice de Condiciones Óptimas)
        optimal_conditions = self.applying_points[
            (self.applying_points['DeltaT_Real'].between(config.DELTA_T_MIN, config.DELTA_T_MAX)) &
            (self.applying_points['Viento'] < config.VIENTO_MAX) &
            (self.applying_points['Temperatura'].between(config.TEMP_MIN, config.TEMP_MAX)) &
            (self.applying_points['Humedad'].between(config.HUMEDAD_MIN, config.HUMEDAD_MAX))
        ]
        ico = (len(optimal_conditions) / len(self.applying_points)) * 100 if not self.applying_points.empty else 0

        # 3. IUA (Índice de Uniformidad de Aplicación)
        cv_producto_hec = utils.calculate_cv(self.applying_points['ProductoHec'])
        iua = 100 * (1 - (cv_producto_hec / 100))

        self.results['kpis'] = {
            'IEO_eficiencia_operacional_%': ieo,
            'ICO_condiciones_optimas_%': ico,
            'IUA_uniformidad_aplicacion_%': iua,
            'CV_tasa_aplicacion_%': cv_producto_hec
        }

    def _perform_temporal_analysis(self):
        """
        (Placeholder) This method could be used to generate plots or identify
        trends over the duration of the flight. For example, plotting key
        parameters against the timestamp.
        """
        print("Temporal analysis is a placeholder for future expansion.")
        self.results['temporal_analysis'] = "Not yet implemented."

# Example of how this class might be used:
#
# from data_preparation import DataPreparator
#
# preparator = DataPreparator('path/to/flight.gpkg')
# prepared_gdf = preparator.run()
#
# analyzer = StatisticalAnalyzer(prepared_gdf)
# stats = analyzer.run()
#
# import json
# print(json.dumps(stats, indent=2))
