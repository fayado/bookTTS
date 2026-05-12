<script setup lang="ts">
import { onMounted, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { useSettingsStore } from '@/stores/settings'

const settingsStore = useSettingsStore()

const form = reactive({
  omnivoice_model_id: '',
  omnivoice_device: 'cuda:0',
  omnivoice_dtype: 'float16',
  tts_num_steps: 32,
  tts_guidance_scale: 2.0,
  tts_speed: 1.0,
  segment_target_chars: 140,
  segment_max_chars: 220,
})

onMounted(async () => {
  await settingsStore.fetchSettings()
  if (settingsStore.settings) {
    Object.assign(form, settingsStore.settings)
  }
})

async function handleSave() {
  try {
    await settingsStore.saveSettings({ ...form })
    ElMessage.success('设置已保存')
  } catch (e: any) {
    ElMessage.error('保存失败：' + (e.message || '未知错误'))
  }
}
</script>

<template>
  <div>
    <h2 style="margin:0 0 24px;">设置</h2>

    <el-card v-loading="settingsStore.loading">
      <el-form label-width="160px" label-position="left">
        <el-divider content-position="left">OmniVoice 模型</el-divider>
        <el-form-item label="模型路径">
          <el-input v-model="form.omnivoice_model_id" placeholder="本地路径或 HuggingFace ID" />
        </el-form-item>
        <el-form-item label="推理设备">
          <el-select v-model="form.omnivoice_device">
            <el-option label="CUDA (GPU)" value="cuda:0" />
            <el-option label="CPU" value="cpu" />
          </el-select>
        </el-form-item>
        <el-form-item label="模型精度">
          <el-select v-model="form.omnivoice_dtype">
            <el-option label="float16" value="float16" />
            <el-option label="bfloat16" value="bfloat16" />
            <el-option label="float32" value="float32" />
          </el-select>
        </el-form-item>

        <el-divider content-position="left">TTS 推理参数</el-divider>
        <el-form-item label="推理步数">
          <el-input-number v-model="form.tts_num_steps" :min="1" :max="128" />
        </el-form-item>
        <el-form-item label="引导强度">
          <el-input-number v-model="form.tts_guidance_scale" :min="0.1" :max="10" :step="0.1" />
        </el-form-item>
        <el-form-item label="语速倍率">
          <el-input-number v-model="form.tts_speed" :min="0.5" :max="2.0" :step="0.1" />
        </el-form-item>

        <el-divider content-position="left">文本分段</el-divider>
        <el-form-item label="目标字数">
          <el-input-number v-model="form.segment_target_chars" :min="50" :max="500" />
        </el-form-item>
        <el-form-item label="最大字数">
          <el-input-number v-model="form.segment_max_chars" :min="100" :max="1000" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleSave">保存设置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>
