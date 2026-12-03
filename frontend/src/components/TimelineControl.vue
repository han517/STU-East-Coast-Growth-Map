<script setup lang="ts">
import { computed } from 'vue'
import type { TimelinePoint } from '../types/growth'
import { yearMonthLabel } from '../presentation/yearFormat'
const props = defineProps<{ points: TimelinePoint[]; selectedYear: number | null; disabled?: boolean }>()
const emit = defineEmits<{ select: [year: number] }>()
const years = computed(() => props.points.map(point => point.year).sort((a, b) => a - b))
const minYear = computed(() => years.value[0] ?? 2019)
const maxYear = computed(() => years.value.at(-1) ?? 2026)
const sliderYear = computed(() => props.selectedYear ?? minYear.value)
const span = computed(() => Math.max(1, maxYear.value - minYear.value))
const valueText = computed(() => {
  if (props.selectedYear === null) return '拖动时间轴选择年份'
  return yearMonthLabel(props.selectedYear)
})
/** 首次进入时读数为空，拖动后才显示对应时间。 */
const readout = computed(() => props.selectedYear === null ? '' : yearMonthLabel(props.selectedYear))
/** 生长进度：滑块在整段年份区间上的百分比。 */
const progress = computed(() => {
  const ratio = (sliderYear.value - minYear.value) / span.value
  return `${Math.min(100, Math.max(0, ratio * 100))}%`
})
/** 年份刻度；有事件证据的年份长出叶片，其余为细小刻痕。 */
const ticks = computed(() => years.value.map(year => {
  const point = props.points.find(item => item.year === year)
  return {
    year,
    left: `${((year - minYear.value) / span.value) * 100}%`,
    hasEvent: (point?.eventCount ?? 0) > 0,
    isCarry: point?.isCarryForward ?? false,
    isCurrent: props.selectedYear !== null && Math.round(props.selectedYear) === year,
  }
}))
function onInput(event: Event) {
  const value = Number((event.target as HTMLInputElement).value)
  if (Number.isFinite(value)) emit('select', value)
}
</script>

<template>
  <nav class="timeline" aria-label="拖动时间轴选择校园历史年份">
    <div class="timeline-caption"><span class="section-kicker">时间轴</span><span>从{{ minYear }}缓缓推向{{ maxYear }}，看校园一寸寸长出来</span></div>
    <div class="timeline-slider" :class="{ 'timeline-empty': selectedYear === null }">
      <span class="slider-end">{{ minYear }}</span>
      <div class="rail">
        <span class="rail-track" aria-hidden="true"></span>
        <span class="rail-fill" aria-hidden="true" :style="{ width: progress }"></span>
        <span v-for="tick in ticks" :key="tick.year" class="rail-tick" aria-hidden="true"
          :class="{ 'has-event': tick.hasEvent, 'is-carry': tick.isCarry, 'is-current': tick.isCurrent }"
          :style="{ left: tick.left }"></span>
        <input class="year-slider" type="range" :min="minYear" :max="maxYear" step="0.01" :value="sliderYear"
          :aria-label="selectedYear === null ? '拖动时间轴选择年份' : `当前${yearMonthLabel(selectedYear)}`" :aria-valuetext="valueText"
          :disabled="disabled" @input="onInput" @change="onInput" />
      </div>
      <span class="slider-end">{{ maxYear }}</span>
    </div>
    <output class="year-readout" aria-live="off">{{ readout }}</output>
    <div v-if="points.length && selectedYear === maxYear && $slots.endAction" class="timeline-end-action">
      <slot name="endAction" />
    </div>
  </nav>
</template>
