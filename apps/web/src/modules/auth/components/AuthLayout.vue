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
      <p class="auth__mark">{{ fa.app.name }}</p>
      <p class="auth__tagline">{{ fa.app.tagline }}</p>
      <ul class="auth__points">
        <li>تکالیف و تاریخ تحویل</li>
        <li>اطلاعیه‌های مدرسه</li>
        <li>نمرات و روند پیشرفت</li>
      </ul>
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
  display: grid;
  min-height: 100vh;
  grid-template-columns: minmax(0, 1fr);
  background:
    radial-gradient(60% 45% at 92% 2%, rgba(31, 107, 91, 0.1), transparent 68%),
    radial-gradient(50% 40% at 0% 100%, rgba(221, 154, 108, 0.14), transparent 62%),
    radial-gradient(45% 35% at 20% 0%, rgba(233, 196, 106, 0.12), transparent 65%),
    var(--color-bg);
}

.auth__brand {
  position: relative;
  overflow: hidden;
  display: none;
  padding: 3.5rem 3rem;
  background:
    radial-gradient(120% 85% at 100% 0%, rgba(255, 255, 255, 0.18), transparent 58%),
    linear-gradient(160deg, #123f37 0%, #1f6b5b 52%, #3e8a76 100%);
  color: #f1f8f5;
}

.auth__brand::before {
  content: '';
  position: absolute;
  inset-block-start: -6rem;
  inset-inline-start: -4rem;
  width: 17rem;
  height: 17rem;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(233, 196, 106, 0.28), transparent 66%);
  pointer-events: none;
}

.auth__brand::after {
  content: '';
  position: absolute;
  inset-block-end: -7rem;
  inset-inline-start: -5rem;
  width: 19rem;
  height: 19rem;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(221, 154, 108, 0.26), transparent 66%);
  pointer-events: none;
}

.auth__mark {
  position: relative;
  font-size: 2rem;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.auth__mark::after {
  content: '';
  display: block;
  width: 2.75rem;
  height: 3px;
  margin-block-start: 0.9rem;
  border-radius: 999px;
  background: linear-gradient(90deg, #f3d9b6, rgba(243, 217, 182, 0));
}

.auth__tagline {
  position: relative;
  margin-block-start: 1.15rem;
  max-width: 28ch;
  font-size: 1.02rem;
  line-height: 1.9;
  opacity: 0.9;
}

.auth__points {
  position: relative;
  margin-block-start: 2.5rem;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 0.6rem;
  font-size: 0.92rem;
}

.auth__points li {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  padding: 0.7rem 0.9rem;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: rgba(255, 255, 255, 0.1);
}

.auth__points li::before {
  content: '✓';
  display: inline-grid;
  place-items: center;
  flex: none;
  width: 1.35rem;
  height: 1.35rem;
  border-radius: 50%;
  font-size: 0.72rem;
  color: #5a4632;
  background: #f6dcc0;
}

.auth__panel {
  position: relative;
  display: grid;
  align-content: center;
  justify-items: center;
  gap: 1.25rem;
  padding: 2.5rem 1rem 2rem;
}

.auth__card {
  position: relative;
  width: min(100%, 26rem);
  max-width: 100%;
  padding: 2.25rem 2rem 1.9rem;
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  background:
    linear-gradient(90deg, var(--color-primary) 0%, var(--color-leaf) 52%, var(--color-accent) 100%) top /
      100% 4px no-repeat,
    linear-gradient(180deg, #ffffff 0%, #ffffff 58%, #fdf8f2 100%);
  box-shadow:
    0 30px 60px -30px rgba(47, 58, 71, 0.22),
    0 2px 8px rgba(47, 58, 71, 0.04);
}

.auth__header {
  text-align: start;
}

.auth__title {
  font-size: clamp(1.4rem, 1.2rem + 0.6vw, 1.6rem);
  font-weight: 800;
  letter-spacing: -0.01em;
  line-height: 1.55;
}

.auth__subtitle {
  margin-block-start: 0.55rem;
  color: var(--color-muted);
  font-size: 0.92rem;
  line-height: 1.85;
}

.auth__footer {
  color: var(--color-muted);
  font-size: 0.78rem;
  letter-spacing: 0.02em;
}

@media (min-width: 900px) {
  .auth {
    grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr);
  }

  .auth__brand {
    display: flex;
    flex-direction: column;
    justify-content: center;
  }

  .auth__card {
    padding: 2.6rem 2.35rem 2.1rem;
  }
}
</style>
