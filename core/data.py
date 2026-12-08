"""
Data Preparation

Loads the city datasets and calculates the pairwise distances used by the models.
"""

from pathlib import Path
from math import radians, cos, sin, sqrt, atan2
import pandas as pd

DATASETS = Path(__file__).resolve().parent.parent / "datasets"

REQUIRED_COLUMNS = ['city', 'country', 'lat', 'lon']

def read_cities(source):
    """Reads a city dataset and validates it."""
    if isinstance(source, str):
        source = DATASETS / source
    try:
        cities_df = pd.read_csv(source)
    except Exception as e:
        raise ValueError(f"The file could not be read as a CSV file ({e}).")

    missing = [col for col in REQUIRED_COLUMNS if col not in cities_df.columns]
    if missing:
        raise ValueError(f"Missing column(s): {', '.join(missing)}. "
                         f"The required columns are: {', '.join(REQUIRED_COLUMNS)}.")

    cities_df = cities_df[REQUIRED_COLUMNS].reset_index(drop=True)
    if len(cities_df) < 3:
        raise ValueError("The dataset must contain at least 3 cities.")
    
    return cities_df


def haversine(lat1, lon1, lat2, lon2):
    """Calculates the haversine distance in km between two cities."""
    R = 6371  # Earth radius in km
    dlat, dlon = radians(lat2 - lat1), radians(lon2 - lon1) 
    a = sin(dlat/2)**2 + cos(radians(lat1))*cos(radians(lat2))*sin(dlon/2)**2
    return 2 * R * atan2(sqrt(a), sqrt(1-a))  # haversine formula


def get_city_data(cities_df):
    """Returns the number of cities, their names and the distances {(i, j): km}."""
    lat = list(cities_df['lat'])
    lon = list(cities_df['lon'])
    num_cities = len(cities_df)

    distances = {}
    for i in range(num_cities):
        for j in range(num_cities):
            if i != j:
                distances[(i, j)] = haversine(lat[i], lon[i], lat[j], lon[j])
    return num_cities, list(cities_df['city']), distances


def add_dummy_depot_to_distances(distances, num_cities):
    """
    Adds a dummy depot (index 0) with distance 0 to all cities for an open tour.
    City k gets index k + 1.
    """
    distances_with_dummy_depot = {}
    # save the distances of the original cities, shifted by 1
    for (i, j), distance in distances.items(): 
        distances_with_dummy_depot[(i + 1, j + 1)] = distance
    # add the dummy depot (index 0) with distance 0 to all cities
    for j in range(1, num_cities + 1): 
        distances_with_dummy_depot[0, j] = distances_with_dummy_depot[j, 0] = 0
    return distances_with_dummy_depot
