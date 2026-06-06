<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useBooksStore } from '@/stores/books'
import { useJobsStore } from '@/stores/jobs'
import { API_BASE } from '@/api/client'
import VoiceConfig from '@/components/VoiceConfig.vue'

const route = useRoute()
const router = useRouter()
const booksStore = useBooksStore()
const jobsStore = useJobsStore()

const bookId = computed(() => Number(route.params.id))
const book = computed(() => booksStore.currentBook)
const selectedChapterIds = ref<number[]>([])
const editingChapter = ref<{ id: number; title: string; content: string } | null>(null)
const showChapterEditor = ref(false)
const playingChapterId = ref<number | null>(null)
let audioEl: HTMLAudioElement | null = null
let stopping = false

onMounted(async () => {
  await booksStore.fetchBook(bookId.value)
})

onUnmounted(() => {
  if (audioEl) {
    stopping = true
    audioEl.pause()
    audioEl.src = ''
    audioEl = null
    playingChapterId.value = null
  }
})

function playAudio(chapterId: number) {
  if (playingChapterId.value === chapterId) {
    // Stop playing
    if (audioEl) {
      stopping = true
      audioEl.pause()
      audioEl.src = ''
      audioEl = null
    }
    playingChapterId.value = null
    return
  }
  // Stop any currently playing audio
  if (audioEl) {
    stopping = true
    audioEl.pause()
    audioEl.src = ''
    audioEl = null
  }
  stopping = false
  playingChapterId.value = chapterId
  const url = `${API_BASE}/chapters/${chapterId}/audio`
  audioEl = new Audio(url)
  audioEl.addEventListener('ended', () => { playingChapterId.value = null })
  audioEl.addEventListener('error', () => {
    if (stopping) return // ignore errors from intentional stop
    ElMessage.error('音频加载失败')
    playingChapterId.value = null
  })
  audioEl.play()
}

function toggleChapter(id: number) {
  const idx = selectedChapterIds.value.indexOf(id)
  if (idx >= 0) {
    selectedChapterIds.value.splice(idx, 1)
  } else {
    selectedChapterIds.value.push(id)
  }
}

function selectAll() {
  if (!book.value) return
  selectedChapterIds.value = book.value.chapters.filter((c) => !c.excluded).map((c) => c.id)
}

function deselectAll() {
  selectedChapterIds.value = []
}

function openEditor(chapterId: number) {
  if (!book.value) return
  const ch = book.value.chapters.find((c) => c.id === chapterId)
  if (!ch) return
  editingChapter.value = { id: ch.id, title: ch.title, content: ch.content }
  showChapterEditor.value = true
}

async function saveChapterEdit() {
  if (!editingChapter.value || !book.value) return
  await booksStore.saveChapter(book.value.id, editingChapter.value.id, {
    title: editingChapter.value.title,
    content: editingChapter.value.content,
  })
  showChapterEditor.value = false
  ElMessage.success('章节已保存')
}

async function handleMerge() {
  if (selectedChapterIds.value.length < 2) {
    ElMessage.warning('请至少选择 2 个章节')
    return
  }
  try {
    await booksStore.mergeSelectedChapters(bookId.value, selectedChapterIds.value)
    selectedChapterIds.value = []
    ElMessage.success('章节已合并')
  } catch (e: any) {
    ElMessage.error('合并失败：' + (e.message || '未知错误'))
  }
}

async function handleCreateJob() {
  const ids = selectedChapterIds.value.length > 0 ? selectedChapterIds.value : undefined
  try {
    const jobId = await jobsStore.startJob(bookId.value, ids)
    ElMessage.success('任务已创建')
    router.push(`/jobs/${jobId}`)
  } catch (e: any) {
    const detail = e.response?.data?.detail || e.message || '未知错误'
    console.error('[handleCreateJob] error:', detail, e.response?.data)
    ElMessage.error('创建任务失败：' + detail)
  }
}
</script>

<template>
  <div v-if="book">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:24px;">
      <h2 style="margin:0;">{{ book.title }}</h2>
      <div style="display:flex;gap:8px;">
        <el-button @click="router.push('/books')">返回列表</el-button>
        <el-button type="primary" @click="handleCreateJob">
          开始 TTS 合成{{ selectedChapterIds.length ? ` (${selectedChapterIds.length}章)` : ' (全部)' }}
        </el-button>
      </div>
    </div>

    <div style="display:grid;grid-template-columns:1fr 360px;gap:16px;">
      <el-card>
        <template #header>
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span>章节列表 ({{ book.chapters.length }})</span>
            <div style="display:flex;gap:8px;">
              <el-button size="small" text @click="selectAll">全选</el-button>
              <el-button size="small" text @click="deselectAll">取消</el-button>
              <el-button size="small" text type="warning" @click="handleMerge" :disabled="selectedChapterIds.length < 2">
                合并选中
              </el-button>
            </div>
          </div>
        </template>

        <el-table :data="book.chapters" size="small">
          <el-table-column width="40">
            <template #default="{ row }">
              <el-checkbox
                :model-value="selectedChapterIds.includes(row.id)"
                @change="toggleChapter(row.id)"
                :disabled="row.excluded"
              />
            </template>
          </el-table-column>
          <el-table-column prop="position" label="#" width="50" />
          <el-table-column label="标题">
            <template #default="{ row }">
              <span>{{ row.title }}</span>
              <el-button
                v-if="row.has_audio"
                size="small"
                text
                :type="playingChapterId === row.id ? 'danger' : 'primary'"
                style="margin-left:4px;"
                @click.stop="playAudio(row.id)"
              >
                {{ playingChapterId === row.id ? '⏹' : '▶' }}
              </el-button>
            </template>
          </el-table-column>
          <el-table-column prop="char_count" label="字数" width="80" />
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag v-if="row.excluded" type="info" size="small">已排除</el-tag>
              <el-tag v-else-if="row.needs_review" type="warning" size="small">待校对</el-tag>
              <el-tag v-else type="success" size="small">正常</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="140" fixed="right">
            <template #default="{ row }">
              <el-button size="small" text @click="openEditor(row.id)">编辑</el-button>
              <el-button
                size="small"
                text
                :type="row.excluded ? 'warning' : 'info'"
                @click="booksStore.saveChapter(bookId, row.id, { excluded: !row.excluded })"
              >
                {{ row.excluded ? '包含' : '排除' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <div style="display:flex;flex-direction:column;gap:16px;">
        <VoiceConfig :book-id="bookId" :narrator="book.narrator" />
      </div>
    </div>

    <el-dialog v-model="showChapterEditor" title="编辑章节" width="640px" :close-on-click-modal="false">
      <el-form v-if="editingChapter" label-position="top">
        <el-form-item label="标题">
          <el-input v-model="editingChapter.title" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="editingChapter.content" type="textarea" :rows="12" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showChapterEditor = false">取消</el-button>
        <el-button type="primary" @click="saveChapterEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>

  <div v-else v-loading="booksStore.loading" style="height:200px;" />
</template>
