/**
 * Custom Polygon Drawing Mode
 *
 * REQUIREMENTS:
 * - Touch events (onTap): Update area after every proper tap. Panning should NOT
 *   update or draw anything. Area should always be visible, starting at 0 until
 *   enough points (3+ vertices).
 * - Mouse click events (onClick): Add next point and update area calculation
 *   immediately.
 * - Mouse move events (onMouseMove): Show preview of the polygon and update area
 *   calculation at most every 150ms (throttled to avoid overwhelming the UI).
 *
 * The "draw.render" event is listened to by MapView.tsx which updates the
 * drawingFeature state for area calculation display.
 */

import MapboxDraw from "@mapbox/mapbox-gl-draw"

const DrawPolygon = { ...MapboxDraw.modes.draw_polygon }

// Throttle interval for mouse move render events (ms)
const RENDER_THROTTLE_MS = 150

// Track last render time for throttling mouse moves
let lastRenderTime = 0

/**
 * Fire a render event to update the area display.
 * @param immediate - If true, fires immediately (for clicks/taps). If false, throttles.
 */
function fireRenderEvent(ctx: any, state: any, immediate: boolean = false) {
  if (!state.polygon || state.currentVertexPosition <= 0) return

  const feature = state.polygon.toGeoJSON()
  if (
    !feature.geometry.coordinates ||
    !feature.geometry.coordinates[0] ||
    feature.geometry.coordinates[0].length < 3
  ) {
    return
  }

  const now = Date.now()

  // For immediate events (clicks/taps), always fire
  // For throttled events (mouse moves), only fire if enough time has passed
  if (immediate || now - lastRenderTime >= RENDER_THROTTLE_MS) {
    lastRenderTime = now
    ctx.map.fire("draw.render", { features: [feature] })
  }
}

function isNearFirstVertex(
  ctx: any,
  state: any,
  e: any,
  thresholdPixels: number
): boolean {
  if (!state.polygon || state.currentVertexPosition < 1) return false

  const coords = state.polygon.getCoordinates()[0]
  if (!coords || coords.length < 1) return false

  const firstVertex = coords[0]
  const firstVertexPoint = ctx.map.project(firstVertex)
  const clickPoint = e.point

  const dx = firstVertexPoint.x - clickPoint.x
  const dy = firstVertexPoint.y - clickPoint.y
  const distance = Math.sqrt(dx * dx + dy * dy)

  return distance <= thresholdPixels
}

function handleClick(ctx: any, state: any, e: any, isTouchEvent: boolean) {
  const closeThreshold = isTouchEvent ? 30 : 20
  const minVerticesForClose = 3

  // Close polygon if clicking near first vertex with enough points
  if (
    state.currentVertexPosition >= minVerticesForClose &&
    isNearFirstVertex(ctx, state, e, closeThreshold)
  ) {
    return ctx.changeMode("simple_select", {
      featureIds: [state.polygon.id],
    })
  }

  ctx.updateUIClasses({ mouse: "add" })

  // Update current vertex position with click location
  state.polygon.updateCoordinate(
    `0.${state.currentVertexPosition}`,
    e.lngLat.lng,
    e.lngLat.lat
  )
  state.currentVertexPosition++

  // Add a trailing vertex for the cursor preview
  state.polygon.updateCoordinate(
    `0.${state.currentVertexPosition}`,
    e.lngLat.lng,
    e.lngLat.lat
  )

  // Fire render event immediately for clicks/taps
  // Use setTimeout(0) to ensure coordinates are fully updated
  setTimeout(() => fireRenderEvent(ctx, state, true), 0)
}

DrawPolygon.onClick = function (state: any, e: any) {
  handleClick(this, state, e, false)
}

DrawPolygon.onTap = function (state: any, e: any) {
  handleClick(this, state, e, true)
}

const originalOnMouseMove = DrawPolygon.onMouseMove

DrawPolygon.onMouseMove = function (state: any, e: any) {
  // Call original to update the cursor preview position
  if (originalOnMouseMove) {
    originalOnMouseMove.call(this, state, e)
  }
  // Fire throttled render event to update area calculation
  fireRenderEvent(this, state, false)
}

export default DrawPolygon
