<script setup lang="ts">
import type { Component } from 'vue'

defineProps<{
  title: string
  icon: Component
  hint?: string
  badge?: string
  badgeTone?: 'neutral' | 'danger'
}>()
</script>

<template>
  <section class="dash-card">
    <header class="dash-card__head">
      <span class="dash-card__icon" aria-hidden="true">
        <component :is="icon" :size="18" />
      </span>
      <h2 class="dash-card__title">{{ title }}</h2>
      <span v-if="badge" class="dash-card__badge" :class="`dash-card__badge--${badgeTone ?? 'neutral'}`">
        {{ badge }}
      </span>
    </header>

    <p v-if="hint" class="dash-card__hint">{{ hint }}</p>

    <slot />
  </section>
</template>

<style scoped>
.dash-card {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  padding: 1.3rem 1.35rem 1.45rem;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: 18px;
  box-shadow:
    0 18px 40px -30px rgba(47, 58, 71, 0.45),
    0 1px 2px rgba(47, 58, 71, 0.04);
}

.dash-card__head {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.dash-card__icon {
  display: grid;
  place-items: center;
  width: 2.15rem;
  height: 2.15rem;
  flex: none;
  border-radius: 11px;
  background: var(--color-primary-soft);
  color: var(--color-primary-strong);
}

.dash-card__title {
  font-size: 1rem;
  font-weight: 700;
}

.dash-card__badge {
  margin-inline-start: auto;
  padding: 0.15rem 0.6rem;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 700;
  white-space: nowrap;
}

.dash-card__badge--neutral {
  background: var(--color-primary-soft);
  color: var(--color-primary-strong);
}

.dash-card__badge--danger {
  background: var(--color-danger-soft);
  color: var(--color-danger);
}

.dash-card__hint {
  margin-block-start: -0.35rem;
  color: var(--color-muted);
  font-size: 0.82rem;
}
</style>
