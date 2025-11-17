"""Constant definitions."""

import pyproj

MIN_PASSWORD_LENGTH = 12

PLANETARY_COMPUTER_STAC_API_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
PLANETARY_COMPUTER_S2_COLLECTION = "sentinel-2-l2a"

SCENE_BUFFER_METERS = 500

CRS_WGS_84 = pyproj.CRS("epsg:4326")

MAX_PIXELS_S2 = 1_000_000
