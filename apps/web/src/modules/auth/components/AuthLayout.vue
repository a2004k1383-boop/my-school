<script setup lang="ts">
import { ClipboardList, GraduationCap, Megaphone, TrendingUp } from 'lucide-vue-next'

import { fa } from '@/shared/i18n/fa'

defineProps<{
  title: string
  subtitle: string
}>()

const points = [
  { icon: ClipboardList, label: fa.auth.brand.points[0] },
  { icon: Megaphone, label: fa.auth.brand.points[1] },
  { icon: TrendingUp, label: fa.auth.brand.points[2] },
]
</script>

<template>
  <main id="main" class="auth">
    <section class="auth__brand" aria-hidden="true">
      <div>
        <div class="auth__lockup">
          <span class="auth__logo">
            <GraduationCap :size="23" :stroke-width="1.8" />
          </span>
          <p class="auth__mark">{{ fa.app.name }}</p>
        </div>
        <p class="auth__tagline">{{ fa.app.tagline }}</p>
      </div>

      <ul class="auth__points">
        <li v-for="point in points" :key="point.label">
          <component :is="point.icon" :size="17" :stroke-width="1.9" />
          <span>{{ point.label }}</span>
        </li>
      </ul>

      <p class="auth__note">{{ fa.auth.brand.note }}</p>
    </section>

    <section class="auth__panel">
      <div class="auth__card">
        <header class="auth__header">
          <span class="auth__badge" aria-hidden="true">
            <GraduationCap :size="21" :stroke-width="1.9" />
          </span>
          <h1 class="auth__title">{{ title }}</h1>
          <p class="auth__subtitle">{{ subtitle }}</p>
        </header>
        <slot />
      </div>
      <p class="auth__footer">{{ fa.app.name }} · نسخه ۰.۱</p>
    </section>
  </main>
</template>

<style scoped>
.auth {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  min-height: 100vh;
  background:
    radial-gradient(65% 50% at 100% 0%, rgba(31, 107, 91, 0.11), transparent 62%),
    radial-gradient(55% 45% at 0% 100%, rgba(221, 154, 108, 0.15), transparent 60%),
    linear-gradient(180deg, #fdfaf5 0%, var(--color-bg) 100%);
}

.auth__brand {
  position: relative;
  display: none;
  overflow: hidden;
  flex-direction: column;
  justify-content: center;
  gap: clamp(1.75rem, 3vw, 2.6rem);
  padding: clamp(2.5rem, 5vw, 4.75rem);
  color: #eef7f3;
  background:
    radial-gradient(85% 70% at 100% 0%, rgba(126, 196, 172, 0.42), transparent 62%),
    radial-gradient(65% 55% at 0% 100%, rgba(221, 154, 108, 0.26), transparent 62%),
    linear-gradient(155deg, #0f3b34 0%, #1b6153 48%, #2f7d6a 100%);
}

.auth__brand::before {
  content: '';
  position: absolute;
  inset: 0;
  background-image: radial-gradient(rgba(255, 255, 255, 0.18) 1px, transparent 1px);
  background-size: 22px 22px;
  -webkit-mask-image: linear-gradient(185deg, rgba(0, 0, 0, 0.7), transparent 68%);
  mask-image: linear-gradient(185deg, rgba(0, 0, 0, 0.7), transparent 68%);
  opacity: 0.55;
  pointer-events: none;
}

.auth__brand::after {
  content: '';
  position: absolute;
  inset-block-end: -10rem;
  inset-inline-start: -10rem;
  width: 26rem;
  height: 26rem;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: radial-gradient(circle at 70% 30%, rgba(255, 255, 255, 0.1), transparent 62%);
  pointer-events: none;
}

.auth__brand > * {
  position: relative;
}

.auth__lockup {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.auth__logo {
  display: inline-grid;
  place-items: center;
  width: 2.9rem;
  height: 2.9rem;
  border-radius: 15px;
  border: 1px solid rgba(255, 255, 255, 0.24);
  background: rgba(255, 255, 255, 0.13);
  color: #f7e6cd;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.22);
  backdrop-filter: blur(6px);
}

.auth__mark {
  font-size: clamp(1.6rem, 1.25rem + 0.9vw, 2.05rem);
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1.35;
}

.auth__tagline {
  margin-block-start: 1.1rem;
  max-width: 30ch;
  font-size: 1rem;
  line-height: 2.05;
  color: rgba(238, 247, 243, 0.82);
}

.auth__points {
  display: grid;
  gap: 0.7rem;
  margin: 0;
  padding: 0;
  list-style: none;
  max-width: 29rem;
}

.auth__points li {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  padding: 0.8rem 1rem;
  border-radius: 16px;
  border: 1px solid rgba(255, 255, 255, 0.17);
  background: rgba(255, 255, 255, 0.09);
  font-size: 0.94rem;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12);
  backdrop-filter: blur(5px);
}

.auth__points li :deep(svg) {
  flex: none;
  color: #f3d9b6;
}

.auth__note {
  padding-block-start: 1.5rem;
  border-block-start: 1px solid rgba(255, 255, 255, 0.15);
  font-size: 0.82rem;
  letter-spacing: 0.01em;
  color: rgba(238, 247, 243, 0.64);
}

.auth__panel {
  position: relative;
  display: grid;
  align-content: center;
  justify-items: center;
  gap: 1.1rem;
  padding: clamp(1.75rem, 4vw, 3.25rem) 1.15rem;
}

.auth__card {
  position: relative;
  width: min(100%, 27rem);
  max-width: 100%;
  padding: clamp(1.7rem, 3.4vw, 2.65rem);
  border-radius: 26px;
  border: 1px solid rgba(232, 224, 211, 0.95);
  background: linear-gradient(180deg, #ffffff 0%, #fffdfa 100%);
  box-shadow:
    0 1px 2px rgba(18, 63, 55, 0.06),
    0 26px 50px -30px rgba(18, 63, 55, 0.3),
    0 60px 90px -70px rgba(18, 63, 55, 0.45);
  animation: card-rise 0.45s cubic-bezier(0.22, 0.61, 0.36, 1) both;
}

.auth__card::before {
  content: '';
  position: absolute;
  inset-block-start: 0;
  inset-inline: clamp(1.5rem, 4vw, 2.65rem);
  height: 3px;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--color-primary), var(--color-leaf) 48%, var(--color-accent));
}

.auth__header {
  text-align: start;
}

.auth__badge {
  display: inline-grid;
  place-items: center;
  width: 2.6rem;
  height: 2.6rem;
  margin-block-end: 1.05rem;
  border-radius: 14px;
  color: var(--color-primary-strong);
  background: linear-gradient(180deg, #eef6f3 0%, var(--color-primary-soft) 100%);
  border: 1px solid #d5e7e0;
  box-shadow: inset 0 1px 0 #fff;
}

.auth__title {
  font-size: clamp(1.45rem, 1.2rem + 0.85vw, 1.82rem);
  font-weight: 800;
  letter-spacing: -0.015em;
  line-height: 1.5;
}

.auth__subtitle {
  margin-block-start: 0.5rem;
  max-width: 34ch;
  color: var(--color-muted);
  font-size: 0.92rem;
  line-height: 1.95;
}

.auth__footer {
  color: var(--color-muted);
  font-size: 0.78rem;
  letter-spacing: 0.02em;
  opacity: 0.85;
}

@keyframes card-rise {
  from {
    opacity: 0;
    transform: translateY(14px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (min-width: 900px) {
  .auth {
    grid-template-columns: minmax(0, 1.06fr) minmax(0, 1fr);
  }

  .auth__brand {
    display: flex;
  }
}
</style>
