<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessageBox, ElMessage } from 'element-plus'
import { useJobsStore } from '@/stores/jobs'

const router = useRouter()
const jobsStore = useJobsStore()

onMounted(() => {
  jobsStore.fetchJobs()
})

function statusType(status: string): string {
  if (status === 'completed') return 'success'
  if (status === 'failed') return 'danger'
  if (status === 'running' || status === 'queued') return 'warning'
  return 'info'
}

async function handleDelete(jobId: number) {
  try {
    await ElMessageBox.confirm('确定删除此任务？', '删除确认', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await jobsStore.removeJob(jobId)
    ElMessage.success('已删除')
  } catch {
    // cancelled
  }
}
</script>

<template>
  <div>
    <h2 style="margin:0 0 24px;">任务历史</h2>

    <el-card>
      <el-table
        :data="jobsStore.jobs"
        v-loading="jobsStore.loading"
        @row-click="(row: any) => router.push(`/jobs/${row.job.id}`)"
        style="cursor:pointer;"
      >
        <el-table-column prop="job.id" label="任务 ID" width="80" />
        <el-table-column label="书籍">
          <template #default="{ row }">
            <span @click.stop="router.push(`/books/${row.book.id}`)" style="color:#3b82f6;cursor:pointer;">
              {{ row.book.title }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="statusType(row.job.status)" size="small">{{ row.job.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="章节进度" width="120">
          <template #default="{ row }">
            {{ row.job.completed_chapters }}/{{ row.job.total_chapters }}
          </template>
        </el-table-column>
        <el-table-column label="分段进度" width="120">
          <template #default="{ row }">
            {{ row.job.completed_segments }}/{{ row.job.total_segments }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80" fixed="right">
          <template #default="{ row }">
            <el-button
              type="danger"
              size="small"
              text
              @click.stop="handleDelete(row.job.id)"
              :disabled="row.job.status === 'running'"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!jobsStore.jobs.length && !jobsStore.loading" description="暂无任务记录" />
    </el-card>
  </div>
</template>
