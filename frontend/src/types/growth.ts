/** 与后端 /openapi.json 一致的传输类型，不依赖视图或地图库。 */
export type BuildingStatus = 'planned' | 'under_construction' | 'completed' | 'not_built' | 'unknown'
export type LoadState = 'idle' | 'loading' | 'ready' | 'empty' | 'error'
export type Position = [number, number]

export interface TimelinePoint {
  year: number
  label: string
  eventCount: number
  isCarryForward: boolean
}

export interface Geometry {
  type: 'Polygon'
  coordinates: Position[][]
}

export interface BaseMap {
  mapId: string
  imageUrl: string
  width: number
  height: number
  sha256: string
  bounds: Position[]
  coordinateSystem: {
    kind: 'image-local'
    leafletCRS: 'Simple'
    axisOrder: ['x', 'y']
    origin: 'bottom-left'
    xDirection: 'right'
    yDirection: 'up'
    unit: 'image-pixel'
  }
  geometryRole: 'schematic_click_area'
  isSurveyed: false
  sourceRefs: string[]
  attribution: string
  license: string
  limitations: string[]
}

/** 地图生长所需的建筑摘要；建筑详情面板已移除，不再提供档案字段。 */
export interface BuildingSummary {
  id: string
  name: string
  completionYear: number | null
  status: BuildingStatus
  geometry: Geometry
  labelCoordinate: Position
  geometryRole: 'schematic_click_area'
  isSurveyed: false
}

export interface MapSnapshot {
  year: number
  isCarryForward: boolean
  notice: string | null
  baseMap: BaseMap
  buildings: BuildingSummary[]
}

export interface RequestOptions { signal?: AbortSignal }
export interface GrowthApi {
  getTimeline(options?: RequestOptions): Promise<TimelinePoint[]>
  getMapSnapshot(year: number, options?: RequestOptions): Promise<MapSnapshot>
}
