<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useBooksStore } from '@/stores/books'
import { useJobsStore } from '@/stores/jobs'
import { useFileAssociationStore } from '@/stores/fileAssociation'
import UploadDialog from '@/components/UploadDialog.vue'

const router = useRouter()
const booksStore = useBooksStore()
const jobsStore = useJobsStore()
const fileAssocStore = useFileAssociationStore()
const showUpload = ref(false)

onMounted(() => {
  booksStore.fetchBooks()
  jobsStore.fetchJobs()
})

// Auto-open upload dialog when a .txt file is opened via file association
watch(() => fileAssocStore.pendingOpen, (pending) => {
  if (pending) {
    showUpload.value = true
    fileAssocStore.consume()
  }
})

function statusType(status: string): string {
  if (status === 'completed') return 'success'
  if (status === 'failed') return 'danger'
  if (status === 'running' || status === 'queued') return 'warning'
  return 'info'
}
</script>

<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:24px;">
      <h2 style="margin:0;">BookTTS_XM</h2>
      <el-button type="primary" @click="showUpload = true">上传小说</el-button>
    </div>

    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
      <el-card>
        <template #header>
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span>最近书籍</span>
            <el-button text size="small" @click="router.push('/books')">查看全部</el-button>
          </div>
        </template>
        <el-table :data="booksStore.books.slice(0, 5)" size="small" @row-click="(row: any) => router.push(`/books/${row.id}`)">
          <el-table-column prop="title" label="书名" />
          <el-table-column prop="chapter_count" label="章节" width="80" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="statusType(row.status)" size="small">{{ row.status }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-if="!booksStore.books.length" description="暂无书籍" :image-size="60" />
      </el-card>

      <el-card>
        <template #header>
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span>进行中的任务</span>
            <el-button text size="small" @click="router.push('/jobs')">查看全部</el-button>
          </div>
        </template>
        <el-table
          :data="jobsStore.jobs.filter((j: any) => ['queued', 'running'].includes(j.job.status)).slice(0, 5)"
          size="small"
          @row-click="(row: any) => router.push(`/jobs/${row.job.id}`)"
        >
          <el-table-column label="书籍">
            <template #default="{ row }">{{ row.book.title }}</template>
          </el-table-column>
          <el-table-column label="进度">
            <template #default="{ row }">
              {{ row.job.completed_chapters }}/{{ row.job.total_chapters }} 章
            </template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="statusType(row.job.status)" size="small">{{ row.job.status }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-if="!jobsStore.jobs.some((j: any) => ['queued', 'running'].includes(j.job.status))" description="无进行中任务" :image-size="60" />
      </el-card>
    </div>

    <UploadDialog v-model:visible="showUpload" />
  </div>
</template>
