<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { GraduationCap, LogOut } from 'lucide-vue-next'

import { useAuthStore } from '@/modules/auth/store'
import { fa } from '@/shared/i18n/fa'

import ParentDashboard from './ParentDashboard.vue'
import StudentDashboard from './StudentDashboard.vue'
import TeacherDashboard from './TeacherDashboard.vue'

const auth = useAuthStore()
const router = useRouter()

const dashboards = {
  parent: ParentDashboard,
  student: StudentDashboard,
  teacher: TeacherDashboard,
}

const user = computed(() => auth.user)
const roleLabel = computed(() => (user.value ? fa.roles[user.value.role] : ''))
const initials = computed(() => user.value?.full_name.trim().charAt(0) ?? '')
const activeDashboard = computed(() => (user.value ? dashboards[user.value.role] : null))

async function onLogout(): Promise<void> {
  await auth.logout()
  await router.push({ name: 'login' })
}
</script>

<template>
  <div class="dash">
    <header class="dash__header">
      <div class="dash__brand">
        <span class="dash__logo" aria-hidden="true">
          <GraduationCap :size="21" />
        </span>
        <span class="dash__brand-text">
          <strong>{{ fa.app.name }}</strong>
          <small>{{ roleLabel }}</small>
        </span>
      </div>

      <div v-if="user" class="dash__user">
        <span class="dash__avatar" aria-hidden="true">{{ initials }}</span>
        <span class="dash__user-name">{{ user.full_name }}</span>
      </div>

      <button class="btn btn--ghost dash__logout" type="button" @click="onLogout">
        <LogOut :size="16" aria-hidden="true" />
        {{ fa.dashboard.logout }}
      </button>
    </header>

    <main id="main" class="dash__main">
      <component :is="activeDashboard" v-if="activeDashboard && user" :user="user" />
      <p v-else class="dash__empty">{{ fa.common.loading }}</p>
    </main>
  </div>
</template>

<style scoped>
.dash {
  min-height: 100vh;
  display: grid;
  align-content: start;
  background: var(--color-bg);
}

.dash__header {
  position: sticky;
  inset-block-start: 0;
  z-index: 5;
  display: flex;
  align-items: center;
  gap: 0.9rem;
  padding: 0.85rem clamp(1rem, 4vw, 2.5rem);
  border-block-end: 1px solid var(--color-border);
  background: rgba(255, 255, 255, 0.88);
  backdrop-filter: blur(10px);
}

.dash__brand {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.dash__logo {
  display: grid;
  place-items: center;
  width: 2.3rem;
  height: 2.3rem;
  border-radius: 12px;
  background: var(--color-primary);
  color: #fff;
}

.dash__brand-text {
  display: grid;
  line-height: 1.35;
}

.dash__brand-text strong {
  font-size: 0.98rem;
  font-weight: 800;
}

.dash__brand-text small {
  color: var(--color-muted);
  font-size: 0.72rem;
}

.dash__user {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-inline-start: auto;
  min-width: 0;
}

.dash__avatar {
  display: grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  flex: none;
  border-radius: 50%;
  background: var(--color-primary-soft);
  color: var(--color-primary-strong);
  font-size: 0.85rem;
  font-weight: 700;
}

.dash__user-name {
  overflow: hidden;
  font-size: 0.88rem;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dash__logout {
  flex: none;
  width: auto;
  padding: 0.45rem 0.85rem;
  font-size: 0.85rem;
  font-weight: 600;
}

.dash__main {
  display: grid;
  gap: 1.15rem;
  padding: clamp(1.1rem, 3vw, 2rem) clamp(1rem, 4vw, 2.5rem);
}

.dash__empty {
  color: var(--color-muted);
}

@media (max-width: 30rem) {
  .dash__user-name {
    display: none;
  }
}
</style>
