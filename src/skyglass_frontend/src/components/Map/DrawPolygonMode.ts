import MapboxDraw from "@mapbox/mapbox-gl-draw"

const DrawPolygon = { ...MapboxDraw.modes.draw_polygon }

const originalOnMouseMove = DrawPolygon.onMouseMove

DrawPolygon.onMouseMove = function (state: any, e: any) {
  if (originalOnMouseMove) {
    originalOnMouseMove.call(this, state, e)
  }

  if (state.polygon && state.currentVertexPosition > 0) {
    const feature = state.polygon.toGeoJSON()
    if (
      feature.geometry.coordinates &&
      feature.geometry.coordinates[0]?.length >= 3
    ) {
      this.map.fire("draw.render", { features: [feature] })
    }
  }
}

const originalOnTouchMove = DrawPolygon.onTouchMove

DrawPolygon.onTouchMove = function (state: any, e: any) {
  if (originalOnTouchMove) {
    originalOnTouchMove.call(this, state, e)
  }

  if (state.polygon && state.currentVertexPosition > 0) {
    const feature = state.polygon.toGeoJSON()
    if (
      feature.geometry.coordinates &&
      feature.geometry.coordinates[0]?.length >= 3
    ) {
      this.map.fire("draw.render", { features: [feature] })
    }
  }
}

export default DrawPolygon
