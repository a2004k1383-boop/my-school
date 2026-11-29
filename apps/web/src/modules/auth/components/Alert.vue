<script setup lang="ts">
withDefaults(
  defineProps<{
    message: string
    tone?: 'error' | 'success'
  }>(),
  { tone: 'error' },
)
</script>

<template>
  <p
    class="alert"
    :class="`alert--${tone}`"
    :role="tone === 'error' ? 'alert' : 'status'"
    aria-live="polite"
  >
    {{ message }}
  </p>
</template>

<style scoped>
.alert {
  padding: 0.7rem 0.9rem;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  font-size: 0.88rem;
  font-weight: 500;
}

.alert--error {
  color: var(--color-danger);
  background: var(--color-danger-soft);
  border-color: rgba(217, 45, 32, 0.18);
}

.alert--success {
  color: var(--color-success);
  background: var(--color-success-soft);
  border-color: rgba(14, 159, 110, 0.2);
}
</style>
