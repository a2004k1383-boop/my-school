<script setup lang="ts">
import { computed, ref } from 'vue'
import { Bell, ClipboardList, Sparkles, Trophy } from 'lucide-vue-next'

import type { User } from '@/modules/auth/types'
import { fa } from '@/shared/i18n/fa'

import {
  parentAnnouncements,
  parentAssignments,
  parentChild,
  parentGrades,
} from '../data'
import DashCard from './DashCard.vue'
import DashWelcome from './DashWelcome.vue'

const props = defineProps<{ user: User }>()

const t = fa.dashboard.parent

const greeting = computed(() => t.greeting(props.user.full_name))
const assignments = ref(parentAssignments.map((item) => ({ ...item })))
const unreadCount = parentAnnouncements.filter((item) => item.unread).length
const unreadLabel = computed(() => `${unreadCount.toLocaleString('fa-IR')} ${t.unread}`)
const average = computed(() => {
  const total = parentGrades.reduce((sum, grade) => sum + grade.score, 0)
  return (total / parentGrades.length).toLocaleString('fa-IR', { maximumFractionDigits: 2 })
})
</script>

<template>
  <div class="dash-body">
    <DashWelcome :title="greeting" :subtitle="t.subtitle" :icon="Sparkles">
      <template #meta>
        <span class="chip">{{ t.child }}: <strong>{{ parentChild.name }}</strong></span>
        <span class="chip">{{ t.className }}: <strong>{{ parentChild.grade }}</strong></span>
      </template>
    </DashWelcome>

    <div class="dash-grid">
      <DashCard :title="t.homeworkTitle" :icon="ClipboardList" :hint="t.homeworkHint">
        <ul class="list">
          <li v-for="item in assignments" :key="item.id">
            <label class="todo">
              <input v-model="item.done" type="checkbox" />
              <span>
                <span class="todo__title" :class="{ 'todo__title--done': item.done }">
                  {{ item.title }}
                </span>
                <span class="todo__meta">{{ item.subject }} · {{ item.due }}</span>
              </span>
            </label>
          </li>
        </ul>
      </DashCard>

      <DashCard
        :title="t.gradesTitle"
        :icon="Trophy"
        :badge="`${t.average}: ${average}`"
        badge-tone="neutral"
      >
        <ul class="list">
          <li v-for="grade in parentGrades" :key="grade.id">
            <span>{{ grade.subject }}</span>
            <span class="score">{{ grade.score.toLocaleString('fa-IR') }}</span>
          </li>
        </ul>
      </DashCard>

      <DashCard
        :title="t.announcementsTitle"
        :icon="Bell"
        :badge="unreadCount > 0 ? unreadLabel : t.allRead"
        :badge-tone="unreadCount > 0 ? 'danger' : 'neutral'"
      >
        <ul class="list">
          <li v-for="notice in parentAnnouncements" :key="notice.id">
            <span class="notice">
              <span
                class="notice__dot"
                :class="{ 'notice__dot--unread': notice.unread }"
                aria-hidden="true"
              />
              <span>
                <span class="notice__title">{{ notice.title }}</span>
                <span class="notice__meta">{{ notice.date }}</span>
              </span>
            </span>
          </li>
        </ul>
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

.todo {
  display: flex;
  align-items: flex-start;
  gap: 0.65rem;
  width: 100%;
  cursor: pointer;
}

.todo input {
  width: 1.1rem;
  height: 1.1rem;
  margin-block-start: 0.3rem;
  flex: none;
  accent-color: var(--color-primary);
  cursor: pointer;
}

.todo__title {
  display: block;
  font-size: 0.9rem;
  line-height: 1.6;
}

.todo__title--done {
  color: var(--color-muted);
  text-decoration: line-through;
}

.todo__meta,
.notice__meta {
  display: block;
  margin-block-start: 0.15rem;
  color: var(--color-muted);
  font-size: 0.75rem;
}

.score {
  min-width: 2.7rem;
  padding: 0.12rem 0.55rem;
  border-radius: 999px;
  background: var(--color-primary-soft);
  color: var(--color-primary-strong);
  font-size: 0.85rem;
  font-weight: 700;
  text-align: center;
  font-variant-numeric: tabular-nums;
}

.notice {
  display: flex;
  align-items: flex-start;
  gap: 0.55rem;
}

.notice__title {
  display: block;
  font-size: 0.88rem;
  line-height: 1.6;
}

.notice__dot {
  width: 0.5rem;
  height: 0.5rem;
  margin-block-start: 0.55rem;
  flex: none;
  border-radius: 50%;
  background: var(--color-border);
}

.notice__dot--unread {
  background: var(--color-danger);
}
</style>
