<script setup lang="ts">
import { computed } from 'vue'
import { Bell, BookOpen, Megaphone, Plus, Sparkles } from 'lucide-vue-next'

import type { User } from '@/modules/auth/types'
import { fa } from '@/shared/i18n/fa'

import { teacherSentAnnouncements } from '../data'
import DashCard from './DashCard.vue'
import DashWelcome from './DashWelcome.vue'

const props = defineProps<{ user: User }>()

const t = fa.dashboard.teacher

const greeting = computed(() => t.greeting(props.user.full_name))
</script>

<template>
  <div class="dash-body">
    <DashWelcome :title="greeting" :subtitle="t.subtitle" :icon="Sparkles" />

    <DashCard :title="t.actionsTitle" :icon="Megaphone" :hint="t.actionsHint">
      <div class="actions">
        <button class="btn actions__btn" type="button">
          <Plus :size="20" aria-hidden="true" />
          {{ t.newAssignment }}
        </button>
        <button class="btn actions__btn" type="button">
          <BookOpen :size="20" aria-hidden="true" />
          {{ t.newGrade }}
        </button>
        <button class="btn actions__btn" type="button">
          <Megaphone :size="20" aria-hidden="true" />
          {{ t.newAnnouncement }}
        </button>
      </div>
    </DashCard>

    <DashCard :title="t.sentTitle" :icon="Bell">
      <ul class="list">
        <li v-for="notice in teacherSentAnnouncements" :key="notice.id">
          <span class="notice__title">{{ notice.title }}</span>
          <span class="notice__date">{{ notice.date }}</span>
        </li>
      </ul>
    </DashCard>
  </div>
</template>

<style scoped>
.dash-body {
  display: grid;
  gap: 1.15rem;
}

.actions {
  display: grid;
  gap: 0.85rem;
  grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
}

.actions__btn {
  width: 100%;
  padding: 1.15rem 1rem;
  border-radius: 16px;
  font-size: 0.95rem;
  gap: 0.6rem;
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

.notice__title {
  font-size: 0.88rem;
  line-height: 1.6;
}

.notice__date {
  flex: none;
  color: var(--color-muted);
  font-size: 0.75rem;
}
</style>
