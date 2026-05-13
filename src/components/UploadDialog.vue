<!-- src/components/UploadDialog.vue -->
<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useBooksStore } from '@/stores/books'
import { useRouter } from 'vue-router'

defineProps<{ visible: boolean }>()
const emit = defineEmits<{ 'update:visible': [value: boolean] }>()

const booksStore = useBooksStore()
const router = useRouter()
const title = ref('')
const file = ref<File | null>(null)
const uploading = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)

function handleClose() {
  emit('update:visible', false)
  title.value = ''
  file.value = null
}

function handleFileSelect(e: Event) {
  const input = e.target as HTMLInputElement
  if (input.files && input.files.length > 0) {
    file.value = input.files[0]
  }
}

async function handleSubmit() {
  if (!title.value.trim() || !file.value) {
    ElMessage.warning('请填写书名并选择 TXT 文件')
    return
  }
  uploading.value = true
  try {
    const bookId = await booksStore.uploadBook(title.value.trim(), file.value)
    ElMessage.success('上传成功')
    handleClose()
    router.push(`/books/${bookId}`)
  } catch (e: any) {
    console.error('[UploadDialog] upload failed:', e)
    ElMessage.error('上传失败：' + (e.message || '未知错误'))
  } finally {
    uploading.value = false
  }
}
</script>

<template>
  <el-dialog
    title="上传 TXT 小说"
    :model-value="visible"
    @update:model-value="emit('update:visible', $event)"
    width="480px"
    :close-on-click-modal="false"
    @close="handleClose"
  >
    <el-form label-position="top">
      <el-form-item label="书名">
        <el-input v-model="title" placeholder="请输入书名" />
      </el-form-item>
      <el-form-item label="TXT 文件">
        <input
          ref="fileInput"
          type="file"
          accept=".txt"
          style="display:none"
          @change="handleFileSelect"
        />
        <el-button type="primary" plain @click="fileInput?.click()">
          选择文件
        </el-button>
        <span v-if="file" style="margin-left:8px;">{{ file.name }}</span>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="handleClose">取消</el-button>
      <el-button type="primary" :loading="uploading" @click="handleSubmit">
        上传并自动拆章
      </el-button>
    </template>
  </el-dialog>
</template>
