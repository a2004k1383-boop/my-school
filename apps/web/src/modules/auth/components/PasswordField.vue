<script setup lang="ts">
import { Eye, EyeOff } from 'lucide-vue-next'
import { computed, ref } from 'vue'

import { fa } from '@/shared/i18n/fa'

const props = defineProps<{
  id: string
  label: string
  modelValue: string
  error?: string
  autocomplete?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const visible = ref(false)
const inputType = computed(() => (visible.value ? 'text' : 'password'))
const describedBy = computed(() => (props.error ? `${props.id}-error` : undefined))
const toggleLabel = computed(() =>
  visible.value ? fa.auth.actions.hidePassword : fa.auth.actions.showPassword,
)

function onInput(event: Event): void {
  emit('update:modelValue', (event.target as HTMLInputElement).value)
}
</script>

<template>
  <div class="field">
    <label class="field__label" :for="id">{{ label }}</label>
    <div class="field__row">
      <input
        :id="id"
        class="field__input"
        :class="{ 'field__input--invalid': error }"
        :type="inputType"
        :value="modelValue"
        :autocomplete="autocomplete"
        :aria-invalid="error ? 'true' : undefined"
        :aria-describedby="describedBy"
        @input="onInput"
      />
      <button
        type="button"
        class="field__toggle"
        :aria-label="toggleLabel"
        :aria-pressed="visible"
        @click="visible = !visible"
      >
        <EyeOff v-if="visible" :size="18" :stroke-width="1.9" />
        <Eye v-else :size="18" :stroke-width="1.9" />
      </button>
    </div>
    <p v-if="error" :id="`${id}-error`" class="field__error">{{ error }}</p>
  </div>
</template>

<style scoped>
.field {
  display: grid;
  gap: 0.4rem;
}

.field__label {
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--color-ink);
}

.field__row {
  display: flex;
  gap: 0.45rem;
}

.field__input {
  flex: 1;
  min-width: 0;
  padding: 0.82rem 1rem;
  border: 1px solid #e2dacb;
  border-radius: 12px;
  font: inherit;
  color: var(--color-ink);
  background: #fbfaf7;
  transition:
    border-color 0.16s ease,
    box-shadow 0.16s ease,
    background 0.16s ease;
}

.field__input:hover {
  border-color: #d3c7b2;
}

.field__input:focus {
  outline: none;
  border-color: var(--color-primary);
  background: #fff;
  box-shadow:
    0 0 0 1px var(--color-primary),
    0 0 0 4px rgba(31, 107, 91, 0.14);
}

.field__input--invalid {
  border-color: var(--color-danger);
  background: var(--color-danger-soft);
}

.field__input--invalid:focus {
  border-color: var(--color-danger);
  box-shadow:
    0 0 0 1px var(--color-danger),
    0 0 0 4px rgba(180, 85, 76, 0.14);
}

.field__toggle {
  display: inline-grid;
  place-items: center;
  min-width: 2.95rem;
  border: 1px solid #e2dacb;
  border-radius: 12px;
  background: #fbfaf7;
  color: #7b8493;
  line-height: 1;
  cursor: pointer;
  transition:
    background 0.16s ease,
    border-color 0.16s ease,
    color 0.16s ease;
}

.field__toggle:hover {
  background: var(--color-primary-soft);
  border-color: #c3d8d0;
  color: var(--color-primary);
}

.field__error {
  color: var(--color-danger);
  font-size: 0.78rem;
  line-height: 1.6;
}
</style>
