<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'

/**
 * 背景音乐开关。
 * 音频文件位于 public/audio/spring-garden.mp3（Pixabay Content License，
 * 曲目 "Cherry Blossom Gardens" by kaazoom，日式筝与笛的春日氛围）。
 *
 * 浏览器自动播放策略有两种拦截方式：
 * 1. play() 直接 reject（NotAllowedError）；
 * 2. play() 正常 resolve，但把元素静音（muted = true）后播放。
 * 只判断 promise 会把第二种情况误报成"正在播放"，因此这里同时检查 muted。
 * 确认被拦截后监听页面首次交互（点击/滚动/键盘/触摸），自动补一次播放。
 */
const playing = ref(false)
const blocked = ref(false)
let audio: HTMLAudioElement | undefined
/** 用户已交互或已确认播放成功，不再重复触发自动播放尝试。 */
let unlocked = false

function ensureAudio() {
  if (audio) return audio
  audio = new Audio('/audio/spring-garden.mp3')
  audio.loop = true
  audio.volume = 0.35
  audio.preload = 'auto'
  return audio
}

/** 播放成功且没有被浏览器静音，才算真的有声音。 */
function isAudible(element: HTMLAudioElement) {
  return !element.paused && !element.muted && element.volume > 0 && !element.error
}

async function start() {
  const element = ensureAudio()
  try {
    await element.play()
  } catch {
    // 方式一：play() 被直接拒绝。
    blocked.value = true
    playing.value = false
    addWakeListeners()
    return
  }
  // 方式二：promise 成功但元素被浏览器静默接管。
  if (!isAudible(element)) {
    blocked.value = true
    playing.value = false
    addWakeListeners()
    return
  }
  playing.value = true
  blocked.value = false
  unlocked = true
  removeWakeListeners()
}

function stop() {
  if (!audio) return
  audio.pause()
  playing.value = false
  // 用户手动关闭是明确意图，不再被首次交互自动唤醒。
  blocked.value = false
  unlocked = true
  removeWakeListeners()
}

/** 用户首次交互时补一次播放尝试，绕过自动播放限制。 */
function wake() {
  if (playing.value || unlocked) return
  void start()
}

const WAKE_EVENTS = ['pointerdown', 'keydown', 'wheel', 'touchstart'] as const

function addWakeListeners() {
  for (const event of WAKE_EVENTS) window.addEventListener(event, wake, { once: true, passive: true })
}

function removeWakeListeners() {
  for (const event of WAKE_EVENTS) window.removeEventListener(event, wake)
}

function toggle() {
  if (playing.value) { stop(); return }
  unlocked = false
  void start()
}

onMounted(() => { void start() })
onUnmounted(() => { removeWakeListeners(); stop() })
</script>

<template>
  <button type="button" class="music-toggle" :class="{ 'is-playing': playing, 'is-blocked': blocked }"
    :aria-pressed="playing" :title="playing ? '关闭背景音乐' : '开启背景音乐'" @click="toggle">
    <span class="music-bars" aria-hidden="true"><i></i><i></i><i></i></span>
    <span class="music-label" aria-hidden="true">{{ playing ? 'on' : 'off' }}</span>
  </button>
</template>
