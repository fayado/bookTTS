<!-- src/components/AppLayout.vue -->
<script setup lang="ts">
import { useRouter, useRoute } from 'vue-router'
import { HomeFilled, Reading, VideoPlay, Setting } from '@element-plus/icons-vue'

const router = useRouter()
const route = useRoute()

const navItems = [
  { path: '/', icon: HomeFilled, label: '首页' },
  { path: '/books', icon: Reading, label: '书籍' },
  { path: '/jobs', icon: VideoPlay, label: '任务' },
  { path: '/settings', icon: Setting, label: '设置' },
]

function isActive(path: string): boolean {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}
</script>

<template>
  <div class="app-layout">
    <aside class="sidebar">
      <div class="sidebar-top">
        <div
          v-for="item in navItems"
          :key="item.path"
          class="nav-icon"
          :class="{ active: isActive(item.path) }"
          @click="router.push(item.path)"
        >
          <el-icon :size="22"><component :is="item.icon" /></el-icon>
          <span class="nav-label">{{ item.label }}</span>
        </div>
      </div>
      <div class="sidebar-bottom">
        <div class="app-logo">BT</div>
      </div>
    </aside>
    <main class="main-content">
      <slot />
    </main>
  </div>
</template>

<style scoped>
.app-layout {
  display: flex;
  height: 100vh;
  overflow: hidden;
}

.sidebar {
  width: 64px;
  background: #111827;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  flex-shrink: 0;
}

.sidebar-top {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.sidebar-bottom {
  padding-bottom: 8px;
}

.nav-icon {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 8px 4px;
  border-radius: 8px;
  cursor: pointer;
  color: #94a3b8;
  transition: all 0.15s;
  min-width: 48px;
}

.nav-icon:hover {
  color: #e2e8f0;
  background: #1e293b;
}

.nav-icon.active {
  color: #3b82f6;
  background: #1e293b;
}

.nav-label {
  font-size: 10px;
  line-height: 1;
}

.app-logo {
  width: 36px;
  height: 36px;
  background: #3b82f6;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-weight: bold;
  font-size: 14px;
}

.main-content {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  background: #f5f6f8;
}
</style>
