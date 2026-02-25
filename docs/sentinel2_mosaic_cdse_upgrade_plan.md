# Sentinel-2 Mosaic CDSE Upgrade Plan

Prepared on 2026-02-23.

## Goal

Replace the current `/sentinel2-mosaic/{z}/{x}/{y}.png` implementation (Sentinel Hub WMTS proxy) with a rio-tiler-based COG mosaicking flow similar to `/scenes/{scene_id}/tiles/{z}/{x}/{y}.png`.

The new source will be Sentinel-2 quarterly mosaics discovered via a STAC API, with COG assets stored in CDSE S3 (`https://eodata.dataspace.copernicus.eu/`).

## Current State

- Route `src/celestscope_backend/celestscope_backend/api/routes/tiles.py` proxies `/sentinel2-mosaic` to Sentinel Hub WMTS using `httpx`.
- `/scenes/{scene_id}/tiles/{z}/{x}/{y}.png` already uses `rio_tiler` + `mosaic_reader`.
- Existing STAC search patterns exist in `src/celestscope_backend/celestscope_backend/services/monitoring_job.py` via `STACClient`.
- Existing `/sentinel2-mosaic` tests in `src/celestscope_backend/celestscope_backend/tests/api/routes/test_tiles.py` patch `httpx.AsyncClient`.

## Target Behavior

- `/sentinel2-mosaic/{z}/{x}/{y}.png` uses `rio_tiler` to mosaic quarterly Sentinel-2 mosaic COGs.
- STAC items are fetched for a recent time window (recommended: last 5 quarters).
- Mosaicking order is newest-first so the newest valid pixel is shown.
- Route path and auth behavior stay the same.
- `/sentinel2-mosaic/available` reports availability based on CDSE/STAC config instead of Sentinel Hub instance config.

## Data Contract To Confirm (Before Implementation)

- CDSE STAC API base URL.
- STAC collection ID for Sentinel-2 quarterly mosaics.
- STAC asset keys for rendering RGB (`B04`, `B03`, `B02` vs `visual`/`TCI`).
- Whether STAC asset href values are `s3://eodata/...` or HTTP URLs.
- Nodata / alpha / internal mask behavior in the COGs.

## Time Window Clarification

As of 2026-02-23, "last year" is ambiguous. Choose one and document it:

- Calendar year: 2025-01-01 to 2025-12-31
- Rolling 12 months: 2025-02-23 to 2026-02-23

Recommendation:

- Query the last 5 quarters rather than exactly 4 to avoid boundary gaps near quarter transitions.

## Configuration Changes

Add to `src/celestscope_backend/celestscope_backend/core/config.py`:

- `CDSE_S3_ENDPOINT` (new; requested, default `https://eodata.dataspace.copernicus.eu/`)

Recommended additional config keys:

- `CDSE_STAC_API_URL`
- `CDSE_S2_MOSAIC_COLLECTION_ID`
- `SENTINEL2_MOSAIC_LOOKBACK_QUARTERS` (default `5`)
- `SENTINEL2_MOSAIC_CACHE_TTL_SECONDS` (optional)
- `SENTINEL2_MOSAIC_SOURCE` (`sentinel_hub|cdse`, optional rollout flag)

Also update:

- `.env.example`
- `docs/deployment.md`

## Service Design (Recommended)

Create a dedicated service, for example:

- `src/celestscope_backend/celestscope_backend/services/sentinel2_mosaic_service.py`

Responsibilities:

- Build/query geometry from requested tile (`z/x/y`) footprint.
- Search CDSE STAC for quarterly mosaic items in the configured time window.
- Filter items that intersect the tile footprint.
- Sort items newest-first.
- Extract and normalize renderable asset URLs (RGB bands or visual asset).
- Return the ordered sources for rio-tiler rendering.

Why separate service:

- Keeps route code small and testable.
- Avoids overloading the existing Planetary Computer-focused `STACClient._parse_stac_item()` logic.

## STAC Client Reuse Strategy

Current `STACClient` is focused on Planetary Computer imagery and parses items into `ImageCreate` using a `visual` asset.

Implementation options:

- Option A (recommended): add a raw-item search method to `STACClient` that returns `pystac.Item` objects for custom parsing.
- Option B: create a small CDSE-specific STAC client/service for this route only.

Do not reuse `search_images()` directly for quarterly mosaics unless the STAC item schema matches the current `ImageCreate` assumptions.

## Route Refactor Plan (`/sentinel2-mosaic`)

Refactor `get_sentinel2_mosaic_tile` in `src/celestscope_backend/celestscope_backend/api/routes/tiles.py`:

- Keep auth and rate limiting unchanged.
- Replace `httpx` WMTS fetching with rio-tiler rendering.
- Keep or align zoom validation with shared tile validation logic.
- Use `mosaic_reader` with sources ordered newest-first.
- Render PNG and keep cache headers (`Cache-Control`).
- Return a clear error when no source items are available for the tile.

Rendering approach:

- Preferred: use a `visual` / `TCI` COG asset if present.
- Fallback: compose from `B04`, `B03`, `B02` assets.

## Remote COG Access (CDSE S3)

The COGs are in paths like:

- `s3://eodata/Global-Mosaics/Sentinel-2/S2MSI_L3__MCQ/2025/07/01/Sentinel-2_mosaic_2025_Q3_60WWV_0_0/B02.tif`

Implementation must ensure rasterio/GDAL can read from CDSE S3 using the configured endpoint:

- `CDSE_S3_ENDPOINT=https://eodata.dataspace.copernicus.eu/`

Plan to configure rasterio/GDAL environment for public S3-compatible access during tile reads (endpoint + no-sign/public settings as needed).

## Availability Endpoint Changes

Update `/sentinel2-mosaic/available` in `src/celestscope_backend/celestscope_backend/api/routes/tiles.py`:

- Current: based on `SENTINEL_HUB_INSTANCE_ID`
- Target: based on required CDSE/STAC config presence

If using a rollout flag, availability should reflect the active source mode.

## Performance and Reliability Guardrails

- Cache STAC search results per tile footprint/time-window (in-memory TTL) to reduce repeated STAC requests.
- Limit max number of source items used per tile render (e.g. newest N items).
- Keep response cache headers.
- Add logging for:
- source item count
- STAC search failures
- tile render failures
- slow renders

## Testing Plan

Update route tests in `src/celestscope_backend/celestscope_backend/tests/api/routes/test_tiles.py`:

- Replace `httpx.AsyncClient` mocking with STAC discovery + rio-tiler/mosaic mocking.
- Keep auth-required tests.
- Verify successful PNG response for authenticated requests.
- Verify availability endpoint with/without CDSE config.
- Add a test for no STAC items -> expected error status.
- Add a test for missing required assets -> handled error.
- Add a test that sources are ordered newest-first before calling `mosaic_reader`.

Add unit tests for the new service:

- Time window selection logic.
- STAC item filtering and sorting.
- Asset extraction and URL normalization.
- Behavior when STAC returns incomplete items.

## Rollout Strategy

- Keep the existing route path (`/sentinel2-mosaic/...`) to avoid frontend changes.
- Add an optional source flag (`sentinel_hub|cdse`) for gradual rollout and fallback.
- Remove Sentinel Hub dependency after CDSE route is stable and validated.

## Open Questions

- What is the exact CDSE STAC API URL?
- What is the exact collection ID for the quarterly mosaics?
- What are the exact STAC asset keys to use for RGB rendering?
- Should "last year" mean calendar year 2025 or rolling 12 months as of 2026-02-23?
- Should `/sentinel2-mosaic` keep the current zoom range (6-14) or expand after moving to rio-tiler?
