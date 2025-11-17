"""Constant definitions."""

import pyproj

MIN_PASSWORD_LENGTH = 12

PLANETARY_COMPUTER_STAC_API_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
PLANETARY_COMPUTER_S2_COLLECTION = "sentinel-2-l2a"

SCENE_BUFFER_METERS = 500

CRS_WGS_84 = pyproj.CRS("epsg:4326")

# The overlap between S2 tiles is 10 km. Anything larger than that will require
# reading multiple tiles.
MAX_PIXELS_S2 = 10_000**2
