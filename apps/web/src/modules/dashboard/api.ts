import { apiFetch } from '@/shared/api/http'
import type { DashboardSummary } from './types'

export function fetchDashboard(): Promise<DashboardSummary> {
  return apiFetch<DashboardSummary>('/dashboard')
}
