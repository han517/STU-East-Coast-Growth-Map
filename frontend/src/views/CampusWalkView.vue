<script setup lang="ts">
import { computed, onMounted, onUnmounted } from 'vue'
import avatarUrl from '../assets/campus-walk-avatar.jpg'
import CampusMap from '../components/CampusMap.vue'
import FeedbackState from '../components/FeedbackState.vue'
import NatureOverlay from '../components/NatureOverlay.vue'
import { createGrowthApi } from '../services/growthApi'
import { createGrowthMapViewModel } from '../stores/useGrowthMapViewModel'

const vm = createGrowthMapViewModel(createGrowthApi())
const { timelineState, timelineError, snapshot, mapState, mapError } = vm
const mapRatio = computed(() => {
  const baseMap = snapshot.value?.baseMap
  return baseMap ? baseMap.width / baseMap.height : 1.5
})

onMounted(vm.reload)
onUnmounted(vm.dispose)
</script>

<template>
  <main class="page walk-page">
    <div class="page-glow walk-glow" aria-hidden="true"></div>
    <NatureOverlay :count="16" />
    <section class="map-panel walk-panel" aria-labelledby="walk-title" :style="{ '--walk-map-ratio': mapRatio }">
      <header class="map-heading walk-heading">
        <div class="walk-title">
          <span class="walk-compass" aria-hidden="true"></span>
          <h1 id="walk-title">校园漫游</h1>
        </div>
        <p class="walk-help">
          <span class="walk-help-keys">
            <span><kbd>W</kbd> ↑</span>
            <span><kbd>S</kbd> ↓</span>
            <span><kbd>A</kbd> ←</span>
            <span><kbd>D</kbd> →</span>
          </span>
          <span class="walk-help-copy">按住移动，松开即停</span>
        </p>
        <a class="map-navigation-link walk-back" href="./?year=latest">返回生长地图</a>
      </header>

      <div class="map-frame walk-frame">
        <CampusMap v-if="mapState === 'ready' && snapshot" :snapshot="snapshot" :current-year="snapshot.year"
          fit-to-frame compact-labels :walk-avatar-url="avatarUrl" @reload="vm.reload" />
        <div v-else class="map-feedback-surface">
          <FeedbackState v-if="timelineState === 'error' || mapState === 'error'" kind="error" title="校园漫游加载失败"
            :description="timelineError ?? mapError" action-label="重新加载" @action="vm.reload" />
          <FeedbackState v-else-if="timelineState === 'empty' || mapState === 'empty'" kind="empty" title="暂无校园漫游资料"
            action-label="重新加载" @action="vm.reload" />
          <FeedbackState v-else kind="loading" title="正在加载校园漫游" />
        </div>
      </div>
    </section>
  </main>
</template>

<style scoped>
.walk-page {
  --walk-gutter: clamp(8px, 1.4vw, 20px);
  --walk-header-height: 70px;
  max-width: none;
  padding: var(--walk-gutter);
}

.walk-glow {
  background:
    radial-gradient(65vw 60vh at 8% 0%, #cbe8dd, transparent 68%),
    radial-gradient(54vw 42vh at 100% 100%, #f5ebd4, transparent 70%);
}

.walk-panel {
  --walk-available-height: max(220px, calc(100svh - var(--walk-header-height) - 2 * var(--walk-gutter) - 2px));
  width: min(100%, calc(var(--walk-available-height) * var(--walk-map-ratio) + 2px));
  margin-inline: auto;
  container-type: inline-size;
  border-color: #c2d9d1;
  box-shadow: 0 20px 48px #123e4021;
}

.walk-frame { aspect-ratio: var(--walk-map-ratio); }

.walk-frame :deep(.map-surface),
.walk-frame .map-feedback-surface {
  position: absolute;
  inset: 0;
  height: auto;
}

.walk-frame :deep(.feedback) { min-height: 0; padding: 12px; }

.walk-heading {
  min-height: var(--walk-header-height);
  padding: 10px clamp(14px, 2.2vw, 30px);
  border-bottom-color: #477d70;
  background:
    radial-gradient(ellipse at 78% 124%, #70a89370, transparent 62%),
    linear-gradient(110deg, #123e40, #195850 62%, #2e6d60);
  color: #f6faf3;
}

.walk-title {
  display: flex;
  align-items: center;
  min-width: 0;
  gap: clamp(9px, 1.4vw, 18px);
}

.walk-title h1 { line-height: 1.3; }

.walk-compass {
  display: grid;
  place-items: center;
  flex: none;
  width: clamp(32px, 4vw, 44px);
  aspect-ratio: 1;
  border: 1px solid #cfedd29c;
  border-radius: 50%;
  background: radial-gradient(circle, #b1d8bc26 53%, #0e35353b 55%);
}

.walk-compass::before {
  content: '';
  width: 26%;
  height: 56%;
  background: linear-gradient(#ffdb95 50%, #ade1cc 50%);
  clip-path: polygon(50% 0, 100% 50%, 50% 100%, 0 50%);
  transform: rotate(30deg);
}

.walk-help {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 6px 10px;
  color: #dfefe7;
  font-size: 12px;
}

.walk-help-keys { display: inline-flex; gap: 6px; }
.walk-help-keys > span { display: inline-flex; align-items: center; gap: 4px; }

.walk-help kbd {
  display: grid;
  place-items: center;
  width: 19px;
  height: 19px;
  border: 1px solid #d9efe95e;
  border-radius: 4px;
  background: #e7f4eb13;
  color: #fff;
  font: 600 11px/1 system-ui, sans-serif;
}

.walk-help-copy { border-inline-start: 1px solid #d9efe94a; padding-inline-start: 10px; }

.walk-back {
  flex: none;
  gap: 9px;
  border-color: #d3e6da;
  background: #f5faf4;
  color: #164f45;
}

.walk-back::before {
  content: '';
  width: 7px;
  height: 7px;
  border-left: 1.5px solid;
  border-bottom: 1.5px solid;
  transform: rotate(45deg);
}

.walk-back:hover { background: #e0f1e7; }
.walk-back:focus-visible { outline-color: #ffdb95; }

@container (max-width: 780px) {
  .walk-heading { flex-wrap: wrap; row-gap: 8px; }
  .walk-help { order: 1; flex-basis: 100%; }
}

@container (max-width: 320px) {
  .walk-help-copy { border: 0; padding: 0; }
}

@media (max-width: 480px) {
  .walk-page { --walk-header-height: 62px; }
  .walk-heading { column-gap: 10px; }
  .walk-back { padding-inline: 10px; gap: 6px; }
}
</style>
