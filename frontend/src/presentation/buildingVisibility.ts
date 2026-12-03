import type { BuildingSummary } from '../types/growth'

export const PROJECT_BACKGROUND_IDS = new Set([
  'ecc-stadium',
  'ecc-dormitory-a',
  'ecc-canteen-1',
  'ecc-canteen-2',
  'ecc-canteen-3',
])

export const PROJECT_BACKGROUND_VISIBLE_YEAR = 2021

/** 时间轴可见性只控制展示，不改写API中的完工年份或状态。 */
export function visibleBuildingsAtYear(buildings: BuildingSummary[], year: number | null): BuildingSummary[] {
  if (year === null) return []
  return buildings.filter(building => {
    if (building.completionYear !== null) return building.completionYear <= year
    return PROJECT_BACKGROUND_IDS.has(building.id) && year >= PROJECT_BACKGROUND_VISIBLE_YEAR
  })
}
