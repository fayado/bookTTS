import { defineStore } from 'pinia'
import { ref } from 'vue'
import { API_BASE } from '@/api/client'

export const useAudioPlayerStore = defineStore('audioPlayer', () => {
  const playingChapterId = ref<number | null>(null)
  let audioEl: HTMLAudioElement | null = null

  function play(chapterId: number) {
    if (playingChapterId.value === chapterId) {
      stop()
      return
    }
    stop()
    playingChapterId.value = chapterId
    const url = `${API_BASE}/chapters/${chapterId}/audio`
    audioEl = new Audio(url)
    audioEl.addEventListener('ended', () => { playingChapterId.value = null })
    audioEl.addEventListener('error', () => { playingChapterId.value = null })
    audioEl.play()
  }

  function stop() {
    if (audioEl) {
      audioEl.pause()
      audioEl.src = ''
      audioEl = null
    }
    playingChapterId.value = null
  }

  return { playingChapterId, play, stop }
})
