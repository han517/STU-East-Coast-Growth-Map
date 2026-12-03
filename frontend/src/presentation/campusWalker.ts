import * as L from 'leaflet'
import type { BuildingSummary } from '../types/growth'
import { attachLandmarkCues } from './walkLandmarkCues'

const AVATAR_SIZE = 42
const EDGE_INSET = AVATAR_SIZE / 2 + 3
const SPEED = 155
const MOVEMENT_KEYS = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD'])

export function attachCampusWalker(map: L.Map, mapBounds: L.LatLngBounds, avatarUrl: string, buildings: BuildingSummary[]) {
  const pressed = new Set<string>()
  const events = new AbortController()
  const listenerOptions = { signal: events.signal }
  let limits = projectedLimits()
  let spawn = randomSpawn()
  let frame: number | undefined
  let previousTime = 0

  const image = document.createElement('img')
  image.src = avatarUrl
  image.alt = '漫游角色头像'
  image.draggable = false
  const content = document.createElement('div')
  content.className = 'campus-walker-content'
  content.append(image)

  const marker = L.marker(spawn, {
    icon: L.divIcon({
      className: 'campus-walker', html: content,
      iconSize: [AVATAR_SIZE, AVATAR_SIZE], iconAnchor: [AVATAR_SIZE / 2, AVATAR_SIZE / 2],
    }),
    interactive: false, keyboard: false, zIndexOffset: 1000,
  }).addTo(map)
  const landmarkCues = attachLandmarkCues(map, marker, content, buildings)

  // 使用当前缩放下的像素坐标，上方为较小的 y，边缘为整个圆形头像留出空间。
  function projectedLimits() {
    const topLeft = map.project(mapBounds.getNorthWest())
    const bottomRight = map.project(mapBounds.getSouthEast())
    const insetX = Math.min(EDGE_INSET, (bottomRight.x - topLeft.x) / 2)
    const insetY = Math.min(EDGE_INSET, (bottomRight.y - topLeft.y) / 2)
    return { minX: topLeft.x + insetX, maxX: bottomRight.x - insetX,
      minY: topLeft.y + insetY, maxY: bottomRight.y - insetY }
  }

  function randomSpawn() {
    return map.unproject([
      limits.minX + Math.random() * (limits.maxX - limits.minX),
      limits.minY + Math.random() * (limits.maxY - limits.minY),
    ])
  }

  function constrain(point: L.Point) {
    return L.point(
      Math.min(limits.maxX, Math.max(limits.minX, point.x)),
      Math.min(limits.maxY, Math.max(limits.minY, point.y)),
    )
  }

  function place(position: L.LatLng) {
    const point = map.project(position)
    const bounded = constrain(point)
    marker.setLatLng(point.equals(bounded) ? position : map.unproject(bounded))
  }

  function onZoom() {
    limits = projectedLimits()
    place(marker.getLatLng())
  }

  function stopAnimation() {
    if (frame !== undefined) window.cancelAnimationFrame(frame)
    frame = undefined
  }

  function reset() {
    pressed.clear()
    stopAnimation()
    place(spawn)
    landmarkCues?.reset()
  }

  function move(time: number) {
    const seconds = Math.min(50, Math.max(0, time - previousTime)) / 1000
    previousTime = time
    const dx = Number(pressed.has('KeyD')) - Number(pressed.has('KeyA'))
    const dy = Number(pressed.has('KeyS')) - Number(pressed.has('KeyW'))
    const direction = Math.hypot(dx, dy)
    if (direction > 0) {
      const current = map.project(marker.getLatLng())
      const distance = SPEED * seconds / direction
      const next = constrain(current.add([dx * distance, dy * distance]))
      if (!next.equals(current)) {
        marker.setLatLng(map.unproject(next))
        landmarkCues?.update()
      }
    }
    frame = window.requestAnimationFrame(move)
  }

  function keyDown(event: KeyboardEvent) {
    const target = event.target
    if (!MOVEMENT_KEYS.has(event.code) || event.altKey || event.ctrlKey || event.metaKey || event.defaultPrevented) return
    if (target instanceof HTMLElement && (target.isContentEditable || target.matches('input, textarea, select'))) return
    event.preventDefault()
    if (event.repeat) return
    pressed.add(event.code)
    if (frame !== undefined) return
    previousTime = performance.now()
    frame = window.requestAnimationFrame(move)
  }

  function keyUp(event: KeyboardEvent) {
    if (pressed.delete(event.code) && pressed.size === 0) stopAnimation()
  }

  window.addEventListener('keydown', keyDown, listenerOptions)
  window.addEventListener('keyup', keyUp, listenerOptions)
  window.addEventListener('blur', reset, listenerOptions)
  window.addEventListener('pagehide', reset, listenerOptions)
  window.addEventListener('pageshow', event => {
    if (!event.persisted) return
    spawn = randomSpawn()
    reset()
  }, listenerOptions)
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) reset()
  }, listenerOptions)
  map.on('zoomend', onZoom)

  return () => {
    events.abort()
    pressed.clear()
    stopAnimation()
    map.off('zoomend', onZoom)
    landmarkCues?.dispose()
    marker.remove()
  }
}
