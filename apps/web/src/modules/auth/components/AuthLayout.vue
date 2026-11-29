<script setup lang="ts">
import { fa } from '@/shared/i18n/fa'

defineProps<{
  title: string
  subtitle: string
}>()
</script>

<template>
  <main id="main" class="auth">
    <section class="auth__brand" aria-hidden="true">
      <div class="auth__brand-inner">
        <p class="auth__logo">
          <span class="auth__logo-mark">م</span>
          <span class="auth__mark">{{ fa.app.name }}</span>
        </p>
        <p class="auth__tagline">{{ fa.app.tagline }}</p>
        <ul class="auth__points">
          <li>تکالیف و تاریخ تحویل</li>
          <li>اطلاعیه‌های مدرسه</li>
          <li>نمرات و روند پیشرفت</li>
        </ul>
      </div>
    </section>

    <section class="auth__panel">
      <div class="auth__card">
        <header class="auth__header">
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
  position: relative;
  display: grid;
  min-height: 100vh;
  grid-template-columns: 1fr;
  background:
    radial-gradient(40rem 30rem at 88% 8%, rgba(124, 92, 255, 0.42), transparent 62%),
    radial-gradient(34rem 26rem at 4% 96%, rgba(20, 184, 166, 0.26), transparent 60%),
    radial-gradient(28rem 24rem at 50% 50%, rgba(245, 158, 11, 0.1), transparent 65%),
    linear-gradient(155deg, #0a0e1c 0%, #141a33 45%, #1b1a4a 100%);
  background-attachment: fixed;
}

.auth__brand {
  position: relative;
  display: none;
  overflow: hidden;
  padding: clamp(2.5rem, 5vw, 4rem);
  background:
    radial-gradient(26rem 26rem at 82% 10%, rgba(143, 99, 255, 0.4), transparent 62%),
    radial-gradient(22rem 22rem at 8% 92%, rgba(245, 158, 11, 0.16), transparent 64%),
    linear-gradient(160deg, rgba(124, 92, 255, 0.2) 0%, rgba(30, 27, 75, 0.28) 60%, rgba(10, 14, 28, 0.32) 100%);
  border-inline-start: 1px solid rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(2px);
  color: #f1eeff;
}

.auth__brand::after {
  content: '';
  position: absolute;
  inset-inline-end: -8rem;
  inset-block-end: -10rem;
  width: 26rem;
  height: 26rem;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.16);
  box-shadow: inset 0 0 0 3.5rem rgba(255, 255, 255, 0.04);
}

.auth__brand-inner {
  position: relative;
  z-index: 1;
  display: grid;
  align-content: center;
  height: 100%;
}

.auth__logo {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.auth__logo-mark {
  display: grid;
  place-items: center;
  width: 2.75rem;
  height: 2.75rem;
  border-radius: 0.9rem;
  background: linear-gradient(140deg, #6d5bff, #a46bff 70%, #f59e0b 140%);
  border: 1px solid rgba(255, 255, 255, 0.3);
  font-size: 1.35rem;
  font-weight: 800;
  color: #fff;
  box-shadow: 0 12px 26px -12px rgba(124, 92, 255, 0.9);
}

.auth__mark {
  font-size: 1.75rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: #fff;
}

.auth__tagline {
  margin-block-start: 1.25rem;
  max-width: 28ch;
  font-size: 1.1rem;
  line-height: 1.85;
  color: rgba(241, 238, 255, 0.86);
}

.auth__points {
  margin-block-start: 2.5rem;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 0.7rem;
  font-size: 0.95rem;
}

.auth__points li {
  padding: 0.55rem 0.9rem;
  border-radius: var(--radius-sm);
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.12);
  backdrop-filter: blur(6px);
  color: rgba(238, 240, 255, 0.92);
}

.auth__points li::before {
  content: '✓';
  margin-inline-end: 0.55rem;
  color: #fcd34d;
  font-weight: 700;
}

.auth__panel {
  display: grid;
  align-content: center;
  justify-items: center;
  gap: 1.5rem;
  padding: 2.5rem 1rem;
}

.auth__card {
  position: relative;
  width: min(100%, 27rem);
  padding: clamp(1.75rem, 4vw, 2.25rem);
  border-radius: var(--radius-lg);
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: var(--color-surface);
  box-shadow:
    0 40px 80px -32px rgba(0, 0, 0, 0.75),
    0 0 0 1px rgba(255, 255, 255, 0.06),
    0 0 60px -20px rgba(124, 92, 255, 0.5);
}

.auth__card::before {
  content: '';
  position: absolute;
  inset-inline: 2rem;
  inset-block-start: 0;
  height: 3px;
  border-radius: 0 0 999px 999px;
  background: linear-gradient(90deg, var(--color-primary), #8f63ff, var(--color-accent));
}

.auth__title {
  font-size: 1.45rem;
  font-weight: 800;
}

.auth__subtitle {
  margin-block-start: 0.45rem;
  color: var(--color-muted);
  font-size: 0.92rem;
}

.auth__footer {
  color: rgba(226, 232, 255, 0.55);
  font-size: 0.8rem;
}

@media (min-width: 900px) {
  .auth {
    grid-template-columns: 1.05fr 1fr;
  }

  .auth__brand {
    display: block;
  }

  .auth__panel {
    padding: 3rem 2rem;
  }
}
</style>
