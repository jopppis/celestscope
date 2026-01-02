import MapboxDraw from "@mapbox/mapbox-gl-draw"

const DrawPolygon = { ...MapboxDraw.modes.draw_polygon }

function fireRenderEvent(ctx: any, state: any) {
  if (state.polygon && state.currentVertexPosition > 0) {
    const feature = state.polygon.toGeoJSON()
    if (
      feature.geometry.coordinates &&
      feature.geometry.coordinates[0]?.length >= 3
    ) {
      ctx.map.fire("draw.render", { features: [feature] })
    }
  }
}

const originalOnClick = DrawPolygon.onClick

DrawPolygon.onClick = function (state: any, e: any) {
  if (originalOnClick) {
    originalOnClick.call(this, state, e)
  }
  setTimeout(() => fireRenderEvent(this, state), 0)
}

const originalOnTap = DrawPolygon.onTap

DrawPolygon.onTap = function (state: any, e: any) {
  if (originalOnTap) {
    originalOnTap.call(this, state, e)
  }
  setTimeout(() => fireRenderEvent(this, state), 0)
}

const originalOnMouseMove = DrawPolygon.onMouseMove

DrawPolygon.onMouseMove = function (state: any, e: any) {
  if (originalOnMouseMove) {
    originalOnMouseMove.call(this, state, e)
  }
  fireRenderEvent(this, state)
}

const originalOnTouchMove = DrawPolygon.onTouchMove

DrawPolygon.onTouchMove = function (state: any, e: any) {
  if (originalOnTouchMove) {
    originalOnTouchMove.call(this, state, e)
  }
  fireRenderEvent(this, state)
}

export default DrawPolygon
