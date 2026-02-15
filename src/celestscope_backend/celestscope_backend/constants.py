"""Constant definitions."""

import pyproj

# Password requirements, need to be synced to frontend as well
MIN_PASSWORD_LENGTH = 8

# STAC APIs
PLANETARY_COMPUTER_STAC_API_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
PLANETARY_COMPUTER_S2_COLLECTION = "sentinel-2-l2a"

# Buffer area around AOIs
SCENE_BUFFER_METERS = 500

# CRS definitions
CRS_WGS_84 = pyproj.CRS("epsg:4326")

# The overlap between S2 tiles is 10 km. Anything larger than that will require
# reading multiple tiles.
PIXEL_SIZE_S2_M = 10
MAX_AOI_LENGTH_M = 10_000
MAX_PIXELS_S2 = (MAX_AOI_LENGTH_M / PIXEL_SIZE_S2_M) ** 2
MAX_AOI_AREA_M2 = MAX_AOI_LENGTH_M**2
MAX_AOI_AREA_KM2 = MAX_AOI_AREA_M2 * 1e-6

# Maximum distance between two image centroids for duplicate detection
SENTINEL_2_DUPLICATE_DISTANCE_M = 20000

# Number of days to look back when searching for new imagery
IMAGERY_LOOKBACK_DAYS = 7

# Image fetching interval
IMAGERY_FETCHING_INTERVAL_MINUTES = 15

# Notification settings
MAX_NOTIFICATIONS_PER_DIGEST = 50
DAILY_DIGEST_HOURS = 24
WEEKLY_DIGEST_HOURS = 168  # 7 days
NOTIFICATION_DEBOUNCE_MINUTES = 5

# AOI limits per tier
MAX_AI_AOIS_FREE = 1
MAX_AI_AOIS_PRO = 50
MAX_IMAGE_ONLY_AOIS_FREE = 10
MAX_IMAGE_ONLY_AOIS_PRO = 100
