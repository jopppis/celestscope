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

  if (
    state.currentVertexPosition >= minVerticesForClose &&
    isNearFirstVertex(ctx, state, e, closeThreshold)
  ) {
    return ctx.changeMode("simple_select", {
      featureIds: [state.polygon.id],
    })
  }

  ctx.updateUIClasses({ mouse: "add" })
  state.polygon.updateCoordinate(
    `0.${state.currentVertexPosition}`,
    e.lngLat.lng,
    e.lngLat.lat
  )
  state.currentVertexPosition++
  state.polygon.updateCoordinate(
    `0.${state.currentVertexPosition}`,
    e.lngLat.lng,
    e.lngLat.lat
  )
  setTimeout(() => fireRenderEvent(ctx, state), 0)
}

DrawPolygon.onClick = function (state: any, e: any) {
  handleClick(this, state, e, false)
}

DrawPolygon.onTap = function (state: any, e: any) {
  handleClick(this, state, e, true)
}

const originalOnMouseMove = DrawPolygon.onMouseMove

DrawPolygon.onMouseMove = function (state: any, e: any) {
  if (originalOnMouseMove) {
    originalOnMouseMove.call(this, state, e)
  }
  fireRenderEvent(this, state)
}

DrawPolygon.onTouchMove = function (state: any, e: any) {
  if (e.originalEvent?.touches?.length > 1) {
    return
  }
  if (state.polygon && state.currentVertexPosition > 0) {
    state.polygon.updateCoordinate(
      `0.${state.currentVertexPosition}`,
      e.lngLat.lng,
      e.lngLat.lat
    )
    fireRenderEvent(this, state)
  }
}

export default DrawPolygon
