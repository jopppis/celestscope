/**
 * Custom Rectangle Drawing Mode
 *
 * REQUIREMENTS:
 * - Touch events (onTap): Set starting point OR finish rectangle. Panning should
 *   NOT update or draw anything. Area should always be visible, starting at 0
 *   until rectangle is complete.
 * - Mouse click events (onClick): Add starting point OR finish the rectangle.
 *   On finish, update area calculation.
 * - Mouse move events (onMouseMove): Show preview of rectangle area and update
 *   area calculation at most every 150ms (throttled to avoid overwhelming UI).
 *
 * The "draw.render" event is listened to by MapView.tsx which updates the
 * drawingFeature state for area calculation display.
 */

import MapboxDraw from "@mapbox/mapbox-gl-draw"

const DrawRectangle = { ...MapboxDraw.modes.draw_polygon }

// Throttle interval for mouse move render events (ms)
const RENDER_THROTTLE_MS = 150

// Track last render time for throttling mouse moves
let lastRenderTime = 0

/**
 * Fire a render event to update the area display.
 * @param immediate - If true, fires immediately (for clicks/taps). If false, throttles.
 */
function fireRenderEvent(
  ctx: any,
  polygon: any,
  immediate: boolean = false
): void {
  const feature = polygon.toGeoJSON()
  if (
    !feature.geometry.coordinates ||
    !feature.geometry.coordinates[0] ||
    feature.geometry.coordinates[0].length < 3
  ) {
    return
  }

  const now = Date.now()

  // For immediate events (clicks/finishing), always fire
  // For throttled events (mouse moves), only fire if enough time has passed
  if (immediate || now - lastRenderTime >= RENDER_THROTTLE_MS) {
    lastRenderTime = now
    ctx.map.fire("draw.render", { features: [feature] })
  }
}

function getRectangleCoords(
  start: [number, number],
  end: [number, number]
): [number, number][] {
  return [
    [start[0], start[1]],
    [end[0], start[1]],
    [end[0], end[1]],
    [start[0], end[1]],
    [start[0], start[1]],
  ]
}

DrawRectangle.onSetup = function () {
  const polygon = this.newFeature({
    type: "Feature",
    properties: {},
    geometry: {
      type: "Polygon",
      coordinates: [[]],
    },
  })
  this.addFeature(polygon)

  const startMarker = this.newFeature({
    type: "Feature",
    properties: { meta: "startPoint" },
    geometry: {
      type: "Point",
      coordinates: [],
    },
  })
  this.addFeature(startMarker)

  this.clearSelectedFeatures()
  this.updateUIClasses({ mouse: "add" })
  this.activateUIButton("line_string")
  this.setActionableState({
    trash: true,
    combineFeatures: false,
    uncombineFeatures: false,
  })
  return {
    polygon,
    startMarker,
    startPoint: null as [number, number] | null,
    currentPosition: null as [number, number] | null,
  }
}

function handleClick(ctx: any, state: any, e: any) {
  if (!state.startPoint) {
    // First click: set starting point
    state.startPoint = [e.lngLat.lng, e.lngLat.lat]
    state.startMarker.updateCoordinate(
      "0",
      state.startPoint[0],
      state.startPoint[1]
    )
  } else {
    // Second click: complete rectangle
    const endPoint: [number, number] = [e.lngLat.lng, e.lngLat.lat]
    const coords = getRectangleCoords(state.startPoint, endPoint)
    state.polygon.updateCoordinate("0.0", coords[0][0], coords[0][1])
    state.polygon.updateCoordinate("0.1", coords[1][0], coords[1][1])
    state.polygon.updateCoordinate("0.2", coords[2][0], coords[2][1])
    state.polygon.updateCoordinate("0.3", coords[3][0], coords[3][1])
    state.polygon.updateCoordinate("0.4", coords[4][0], coords[4][1])
    ctx.deleteFeature(state.startMarker.id, { silent: true })
    ctx.map.fire("draw.create", { features: [state.polygon.toGeoJSON()] })
    ctx.changeMode("simple_select", { featureIds: [state.polygon.id] })
  }
}

DrawRectangle.onClick = function (state: any, e: any) {
  handleClick(this, state, e)
}

DrawRectangle.onTap = function (state: any, e: any) {
  handleClick(this, state, e)
}

DrawRectangle.onMouseMove = function (state: any, e: any) {
  state.currentPosition = [e.lngLat.lng, e.lngLat.lat]

  if (state.startPoint) {
    // Update rectangle preview
    const endPoint: [number, number] = [e.lngLat.lng, e.lngLat.lat]
    const coords = getRectangleCoords(state.startPoint, endPoint)
    state.polygon.updateCoordinate("0.0", coords[0][0], coords[0][1])
    state.polygon.updateCoordinate("0.1", coords[1][0], coords[1][1])
    state.polygon.updateCoordinate("0.2", coords[2][0], coords[2][1])
    state.polygon.updateCoordinate("0.3", coords[3][0], coords[3][1])
    state.polygon.updateCoordinate("0.4", coords[4][0], coords[4][1])
    // Fire throttled render event to update area calculation
    fireRenderEvent(this, state.polygon, false)
  } else {
    // Move start marker to follow cursor before first click
    state.startMarker.updateCoordinate("0", e.lngLat.lng, e.lngLat.lat)
  }
}

DrawRectangle.onKeyUp = function (state: any, e: any) {
  if (e.keyCode === 27) {
    this.deleteFeature(state.polygon.id, { silent: true })
    this.deleteFeature(state.startMarker.id, { silent: true })
    this.changeMode("simple_select")
  }
}

DrawRectangle.toDisplayFeatures = (state: any, geojson: any, display: any) => {
  const isStartMarker = geojson.properties.id === state.startMarker?.id
  if (isStartMarker) {
    if (
      geojson.geometry.coordinates &&
      geojson.geometry.coordinates.length === 2
    ) {
      geojson.properties.active = "true"
      geojson.properties.meta = "startPoint"
      return display(geojson)
    }
    return null
  }

  const isActivePolygon = geojson.properties.id === state.polygon.id
  geojson.properties.active = isActivePolygon ? "true" : "false"
  if (!isActivePolygon) return display(geojson)

  if (
    !geojson.geometry.coordinates ||
    !geojson.geometry.coordinates[0] ||
    geojson.geometry.coordinates[0].length < 3
  ) {
    return null
  }
  return display(geojson)
}

export default DrawRectangle
