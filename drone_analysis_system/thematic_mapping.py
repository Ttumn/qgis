# thematic_mapping.py - Generates thematic maps from analysis data.
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
import os

from . import config

class ThematicMapper:
    """
    Generates and saves various thematic maps based on the processed
    flight data and analysis grid.

    NOTE: This implementation uses Matplotlib to generate static PNG maps.
    A full PyQGIS implementation would create styled QGIS layers.
    """
    def __init__(self, points_gdf, grid_gdf, output_dir="maps"):
        """
        Initializes the mapper.

        Args:
            points_gdf (geopandas.GeoDataFrame): Prepared flight points.
            grid_gdf (geopandas.GeoDataFrame): Grid with aggregated data.
            output_dir (str): Directory to save the map images.
        """
        self.points = points_gdf
        self.grid = grid_gdf
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def run_all(self):
        """Generates and saves all available thematic maps."""
        print("Generating all thematic maps...")
        self.generate_trajectory_map()
        self.generate_delta_t_map()
        self.generate_application_rate_map()
        self.generate_flight_height_map()
        # Add calls to other map generators here as they are implemented
        print(f"All maps saved in '{self.output_dir}' directory.")

    def _setup_plot(self, title, figsize=(12, 10)):
        """Helper to create a standard Matplotlib figure and axis for maps."""
        fig, ax = plt.subplots(figsize=figsize)
        ax.set_title(title, fontsize=16)
        ax.set_aspect('equal')
        ax.tick_params(axis='x', rotation=45)
        ax.set_xlabel("Easting (meters)")
        ax.set_ylabel("Northing (meters)")
        return fig, ax

    def _save_plot(self, fig, filename):
        """Helper to save a figure to a file."""
        path = os.path.join(self.output_dir, filename)
        fig.savefig(path, bbox_inches='tight', dpi=150)
        plt.close(fig) # Close the figure to free up memory
        print(f"  - Saved map: {path}")

    def generate_trajectory_map(self):
        """Generates a map of the flight path, colored by operational status."""
        print("Generating Trajectory Map...")
        fig, ax = self._setup_plot("Mapa de Trayectorias por Estado")

        # Define colors for each state
        color_map = {'APLICANDO': 'green', 'TRASLADO': 'red', 'GIRO': 'yellow'}

        # Plot the grid as a base layer for context (optional)
        if not self.grid.empty:
            self.grid.plot(ax=ax, color='lightgrey', edgecolor='white', linewidth=0.5)

        # Plot the points, colored by status
        for status, color in color_map.items():
            subset = self.points[self.points['Estado_Operacion'] == status]
            if not subset.empty:
                subset.plot(ax=ax, color=color, markersize=5, label=status)

        ax.legend(title="Estado de Operación")
        self._save_plot(fig, "map_trayectorias.png")

    def generate_delta_t_map(self):
        """Generates a choropleth map of Delta T values across the grid."""
        print("Generating Delta T Map...")
        if self.grid.empty or 'delta_t_mean' not in self.grid.columns:
            print("  - Skipping: Grid is empty or missing 'delta_t_mean' data.")
            return

        fig, ax = self._setup_plot("Mapa de Delta T (°C)")

        # Define classification breaks and colors from README
        # <2, 2-8, 8-10, >10
        cmap = ListedColormap(['blue', 'green', 'yellow', 'red'])
        norm = BoundaryNorm([-100, 2, 8, 10, 100], cmap.N)

        self.grid.plot(column='delta_t_mean', ax=ax, cmap=cmap, norm=norm,
                       legend=True, legend_kwds={'label': "Delta T (°C)", 'orientation': "horizontal"})

        self._save_plot(fig, "map_delta_t.png")

    def generate_application_rate_map(self):
        """Generates a choropleth map of the application rate (L/ha)."""
        print("Generating Application Rate Map...")
        if self.grid.empty or 'producto_mean' not in self.grid.columns:
            print("  - Skipping: Grid is empty or missing 'producto_mean' data.")
            return

        fig, ax = self._setup_plot("Mapa de Tasa de Aplicación (L/ha)")

        # Use a continuous color ramp for application rate
        self.grid.plot(column='producto_mean', ax=ax, cmap='viridis',
                       legend=True, legend_kwds={'label': "Tasa de Aplicación (L/ha)", 'orientation': "horizontal"})

        self._save_plot(fig, "map_application_rate.png")

    def generate_flight_height_map(self):
        """Generates a choropleth map of the average flight height."""
        print("Generating Flight Height Map...")
        if self.grid.empty or 'altura_mean' not in self.grid.columns:
            print("  - Skipping: Grid is empty or missing 'altura_mean' data.")
            return

        fig, ax = self._setup_plot("Mapa de Altura de Vuelo (m)")

        self.grid.plot(column='altura_mean', ax=ax, cmap='plasma',
                       legend=True, legend_kwds={'label': "Altura Promedio (m)", 'orientation': "horizontal"})

        self._save_plot(fig, "map_flight_height.png")

    # --- Stubs for future map implementations ---
    def generate_wind_speed_map(self):
        """(Stub) Generates a map of wind speed."""
        print("generate_wind_speed_map is not yet implemented.")

    def generate_operational_efficiency_map(self):
        """(Stub) Generates a map of operational efficiency."""
        print("generate_operational_efficiency_map is not yet implemented.")
