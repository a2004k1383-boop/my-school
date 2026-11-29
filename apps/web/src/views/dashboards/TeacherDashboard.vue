<script setup lang="ts">
import { computed } from 'vue'

import type { User } from '@/modules/auth/types'
import type { AttentionKind, TeacherSummary } from '@/modules/dashboard/types'
import { useDashboardSummary } from '@/modules/dashboard/useDashboardSummary'
import { fa } from '@/shared/i18n/fa'
import { faDateTime, faDigits, faNumber, faToday } from '@/shared/i18n/format'

defineProps<{ user: User }>()

const t = fa.dashboard
const tc = t.teacher
const common = t.common

const { data, state, errorMessage, load } = useDashboardSummary()

const summary = computed<TeacherSummary | null>(() => {
  const value = data.value
  return value !== null && value.role === 'teacher' ? value : null
})

const attentionTone: Record<AttentionKind, string> = {
  grades: 'danger',
  attendance: 'warn',
  assignments: 'warn',
}

function metaLine(value: TeacherSummary): string {
  const classes = tc.metaClasses.replace('{count}', faNumber(value.stats.classes_today, 0))
  const grading = tc.metaGrading.replace('{count}', faNumber(value.stats.to_grade, 0))
  return `${common.today} · ${classes} · ${grading}`
}

function attentionDetail(item: TeacherSummary['attention'][number]): string {
  if (item.kind === 'grades') {
    return tc.attentionGrades.replace('{value}', faNumber(item.value))
  }
  if (item.kind === 'attendance') {
    return tc.attentionAttendance.replace('{count}', faNumber(item.count, 0))
  }
  return tc.attentionAssignments.replace('{count}', faNumber(item.count, 0))
}
</script>

<template>
  <div class="role-dash role--teacher">
    <section class="hero">
      <p class="hero__eyebrow">{{ tc.eyebrow }}</p>
      <h1 class="hero__title">{{ t.welcome }}، {{ user.full_name }}</h1>
      <p class="hero__sub">{{ tc.subtitle }}</p>
      <p v-if="summary" class="hero__meta">{{ metaLine(summary) }}</p>
    </section>

    <section v-if="state === 'loading'" class="panel panel--state" aria-live="polite">
      <p class="state-text">{{ fa.common.loadingDashboard }}</p>
    </section>

    <section v-else-if="state === 'error'" class="panel panel--state" role="alert">
      <p class="state-text state-text--error">{{ errorMessage }}</p>
      <button class="quick__btn" type="button" @click="load">{{ fa.common.retry }}</button>
    </section>

    <template v-else-if="summary !== null">
      <section class="stats" :aria-label="common.statsLabel">
        <article class="stat">
          <p class="stat__label">{{ tc.stats.classes }}</p>
          <p class="stat__value">{{ faNumber(summary.stats.classes_today, 0) }}</p>
        </article>
        <article class="stat">
          <p class="stat__label">{{ tc.stats.students }}</p>
          <p class="stat__value">{{ faNumber(summary.stats.students, 0) }}</p>
        </article>
        <article class="stat">
          <p class="stat__label">{{ tc.stats.toGrade }}</p>
          <p class="stat__value">{{ faNumber(summary.stats.to_grade, 0) }}</p>
        </article>
        <article class="stat">
          <p class="stat__label">{{ tc.stats.attendance }}</p>
          <p class="stat__value">
            {{ faNumber(summary.stats.attendance_rate) }}<span v-if="summary.stats.attendance_rate !== null">٪</span>
          </p>
        </article>
      </section>

      <div class="layout">
        <div class="stack">
          <section class="panel" aria-labelledby="teacher-classes">
            <div class="panel__head">
              <h2 id="teacher-classes" class="panel__title">{{ tc.todayClasses }}</h2>
              <span class="panel__hint">{{ faToday() }}</span>
            </div>
            <p v-if="summary.today_classes.length === 0" class="state-text">
              {{ tc.noClasses }}
            </p>
            <div v-else class="rows">
              <div
                v-for="lesson in summary.today_classes"
                :key="lesson.starts_at"
                class="row"
              >
                <span class="time-chip">{{ faDigits(lesson.starts_at) }}</span>
                <div style="flex: 1">
                  <p class="row__title">{{ lesson.subject }}</p>
                  <p class="row__meta">
                    {{ lesson.room }} · {{ common.attendance }}:
                    {{ faNumber(lesson.present, 0) }} / {{ faNumber(lesson.total, 0) }}
                  </p>
                </div>
                <span class="badge badge--info">{{ lesson.class_name }}</span>
              </div>
            </div>
          </section>

          <section class="panel" aria-labelledby="teacher-grade">
            <div class="panel__head">
              <h2 id="teacher-grade" class="panel__title">{{ tc.toGrade }}</h2>
              <span class="panel__hint">
                {{ faNumber(summary.stats.to_grade, 0) }} {{ common.assignments }}
              </span>
            </div>
            <p v-if="summary.to_grade.length === 0" class="state-text">{{ tc.noGrading }}</p>
            <div v-else class="rows">
              <div v-for="item in summary.to_grade" :key="item.title" class="row">
                <div>
                  <p class="row__title">{{ item.title }}</p>
                  <p class="row__meta">
                    {{ item.class_name }} · {{ common.due }}: {{ faDateTime(item.due_at) }}
                  </p>
                </div>
                <span class="row__value">
                  {{ faNumber(item.count, 0) }} {{ common.assignments }}
                </span>
              </div>
            </div>
          </section>
        </div>

        <div class="stack">
          <section class="panel" aria-labelledby="teacher-attention">
            <div class="panel__head">
              <h2 id="teacher-attention" class="panel__title">{{ tc.attention }}</h2>
            </div>
            <p v-if="summary.attention.length === 0" class="state-text">
              {{ tc.noAttention }}
            </p>
            <div v-else class="rows">
              <div v-for="item in summary.attention" :key="item.name" class="row row--start">
                <div>
                  <p class="row__title">{{ item.name }}</p>
                  <p class="row__meta">{{ attentionDetail(item) }}</p>
                </div>
                <span class="badge" :class="`badge--${attentionTone[item.kind]}`">
                  {{ tc.attentionKinds[item.kind] }}
                </span>
              </div>
            </div>
          </section>

          <section class="quick" :aria-label="common.quickActionsLabel">
            <p class="quick__title">{{ common.quickActions }}</p>
            <button class="quick__btn" type="button">{{ tc.actions.rollCall }}</button>
            <button class="quick__btn" type="button">{{ tc.actions.newAssignment }}</button>
            <button class="quick__btn" type="button">{{ tc.actions.announcement }}</button>
          </section>
        </div>
      </div>
    </template>
  </div>
</template>
