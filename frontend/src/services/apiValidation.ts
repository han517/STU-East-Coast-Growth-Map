/** 在网络边界拒绝无法供页面使用的响应，错误交给ViewModel展示。 */
import type { MapSnapshot, TimelinePoint } from '../types/growth'

export const object = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null && !Array.isArray(value)
const strings = (value: unknown) => Array.isArray(value) && value.every(item => typeof item === 'string')
const fields = (value: Record<string, unknown>, names: string[]) => names.every(name => typeof value[name] === 'string')
const nullableString = (value: unknown) => value === null || typeof value === 'string'
const year = (value: unknown) => typeof value === 'number' && Number.isInteger(value) && value >= 1 && value <= 9999
const point = (value: unknown) => Array.isArray(value) && value.length === 2 && value.every(n => typeof n === 'number' && Number.isFinite(n))
const geometry = (value: unknown) => object(value) && value.type === 'Polygon' && Array.isArray(value.coordinates) && value.coordinates.length > 0 && value.coordinates.every(ring => Array.isArray(ring) && ring.length >= 4 && ring.every(point))
const precision = (value: Record<string, unknown>) => value.geometryRole === 'schematic_click_area' && value.isSurveyed === false
const arrayOf = (value: unknown, check: (item: unknown) => boolean) => Array.isArray(value) && value.every(check)
const summary = (value: unknown) => object(value) && fields(value, ['id', 'name']) &&
  (value.completionYear === null || year(value.completionYear)) && ['planned', 'under_construction', 'completed', 'not_built', 'unknown'].includes(String(value.status)) &&
  geometry(value.geometry) && point(value.labelCoordinate) && precision(value)

export function isTimeline(value: unknown): value is TimelinePoint[] {
  return arrayOf(value, item => object(item) && year(item.year) && typeof item.label === 'string' && Number.isInteger(item.eventCount) && Number(item.eventCount) >= 0 && typeof item.isCarryForward === 'boolean')
}

export function isSnapshot(value: unknown): value is MapSnapshot {
  if (!object(value) || !year(value.year) || typeof value.isCarryForward !== 'boolean' || !nullableString(value.notice) || !arrayOf(value.buildings, summary)) return false
  const map = value.baseMap
  if (!object(map) || !fields(map, ['mapId', 'imageUrl', 'sha256', 'attribution', 'license']) || !precision(map)) return false
  if (typeof map.width !== 'number' || map.width <= 0 || typeof map.height !== 'number' || map.height <= 0 || !strings(map.sourceRefs) || !strings(map.limitations)) return false
  if (!Array.isArray(map.bounds) || map.bounds.length !== 2 || !map.bounds.every(point)) return false
  const crs = map.coordinateSystem
  return object(crs) && crs.kind === 'image-local' && crs.leafletCRS === 'Simple' && crs.origin === 'bottom-left' &&
    crs.xDirection === 'right' && crs.yDirection === 'up' && crs.unit === 'image-pixel' && Array.isArray(crs.axisOrder) && crs.axisOrder.join(',') === 'x,y'
}
