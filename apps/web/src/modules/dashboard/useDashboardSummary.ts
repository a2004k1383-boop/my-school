import { onMounted, ref } from 'vue'

import { toMessage } from '@/shared/i18n/errors'
import { fetchDashboard } from './api'
import type { DashboardSummary } from './types'

export type DashboardState = 'loading' | 'ready' | 'error'

/** Fetch the signed-in user's role summary once on mount, with retry. */
export function useDashboardSummary() {
  const data = ref<DashboardSummary | null>(null)
  const state = ref<DashboardState>('loading')
  const errorMessage = ref<string | null>(null)

  async function load(): Promise<void> {
    state.value = 'loading'
    errorMessage.value = null
    try {
      data.value = await fetchDashboard()
      state.value = 'ready'
    } catch (error) {
      errorMessage.value = toMessage(error)
      state.value = 'error'
    }
  }

  onMounted(load)

  return { data, state, errorMessage, load }
}
