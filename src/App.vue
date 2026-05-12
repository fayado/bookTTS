<!-- src/App.vue -->
<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { listen } from '@tauri-apps/api/event'
import AppLayout from '@/components/AppLayout.vue'
import { useFileAssociationStore } from '@/stores/fileAssociation'

const router = useRouter()
const fileAssocStore = useFileAssociationStore()

let unlisten: (() => void) | null = null

onMounted(async () => {
  // Listen for file-opened events from Tauri (file association)
  unlisten = await listen<string[]>('file-opened', (event) => {
    const paths = event.payload
    if (paths.length > 0) {
      console.log('File association: received file paths', paths)
      // Navigate to dashboard and open upload dialog
      fileAssocStore.triggerOpen()
      if (router.currentRoute.value.path !== '/') {
        router.push('/')
      }
    }
  })
})

onUnmounted(() => {
  unlisten?.()
})
</script>

<template>
  <AppLayout>
    <router-view />
  </AppLayout>
</template>

<style>
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  background: #f5f6f8;
  color: #1f2937;
}
</style>
