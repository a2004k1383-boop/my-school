import { createPinia } from 'pinia'
import { createApp } from 'vue'

import '@fontsource-variable/vazirmatn/index.css'

import App from './App.vue'
import router from './router'
import '@/shared/styles/base.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
