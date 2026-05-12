<!-- src/components/ProgressBar.vue -->
<script setup lang="ts">
defineProps<{
  label: string
  current: number
  total: number
}>()
</script>

<template>
  <div style="margin-bottom:12px;">
    <div style="display:flex;justify-content:space-between;margin-bottom:4px;font-size:13px;">
      <span>{{ label }}</span>
      <span>{{ current }}/{{ total }}</span>
    </div>
    <el-progress
      :percentage="total > 0 ? Math.round((current / total) * 100) : 0"
      :stroke-width="8"
    />
  </div>
</template>
