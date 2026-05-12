import client, { API_BASE } from './client'

export interface TTSJob {
  id: number
  book_id: number
  status: string
  selected_chapter_ids: number[]
  total_chapters: number
  completed_chapters: number
  total_segments: number
  completed_segments: number
  current_chapter_id: number | null
  error_message: string | null
  started_at: string | null
  finished_at: string | null
}

export interface JobListItem {
  job: TTSJob
  book: { id: number; title: string }
}

export async function createJob(bookId: number, chapterIds?: number[]): Promise<{ job_id: number; status: string }> {
  const { data } = await client.post(`/books/${bookId}/jobs`, { chapter_ids: chapterIds })
  return data
}

export async function getJob(jobId: number): Promise<TTSJob> {
  const { data } = await client.get(`/jobs/${jobId}`)
  return data
}

export async function listJobs(): Promise<JobListItem[]> {
  const { data } = await client.get('/jobs')
  return data
}

export async function cancelJob(jobId: number): Promise<void> {
  await client.post(`/jobs/${jobId}/cancel`)
}

export async function deleteJob(jobId: number): Promise<void> {
  await client.delete(`/jobs/${jobId}`)
}

export function createJobEventSource(jobId: number): EventSource {
  return new EventSource(`${API_BASE}/jobs/${jobId}/events`)
}

export async function getChapterAudioUrl(chapterId: number): Promise<string> {
  return `${API_BASE}/chapters/${chapterId}/audio`
}

export async function getBookDownloadUrl(bookId: number): Promise<string> {
  return `${API_BASE}/books/${bookId}/download`
}
