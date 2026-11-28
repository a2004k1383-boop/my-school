<script setup lang="ts">
import { ArrowLeft } from 'lucide-vue-next'

import { fa } from '@/shared/i18n/fa'

defineProps<{
  label: string
  loading?: boolean
}>()
</script>

<template>
  <button class="btn btn--submit" type="submit" :disabled="loading" :aria-busy="loading ? 'true' : undefined">
    <span v-if="loading" class="spinner" aria-hidden="true" />
    <span>{{ loading ? fa.common.loading : label }}</span>
    <ArrowLeft v-if="!loading" :size="18" :stroke-width="2.2" aria-hidden="true" />
  </button>
</template>

<style scoped>
.btn--submit {
  margin-block-start: 0.15rem;
  padding-block: 0.95rem;
  border-radius: 12px;
  font-size: 1rem;
  letter-spacing: 0.02em;
}

.btn--submit svg {
  transition: transform 0.16s ease;
}

.btn--submit:hover:not(:disabled) svg {
  transform: translateX(-3px);
}
</style>
