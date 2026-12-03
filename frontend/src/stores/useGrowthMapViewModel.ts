import { computed, shallowRef } from 'vue'
import type { GrowthApi, LoadState, MapSnapshot, TimelinePoint } from '../types/growth'

/** 管理生长地图和校园漫游共用的年份与快照状态。 */
export function createGrowthMapViewModel(api: GrowthApi, { selectLatestOnLoad = false } = {}) {
  const timeline = shallowRef<TimelinePoint[]>([])
  const snapshot = shallowRef<MapSnapshot | null>(null)
  const selectedYear = shallowRef<number | null>(null)
  const timelineState = shallowRef<LoadState>('idle')
  const mapState = shallowRef<LoadState>('idle')
  const timelineError = shallowRef<string | null>(null)
  const mapError = shallowRef<string | null>(null)
  let timelineRequest: AbortController | undefined
  let mapRequest: AbortController | undefined
  let disposed = false
  const message = (error: unknown) => error instanceof Error ? error.message : '资料暂不可用，请重试。'
  const MIN_SELECTABLE_YEAR = 2019
  const MAX_SELECTABLE_YEAR = 2026

  async function selectYear(year: number, options: { keepSelection?: boolean } = {}) {
    if (disposed || timelineState.value !== 'ready') return
    const apiYear = Math.min(MAX_SELECTABLE_YEAR, Math.max(MIN_SELECTABLE_YEAR, Math.round(year)))
    const fractional = Math.abs(year - apiYear) >= 0.001
    if (!fractional && apiYear === selectedYear.value && mapState.value === 'ready') return
    mapRequest?.abort()
    const previous = snapshot.value
    const previousYear = selectedYear.value
    snapshot.value = null
    if (!fractional) mapError.value = null
    selectedYear.value = options.keepSelection ? null : year
    if (!timeline.value.some(point => point.year === apiYear)) {
      mapError.value = '请选择时间轴中可用的年份。'
      mapState.value = 'error'
      return
    }
    if (previous?.year === Math.round(previousYear ?? apiYear) && Math.round(previousYear ?? apiYear) === apiYear) {
      snapshot.value = previous
      mapState.value = 'ready'
      return
    }
    const request = mapRequest = new AbortController()
    mapState.value = 'loading'
    try {
      const result = await api.getMapSnapshot(apiYear, { signal: request.signal })
      if (disposed || request.signal.aborted) return
      if (result.year !== apiYear) throw new Error('返回快照年份与所选年份不一致，请重试。')
      snapshot.value = result
      mapState.value = result.buildings.length ? 'ready' : 'empty'
    } catch (error) {
      if (disposed || request.signal.aborted) return
      mapError.value = message(error)
      mapState.value = 'error'
    }
  }

  async function reload() {
    if (disposed) return
    timelineRequest?.abort()
    mapRequest?.abort()
    snapshot.value = null
    timeline.value = []
    timelineError.value = null
    mapError.value = null
    timelineState.value = 'loading'
    mapState.value = 'idle'
    const request = timelineRequest = new AbortController()
    try {
      const points = await api.getTimeline({ signal: request.signal })
      if (disposed || request.signal.aborted) return
      timeline.value = [...points].sort((a, b) => a.year - b.year)
      if (!points.length) {
        timelineState.value = 'empty'
        selectedYear.value = null
        return
      }
      timelineState.value = 'ready'
      selectedYear.value = null
      mapState.value = 'idle'
      await selectYear(timeline.value.at(-1)!.year, { keepSelection: !selectLatestOnLoad })
      return
    } catch (error) {
      if (disposed || request.signal.aborted) return
      timelineError.value = message(error)
      timelineState.value = 'error'
    }
  }

  function dispose() {
    disposed = true
    timelineRequest?.abort()
    mapRequest?.abort()
  }

  return {
    timeline: computed(() => timeline.value), snapshot: computed(() => snapshot.value),
    selectedYear: computed(() => selectedYear.value),
    timelineState: computed(() => timelineState.value), mapState: computed(() => mapState.value),
    timelineError: computed(() => timelineError.value), mapError: computed(() => mapError.value),
    selectYear, reload, dispose,
  }
}
