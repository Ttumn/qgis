# utils.py - Utility functions for the Drone Analysis System
import math
import numpy as np

# --- Conversion Functions ---

def ms_to_kmh(velocity_ms):
    """Converts velocity from meters per second to kilometers per hour."""
    if velocity_ms is None:
        return None
    return velocity_ms * 3.6

def calculate_dew_point(temp_c, humidity_percent):
    """
    Calculates the dew point in Celsius using the Magnus formula approximation.
    This is a common method used in meteorology.
    """
    if temp_c is None or humidity_percent is None or humidity_percent <= 0:
        return None
    b = 17.62
    c = 243.12
    gamma = (b * temp_c) / (c + temp_c) + math.log(humidity_percent / 100.0)
    dew_point = (c * gamma) / (b - gamma)
    return dew_point

def calculate_delta_t(temp_c, humidity_percent):
    """
    Calculates Delta T, which is the crucial difference between the dry-bulb
    temperature and the dew point.
    """
    if temp_c is None or humidity_percent is None:
        return None
    dew_point = calculate_dew_point(temp_c, humidity_percent)
    if dew_point is None:
        return None
    return temp_c - dew_point

# --- Geometric Calculations ---

def calculate_distance(point1, point2):
    """
    Calculates the distance between two points.
    NOTE: This is a placeholder. For high accuracy, this should be replaced with
    a projection-aware calculation from a library like PyQGIS (e.g., QgsDistanceArea).
    This version uses a simplified equirectangular approximation.

    Args:
        point1 (tuple): (longitude, latitude) of the first point.
        point2 (tuple): (longitude, latitude) of the second point.

    Returns:
        float: Distance in meters.
    """
    lon1, lat1 = point1
    lon2, lat2 = point2

    R = 6371000  # Approximate radius of Earth in meters
    x = (math.radians(lon2) - math.radians(lon1)) * math.cos(0.5 * (math.radians(lat2) + math.radians(lat1)))
    y = math.radians(lat2) - math.radians(lat1)
    distance = R * math.sqrt(x*x + y*y)
    return distance

def calculate_bearing(point1, point2):
    """
    Calculates the bearing (initial course) between two points.

    Args:
        point1 (tuple): (longitude, latitude) of the first point.
        point2 (tuple): (longitude, latitude) of the second point.

    Returns:
        float: Bearing in degrees (0-360).
    """
    lon1, lat1 = math.radians(point1[0]), math.radians(point1[1])
    lon2, lat2 = math.radians(point2[0]), math.radians(point2[1])

    dLon = lon2 - lon1
    y = math.sin(dLon) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dLon)
    bearing = math.atan2(y, x)
    return (math.degrees(bearing) + 360) % 360

# --- Statistical Calculations ---

def calculate_cv(values):
    """
    Calculates the Coefficient of Variation (CV) for a sequence of numbers.
    The CV is a standardized measure of dispersion.

    Args:
        values (list or np.array): A list of numerical values.

    Returns:
        float: The CV as a percentage. Returns 0.0 for empty lists or zero mean.
    """
    values = [v for v in values if v is not None]
    if not values:
        return 0.0

    mean = np.mean(values)
    std_dev = np.std(values)

    if mean == 0:
        return 0.0

    return abs(std_dev / mean) * 100

# --- Validation Functions ---

def validate_range(value, min_val, max_val):
    """
    Checks if a value is within a specified min/max range (inclusive).

    Args:
        value: The value to check.
        min_val: The minimum acceptable value.
        max_val: The maximum acceptable value.

    Returns:
        bool: True if the value is within the range, False otherwise.
    """
    if value is None:
        return False
    return min_val <= value <= max_val
