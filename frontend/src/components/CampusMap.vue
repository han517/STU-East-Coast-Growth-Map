<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import * as L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import type { BuildingSummary, MapSnapshot } from '../types/growth'
import { statuses } from '../presentation/labels'
import { buildingGrowthProgress, scaledGeometry } from '../presentation/buildingGrowth'
import { attachCampusWalker } from '../presentation/campusWalker'
import { layoutLabels } from '../presentation/labelLayout'
import FeedbackState from './FeedbackState.vue'

const props = defineProps<{
  snapshot: MapSnapshot
  visibleIds?: string[] | null
  currentYear?: number | null
  fitToFrame?: boolean
  compactLabels?: boolean
  walkAvatarUrl?: string
}>()
const emit = defineEmits<{ reload: [] }>()
const container = ref<HTMLElement | null>(null)
const imageState = ref<'loading' | 'ready' | 'error'>('loading')
const mapFailed = ref(false)
let map: L.Map | undefined
let image: L.ImageOverlay | undefined
let layers: L.FeatureGroup | undefined
let bounds: L.LatLngBounds | undefined
let resize: ResizeObserver | undefined
let removeWalker: (() => void) | undefined
let imageTimer: ReturnType<typeof setTimeout> | undefined
let imageKey = ''
const buildings = new Map<string, { polygon: L.Polygon; marker: L.Marker; leader: L.Polyline; button: HTMLSpanElement; building: BuildingSummary }>()

function style(building: BuildingSummary): L.PathOptions {
  const state = statuses[building.status]
  // interactive:false 让轮廓不参与任何鼠标交互；建筑详情面板已移除，标签与轮廓都不可点击。
  return { color: state.color, fillColor: state.color, fillOpacity: state.fill, weight: 2.5, dashArray: state.dash, opacity: 1, interactive: false }
}

function fit() {
  if (!map || !bounds) return
  const padding = props.fitToFrame ? 0 : 18
  map.fitBounds(bounds, { padding: [padding, padding], animate: false })
}

function positionLabels() {
  if (!map) return
  const size = map.getSize()
  const labels = []
  for (const [id, layer] of buildings) {
    const [x, y] = layer.building.labelCoordinate
    const progress = props.currentYear === undefined || props.currentYear === null ? 0 : buildingGrowthProgress(layer.building, props.currentYear)
    const point = map.latLngToContainerPoint([y, x])
    const visible = progress > 0 && point.x >= 0 && point.x <= size.x && point.y >= 0 && point.y <= size.y
    layer.button.style.visibility = visible ? 'visible' : 'hidden'
    layer.leader.setLatLngs([])
    if (visible) labels.push({ id, x: point.x, y: point.y, width: layer.button.offsetWidth, height: layer.button.offsetHeight })
  }
  for (const label of layoutLabels(labels, { width: size.x, height: size.y })) {
    const layer = buildings.get(label.id)!
    const [x, y] = layer.building.labelCoordinate
    const destination = map.containerPointToLatLng([label.x, label.y])
    layer.marker.setLatLng(destination)
    const anchor = map.latLngToContainerPoint([y, x])
    if (anchor.distanceTo([label.x, label.y]) > 3) layer.leader.setLatLngs([[y, x], destination])
  }
}

function startImageTimer() {
  clearTimeout(imageTimer)
  imageState.value = 'loading'
  imageTimer = setTimeout(() => { imageState.value = 'error' }, 12000)
}

function releaseImage() {
  if (!image) return
  image.off()
  const element = image.getElement()
  if (element) { element.onload = null; element.onerror = null; element.removeAttribute('src') }
  image.remove()
  image = undefined
}

function retryImage() {
  if (!image || mapFailed.value) { emit('reload'); return }
  startImageTimer()
  const url = props.snapshot.baseMap.imageUrl
  image.setUrl(`${url}${url.includes('?') ? '&' : '?'}retry=${Date.now()}`)
}

function labelName(name: string) {  if (name.includes('主体育场')) return '主体育场'
  return name.replace(/（.*?）/g, '').replace(/^学生宿舍/, '宿舍').replace('栋', ' ')
   }

function renderSnapshot() {
  if (!map) return
  const definition = props.snapshot.baseMap
  const key = `${definition.mapId}:${definition.imageUrl}:${definition.sha256}`
  if (imageKey !== key) {
    imageKey = key
    releaseImage()
    bounds = L.latLngBounds(definition.bounds)
    map.setMaxBounds(bounds.pad(0.3))
    startImageTimer()
    image = L.imageOverlay(definition.imageUrl, bounds, { alt: '依据学校公开2024版手绘地图重绘的空白框架底图' })
      .on('load', () => { clearTimeout(imageTimer); imageState.value = 'ready' })
      .on('error', () => { clearTimeout(imageTimer); imageState.value = 'error' })
      .addTo(map)
    fit()
  }
  layers?.remove()
  layers = L.featureGroup().addTo(map)
  buildings.clear()
  const visible = props.visibleIds === null || props.visibleIds === undefined
    ? props.snapshot.buildings
    : props.snapshot.buildings.filter(building => props.visibleIds!.includes(building.id))
  const [labelWidth, labelHeight] = props.compactLabels ? [64, 22] : [84, 28]
  const labelClass = props.compactLabels ? 'building-label building-label-compact' : 'building-label'
  for (const building of visible) {
    // 未选择年份时 progress 为 0，建筑轮廓完全不渲染，只显示空白底图。
    const progress = props.currentYear === undefined || props.currentYear === null ? 0 : buildingGrowthProgress(building, props.currentYear)
    if (progress <= 0) continue
    const geometry = scaledGeometry(building, progress)
    // GeoJSON局部[x,y]显式转换成Leaflet[y,x]，不使用经纬度投影。
    const rings = geometry.coordinates.map(ring => ring.map(([x, y]) => L.latLng(y, x)))
    const polygon = L.polygon(rings, { ...style(building), className: `building-area area-${building.status}`, opacity: progress, fillOpacity: style(building).fillOpacity! * progress })
      .addTo(layers)
    // 名称标签只作说明，不可点击；建筑详情面板已移除。
    const button = document.createElement('span')
    button.className = `building-label-button label-${building.status}`
    button.style.opacity = String(Math.max(0.25, progress))
    button.textContent = labelName(building.name)
    button.title = `${building.name} · ${statuses[building.status].label}`
    button.dataset.buildingId = building.id
    const leader = L.polyline([], {
      color: statuses[building.status].color,
      weight: props.compactLabels ? 0.75 : 1,
      opacity: props.compactLabels ? 0.48 : 0.7,
      interactive: false,
      className: 'label-leader',
    }).addTo(layers)
    const marker = L.marker([building.labelCoordinate[1], building.labelCoordinate[0]], {
      icon: L.divIcon({ className: labelClass, html: button, iconSize: [labelWidth, labelHeight], iconAnchor: [labelWidth / 2, labelHeight / 2] }),
      keyboard: false, interactive: false, autoPanOnFocus: false,
    }).addTo(layers)
    buildings.set(building.id, { polygon, marker, leader, button, building })
  }
  positionLabels()
}

onMounted(() => {
  if (!container.value) return
  try {
    map = L.map(container.value, { crs: L.CRS.Simple, minZoom: -4, maxZoom: 2, zoomSnap: props.fitToFrame ? 0 : 0.25,
      zoomDelta: 0.5, attributionControl: false, zoomControl: false, scrollWheelZoom: false })
    L.control.zoom({ position: 'bottomright', zoomInTitle: '放大地图', zoomOutTitle: '缩小地图' }).addTo(map)
    map.on('zoomend moveend resize', positionLabels)
    renderSnapshot()
    resize = new ResizeObserver(() => { map?.invalidateSize({ pan: false }); fit() })
    resize.observe(container.value)
  } catch {
    mapFailed.value = true
    imageState.value = 'error'
  }
})
watch(() => props.snapshot, renderSnapshot)
watch(() => props.currentYear, renderSnapshot)
watch(() => props.compactLabels, renderSnapshot)
watch(() => props.visibleIds, renderSnapshot, { deep: true })
watch([imageState, () => props.walkAvatarUrl, () => props.snapshot.buildings], ([state, avatarUrl, buildings]) => {
  removeWalker?.()
  removeWalker = state === 'ready' && map && bounds && avatarUrl ? attachCampusWalker(map, bounds, avatarUrl, buildings) : undefined
})
onUnmounted(() => {
  clearTimeout(imageTimer)
  resize?.disconnect()
  removeWalker?.()
  releaseImage()
  map?.remove()
  buildings.clear()
})
</script>

<template>
  <div class="map-surface" :aria-busy="imageState === 'loading'">
    <div ref="container" class="leaflet-campus" role="region" aria-label="校园交互地图" :inert="imageState !== 'ready'"></div>
    <div v-if="imageState !== 'ready'" class="map-image-feedback">
      <FeedbackState v-if="imageState === 'loading'" kind="loading" title="正在加载校园底图" description="读取本地官方地图。" />
      <FeedbackState v-else kind="error" :title="mapFailed ? '地图初始化失败' : '校园底图加载失败'" description="请确认地图资源可用后重试。" action-label="重试地图" @action="retryImage" />
    </div>
  </div>
</template>
