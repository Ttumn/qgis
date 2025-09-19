import geopandas as gpd
import pandas as pd
from shapely.geometry import Point
import os

def create_dummy_flight_data(filename="dummy_flight_data.gpkg"):
    """
    Creates a dummy GeoPackage file with sample drone flight data for testing.
    The data includes points for transit, application, and turns.
    """
    print(f"Creating dummy flight data file: {filename}")

    # Define the data columns as specified in the README
    data = {
        'Fecha': ['2025/09/20'] * 6,
        'Hora': ['10:00:00', '10:00:01', '10:00:02', '10:00:03', '10:00:04', '10:00:05'],
        'ProductoHec': [0.0, 10.5, 10.8, 11.0, 0.0, 10.2],  # L/ha
        'Velocidad': [20.0, 22.0, 21.5, 8.0, 15.0, 22.5],  # km/h
        'Altura': [3.0, 3.1, 3.0, 2.9, 3.5, 3.1],         # m
        'Temperatura': [25.0, 25.1, 25.2, 25.3, 25.4, 25.5], # °C
        'Humedad': [60.0, 61.0, 60.5, 61.5, 62.0, 61.0],   # %
        'Viento': [8.0, 8.5, 8.2, 9.0, 8.8, 8.1],         # km/h
        'VientoDire': [180, 182, 181, 220, 270, 185],      # degrees
        'Ancho': [9.3] * 6,                                # m
        'DeltaT': [5.0, 4.9, 5.0, 4.8, 4.7, 4.9]           # °C - Pre-calculated for simplicity
    }

    # Create sample geometries (a simple flight path)
    # Using a local CRS for simplicity, e.g., UTM zone (in meters)
    # These are not real lat/lon
    geometry = [
        Point(0, 0),      # Start, transit
        Point(0, 10),     # Applying
        Point(0, 20),     # Applying
        Point(5, 25),     # Turning
        Point(10, 20),    # Transit/Turn recovery
        Point(10, 10)     # Applying again
    ]

    # Create a GeoDataFrame
    gdf = gpd.GeoDataFrame(data, geometry=geometry, crs="EPSG:32632") # Example CRS: WGS 84 / UTM zone 32N

    # Save to GeoPackage
    if os.path.exists(filename):
        os.remove(filename)
    gdf.to_file(filename, driver='GPKG')

    print("Dummy data file created successfully.")
    return filename

if __name__ == '__main__':
    create_dummy_flight_data()
