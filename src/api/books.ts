import client from './client'

export interface BookSummary {
  id: number
  title: string
  status: string
  chapter_count: number
  created_at: string
}

export interface Chapter {
  id: number
  position: number
  title: string
  content: string
  char_count: number
  excluded: boolean
  needs_review: boolean
  split_confidence: number | null
  has_audio: boolean
}

export interface NarratorProfile {
  voice_mode: string
  reference_text: string
  instruct_text: string
  reference_audio_path: string | null
}

export interface BookDetail {
  id: number
  title: string
  status: string
  chapters: Chapter[]
  narrator: NarratorProfile | null
}

export async function listBooks(): Promise<BookSummary[]> {
  const { data } = await client.get('/books')
  return data
}

export async function getBook(bookId: number): Promise<BookDetail> {
  const { data } = await client.get(`/books/${bookId}`)
  return data
}

export async function createBook(title: string, file: File, referenceAudio?: File, referenceText?: string): Promise<{ book_id: number }> {
  const form = new FormData()
  form.append('title', title)
  form.append('book_file', file)
  if (referenceAudio) form.append('reference_audio', referenceAudio)
  if (referenceText) form.append('reference_text', referenceText)
  console.log('[createBook] POST /books', { title, fileName: file.name, fileSize: file.size })
  const { data } = await client.post('/books', form)
  return data
}

export async function deleteBook(bookId: number): Promise<void> {
  await client.delete(`/books/${bookId}`)
}

export async function getChapters(bookId: number): Promise<Chapter[]> {
  const { data } = await client.get(`/books/${bookId}/chapters`)
  return data
}

export async function updateChapter(bookId: number, chapterId: number, payload: { title?: string; content?: string; excluded?: boolean; needs_review?: boolean }): Promise<void> {
  await client.patch(`/chapters/${chapterId}`, payload)
}

export async function mergeChapters(bookId: number, chapterIds: number[], title?: string): Promise<void> {
  await client.post(`/books/${bookId}/chapters/merge`, { chapter_ids: chapterIds, title })
}

export async function splitChapter(bookId: number, chapterId: number, splitIndex: number, titleFirst?: string, titleSecond?: string): Promise<void> {
  await client.post(`/books/${bookId}/chapters/split`, {
    chapter_id: chapterId,
    split_index: splitIndex,
    new_title_first: titleFirst,
    new_title_second: titleSecond,
  })
}

export async function updateVoiceConfig(bookId: number, payload: { voice_mode: string; reference_text?: string; instruct_text?: string }): Promise<void> {
  await client.patch(`/books/${bookId}/voice`, payload)
}

export async function uploadReferenceAudio(bookId: number, audio: File, text?: string): Promise<void> {
  const form = new FormData()
  form.append('reference_audio', audio)
  if (text) form.append('reference_text', text)
  await client.post(`/books/${bookId}/reference-audio`, form)
}
