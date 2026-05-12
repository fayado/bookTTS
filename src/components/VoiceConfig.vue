<!-- src/components/VoiceConfig.vue -->
<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { useBooksStore } from '@/stores/books'
import { uploadReferenceAudio } from '@/api/books'
import type { NarratorProfile } from '@/api/books'

const props = defineProps<{
  bookId: number
  narrator: NarratorProfile | null
}>()

const booksStore = useBooksStore()
const voiceMode = ref(props.narrator?.voice_mode || 'auto')
const instructText = ref(props.narrator?.instruct_text || '')
const refText = ref(props.narrator?.reference_text || '')
const refAudioFile = ref<File | null>(null)
const saving = ref(false)
const uploadingAudio = ref(false)

watch(() => props.narrator, (n) => {
  if (n) {
    voiceMode.value = n.voice_mode
    instructText.value = n.instruct_text || ''
    refText.value = n.reference_text || ''
  }
})

async function handleSave() {
  saving.value = true
  try {
    await booksStore.saveVoiceConfig(props.bookId, {
      voice_mode: voiceMode.value,
      reference_text: refText.value,
      instruct_text: instructText.value,
    })
    ElMessage.success('语音配置已保存')
  } catch (e: any) {
    ElMessage.error('保存失败：' + (e.message || '未知错误'))
  } finally {
    saving.value = false
  }
}

async function handleUploadAudio() {
  if (!refAudioFile.value) {
    ElMessage.warning('请选择参考音频文件')
    return
  }
  uploadingAudio.value = true
  try {
    await uploadReferenceAudio(props.bookId, refAudioFile.value, refText.value)
    voiceMode.value = 'clone'
    await booksStore.fetchBook(props.bookId)
    ElMessage.success('参考音频已上传')
  } catch (e: any) {
    ElMessage.error('上传失败：' + (e.message || '未知错误'))
  } finally {
    uploadingAudio.value = false
  }
}
</script>

<template>
  <el-card>
    <template #header>语音配置</template>
    <p style="color:#64748b;font-size:13px;margin:0 0 16px;">选择语音合成模式并配置对应参数。</p>

    <el-radio-group v-model="voiceMode" style="display:flex;flex-direction:column;gap:8px;margin-bottom:16px;">
      <el-radio value="clone">Voice Cloning（上传参考音频克隆声音）</el-radio>
      <el-radio value="design">Voice Design（通过属性描述声音）</el-radio>
      <el-radio value="auto">Auto Voice（自动选择声音）</el-radio>
    </el-radio-group>

    <div v-if="voiceMode === 'clone'" style="margin-bottom:16px;padding:12px;background:#f8fafc;border-radius:8px;">
      <el-form label-position="top" size="small">
        <el-form-item label="参考音频（WAV, 3-10秒）">
          <el-upload :auto-upload="false" :limit="1" accept="audio/wav,audio/*" :on-change="(f: any) => refAudioFile = f.raw">
            <el-button size="small" plain>选择音频</el-button>
          </el-upload>
          <div v-if="narrator?.reference_audio_path" style="color:#64748b;font-size:12px;margin-top:4px;">
            当前: {{ narrator.reference_audio_path.split('/').pop() }}
          </div>
        </el-form-item>
        <el-form-item label="参考音频文本">
          <el-input v-model="refText" type="textarea" :rows="2" />
        </el-form-item>
        <el-button size="small" :loading="uploadingAudio" @click="handleUploadAudio">上传参考音频</el-button>
      </el-form>
    </div>

    <div v-if="voiceMode === 'design'" style="margin-bottom:16px;padding:12px;background:#f8fafc;border-radius:8px;">
      <el-form label-position="top" size="small">
        <el-form-item label="声音描述">
          <el-input v-model="instructText" placeholder="例如: female, young adult, high pitch, british accent" />
        </el-form-item>
      </el-form>
    </div>

    <el-button type="primary" :loading="saving" @click="handleSave">保存语音设置</el-button>
  </el-card>
</template>
