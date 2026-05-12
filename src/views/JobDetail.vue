<!-- src/views/JobDetail.vue -->
<script setup lang="ts">
import { computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useJobsStore } from '@/stores/jobs'
import ProgressBar from '@/components/ProgressBar.vue'
import { getBookDownloadUrl } from '@/api/jobs'

const route = useRoute()
const router = useRouter()
const jobsStore = useJobsStore()

const jobId = computed(() => Number(route.params.id))
const job = computed(() => jobsStore.currentJob)

const isRunning = computed(() => job.value && ['queued', 'running'].includes(job.value.status))
const isDone = computed(() => job.value && ['completed', 'failed', 'canceled'].includes(job.value.status))

onMounted(async () => {
  await jobsStore.fetchJob(jobId.value)
  if (isRunning.value) {
    jobsStore.subscribeJobEvents(
      jobId.value,
      () => {},
      () => jobsStore.fetchJob(jobId.value)
    )
  }
})

onUnmounted(() => {
  jobsStore.closeJobEvents()
})

async function handleCancel() {
  if (!job.value) return
  try {
    await jobsStore.cancelJob(jobId.value)
    ElMessage.info('已提交取消请求')
  } catch (e: any) {
    ElMessage.error('取消失败：' + (e.message || '未知错误'))
  }
}

function statusType(status: string): string {
  if (status === 'completed') return 'success'
  if (status === 'failed') return 'danger'
  if (status === 'running' || status === 'queued') return 'warning'
  return 'info'
}

function statusText(status: string): string {
  const map: Record<string, string> = {
    queued: '排队中',
    running: '运行中',
    completed: '已完成',
    failed: '失败',
    canceled: '已取消',
    cancel_requested: '取消中...',
  }
  return map[status] || status
}

async function handleDownloadBook() {
  if (!job.value) return
  const url = await getBookDownloadUrl(job.value.book_id)
  window.open(url, '_blank')
}
</script>

<template>
  <div v-if="job">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:24px;">
      <h2 style="margin:0;">任务 #{{ job.id }}</h2>
      <el-button @click="router.push(`/jobs`)">返回列表</el-button>
    </div>

    <el-card>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:24px;">
        <div>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="书籍">
              <el-button text type="primary" @click="router.push(`/books/${job.book_id}`)">
                查看书籍
              </el-button>
            </el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="statusType(job.status)">{{ statusText(job.status) }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="开始时间">
              {{ job.started_at || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="结束时间">
              {{ job.finished_at || '-' }}
            </el-descriptions-item>
          </el-descriptions>

          <div v-if="job.error_message" style="margin-top:16px;padding:12px;background:#fef2f2;border-radius:8px;color:#991b1b;font-size:13px;">
            {{ job.error_message }}
          </div>

          <div style="display:flex;gap:8px;margin-top:16px;">
            <el-button
              v-if="isRunning"
              type="warning"
              @click="handleCancel"
              :disabled="job.status === 'cancel_requested'"
            >
              {{ job.status === 'cancel_requested' ? '取消中...' : '取消任务' }}
            </el-button>
            <el-button v-if="isDone" type="primary" @click="handleDownloadBook">
              下载整书 ZIP
            </el-button>
          </div>
        </div>

        <div>
          <ProgressBar label="章节进度" :current="job.completed_chapters" :total="job.total_chapters" />
          <ProgressBar label="分段进度" :current="job.completed_segments" :total="job.total_segments" />
        </div>
      </div>
    </el-card>
  </div>

  <div v-else v-loading="jobsStore.loading" style="height:200px;" />
</template>
