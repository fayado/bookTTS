import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '@/api/settings'
import type { AppSettings } from '@/api/settings'

export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<AppSettings | null>(null)
  const loading = ref(false)

  async function fetchSettings() {
    loading.value = true
    try {
      settings.value = await api.getSettings()
    } finally {
      loading.value = false
    }
  }

  async function saveSettings(payload: Partial<AppSettings>) {
    settings.value = await api.updateSettings(payload)
  }

  return { settings, loading, fetchSettings, saveSettings }
})
