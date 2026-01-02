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

DrawPolygon.onTouchStart = (state: any, e: any) => {
  if (e.originalEvent?.touches?.length === 1) {
    state.touchStartTime = Date.now()
    state.touchStartPos = {
      x: e.originalEvent.touches[0].clientX,
      y: e.originalEvent.touches[0].clientY,
    }
  }
}

DrawPolygon.onTouchEnd = function (state: any, e: any) {
  if (!state.touchStartTime || !state.touchStartPos) return

  const touchDuration = Date.now() - state.touchStartTime
  const touch = e.originalEvent?.changedTouches?.[0]

  if (touch && touchDuration < 300) {
    const dx = Math.abs(touch.clientX - state.touchStartPos.x)
    const dy = Math.abs(touch.clientY - state.touchStartPos.y)

    if (dx < 15 && dy < 15) {
      if (originalOnTap) {
        originalOnTap.call(this, state, e)
      }
      setTimeout(() => fireRenderEvent(this, state), 0)
    }
  }

  state.touchStartTime = null
  state.touchStartPos = null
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
  if (e.originalEvent?.touches?.length > 1) {
    state.touchStartTime = null
    state.touchStartPos = null
  } else if (state.touchStartPos && e.originalEvent?.touches?.[0]) {
    const touch = e.originalEvent.touches[0]
    const dx = Math.abs(touch.clientX - state.touchStartPos.x)
    const dy = Math.abs(touch.clientY - state.touchStartPos.y)
    if (dx > 15 || dy > 15) {
      state.touchStartTime = null
      state.touchStartPos = null
    }
  }

  if (originalOnTouchMove) {
    originalOnTouchMove.call(this, state, e)
  }
  fireRenderEvent(this, state)
}

export default DrawPolygon
