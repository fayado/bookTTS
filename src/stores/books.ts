import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '@/api/books'
import type { BookSummary, BookDetail } from '@/api/books'

export const useBooksStore = defineStore('books', () => {
  const books = ref<BookSummary[]>([])
  const currentBook = ref<BookDetail | null>(null)
  const loading = ref(false)

  async function fetchBooks() {
    loading.value = true
    try {
      books.value = await api.listBooks()
    } finally {
      loading.value = false
    }
  }

  async function fetchBook(bookId: number) {
    loading.value = true
    try {
      currentBook.value = await api.getBook(bookId)
    } finally {
      loading.value = false
    }
  }

  async function uploadBook(title: string, file: File) {
    const result = await api.createBook(title, file)
    await fetchBooks()
    return result.book_id
  }

  async function removeBook(bookId: number) {
    await api.deleteBook(bookId)
    books.value = books.value.filter((b) => b.id !== bookId)
  }

  async function saveChapter(
    bookId: number,
    chapterId: number,
    payload: { title?: string; content?: string; excluded?: boolean; needs_review?: boolean },
  ) {
    await api.updateChapter(bookId, chapterId, payload)
    if (currentBook.value?.id === bookId) {
      await fetchBook(bookId)
    }
  }

  async function saveVoiceConfig(
    bookId: number,
    payload: { voice_mode: string; reference_text?: string; instruct_text?: string },
  ) {
    await api.updateVoiceConfig(bookId, payload)
    if (currentBook.value?.id === bookId) {
      await fetchBook(bookId)
    }
  }

  async function mergeSelectedChapters(bookId: number, chapterIds: number[]) {
    await api.mergeChapters(bookId, chapterIds)
    if (currentBook.value?.id === bookId) {
      await fetchBook(bookId)
    }
  }

  return {
    books,
    currentBook,
    loading,
    fetchBooks,
    fetchBook,
    uploadBook,
    removeBook,
    saveChapter,
    saveVoiceConfig,
    mergeSelectedChapters,
  }
})
