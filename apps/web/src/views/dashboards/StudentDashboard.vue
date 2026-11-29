<script setup lang="ts">
import { computed } from 'vue'

import type { User } from '@/modules/auth/types'
import type { AssignmentStatus, StudentSummary } from '@/modules/dashboard/types'
import { useDashboardSummary } from '@/modules/dashboard/useDashboardSummary'
import { fa } from '@/shared/i18n/fa'
import { faDateTime, faDigits, faNumber, faToday } from '@/shared/i18n/format'

defineProps<{ user: User }>()

const t = fa.dashboard
const s = t.student
const common = t.common

const { data, state, errorMessage, load } = useDashboardSummary()

const summary = computed<StudentSummary | null>(() => {
  const value = data.value
  return value !== null && value.role === 'student' ? value : null
})

const assignmentTone: Record<AssignmentStatus, string> = {
  not_started: 'warn',
  in_progress: 'info',
  submitted: 'ok',
  late: 'danger',
  pending: 'warn',
}

function metaLine(value: StudentSummary): string {
  const classes = s.metaClasses.replace('{count}', faNumber(value.schedule.length, 0))
  const pending = s.metaPending.replace(
    '{count}',
    faNumber(value.stats.pending_assignments, 0),
  )
  return `${common.today} · ${classes} · ${pending}`
}
</script>

<template>
  <div class="role-dash role--student">
    <section class="hero">
      <p class="hero__eyebrow">{{ s.eyebrow }}</p>
      <h1 class="hero__title">{{ t.welcome }}، {{ user.full_name }}</h1>
      <p class="hero__sub">{{ s.subtitle }}</p>
      <p v-if="summary" class="hero__meta">{{ metaLine(summary) }}</p>
    </section>

    <section v-if="state === 'loading'" class="panel panel--state" aria-live="polite">
      <p class="state-text">{{ fa.common.loadingDashboard }}</p>
    </section>

    <section v-else-if="state === 'error'" class="panel panel--state" role="alert">
      <p class="state-text state-text--error">{{ errorMessage }}</p>
      <button class="quick__btn" type="button" @click="load">{{ fa.common.retry }}</button>
    </section>

    <section
      v-else-if="summary === null || summary.student === null"
      class="panel panel--state"
    >
      <p class="state-text">{{ s.noStudent }}</p>
    </section>

    <template v-else>
      <section class="stats" :aria-label="common.statsLabel">
        <article class="stat">
          <p class="stat__label">{{ s.stats.average }}</p>
          <p class="stat__value">{{ faNumber(summary.stats.average) }}</p>
          <p class="stat__note">{{ common.outOfTwenty }}</p>
        </article>
        <article class="stat">
          <p class="stat__label">{{ s.stats.pending }}</p>
          <p class="stat__value">{{ faNumber(summary.stats.pending_assignments, 0) }}</p>
        </article>
        <article class="stat">
          <p class="stat__label">{{ s.stats.attendance }}</p>
          <p class="stat__value">
            {{ faNumber(summary.stats.attendance_rate) }}<span v-if="summary.stats.attendance_rate !== null">٪</span>
          </p>
        </article>
        <article class="stat">
          <p class="stat__label">{{ s.stats.announcements }}</p>
          <p class="stat__value">{{ faNumber(summary.stats.announcements, 0) }}</p>
        </article>
      </section>

      <div class="layout">
        <div class="stack">
          <section class="panel" aria-labelledby="student-schedule">
            <div class="panel__head">
              <h2 id="student-schedule" class="panel__title">{{ s.schedule }}</h2>
              <span class="panel__hint">{{ faToday() }}</span>
            </div>
            <p v-if="summary.schedule.length === 0" class="state-text">{{ s.noSchedule }}</p>
            <div v-else class="rows">
              <div v-for="lesson in summary.schedule" :key="lesson.starts_at" class="row">
                <span class="time-chip">{{ faDigits(lesson.starts_at) }}</span>
                <div style="flex: 1">
                  <p class="row__title">{{ lesson.subject }}</p>
                  <p class="row__meta">
                    {{ common.teacher }}: {{ lesson.teacher }} · {{ lesson.room }}
                  </p>
                </div>
                <span class="badge badge--info">{{ lesson.class_name }}</span>
              </div>
            </div>
          </section>

          <section class="panel" aria-labelledby="student-assignments">
            <div class="panel__head">
              <h2 id="student-assignments" class="panel__title">{{ s.assignments }}</h2>
            </div>
            <p v-if="summary.assignments.length === 0" class="state-text">
              {{ s.noAssignments }}
            </p>
            <div v-else class="rows">
              <div
                v-for="item in summary.assignments"
                :key="item.title"
                class="row row--start"
              >
                <div style="flex: 1">
                  <p class="row__title">{{ item.title }}</p>
                  <p class="row__meta">
                    {{ item.subject }} · {{ common.due }}: {{ faDateTime(item.due_at) }}
                  </p>
                  <div class="bar" style="margin-block-start: 0.45rem">
                    <div class="bar__fill" :style="{ width: `${item.progress}%` }"></div>
                  </div>
                </div>
                <span class="badge" :class="`badge--${assignmentTone[item.status]}`">
                  {{ common.assignmentStatus[item.status] }}
                </span>
              </div>
            </div>
          </section>
        </div>

        <div class="stack">
          <section class="panel" aria-labelledby="student-progress">
            <div class="panel__head">
              <h2 id="student-progress" class="panel__title">{{ s.progress }}</h2>
            </div>
            <p v-if="summary.progress.length === 0" class="state-text">{{ s.noGrades }}</p>
            <div v-else class="bars">
              <div v-for="subject in summary.progress" :key="subject.subject">
                <div class="bar__head">
                  <span>{{ subject.subject }}</span>
                  <span>{{ faNumber(subject.percent, 0) }}٪</span>
                </div>
                <div class="bar">
                  <div class="bar__fill" :style="{ width: `${subject.percent}%` }"></div>
                </div>
              </div>
            </div>
          </section>

          <section class="panel" aria-labelledby="student-news">
            <div class="panel__head">
              <h2 id="student-news" class="panel__title">{{ s.announcements }}</h2>
            </div>
            <p v-if="summary.announcements.length === 0" class="state-text">
              {{ s.noAnnouncements }}
            </p>
            <div v-else class="rows">
              <div
                v-for="news in summary.announcements"
                :key="news.title"
                class="row row--start"
              >
                <div>
                  <p class="row__title">{{ news.title }}</p>
                  <p class="row__meta">{{ news.body }}</p>
                </div>
                <span class="time-chip">{{ faDateTime(news.published_at) }}</span>
              </div>
            </div>
          </section>
        </div>
      </div>

      <section class="quick" :aria-label="common.quickActionsLabel">
        <p class="quick__title">{{ common.quickActions }}</p>
        <button class="quick__btn" type="button">{{ s.actions.assignments }}</button>
        <button class="quick__btn" type="button">{{ s.actions.timetable }}</button>
        <button class="quick__btn" type="button">{{ s.actions.grades }}</button>
      </section>
    </template>
  </div>
</template>
