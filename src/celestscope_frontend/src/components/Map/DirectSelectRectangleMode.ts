import MapboxDraw from "@mapbox/mapbox-gl-draw"

const DirectSelectRectangle = { ...MapboxDraw.modes.direct_select }

function isRectangle(coords: [number, number][]): boolean {
  if (coords.length !== 5) return false
  const lngs = new Set(coords.slice(0, 4).map((c) => c[0]))
  const lats = new Set(coords.slice(0, 4).map((c) => c[1]))
  return lngs.size === 2 && lats.size === 2
}

function getVertexIndex(coordPath: string): number | null {
  const match = coordPath.match(/^0\.(\d+)$/)
  if (!match) return null
  const index = parseInt(match[1], 10)
  if (index >= 0 && index < 4) return index
  return null
}

function resizeRectangle(
  draggedIndex: number,
  fixedCorner: [number, number],
  newDraggedCorner: [number, number]
): [number, number][] {
  const [fx, fy] = fixedCorner
  const [dx, dy] = newDraggedCorner

  switch (draggedIndex) {
    case 0:
      return [
        [dx, dy],
        [fx, dy],
        [fx, fy],
        [dx, fy],
        [dx, dy],
      ]
    case 1:
      return [
        [fx, dy],
        [dx, dy],
        [dx, fy],
        [fx, fy],
        [fx, dy],
      ]
    case 2:
      return [
        [fx, fy],
        [dx, fy],
        [dx, dy],
        [fx, dy],
        [fx, fy],
      ]
    case 3:
      return [
        [dx, fy],
        [fx, fy],
        [fx, dy],
        [dx, dy],
        [dx, fy],
      ]
    default:
      return [
        [fx, fy],
        [dx, fy],
        [dx, dy],
        [fx, dy],
        [fx, fy],
      ]
  }
}

const originalOnDrag = DirectSelectRectangle.onDrag

DirectSelectRectangle.onDrag = function (state: any, e: any) {
  if (!state.canDragMove) return

  state.dragMoving = true
  e.originalEvent.stopPropagation()

  const feature = this.getFeature(state.featureId)
  if (feature && state.selectedCoordPaths?.length > 0) {
    const coordPath = state.selectedCoordPaths[0]
    const draggedIndex = getVertexIndex(coordPath)

    if (draggedIndex !== null) {
      // First drag event - capture the fixed corner
      if (state.rectangleFixedCorner === undefined) {
        const coords = feature.getCoordinates()[0] as [number, number][]
        if (isRectangle(coords)) {
          const fixedIndex = (draggedIndex + 2) % 4
          state.rectangleDraggedIndex = draggedIndex
          state.rectangleFixedCorner = [
            coords[fixedIndex][0],
            coords[fixedIndex][1],
          ]
        }
      }

      // If we have rectangle state, do rectangle resize
      if (
        state.rectangleFixedCorner &&
        state.rectangleDraggedIndex !== undefined
      ) {
        const newDraggedCorner: [number, number] = [e.lngLat.lng, e.lngLat.lat]

        const newCoords = resizeRectangle(
          state.rectangleDraggedIndex,
          state.rectangleFixedCorner,
          newDraggedCorner
        )

        // Only update the 4 corners - MapboxDraw handles closing point
        for (let i = 0; i < 4; i++) {
          feature.updateCoordinate(`0.${i}`, newCoords[i][0], newCoords[i][1])
        }

        this.map.fire("draw.render", { features: [feature.toGeoJSON()] })
        state.dragMoveLocation = e.lngLat
        return
      }
    }
  }

  if (originalOnDrag) {
    originalOnDrag.call(this, state, e)
  }

  if (feature) {
    this.map.fire("draw.render", { features: [feature.toGeoJSON()] })
  }

  state.dragMoveLocation = e.lngLat
}

const originalOnMouseUp = DirectSelectRectangle.onMouseUp

DirectSelectRectangle.onMouseUp = function (state: any, e: any) {
  state.rectangleDraggedIndex = undefined
  state.rectangleFixedCorner = undefined
  if (originalOnMouseUp) {
    return originalOnMouseUp.call(this, state, e)
  }
}

const originalOnTouchEnd = DirectSelectRectangle.onTouchEnd

DirectSelectRectangle.onTouchEnd = function (state: any, e: any) {
  state.rectangleDraggedIndex = undefined
  state.rectangleFixedCorner = undefined
  if (originalOnTouchEnd) {
    return originalOnTouchEnd.call(this, state, e)
  }
}

export default DirectSelectRectangle
