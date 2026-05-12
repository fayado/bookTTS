<!-- src/views/BookList.vue -->
<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessageBox, ElMessage } from 'element-plus'
import { useBooksStore } from '@/stores/books'
import { useFileAssociationStore } from '@/stores/fileAssociation'
import UploadDialog from '@/components/UploadDialog.vue'

const router = useRouter()
const booksStore = useBooksStore()
const fileAssocStore = useFileAssociationStore()
const showUpload = ref(false)

onMounted(() => {
  booksStore.fetchBooks()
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

async function handleDelete(bookId: number, title: string) {
  try {
    await ElMessageBox.confirm(`确定删除《${title}》？此操作不可恢复。`, '删除确认', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await booksStore.removeBook(bookId)
    ElMessage.success('已删除')
  } catch {
    // user cancelled
  }
}
</script>

<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:24px;">
      <h2 style="margin:0;">书籍管理</h2>
      <el-button type="primary" @click="showUpload = true">上传小说</el-button>
    </div>

    <el-card>
      <el-table
        :data="booksStore.books"
        v-loading="booksStore.loading"
        @row-click="(row: any) => router.push(`/books/${row.id}`)"
        style="cursor:pointer;"
      >
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="title" label="书名" />
        <el-table-column prop="chapter_count" label="章节数" width="100" />
        <el-table-column prop="status" label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="上传时间" width="180" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button
              type="danger"
              size="small"
              text
              @click.stop="handleDelete(row.id, row.title)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!booksStore.books.length && !booksStore.loading" description="暂无书籍，请先上传一本小说" />
    </el-card>

    <UploadDialog v-model:visible="showUpload" />
  </div>
</template>
