import type { BuildingSummary } from '../types/growth'
import { PROJECT_BACKGROUND_IDS, PROJECT_BACKGROUND_VISIBLE_YEAR } from './buildingVisibility'

export function buildingGrowthProgress(building: BuildingSummary, year: number): number {
  const fullYear = building.completionYear
    ?? (PROJECT_BACKGROUND_IDS.has(building.id) ? PROJECT_BACKGROUND_VISIBLE_YEAR : null)
  if (fullYear === null) return 0
  const start = fullYear - 1
  if (year <= start) return 0
  if (year >= fullYear) return 1
  return Math.min(1, Math.max(0, (year - start) / (fullYear - start)))
}

export function scaledGeometry(building: BuildingSummary, progress: number): BuildingSummary['geometry'] {
  if (progress <= 0) return building.geometry
  if (progress >= 1) return building.geometry
  const ring = building.geometry.coordinates[0]!
  const cx = ring.reduce((sum, [x]) => sum + x, 0) / (ring.length - 1)
  const cy = ring.reduce((sum, [, y]) => sum + y, 0) / (ring.length - 1)
  const scale = 0.05 + 0.95 * progress
  return {
    type: 'Polygon',
    coordinates: [[...ring.map(([x, y]) => [cx + (x - cx) * scale, cy + (y - cy) * scale] as [number, number])]],
  }
}
