<script setup lang="ts">
import { computed } from 'vue'
import { CalendarDays, ClipboardList, Sparkles, TrendingUp } from 'lucide-vue-next'

import type { User } from '@/modules/auth/types'
import { fa } from '@/shared/i18n/fa'

import { studentAssignments, studentAverage, studentLessons } from '../data'
import DashCard from './DashCard.vue'
import DashWelcome from './DashWelcome.vue'

const props = defineProps<{ user: User }>()

const t = fa.dashboard.student

const greeting = computed(() => t.greeting(props.user.full_name))
const average = computed(() =>
  studentAverage.score.toLocaleString('fa-IR', { maximumFractionDigits: 2 }),
)
const averagePercent = computed(() => Math.round((studentAverage.score / studentAverage.outOf) * 100))
</script>

<template>
  <div class="dash-body">
    <DashWelcome :title="greeting" :subtitle="t.subtitle" :icon="Sparkles" />

    <div class="dash-grid">
      <DashCard :title="t.scheduleTitle" :icon="CalendarDays">
        <ul class="list">
          <li v-for="lesson in studentLessons" :key="lesson.id">
            <span class="lesson">
              <span class="lesson__slot">{{ lesson.slot }}</span>
              <span class="lesson__subject">{{ lesson.subject }}</span>
            </span>
            <span class="lesson__time">{{ lesson.time }}</span>
          </li>
        </ul>
      </DashCard>

      <DashCard :title="t.assignmentsTitle" :icon="ClipboardList">
        <ul class="list">
          <li v-for="item in studentAssignments" :key="item.id">
            <span>
              <span class="title" :class="{ 'title--done': item.done }">{{ item.title }}</span>
              <span class="meta">{{ item.subject }}</span>
            </span>
            <span class="due" :class="{ 'due--soon': !item.done }">{{ item.due }}</span>
          </li>
        </ul>
      </DashCard>

      <DashCard :title="t.averageTitle" :icon="TrendingUp">
        <div class="gpa">
          <div class="gpa__head">
            <span class="gpa__value">{{ average }}</span>
            <span class="gpa__out">{{ t.averageNote }}</span>
          </div>
          <p class="gpa__label">{{ t.averageLabel }}</p>
          <div class="gpa__bar" role="presentation">
            <span class="gpa__fill" :style="{ width: `${averagePercent}%` }" />
          </div>
          <p class="gpa__trend">
            <TrendingUp :size="15" aria-hidden="true" />
            {{ studentAverage.trend }}
          </p>
        </div>
      </DashCard>
    </div>
  </div>
</template>

<style scoped>
.dash-body {
  display: grid;
  gap: 1.15rem;
}

.list {
  display: grid;
  gap: 0.35rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.list > li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  padding-block: 0.6rem;
  border-block-end: 1px dashed var(--color-border);
}

.list > li:last-child {
  padding-block-end: 0;
  border-block-end: 0;
}

.lesson {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.lesson__slot {
  padding: 0.1rem 0.55rem;
  border-radius: 999px;
  background: var(--color-primary-soft);
  color: var(--color-primary-strong);
  font-size: 0.73rem;
  font-weight: 600;
}

.lesson__subject {
  font-size: 0.9rem;
}

.lesson__time {
  color: var(--color-muted);
  font-size: 0.8rem;
  font-variant-numeric: tabular-nums;
}

.title {
  display: block;
  font-size: 0.9rem;
  line-height: 1.6;
}

.title--done {
  color: var(--color-muted);
  text-decoration: line-through;
}

.meta {
  display: block;
  margin-block-start: 0.15rem;
  color: var(--color-muted);
  font-size: 0.75rem;
}

.due {
  flex: none;
  padding: 0.12rem 0.6rem;
  border-radius: 999px;
  border: 1px solid var(--color-border);
  color: var(--color-muted);
  font-size: 0.75rem;
}

.due--soon {
  border-color: transparent;
  background: var(--color-accent-soft);
  color: #8a5433;
}

.gpa {
  display: grid;
  gap: 0.55rem;
  padding: 1rem 1.1rem;
  border-radius: 14px;
  background: var(--color-primary-soft);
}

.gpa__head {
  display: flex;
  align-items: baseline;
  gap: 0.4rem;
}

.gpa__value {
  font-size: 1.9rem;
  font-weight: 800;
  line-height: 1.2;
  color: var(--color-primary-strong);
  font-variant-numeric: tabular-nums;
}

.gpa__out,
.gpa__label {
  color: var(--color-muted);
  font-size: 0.78rem;
}

.gpa__out {
  margin-inline-start: auto;
}

.gpa__bar {
  height: 0.45rem;
  overflow: hidden;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.75);
}

.gpa__fill {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--color-primary), var(--color-leaf));
}

.gpa__trend {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  color: var(--color-primary-strong);
  font-size: 0.78rem;
}
</style>
