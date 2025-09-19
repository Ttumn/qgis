# quality_control.py - Performs quality control checks and generates alerts.
import pandas as pd

from . import config

class QualityController:
    """
    Evaluates the flight data against a set of quality criteria and
    generates a list of alerts for potential issues.
    """
    def __init__(self, points_gdf, grid_gdf, stats_results):
        """
        Initializes the controller.

        Args:
            points_gdf (geopandas.GeoDataFrame): Prepared flight points.
            grid_gdf (geopandas.GeoDataFrame): Grid with aggregated data.
            stats_results (dict): The output from the StatisticalAnalyzer.
        """
        self.points = points_gdf
        self.grid = grid_gdf
        self.stats = stats_results
        self.alerts = []
        self.applying_points = self.points[self.points['Estado_Operacion'] == 'APLICANDO']

    def run(self):
        """
        Runs all quality control checks and returns the generated alerts.

        Returns:
            list: A list of dictionaries, where each dictionary is an alert.
        """
        print("Running quality control checks...")
        self._check_application_quality()
        self._check_meteorological_conditions()
        self._check_operational_parameters()

        # Assign an overall alert level
        if any(alert['level'] == 'CRITICO' for alert in self.alerts):
            overall = 'CRITICO'
        elif any(alert['level'] == 'ALTO' for alert in self.alerts):
            overall = 'ALTO'
        elif any(alert['level'] == 'MEDIO' for alert in self.alerts):
            overall = 'MEDIO'
        else:
            overall = 'OK'
        self._add_alert(overall, "Calificación General", f"La calificación general de la aplicación es {overall}.")

        print("Quality control checks complete.")
        return self.alerts

    def _add_alert(self, level, title, message):
        """Helper to format and add an alert to the list."""
        self.alerts.append({'level': level, 'title': title, 'message': message})

    def _check_application_quality(self):
        """Checks related to the quality of the product application."""
        # 1. Uniformity Check (CV)
        cv = self.stats['kpis']['CV_tasa_aplicacion_%']
        if cv > config.CV_OBJETIVO * 1.5: # More than 50% above target
            level = 'ALTO'
            msg = f"El Coeficiente de Variación (CV) es {cv:.1f}%, que es muy superior al objetivo de {config.CV_OBJETIVO}%. La aplicación es muy desuniforme."
        elif cv > config.CV_OBJETIVO:
            level = 'MEDIO'
            msg = f"El Coeficiente de Variación (CV) es {cv:.1f}%, superando el objetivo de {config.CV_OBJETIVO}%. Se recomienda revisar la uniformidad."
        else:
            level = 'OK'
            msg = f"La uniformidad de la aplicación (CV={cv:.1f}%) está dentro del objetivo."
        self._add_alert(level, "Uniformidad de Aplicación", msg)

        # 2. Gaps Check (simplified)
        if not self.grid.empty:
            applied_cells = self.grid[self.grid['puntos_n'] > 0]
            empty_cells = self.grid[self.grid['puntos_n'] == 0]

            if not applied_cells.empty and not empty_cells.empty:
                # Create a single union of all applied cell geometries for efficient checking
                applied_union = applied_cells.unary_union

                # Find empty cells that touch the boundary of the applied area
                gaps_mask = empty_cells.geometry.touches(applied_union)
                num_gaps = gaps_mask.sum()

                if num_gaps > 0:
                    self._add_alert('MEDIO', "Gaps en Aplicación", f"Se detectaron {num_gaps} celdas sin aplicación junto a zonas aplicadas, sugiriendo posibles 'gaps'.")

    def _check_meteorological_conditions(self):
        """Checks related to weather conditions during application."""
        # 1. Overall Conditions (ICO)
        ico = self.stats['kpis']['ICO_condiciones_optimas_%']
        if ico < 60:
            level = 'ALTO'
            msg = f"Solo el {ico:.1f}% del vuelo se realizó en condiciones meteorológicas óptimas. Riesgo alto de mala aplicación."
        elif ico < 80:
            level = 'MEDIO'
            msg = f"El {ico:.1f}% del vuelo se realizó en condiciones óptimas. Se recomienda monitorear las zonas no óptimas."
        else:
            level = 'OK'
            msg = f"El {ico:.1f}% del vuelo transcurrió en condiciones óptimas."
        self._add_alert(level, "Condiciones Climáticas", msg)

        # 2. Specific weather issue checks
        total_applying_time = self.applying_points['Tiempo_Aplicacion'].sum()
        if total_applying_time > 0:
            drift_time = self.applying_points[self.applying_points['Viento'] > config.VIENTO_MAX]['Tiempo_Aplicacion'].sum()
            evap_time = self.applying_points[self.applying_points['DeltaT_Real'] > config.DELTA_T_MAX]['Tiempo_Aplicacion'].sum()
            inv_time = self.applying_points[self.applying_points['DeltaT_Real'] < config.DELTA_T_MIN]['Tiempo_Aplicacion'].sum()

            if (drift_time / total_applying_time) > 0.1:
                self._add_alert('ALTO', "Riesgo de Deriva", f"Se aplicó durante {drift_time/60:.1f} min con viento superior a {config.VIENTO_MAX} km/h.")
            if (evap_time / total_applying_time) > 0.1:
                self._add_alert('ALTO', "Riesgo de Evaporación", f"Se aplicó durante {evap_time/60:.1f} min con Delta T superior a {config.DELTA_T_MAX}°C.")
            if (inv_time / total_applying_time) > 0.1:
                self._add_alert('CRITICO', "Riesgo de Inversión Térmica", f"Se aplicó durante {inv_time/60:.1f} min con Delta T inferior a {config.DELTA_T_MIN}°C.")

    def _check_operational_parameters(self):
        """Checks related to the drone's operational parameters like speed and height."""
        # 1. Flight Speed
        avg_speed = self.stats['global_stats']['velocidad_promedio_kmh']
        if not (config.VELOCIDAD_MIN <= avg_speed <= config.VELOCIDAD_MAX):
            self._add_alert('MEDIO', "Velocidad de Vuelo", f"La velocidad promedio ({avg_speed:.1f} km/h) está fuera del rango ideal de {config.VELOCIDAD_MIN}-{config.VELOCIDAD_MAX} km/h.")

        # 2. Flight Height
        avg_height = self.stats['global_stats']['altura_promedio_m']
        if abs(avg_height - config.ALTURA_OBJETIVO) > config.ALTURA_TOLERANCIA:
            self._add_alert('MEDIO', "Altura de Vuelo", f"La altura promedio ({avg_height:.1f} m) difiere en más de {config.ALTURA_TOLERANCIA} m del objetivo de {config.ALTURA_OBJETIVO} m.")
