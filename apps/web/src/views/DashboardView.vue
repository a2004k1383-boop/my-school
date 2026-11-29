<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/modules/auth/store'
import { fa } from '@/shared/i18n/fa'
import ParentDashboard from './dashboards/ParentDashboard.vue'
import StudentDashboard from './dashboards/StudentDashboard.vue'
import TeacherDashboard from './dashboards/TeacherDashboard.vue'
import './dashboards/dashboard.css'

const auth = useAuthStore()
const router = useRouter()

const user = computed(() => auth.user)
const roleLabel = computed(() => (user.value ? fa.roles[user.value.role] : ''))
const roleView = computed(() => {
  switch (user.value?.role) {
    case 'parent':
      return ParentDashboard
    case 'teacher':
      return TeacherDashboard
    default:
      return StudentDashboard
  }
})

async function onLogout(): Promise<void> {
  await auth.logout()
  await router.push({ name: 'login' })
}
</script>

<template>
  <div class="dash" :class="user ? `role--${user.role}` : ''">
    <header class="topbar">
      <p class="topbar__brand">
        <span class="topbar__mark">م</span>
        {{ fa.app.name }}
      </p>
      <div class="topbar__actions">
        <span v-if="user" class="role-chip">{{ roleLabel }}</span>
        <button class="btn btn--ghost" type="button" @click="onLogout">
          {{ fa.dashboard.logout }}
        </button>
      </div>
    </header>

    <main v-if="user" id="main">
      <component :is="roleView" :user="user" />
    </main>
  </div>
</template>
