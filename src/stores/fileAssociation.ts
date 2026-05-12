import { defineStore } from 'pinia'
import { ref } from 'vue'

/**
 * Manages file association state.
 * When a .txt file is opened via OS file association, the Tauri backend
 * emits a `file-opened` event. The App.vue component listens for this event
 * and sets `pendingOpen` to true, which triggers the upload dialog.
 */
export const useFileAssociationStore = defineStore('fileAssociation', () => {
  /** Set to true when a file is opened via OS file association */
  const pendingOpen = ref(false)

  function triggerOpen() {
    pendingOpen.value = true
  }

  function consume() {
    pendingOpen.value = false
  }

  return { pendingOpen, triggerOpen, consume }
})
