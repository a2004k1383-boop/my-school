<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  id: string
  label: string
  modelValue: string
  type?: string
  error?: string
  autocomplete?: string
  placeholder?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const describedBy = computed(() => (props.error ? `${props.id}-error` : undefined))

function onInput(event: Event): void {
  emit('update:modelValue', (event.target as HTMLInputElement).value)
}
</script>

<template>
  <div class="field">
    <label class="field__label" :for="id">{{ label }}</label>
    <input
      :id="id"
      class="field__input"
      :class="{ 'field__input--invalid': error }"
      :type="type ?? 'text'"
      :value="modelValue"
      :autocomplete="autocomplete"
      :placeholder="placeholder"
      :aria-invalid="error ? 'true' : undefined"
      :aria-describedby="describedBy"
      @input="onInput"
    />
    <p v-if="error" :id="`${id}-error`" class="field__error">{{ error }}</p>
  </div>
</template>

<style scoped>
.field {
  display: grid;
  gap: 0.42rem;
}

.field__label {
  font-size: 0.85rem;
  font-weight: 600;
  letter-spacing: 0.01em;
  color: #46505f;
}

.field__input {
  width: 100%;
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

.field__input::placeholder {
  color: #a3a9b3;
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

.field__error {
  color: var(--color-danger);
  font-size: 0.78rem;
  line-height: 1.65;
}
</style>
