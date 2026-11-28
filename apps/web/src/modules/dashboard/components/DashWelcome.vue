<script setup lang="ts">
import type { Component } from 'vue'

defineProps<{
  title: string
  subtitle?: string
  icon: Component
}>()
</script>

<template>
  <section class="dash-welcome">
    <span class="dash-welcome__icon" aria-hidden="true">
      <component :is="icon" :size="22" />
    </span>

    <div class="dash-welcome__text">
      <h1>{{ title }}</h1>
      <p v-if="subtitle" class="dash-welcome__subtitle">{{ subtitle }}</p>
      <div v-if="$slots.meta" class="dash-welcome__meta">
        <slot name="meta" />
      </div>
    </div>
  </section>
</template>

<style scoped>
.dash-welcome {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1.45rem 1.5rem;
  border: 1px solid var(--color-border);
  border-radius: 20px;
  background:
    radial-gradient(120% 130% at 100% 0%, rgba(233, 196, 106, 0.16), transparent 60%),
    radial-gradient(90% 120% at 0% 100%, rgba(221, 154, 108, 0.16), transparent 62%),
    linear-gradient(180deg, #ffffff 0%, #fdf8f2 100%);
  box-shadow:
    0 18px 40px -32px rgba(47, 58, 71, 0.4),
    0 1px 2px rgba(47, 58, 71, 0.04);
}

.dash-welcome__icon {
  display: grid;
  place-items: center;
  width: 2.9rem;
  height: 2.9rem;
  flex: none;
  border-radius: 15px;
  background: var(--color-primary-soft);
  color: var(--color-primary-strong);
}

.dash-welcome__text h1 {
  font-size: clamp(1.1rem, 2.2vw, 1.4rem);
  font-weight: 800;
  line-height: 1.6;
}

.dash-welcome__subtitle {
  margin-block-start: 0.35rem;
  color: var(--color-muted);
  font-size: 0.88rem;
}

.dash-welcome__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-block-start: 0.85rem;
}

</style>
