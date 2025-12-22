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
    startPoint: null as [number, number] | null,
  }
}

DrawRectangle.onClick = function (state: any, e: any) {
  if (!state.startPoint) {
    state.startPoint = [e.lngLat.lng, e.lngLat.lat]
  } else {
    const endPoint: [number, number] = [e.lngLat.lng, e.lngLat.lat]
    const coords = getRectangleCoords(state.startPoint, endPoint)
    state.polygon.updateCoordinate("0.0", coords[0][0], coords[0][1])
    state.polygon.updateCoordinate("0.1", coords[1][0], coords[1][1])
    state.polygon.updateCoordinate("0.2", coords[2][0], coords[2][1])
    state.polygon.updateCoordinate("0.3", coords[3][0], coords[3][1])
    state.polygon.updateCoordinate("0.4", coords[4][0], coords[4][1])
    this.map.fire("draw.create", { features: [state.polygon.toGeoJSON()] })
    this.changeMode("simple_select", { featureIds: [state.polygon.id] })
  }
}

// biome-ignore lint/complexity/useArrowFunction: MapboxDraw requires regular function for 'this' binding
DrawRectangle.onMouseMove = function (state: any, e: any) {
  if (state.startPoint) {
    const endPoint: [number, number] = [e.lngLat.lng, e.lngLat.lat]
    const coords = getRectangleCoords(state.startPoint, endPoint)
    state.polygon.updateCoordinate("0.0", coords[0][0], coords[0][1])
    state.polygon.updateCoordinate("0.1", coords[1][0], coords[1][1])
    state.polygon.updateCoordinate("0.2", coords[2][0], coords[2][1])
    state.polygon.updateCoordinate("0.3", coords[3][0], coords[3][1])
    state.polygon.updateCoordinate("0.4", coords[4][0], coords[4][1])
  }
}

DrawRectangle.onKeyUp = function (state: any, e: any) {
  if (e.keyCode === 27) {
    this.deleteFeature(state.polygon.id, { silent: true })
    this.changeMode("simple_select")
  }
}

DrawRectangle.toDisplayFeatures = (state: any, geojson: any, display: any) => {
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
