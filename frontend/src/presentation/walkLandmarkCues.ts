import type * as L from 'leaflet'
import administrationVoice from '../assets/walk-administration-voice.wav'
import canteenOneVoice from '../assets/walk-canteen-1-voice.wav'
import canteenTwoVoice from '../assets/walk-canteen-2-voice.wav'
import canteenThreeVoice from '../assets/walk-canteen-3-voice.wav'
import complexVoice from '../assets/walk-complex-voice.wav'
import dormitoryVoice from '../assets/walk-dormitory-voice.wav'
import laboratoryVoice from '../assets/walk-laboratory-voice.wav'
import libraryVoice from '../assets/walk-library-voice.wav'
import stadiumVoice from '../assets/walk-stadium-voice.wav'
import teachingVoice from '../assets/walk-teaching-voice.wav'
import type { BuildingSummary, Geometry, Position } from '../types/growth'

const landmarkCues = new Map([
  ['ecc-stadium', { text: '嘿！腿先冲了，我还没热身呢！', theme: 'stadium', voiceUrl: stadiumVoice }],
  ['ecc-dormitory-a', { text: '嗯……被窝说缺个人，我去凑个数。', theme: 'dormitory', voiceUrl: dormitoryVoice }],
  ['ecc-library-a', { text: '嘘……我的脚步声都在背重点。', theme: 'library', voiceUrl: libraryVoice }],
  ['ecc-canteen-1', { text: '快，来碗饭！我肚子都开始催单了！', theme: 'canteen-1', voiceUrl: canteenOneVoice }],
  ['ecc-canteen-2', { text: '嗝……吃饱了，脑子先下班咯。', theme: 'canteen-2', voiceUrl: canteenTwoVoice }],
  ['ecc-canteen-3', { text: '哗，咁好食？我想同个饭煲影张相！', theme: 'canteen-3', voiceUrl: canteenThreeVoice }],
  ['ecc-teaching-e', { text: '这也叫送分题？我申请拒收！', theme: 'teaching', voiceUrl: teachingVoice }],
  ['ecc-laboratory-d', { text: '咦，怎么冒泡了？我还没开始呢！', theme: 'laboratory', voiceUrl: laboratoryVoice }],
  ['ecc-administration-c', { text: '章盖好了？那我能喘气了吗？', theme: 'administration', voiceUrl: administrationVoice }],
  ['ecc-complex-b', { text: '奇怪，这电梯怎么又遇见我了？', theme: 'complex', voiceUrl: complexVoice }],
])

function ringContains(ring: Position[], [x, y]: Position) {
  let inside = false
  for (let current = 0, previous = ring.length - 1; current < ring.length; previous = current++) {
    const [ax, ay] = ring[previous]!
    const [bx, by] = ring[current]!
    const crossProduct = (x - ax) * (by - ay) - (y - ay) * (bx - ax)
    if (Math.abs(crossProduct) < 1e-7 && x >= Math.min(ax, bx) && x <= Math.max(ax, bx) &&
        y >= Math.min(ay, by) && y <= Math.max(ay, by)) return true
    if ((ay > y) !== (by > y) && x < ax + (bx - ax) * (y - ay) / (by - ay)) inside = !inside
  }
  return inside
}

function contains(geometry: Geometry, point: Position) {
  const [outside, ...holes] = geometry.coordinates
  return !!outside && ringContains(outside, point) && !holes.some(ring => ringContains(ring, point))
}

export function attachLandmarkCues(map: L.Map, marker: L.Marker, host: HTMLElement, buildings: BuildingSummary[]) {
  const landmarks = buildings.flatMap(building => {
    const cue = landmarkCues.get(building.id)
    if (!cue) return []
    const voice = new Audio(cue.voiceUrl)
    voice.preload = 'auto'
    voice.hidden = true
    return [{ geometry: building.geometry, text: cue.text, theme: cue.theme, voice }]
  })
  if (!landmarks.length) return

  const bubble = document.createElement('span')
  bubble.hidden = true
  host.append(bubble)

  let currentLandmark = findLandmark()
  let activeVoice: HTMLAudioElement | undefined
  let fallback: number | undefined

  function findLandmark() {
    const { lng, lat } = marker.getLatLng()
    return landmarks.find(landmark => contains(landmark.geometry, [lng, lat]))
  }

  function align() {
    if (bubble.hidden) return
    const { x } = map.latLngToContainerPoint(marker.getLatLng())
    const frameWidth = map.getSize().x
    const bubbleWidth = bubble.offsetWidth
    const centeredLeft = x - bubbleWidth / 2
    const left = x >= 0 && x <= frameWidth && bubbleWidth + 12 <= frameWidth
      ? Math.max(6, Math.min(centeredLeft, frameWidth - bubbleWidth - 6))
      : centeredLeft
    bubble.style.setProperty('--walk-cue-shift', `${left - centeredLeft}px`)
    bubble.style.setProperty('--walk-cue-tail', `${x - left}px`)
  }

  function hide() {
    window.clearTimeout(fallback)
    fallback = undefined
    bubble.hidden = true
  }

  function stopVoice() {
    activeVoice?.pause()
    activeVoice = undefined
    hide()
  }

  function onVoiceEnded(event: Event) {
    if (event.currentTarget !== activeVoice) return
    activeVoice = undefined
    hide()
  }

  function update() {
    const nextLandmark = findLandmark()
    if (nextLandmark === currentLandmark) return
    currentLandmark = nextLandmark
    if (!nextLandmark) return

    const { voice } = nextLandmark
    if (activeVoice !== voice) activeVoice?.pause()
    activeVoice = voice
    if (voice.currentTime > 0) voice.currentTime = 0
    bubble.className = `walk-cue walk-cue-${nextLandmark.theme}`
    bubble.textContent = nextLandmark.text
    bubble.hidden = false
    window.clearTimeout(fallback)
    // 自动播放被拦截时，也给玩家时间读完气泡。
    const timer = fallback = window.setTimeout(stopVoice, 4000)
    void voice.play().then(() => {
      if (fallback === timer) {
        window.clearTimeout(timer)
        fallback = undefined
      }
    }).catch(() => {})
    align()
  }

  function reset() {
    currentLandmark = findLandmark()
    stopVoice()
  }

  for (const { voice } of landmarks) {
    voice.addEventListener('ended', onVoiceEnded)
    host.append(voice)
  }
  marker.on('move', align)
  map.on('move zoomend resize', align)

  function dispose() {
    stopVoice()
    for (const { voice } of landmarks) voice.removeEventListener('ended', onVoiceEnded)
    marker.off('move', align)
    map.off('move zoomend resize', align)
  }

  return { update, reset, dispose }
}
