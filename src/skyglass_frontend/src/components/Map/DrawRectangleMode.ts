import MapboxDraw from "@mapbox/mapbox-gl-draw"

const DrawRectangle = { ...MapboxDraw.modes.draw_polygon }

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
    state.startPoint = [e.lngLat.lng, e.lngLat.lat]
    state.startMarker.updateCoordinate(
      "0",
      state.startPoint[0],
      state.startPoint[1]
    )
  } else {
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

function handleMove(state: any, e: any) {
  state.currentPosition = [e.lngLat.lng, e.lngLat.lat]

  if (state.startPoint) {
    const endPoint: [number, number] = [e.lngLat.lng, e.lngLat.lat]
    const coords = getRectangleCoords(state.startPoint, endPoint)
    state.polygon.updateCoordinate("0.0", coords[0][0], coords[0][1])
    state.polygon.updateCoordinate("0.1", coords[1][0], coords[1][1])
    state.polygon.updateCoordinate("0.2", coords[2][0], coords[2][1])
    state.polygon.updateCoordinate("0.3", coords[3][0], coords[3][1])
    state.polygon.updateCoordinate("0.4", coords[4][0], coords[4][1])
  } else {
    state.startMarker.updateCoordinate("0", e.lngLat.lng, e.lngLat.lat)
  }
}

// biome-ignore lint/complexity/useArrowFunction: MapboxDraw requires regular function for 'this' binding
DrawRectangle.onMouseMove = function (state: any, e: any) {
  handleMove(state, e)
}

// biome-ignore lint/complexity/useArrowFunction: MapboxDraw requires regular function for 'this' binding
DrawRectangle.onTouchMove = function (state: any, e: any) {
  handleMove(state, e)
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

export default DrawRectangle
