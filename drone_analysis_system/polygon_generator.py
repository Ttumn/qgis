# polygon_generator.py - Generates analysis polygons and aggregates data.
import geopandas as gpd
import pandas as pd
import numpy as np
from shapely.geometry import Polygon
import math

from . import utils
from . import config

class PolygonGenerator:
    """
    Generates a spatial grid (hexagonal or rectangular) over the flight area
    and aggregates point data into the grid cells to create a summary layer.
    """
    def __init__(self, points_gdf):
        """
        Initializes the generator with a GeoDataFrame of prepared flight points.

        Args:
            points_gdf (geopandas.GeoDataFrame): The output from DataPreparator.
        """
        if not isinstance(points_gdf, gpd.GeoDataFrame):
            raise TypeError("Input must be a GeoPandas GeoDataFrame.")

        # We only want to analyze points where the drone was actually applying product
        self.points = points_gdf[points_gdf['Estado_Operacion'] == 'APLICANDO'].copy()
        if self.points.empty:
            print("Warning: No 'APLICANDO' points found in the data. Polygon generation will be skipped.")
            self.grid = gpd.GeoDataFrame()
        else:
            self.grid = None

    def run(self, grid_type=config.GRID_TYPE, grid_size=config.GRID_SIZE):
        """
        Executes the full polygon generation and data aggregation pipeline.

        Args:
            grid_type (str): The type of grid to generate ('hexagonal' or 'rectangular').
            grid_size (int): The size of the grid cells in meters.

        Returns:
            geopandas.GeoDataFrame: A GeoDataFrame of grid polygons with aggregated data.
        """
        if self.points.empty:
            return self.grid

        self._generate_grid_tessellation(grid_type, grid_size)
        self._aggregate_data_to_grid()

        print("Polygon generation and data aggregation complete.")
        return self.grid

    def _generate_grid_tessellation(self, grid_type, grid_size):
        """Creates a grid of polygons covering the extent of the flight points."""
        print(f"Generating {grid_type} grid with size {grid_size}m...")
        xmin, ymin, xmax, ymax = self.points.total_bounds

        polygons = []
        if grid_type == 'hexagonal':
            # Calculations for hexagonal tiling
            h_size = grid_size / 2
            v_size = h_size * (math.sqrt(3) / 2)

            x_step = h_size * 1.5
            y_step = v_size * 2

            for i, x in enumerate(np.arange(xmin - h_size, xmax + h_size, x_step)):
                y_start = ymin - v_size if i % 2 == 0 else ymin - (2 * v_size)
                for y in np.arange(y_start, ymax + v_size, y_step):
                    center_x, center_y = x, y
                    hexagon = Polygon([
                        (center_x + h_size * math.cos(math.radians(angle)), center_y + h_size * math.sin(math.radians(angle)))
                        for angle in range(0, 360, 60)
                    ])
                    polygons.append(hexagon)
        else: # Rectangular grid
            for x in np.arange(xmin, xmax, grid_size):
                for y in np.arange(ymin, ymax, grid_size):
                    polygons.append(Polygon([(x, y), (x + grid_size, y), (x + grid_size, y + grid_size), (x, y + grid_size)]))

        self.grid = gpd.GeoDataFrame({'geometry': polygons}, crs=self.points.crs)
        self.grid['id'] = self.grid.index

    def _aggregate_data_to_grid(self):
        """Spatially joins points to the grid and calculates summary statistics for each cell."""
        print("Aggregating point data to grid cells...")

        # Perform the spatial join
        # The 'op' parameter is deprecated and replaced by 'predicate' in recent geopandas versions.
        joined_gdf = gpd.sjoin(self.points, self.grid, how="inner", predicate="within")

        # Define aggregations
        aggregations = {
            'ProductoHec': ['mean', 'std', 'min', 'max'],
            'Altura': ['mean'],
            'Velocidad': ['mean'],
            'DeltaT_Real': ['mean'],
            'Viento': ['mean'],
            'Tiempo_Aplicacion': ['sum'],
            'geometry': ['count'] # Use geometry count to get number of points
        }

        # Group by grid cell and aggregate
        grid_agg = joined_gdf.groupby('id').agg(aggregations)

        # Flatten multi-index columns
        grid_agg.columns = ['_'.join(col).strip() for col in grid_agg.columns.values]
        grid_agg.rename(columns={'geometry_count': 'puntos_n'}, inplace=True)

        # Merge aggregated data back to the grid
        self.grid = self.grid.merge(grid_agg, on='id', how='left')

        # --- Calculate additional attributes from the aggregated data ---
        self.grid['area_m2'] = self.grid.geometry.area
        self.grid['area_ha'] = self.grid['area_m2'] / 10000

        # Calculate CV for application rate
        self.grid['producto_cv'] = (self.grid['ProductoHec_std'] / self.grid['ProductoHec_mean']) * 100

        # Calculate total product applied in the cell
        # Liters = (Liters / Hectare) * Hectares
        self.grid['producto_total'] = self.grid['ProductoHec_mean'] * self.grid['area_ha']

        # Rename columns to match README spec
        self.grid.rename(columns={
            'ProductoHec_mean': 'producto_mean',
            'ProductoHec_std': 'producto_std',
            'ProductoHec_min': 'producto_min',
            'ProductoHec_max': 'producto_max',
            'Altura_mean': 'altura_mean',
            'Velocidad_mean': 'velocidad_mean',
            'DeltaT_Real_mean': 'delta_t_mean',
            'Viento_mean': 'viento_mean',
            'Tiempo_Aplicacion_sum': 'tiempo_seg'
        }, inplace=True)

        # Placeholder for complex attributes
        self.grid['pasadas_n'] = 1 # Simplified placeholder
        self.grid['superposicion'] = 0.0 # Simplified placeholder

        # Calculate Quality Score
        self.grid['calidad_score'] = self._calculate_quality_score(self.grid)

        # Set final status
        self.grid['estado'] = self.grid['calidad_score'].apply(self._get_status_from_score)

        # Fill NaNs in empty cells for a cleaner output
        self.grid.fillna(0, inplace=True)

    def _calculate_quality_score(self, df):
        """Calculates a weighted quality score for each grid cell."""
        # Normalize metrics to a 0-1 scale, where 1 is best.

        # 1. Uniformity (lower CV is better)
        norm_cv = 1 - np.clip(df['producto_cv'] / (config.CV_OBJETIVO * 2), 0, 1) # Penalize CV > 2*target

        # 2. Conditions (values within optimal range are better)
        norm_delta_t = np.clip(1 - abs(df['delta_t_mean'] - (config.DELTA_T_MIN + config.DELTA_T_MAX)/2) / ((config.DELTA_T_MAX - config.DELTA_T_MIN)/2), 0, 1)
        norm_viento = np.clip(1 - df['viento_mean'] / config.VIENTO_MAX, 0, 1)
        norm_condiciones = (norm_delta_t + norm_viento) / 2

        # 3. Coverage (more points per area is better, up to a point)
        puntos_por_ha = df['puntos_n'] / df['area_ha']
        norm_cobertura = np.clip(puntos_por_ha / 500, 0, 1) # Assume 500 points/ha is good coverage

        # 4. Operational (speed/height within optimal range)
        norm_velocidad = np.clip(1 - abs(df['velocidad_mean'] - (config.VELOCIDAD_MIN + config.VELOCIDAD_MAX)/2) / ((config.VELOCIDAD_MAX - config.VELOCIDAD_MIN)/2), 0, 1)
        norm_altura = np.clip(1 - abs(df['altura_mean'] - config.ALTURA_OBJETIVO) / config.ALTURA_TOLERANCIA, 0, 1)
        norm_operacional = (norm_velocidad + norm_altura) / 2

        # Weighted average
        score = (norm_cv * 0.4 + norm_condiciones * 0.3 + norm_cobertura * 0.2 + norm_operacional * 0.1) * 100
        return score

    def _get_status_from_score(self, score):
        """Assigns a qualitative status based on the numerical score."""
        if score > 85: return 'OPTIMO'
        if score > 70: return 'ACEPTABLE'
        if score > 0: return 'REVISAR'
        return 'SIN_APLICAR'
