<script setup lang="ts">
defineProps<{ kind: 'loading' | 'error' | 'empty'; title: string; description?: string | null; actionLabel?: string }>()
defineEmits<{ action: [] }>()
</script>

<template>
  <div class="feedback" :class="`feedback-${kind}`" :role="kind === 'error' ? 'alert' : 'status'" :aria-busy="kind === 'loading'">
    <span v-if="kind === 'loading'" class="spinner" aria-hidden="true"></span>
    <span v-else class="feedback-symbol" aria-hidden="true">{{ kind === 'error' ? '!' : '·' }}</span>
    <h3>{{ title }}</h3>
    <p v-if="description">{{ description }}</p>
    <button v-if="actionLabel" type="button" class="button button-secondary" @click="$emit('action')">{{ actionLabel }}</button>
  </div>
</template>
