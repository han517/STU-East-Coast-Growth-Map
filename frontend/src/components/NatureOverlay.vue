<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'

/**
 * 飘落树叶与花瓣的纯装饰层。
 * 思路参考开源实现 petalfall / lwkfall / SeasonalOverlaysLibrary：
 * 动画全部交给 CSS，每个粒子带随机负延迟，让整批看起来连续而不是同步。
 * 组件不请求任何数据，也不参与页面交互。
 */
const props = withDefaults(defineProps<{ count?: number }>(), { count: 22 })

type Shape = 'leaf' | 'petal' | 'maple'

interface Particle {
  id: number
  shape: Shape
  left: number
  size: number
  duration: number
  delay: number
  drift: number
  spin: number
  opacity: number
  hue: string
  sway: number
}

const particles = ref<Particle[]>([])

/** 叶与花瓣的配色，偏向校园初夏的青绿与淡粉。 */
const LEAF_COLORS = ['#4f9d76', '#6fb48f', '#3f8763', '#88c39c', '#5aa37f']
const PETAL_COLORS = ['#f2a7bd', '#f6c3cf', '#efa3b4', '#f7d3da', '#e99cb0']
const MAPLE_COLORS = ['#d98b4a', '#c9753c', '#e0a05c']

function pick<T>(list: T[]): T { return list[Math.floor(Math.random() * list.length)] }

function build(count: number): Particle[] {
  const list: Particle[] = []
  for (let i = 0; i < count; i += 1) {
    const roll = Math.random()
    // 叶片占多数，花瓣与枫叶点缀，避免背景过于单一。
    const shape: Shape = roll < 0.52 ? 'leaf' : roll < 0.86 ? 'petal' : 'maple'
    const colors = shape === 'leaf' ? LEAF_COLORS : shape === 'petal' ? PETAL_COLORS : MAPLE_COLORS
    list.push({
      id: i,
      shape,
      left: Math.random() * 100,
      size: shape === 'petal' ? 9 + Math.random() * 7 : 11 + Math.random() * 10,
      // 落叶周期偏长，飘落节奏更接近真实体感。
      duration: (shape === 'petal' ? 13 : 18) + Math.random() * 12,
      // 负延迟让粒子一开始就分散在整个轨道上。
      delay: -Math.random() * 30,
      drift: (Math.random() * 2 - 1) * 90,
      spin: 180 + Math.random() * 540,
      opacity: 0.25 + Math.random() * 0.4,
      hue: pick(colors),
      sway: 0.5 + Math.random() * 1.1,
    })
  }
  return list
}

onMounted(() => { particles.value = build(props.count) })
onUnmounted(() => { particles.value = [] })
</script>

<template>
  <div class="nature-layer" aria-hidden="true">
    <span v-for="particle in particles" :key="particle.id" class="nature-particle" :class="`nature-${particle.shape}`"
      :style="{
        left: `${particle.left}%`,
        width: `${particle.size}px`,
        height: `${particle.size * 0.82}px`,
        background: particle.hue,
        opacity: String(particle.opacity),
        animationDuration: `${particle.duration}s`,
        animationDelay: `${particle.delay}s`,
        '--drift': `${particle.drift}px`,
        '--spin': `${particle.spin}deg`,
        '--sway': String(particle.sway),
      }"></span>
  </div>
</template>
