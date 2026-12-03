import type { BuildingStatus } from '../types/growth'

export const statuses: Record<BuildingStatus, { label: string; color: string; dash: string | undefined; fill: number }> = {
  completed: { label: '已完工', color: '#087e72', dash: undefined, fill: 0.28 },
  under_construction: { label: '建设中', color: '#b56d0d', dash: '7 4', fill: 0.24 },
  planned: { label: '已规划', color: '#7752a3', dash: '9 5', fill: 0.12 },
  not_built: { label: '尚未建成', color: '#536d88', dash: '5 5', fill: 0.12 },
  unknown: { label: '资料未知', color: '#647078', dash: '2 5', fill: 0.08 },
}

const eventLabels: Record<string, string> = {
  building_planned: '建筑规划', construction_started: '开始施工', construction_completed: '工程完工',
  formal_completion_confirmed: '明确点名确认完工', handed_over_for_university_use: '移交学校使用',
  formal_library_opening_ceremony: '图书馆正式开馆仪式', teaching_rooms_in_use_and_training: '教学空间使用及培训',
  opening_planned_in_tender: '招标中的开业计划', meal_service_and_POS_stress_test: '供餐及系统压力测试',
  kitchen_equipment_prepared_and_opening_planned: '厨房设备准备与开业预告', holiday_closure_and_resumption_schedule: '假期停业及恢复营业安排',
  normal_operation_reported: '正常运营报道', autumn_resumption_announced: '秋季恢复营业公告',
  autumn_trial_and_formal_operation_announced: '秋季试营业及正式营业安排',
  project_construction_started: '项目开工', project_completion_acceptance_passed: '项目通过竣工验收',
}
const evidenceLabels: Record<string, string> = {
  reported_actual: '已报道实况', announced_plan: '计划公告', announced_schedule: '营业安排公告',
  reported_current_state: '运营现状报道', reported_preparation_and_announced_plan: '准备情况与计划公告',
}
export const eventLabel = (type: string) => eventLabels[type] ?? '其他历史记录'
export const evidenceLabel = (value: string) => evidenceLabels[value] ?? '按原资料性质记录'

export function safeSourceUrl(value: string | null): string | null {
  if (!value) return null
  try {
    const url = new URL(value)
    return ['http:', 'https:'].includes(url.protocol) ? url.href : null
  } catch { return null }
}
