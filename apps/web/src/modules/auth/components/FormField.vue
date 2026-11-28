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
  gap: 0.4rem;
}

.field__label {
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--color-ink);
}

.field__input {
  width: 100%;
  padding: 0.78rem 0.95rem;
  border: 1px solid var(--color-border);
  border-radius: 10px;
  font: inherit;
  color: var(--color-ink);
  background: #fdfcf9;
  transition:
    border-color 0.15s ease,
    box-shadow 0.15s ease,
    background 0.15s ease;
}

.field__input::placeholder {
  color: #98a1ad;
}

.field__input:hover {
  border-color: #d6cbb9;
}

.field__input:focus {
  outline: none;
  border-color: var(--color-primary);
  background: #fff;
  box-shadow:
    0 0 0 1px var(--color-primary),
    0 0 0 4px rgba(31, 107, 91, 0.16);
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
  line-height: 1.6;
}
</style>
