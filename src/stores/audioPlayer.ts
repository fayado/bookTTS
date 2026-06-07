import { defineStore } from 'pinia'
import { ref } from 'vue'
import { API_BASE } from '@/api/client'

export const useAudioPlayerStore = defineStore('audioPlayer', () => {
  const playingChapterId = ref<number | null>(null)
  let audioEl: HTMLAudioElement | null = null
  let activeChapterId: number | null = null

  function play(chapterId: number) {
    if (playingChapterId.value === chapterId && audioEl) {
      if (audioEl.paused) {
        audioEl.play() // Resume
      } else {
        audioEl.pause() // Pause
      }
      return
    }
    stop()
    activeChapterId = chapterId
    playingChapterId.value = chapterId
    const url = `${API_BASE}/chapters/${chapterId}/audio`
    audioEl = new Audio(url)
    audioEl.addEventListener('play', () => {
      if (activeChapterId === chapterId) playingChapterId.value = chapterId
    })
    audioEl.addEventListener('pause', () => {
      // Only clear if it's the same track and it ended (not manual pause)
      if (activeChapterId === chapterId && audioEl?.ended) {
        playingChapterId.value = null
      }
    })
    audioEl.addEventListener('ended', () => {
      if (activeChapterId === chapterId) {
        playingChapterId.value = null
        activeChapterId = null
      }
    })
    audioEl.play().catch(() => {
      if (activeChapterId === chapterId) {
        playingChapterId.value = null
        activeChapterId = null
      }
    })
  }

  function stop() {
    if (audioEl) {
      const el = audioEl
      audioEl = null
      activeChapterId = null
      el.pause()
      el.removeAttribute('src')
      el.load()
    }
    playingChapterId.value = null
  }

  return { playingChapterId, play, stop }
})
