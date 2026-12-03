<script setup lang="ts">
import { computed, onMounted, onUnmounted } from 'vue'
import { createGrowthApi } from '../services/growthApi'
import { createGrowthMapViewModel } from '../stores/useGrowthMapViewModel'
import { statuses } from '../presentation/labels'
import { visibleBuildingsAtYear } from '../presentation/buildingVisibility'
import { yearMonthLabel } from '../presentation/yearFormat'
import type { BuildingStatus } from '../types/growth'
import CampusMap from '../components/CampusMap.vue'
import FeedbackState from '../components/FeedbackState.vue'
import MusicToggle from '../components/MusicToggle.vue'
import NatureOverlay from '../components/NatureOverlay.vue'
import TimelineControl from '../components/TimelineControl.vue'

const selectLatestOnLoad = new URLSearchParams(window.location.search).get('year') === 'latest'
const vm = createGrowthMapViewModel(createGrowthApi(), { selectLatestOnLoad })
const { timeline, timelineState, timelineError, selectedYear, snapshot, mapState, mapError } = vm
const legend: BuildingStatus[] = ['completed', 'under_construction', 'planned', 'not_built', 'unknown']
const visibleIds = computed(() => snapshot.value ? visibleBuildingsAtYear(snapshot.value.buildings, selectedYear.value).map(item => item.id) : [])
onMounted(vm.reload)
onUnmounted(vm.dispose)
</script>

<template>
  <main class="page">
    <div class="page-glow" aria-hidden="true"></div>
    <NatureOverlay />
    <header class="page-header">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true"><span class="brand-leaf" aria-hidden="true"></span>STU<span>汕头大学</span></span>
        <div class="brand-text">
          <p class="eyebrow">SHANTOU UNIVERSITY · EAST COAST CAMPUS</p>
          <h1>东海岸校区生长地图</h1>
          <p class="intro">沿着时间，读懂校园的生长<span class="footprint" aria-hidden="true"></span></p>
          <span class="brand-rule" aria-hidden="true"></span>
        </div>
      </div>
      <div class="header-side">
        <MusicToggle />
        <span class="header-vine" aria-hidden="true">
          <svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path class="vine-stem" d="M112 8C96 26 104 44 84 52C66 59 58 46 46 54C34 62 40 82 24 90C16 94 10 100 8 112" />
            <path class="vine-stem vine-stem-soft" d="M104 30C92 38 88 52 74 56C60 60 52 52 42 60" />
            <ellipse class="vine-leaf" cx="70" cy="38" rx="9" ry="5" transform="rotate(-28 70 38)" />
            <ellipse class="vine-leaf" cx="40" cy="44" rx="7" ry="4" transform="rotate(22 40 44)" />
            <ellipse class="vine-leaf" cx="58" cy="70" rx="8" ry="4.5" transform="rotate(-12 58 70)" />
            <ellipse class="vine-leaf" cx="28" cy="66" rx="6" ry="3.5" transform="rotate(30 28 66)" />
            <circle class="vine-bloom" cx="46" cy="27" r="4" />
            <circle class="vine-bloom vine-bloom-pale" cx="88" cy="72" r="3" />
            <circle class="vine-bloom vine-bloom-pale" cx="22" cy="52" r="2.5" />
          </svg>
        </span>
      </div>
    </header>

    <template v-if="timelineState === 'ready'">
      <TimelineControl :points="timeline" :selected-year="selectedYear" @select="vm.selectYear">
        <template #endAction>
          <a class="map-navigation-link" href="./walk.html">进入校园漫游</a>
        </template>
      </TimelineControl>
      <div class="workspace">
        <section class="map-panel" aria-labelledby="map-title">
          <header class="map-heading">
            <h2 id="map-title">{{ selectedYear === null ? '东海岸校区' : `${yearMonthLabel(selectedYear)}的校园` }}</h2>
          </header>
          <div class="map-frame">
            <CampusMap v-if="mapState === 'ready' && snapshot" :snapshot="snapshot" :visible-ids="visibleIds" :current-year="selectedYear" @reload="vm.reload" />
            <div v-else class="map-feedback-surface">
              <FeedbackState v-if="mapState === 'loading'" kind="loading" title="正在加载年份快照" description="准备建筑状态和地图范围。" />
              <FeedbackState v-else-if="mapState === 'error'" kind="error" title="校园资料加载失败" :description="mapError" action-label="重试该年" @action="vm.reload" />
              <FeedbackState v-else kind="empty" title="底图暂不可用" description="请稍后重新加载校园地图。" action-label="重新加载" @action="vm.reload" />
            </div>
            <span class="map-vignette" aria-hidden="true"></span>
          </div>
          <footer class="map-legend" aria-label="建筑状态图例"><span v-for="status in legend" :key="status" class="legend-chip"><i :class="`legend-${status}`" aria-hidden="true"></i>{{ statuses[status].label }}</span></footer>
        </section>
      </div>
    </template>
    <section v-else class="page-feedback" aria-label="校园资料加载状态">
      <FeedbackState v-if="timelineState === 'loading' || timelineState === 'idle'" kind="loading" title="正在打开校园档案" description="读取可选年份与建筑资料。" />
      <FeedbackState v-else-if="timelineState === 'error'" kind="error" title="暂时无法打开校园档案" :description="timelineError" action-label="重新加载" @action="vm.reload" />
      <FeedbackState v-else kind="empty" title="暂无可选年份" description="资料尚未提供时间点，请稍后重新加载。" action-label="重新加载" @action="vm.reload" />
    </section>
    <footer class="page-footer"><span>汕头大学东海岸校区 · 校园生长档案</span><span>已知有所据，未知有标注</span></footer>
  </main>
</template>
