<script setup lang="ts">
import { nextTick, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { ApiError } from '@/shared/api/http'
import { toMessage } from '@/shared/i18n/errors'
import { fa } from '@/shared/i18n/fa'

import Alert from '../components/Alert.vue'
import AuthLayout from '../components/AuthLayout.vue'
import FormField from '../components/FormField.vue'
import PasswordField from '../components/PasswordField.vue'
import SubmitButton from '../components/SubmitButton.vue'
import { useAuthStore } from '../store'
import { issuesToFields, loginSchema } from '../validation'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const values = reactive({ email: '', password: '', remember: false })
const errors = ref<Record<string, string>>({})
const formError = ref('')
const loading = ref(false)
const successMessage = ref(route.query.registered === '1' ? fa.auth.success.registered : '')

async function focusFirstInvalid(): Promise<void> {
  await nextTick()
  const element = document.querySelector<HTMLElement>('[aria-invalid="true"]')
  element?.focus()
}

async function onSubmit(): Promise<void> {
  errors.value = {}
  formError.value = ''
  successMessage.value = ''

  const parsed = loginSchema.safeParse({ email: values.email, password: values.password })
  if (!parsed.success) {
    errors.value = issuesToFields(parsed.error)
    await focusFirstInvalid()
    return
  }

  loading.value = true
  try {
    await auth.login(parsed.data.email, parsed.data.password, values.remember)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/dashboard'
    await router.push(redirect)
  } catch (error) {
    if (error instanceof ApiError && Object.keys(error.fields).length > 0) {
      errors.value = error.fields
      await focusFirstInvalid()
    } else {
      formError.value = toMessage(error)
    }
    values.password = ''
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthLayout :title="fa.auth.login.title" :subtitle="fa.auth.login.subtitle">
    <form class="form" novalidate @submit.prevent="onSubmit">
      <Alert v-if="successMessage" :message="successMessage" tone="success" />
      <Alert v-if="formError" :message="formError" />

      <FormField
        id="email"
        v-model="values.email"
        :label="fa.auth.fields.email"
        type="email"
        autocomplete="email"
        placeholder="name@example.com"
        :error="errors.email"
      />
      <PasswordField
        id="password"
        v-model="values.password"
        :label="fa.auth.fields.password"
        autocomplete="current-password"
        :error="errors.password"
      />

      <label class="checkbox">
        <input v-model="values.remember" type="checkbox" name="remember" />
        <span>{{ fa.auth.fields.rememberMe }}</span>
      </label>

      <SubmitButton :label="fa.auth.login.submit" :loading="loading" />

      <p class="switch">
        {{ fa.auth.login.noAccount }}
        <RouterLink to="/register">{{ fa.auth.login.createAccount }}</RouterLink>
      </p>
    </form>
  </AuthLayout>
</template>

<style scoped>
.form {
  display: grid;
  gap: 1rem;
  margin-block-start: 1.6rem;
}

.checkbox {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  width: fit-content;
  margin-block: 0.15rem 0.35rem;
  font-size: 0.88rem;
  color: #46505f;
  cursor: pointer;
  user-select: none;
}

.checkbox input {
  appearance: none;
  -webkit-appearance: none;
  flex: none;
  width: 1.15rem;
  height: 1.15rem;
  margin: 0;
  border: 1.5px solid #d2c8b6;
  border-radius: 6px;
  background: #fff;
  cursor: pointer;
  transition:
    background 0.16s ease,
    border-color 0.16s ease,
    box-shadow 0.16s ease;
}

.checkbox input:hover {
  border-color: #bfae92;
}

.checkbox input:checked {
  border-color: var(--color-primary);
  background: var(--color-primary)
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='%23fff' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3.5 8.4 6.4 11.3 12.5 5'/%3E%3C/svg%3E")
    center / 82% no-repeat;
  box-shadow: 0 4px 10px -6px rgba(31, 107, 91, 0.7);
}

.checkbox:hover span {
  color: var(--color-ink);
}

.switch {
  margin-block-start: 0.4rem;
  padding-block-start: 1.25rem;
  border-block-start: 1px solid #eee7da;
  text-align: center;
  font-size: 0.89rem;
  color: var(--color-muted);
}

.switch a {
  margin-inline-start: 0.25rem;
  font-weight: 700;
  text-decoration: none;
  color: var(--color-primary-strong);
  border-block-end: 1px solid rgba(31, 107, 91, 0.35);
  padding-block-end: 1px;
  transition:
    border-color 0.16s ease,
    color 0.16s ease;
}

.switch a:hover {
  color: var(--color-primary);
  border-block-end-color: var(--color-primary);
}
</style>
