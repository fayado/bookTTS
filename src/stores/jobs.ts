import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '@/api/jobs'
import type { TTSJob, JobListItem } from '@/api/jobs'

export const useJobsStore = defineStore('jobs', () => {
  const jobs = ref<JobListItem[]>([])
  const currentJob = ref<TTSJob | null>(null)
  const loading = ref(false)
  let eventSource: EventSource | null = null

  async function fetchJobs() {
    loading.value = true
    try {
      jobs.value = await api.listJobs()
    } finally {
      loading.value = false
    }
  }

  async function fetchJob(jobId: number) {
    loading.value = true
    try {
      currentJob.value = await api.getJob(jobId)
    } finally {
      loading.value = false
    }
  }

  async function startJob(bookId: number, chapterIds?: number[]) {
    const result = await api.createJob(bookId, chapterIds)
    await fetchJobs()
    return result.job_id
  }

  function subscribeJobEvents(
    jobId: number,
    onUpdate: (data: TTSJob) => void,
    onDone: () => void,
  ) {
    closeJobEvents()
    eventSource = api.createJobEventSource(jobId)
    eventSource.addEventListener('progress', async (event) => {
      const data = JSON.parse((event as MessageEvent).data) as TTSJob
      currentJob.value = data
      onUpdate(data)
      if (['completed', 'failed', 'canceled'].includes(data.status)) {
        closeJobEvents()
        onDone()
        // Send system notification for terminal states
        try {
          const { sendNotification } = await import('@tauri-apps/plugin-notification')
          if (data.status === 'completed') {
            sendNotification({ title: 'BookTTS_XM', body: 'TTS 任务已完成' })
          } else if (data.status === 'failed') {
            sendNotification({ title: 'BookTTS_XM', body: 'TTS 任务失败' })
          }
        } catch {
          // Not in Tauri environment, skip notification
        }
      }
    })
    eventSource.addEventListener('error', () => {
      closeJobEvents()
      onDone()
    })
  }

  function closeJobEvents() {
    if (eventSource) {
      eventSource.close()
      eventSource = null
    }
  }

  async function cancelJob(jobId: number) {
    await api.cancelJob(jobId)
    if (currentJob.value?.id === jobId) {
      await fetchJob(jobId)
    }
  }

  async function removeJob(jobId: number) {
    await api.deleteJob(jobId)
    jobs.value = jobs.value.filter((j) => j.job.id !== jobId)
  }

  return {
    jobs,
    currentJob,
    loading,
    fetchJobs,
    fetchJob,
    startJob,
    subscribeJobEvents,
    closeJobEvents,
    cancelJob,
    removeJob,
  }
})
