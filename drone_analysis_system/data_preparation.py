# data_preparation.py - Data preparation and validation module
import geopandas as gpd
import pandas as pd
import numpy as np

# Using relative imports to ensure modularity
from . import utils
from . import config

class DataPreparator:
    """
    Handles the validation, cleaning, and enrichment of drone flight data
    from a GeoPackage file. This class is designed to be the first step in
    the analysis pipeline.

    NOTE: This implementation uses GeoPandas to handle GeoPackage files.
    A full PyQGIS implementation would use QgsVectorLayer objects.
    """
    def __init__(self, gpkg_path):
        """
        Initializes the preparator and loads the data from a GeoPackage file.

        Args:
            gpkg_path (str): The file path to the input GeoPackage.
        """
        try:
            self.gdf = gpd.read_file(gpkg_path)
        except Exception as e:
            # In a real application, a robust logging framework would be used.
            print(f"Error: Could not read the GeoPackage file at '{gpkg_path}'. Please check the path and file integrity.")
            raise e

        # The README specifies 'Fecha' and 'Hora'. We combine them into a single
        # timestamp for proper chronological sorting, which is critical for
        # sequential calculations like distance and bearing changes.
        try:
            self.gdf['timestamp'] = pd.to_datetime(self.gdf['Fecha'] + ' ' + self.gdf['Hora'], format='%Y/%m/%d %H:%M:%S')
            self.gdf = self.gdf.sort_values(by='timestamp').reset_index(drop=True)
        except KeyError:
             raise ValueError("Data must contain 'Fecha' and 'Hora' columns for temporal sorting.")

        self.required_fields = [
            'Viento', 'Altura', 'ProductoHec', 'Velocidad',
            'Temperatura', 'Humedad'
        ]

    def run(self):
        """
        Executes the full data preparation pipeline in the correct order.

        Returns:
            geopandas.GeoDataFrame: The prepared and enriched GeoDataFrame.
        """
        self._validate_fields()
        self._clean_outliers_and_validate()
        self._calculate_derived_fields()
        self._set_operation_status()
        self._check_data_integrity()

        print("Data preparation pipeline completed successfully.")
        return self.gdf

    def _validate_fields(self):
        """(Step 1) Verifies that all required data fields exist in the GeoDataFrame."""
        print("Validating required fields...")
        missing_fields = [field for field in self.required_fields if field not in self.gdf.columns]
        if missing_fields:
            raise ValueError(f"Missing required fields in the input data: {', '.join(missing_fields)}")

    def _clean_outliers_and_validate(self):
        """(Step 2) Cleans outliers by clipping values to valid operational ranges defined in config."""
        print("Cleaning outliers and validating data ranges...")
        self.gdf['Velocidad'] = self.gdf['Velocidad'].clip(0, 40)
        self.gdf['Altura'] = self.gdf['Altura'].clip(0.5, 10)
        self.gdf['ProductoHec'] = self.gdf['ProductoHec'].clip(0, 50)
        self.gdf['Temperatura'] = self.gdf['Temperatura'].clip(-10, 50)
        self.gdf['Humedad'] = self.gdf['Humedad'].clip(0, 100)
        self.gdf['Viento'] = self.gdf['Viento'].clip(0, 30)

    def _calculate_derived_fields(self):
        """(Step 3) Calculates new data fields as specified in the README."""
        print("Calculating derived fields...")

        # Calculate DeltaT if it's not already in the data
        if 'DeltaT' not in self.gdf.columns:
            self.gdf['DeltaT_Real'] = utils.calculate_delta_t(
                self.gdf['Temperatura'], self.gdf['Humedad']
            )
        else:
            self.gdf['DeltaT_Real'] = self.gdf['DeltaT']

        # Use shifted geometry to calculate distance and bearing from the previous point
        self.gdf['prev_geom'] = self.gdf['geometry'].shift(1)

        # Calculate distance from previous point in meters
        self.gdf['Distancia_Punto'] = self.gdf.apply(
            lambda row: utils.calculate_distance(
                (row['prev_geom'].x, row['prev_geom'].y),
                (row['geometry'].x, row['geometry'].y)
            ) if pd.notnull(row['prev_geom']) else 0,
            axis=1
        )

        # Calculate bearing and the change in direction (turn angle)
        self.gdf['bearing'] = self.gdf.apply(
            lambda row: utils.calculate_bearing(
                (row['prev_geom'].x, row['prev_geom'].y),
                (row['geometry'].x, row['geometry'].y)
            ) if pd.notnull(row['prev_geom']) else np.nan,
            axis=1
        )
        self.gdf['prev_bearing'] = self.gdf['bearing'].shift(1)
        self.gdf['Cambio_Direccion'] = abs(self.gdf['bearing'] - self.gdf['prev_bearing'])
        self.gdf['Cambio_Direccion'] = self.gdf['Cambio_Direccion'].apply(
            lambda x: 360 - x if x > 180 else x
        ).fillna(0)

        # Calculate time elapsed since last point in seconds
        self.gdf['Tiempo_Aplicacion'] = self.gdf['timestamp'].diff().dt.total_seconds().fillna(0)

        # Clean up temporary helper columns
        self.gdf.drop(columns=['prev_geom', 'prev_bearing', 'bearing'], inplace=True)

    def _set_operation_status(self):
        """(Step 4) Separates trajectories into 'APLICANDO', 'TRASLADO', or 'GIRO' states."""
        print("Setting operational status for each point...")

        # Define a threshold for what constitutes a sharp turn. This is a configurable parameter
        # that could be moved to config.py. 45 degrees is a reasonable starting point.
        TURN_ANGLE_THRESHOLD = 45.0

        is_applying = self.gdf['ProductoHec'] > config.UMBRAL_APLICACION_MIN
        is_turning = self.gdf['Cambio_Direccion'] > TURN_ANGLE_THRESHOLD

        # Set status based on a priority system: Turns override application status.
        self.gdf['Estado_Operacion'] = 'TRASLADO'  # Default state is 'not applying'
        self.gdf.loc[is_applying, 'Estado_Operacion'] = 'APLICANDO'
        self.gdf.loc[is_turning, 'Estado_Operacion'] = 'GIRO'

    def _check_data_integrity(self):
        """(Step 5) Performs basic consistency checks on the data."""
        print("Performing final data integrity checks...")
        # Check for duplicate timestamps, which could indicate data logging errors.
        if self.gdf['timestamp'].duplicated().any():
            print("Warning: Duplicate timestamps were found in the data.")

        # Check for unusually large jumps between points, which could indicate GPS errors.
        max_dist = self.gdf['Distancia_Punto'].max()
        # A drone flying at 40 km/h (11.1 m/s) shouldn't cover more than ~22m in 2s.
        # A value over 50m is highly suspect.
        if max_dist > 50:
            print(f"Warning: A large distance of {max_dist:.1f}m was found between two consecutive points. This may indicate a GPS data jump.")
