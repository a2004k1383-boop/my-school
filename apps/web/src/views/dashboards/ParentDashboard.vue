<script setup lang="ts">
import { computed } from 'vue'

import type { User } from '@/modules/auth/types'
import type {
  AssignmentStatus,
  GradeStatus,
  ParentSummary,
} from '@/modules/dashboard/types'
import { useDashboardSummary } from '@/modules/dashboard/useDashboardSummary'
import { fa } from '@/shared/i18n/fa'
import { faDateTime, faDigits, faNumber } from '@/shared/i18n/format'

defineProps<{ user: User }>()

const t = fa.dashboard
const p = t.parent
const common = t.common

const { data, state, errorMessage, load } = useDashboardSummary()

const summary = computed<ParentSummary | null>(() => {
  const value = data.value
  return value !== null && value.role === 'parent' ? value : null
})

const gradeTone: Record<GradeStatus, string> = {
  excellent: 'ok',
  good: 'info',
  needs_review: 'warn',
}

const assignmentTone: Record<AssignmentStatus, string> = {
  not_started: 'warn',
  in_progress: 'info',
  submitted: 'ok',
  late: 'danger',
  pending: 'warn',
}
</script>

<template>
  <div class="role-dash role--parent">
    <section class="hero">
      <p class="hero__eyebrow">{{ p.eyebrow }}</p>
      <h1 class="hero__title">{{ t.welcome }}، {{ user.full_name }}</h1>
      <p class="hero__sub">{{ p.subtitle }}</p>
      <p v-if="summary?.child" class="hero__meta">
        {{ p.child }}: {{ summary.child.full_name }} · {{ summary.child.class_name }}
      </p>
    </section>

    <section v-if="state === 'loading'" class="panel panel--state" aria-live="polite">
      <p class="state-text">{{ fa.common.loadingDashboard }}</p>
    </section>

    <section v-else-if="state === 'error'" class="panel panel--state" role="alert">
      <p class="state-text state-text--error">{{ errorMessage }}</p>
      <button class="quick__btn" type="button" @click="load">{{ fa.common.retry }}</button>
    </section>

    <section
      v-else-if="summary === null || summary.child === null"
      class="panel panel--state"
    >
      <p class="state-text">{{ p.noChild }}</p>
    </section>

    <template v-else>
      <section class="stats" :aria-label="common.statsLabel">
        <article class="stat">
          <p class="stat__label">{{ p.stats.average }}</p>
          <p class="stat__value">{{ faNumber(summary.stats.average) }}</p>
          <p class="stat__note">{{ common.outOfTwenty }}</p>
        </article>
        <article class="stat">
          <p class="stat__label">{{ p.stats.attendance }}</p>
          <p class="stat__value">
            {{ faNumber(summary.stats.attendance_rate) }}<span v-if="summary.stats.attendance_rate !== null">٪</span>
          </p>
        </article>
        <article class="stat">
          <p class="stat__label">{{ p.stats.missing }}</p>
          <p class="stat__value">{{ faNumber(summary.stats.missing_assignments, 0) }}</p>
          <p class="stat__note">{{ t.badges.pending }}</p>
        </article>
        <article class="stat">
          <p class="stat__label">{{ p.stats.upcomingCount }}</p>
          <p class="stat__value">{{ faNumber(summary.stats.upcoming_assignments, 0) }}</p>
        </article>
      </section>

      <div class="layout">
        <div class="stack">
          <section class="panel" aria-labelledby="parent-grades">
            <div class="panel__head">
              <h2 id="parent-grades" class="panel__title">{{ p.recentGrades }}</h2>
            </div>
            <p v-if="summary.grades.length === 0" class="state-text">{{ p.noGrades }}</p>
            <table v-else class="grades">
              <thead>
                <tr>
                  <th scope="col">{{ common.subject }}</th>
                  <th scope="col">{{ common.score }}</th>
                  <th scope="col">{{ common.status }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="grade in summary.grades" :key="`${grade.subject}-${grade.recorded_at}`">
                  <td>{{ grade.subject }}</td>
                  <td>{{ faNumber(grade.score) }}</td>
                  <td>
                    <span class="badge" :class="`badge--${gradeTone[grade.status]}`">
                      {{ common.gradesStatus[grade.status] }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </section>

          <section class="panel" aria-labelledby="parent-upcoming">
            <div class="panel__head">
              <h2 id="parent-upcoming" class="panel__title">{{ p.upcoming }}</h2>
            </div>
            <p v-if="summary.upcoming.length === 0" class="state-text">{{ p.noUpcoming }}</p>
            <div v-else class="rows">
              <div v-for="item in summary.upcoming" :key="item.title" class="row">
                <div>
                  <p class="row__title">{{ item.title }}</p>
                  <p class="row__meta">
                    {{ item.subject }} · {{ common.due }}: {{ faDateTime(item.due_at) }}
                  </p>
                </div>
                <span class="badge" :class="`badge--${assignmentTone[item.status]}`">
                  {{ common.assignmentStatus[item.status] }}
                </span>
              </div>
            </div>
          </section>
        </div>

        <div class="stack">
          <section class="panel" aria-labelledby="parent-overview">
            <div class="panel__head">
              <h2 id="parent-overview" class="panel__title">{{ p.overview }}</h2>
            </div>
            <div class="rows">
              <div class="row">
                <span class="row__meta">{{ p.child }}</span>
                <span class="row__value">{{ summary.child.full_name }}</span>
              </div>
              <div class="row">
                <span class="row__meta">{{ common.classLabel }}</span>
                <span class="row__value">{{ summary.child.class_name }}</span>
              </div>
              <div class="row">
                <span class="row__meta">{{ p.gradeLevel }}</span>
                <span class="row__value">{{ faDigits(summary.child.grade_level) }}</span>
              </div>
              <div class="row">
                <span class="row__meta">{{ common.average }}</span>
                <span class="row__value">{{ faNumber(summary.stats.average) }}</span>
              </div>
            </div>
          </section>

          <section class="panel" aria-labelledby="parent-news">
            <div class="panel__head">
              <h2 id="parent-news" class="panel__title">{{ p.announcements }}</h2>
            </div>
            <p v-if="summary.announcements.length === 0" class="state-text">
              {{ p.noAnnouncements }}
            </p>
            <div v-else class="rows">
              <div v-for="news in summary.announcements" :key="news.title" class="row row--start">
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
        <button class="quick__btn" type="button">{{ p.actions.report }}</button>
        <button class="quick__btn" type="button">{{ p.actions.followUp }}</button>
        <button class="quick__btn" type="button">{{ p.actions.talk }}</button>
      </section>
    </template>
  </div>
</template>
