# BookTTS_XM 桌面客户端重构实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 BookTTS_XM 从 FastAPI + Jinja2 SSR 重构为 Tauri + Vue3 桌面客户端

**Architecture:** 后端 FastAPI 精简为纯 API 服务（移除 SSR），前端用 Vue3 + TypeScript + Element Plus 重写为 SPA，Tauri 2.x 提供桌面窗口壳、系统托盘、通知和文件关联。后端服务层、数据库层、TTS Worker 完全不变。

**Tech Stack:** Tauri 2.x, Vue 3, TypeScript, Pinia, Vue Router 4, Element Plus, Vite 6, FastAPI, SQLite, SQLAlchemy 2.0

---

## 文件结构总览

### 新建文件

| 文件路径 | 职责 |
|---|---|
| `package.json` | 前端依赖管理 |
| `vite.config.ts` | Vite 构建配置 |
| `tsconfig.json` | TypeScript 配置 |
| `tsconfig.node.json` | Node.js TypeScript 配置 |
| `index.html` | SPA 入口 HTML |
| `src/main.ts` | Vue 应用入口 |
| `src/App.vue` | 根组件 |
| `src/router/index.ts` | Vue Router 路由定义 |
| `src/stores/books.ts` | 书籍 Pinia store |
| `src/stores/jobs.ts` | 任务 Pinia store |
| `src/stores/settings.ts` | 设置 Pinia store |
| `src/api/client.ts` | axios 实例配置 |
| `src/api/books.ts` | 书籍 API 封装 |
| `src/api/jobs.ts` | 任务 API 封装 |
| `src/api/settings.ts` | 设置 API 封装 |
| `src/views/Dashboard.vue` | 首页仪表盘 |
| `src/views/BookList.vue` | 书籍列表页 |
| `src/views/BookDetail.vue` | 书籍详情页（章节编辑+语音配置+创建任务） |
| `src/views/JobList.vue` | 任务列表页 |
| `src/views/JobDetail.vue` | 任务详情页（实时进度） |
| `src/views/Settings.vue` | 设置页 |
| `src/components/AppLayout.vue` | 图标侧边栏布局 |
| `src/components/UploadDialog.vue` | 上传对话框 |
| `src/components/VoiceConfig.vue` | 语音配置组件 |
| `src/components/ProgressBar.vue` | 进度条组件 |
| `src-tauri/Cargo.toml` | Tauri Rust 依赖 |
| `src-tauri/tauri.conf.json` | Tauri 配置 |
| `src-tauri/src/main.rs` | Tauri 主入口（窗口、托盘） |
| `src-tauri/src/lib.rs` | Tauri 命令定义 |
| `src-tauri/build.rs` | Tauri 构建脚本 |
| `src-tauri/capabilities/default.json` | Tauri 权限配置 |
| `src-tauri/icons/icon.png` | 应用图标 |

### 修改文件

| 文件路径 | 变更 |
|---|---|
| `backend/app/main.py` | 移除 SSR 相关代码，纯 API |
| `backend/app/api/routes/books.py` | 移除页面路由，保留 API |
| `backend/app/api/routes/jobs.py` | 不变 |
| `backend/app/core/config.py` | 新增 settings API 端点支持 |
| `backend/tests/conftest.py` | 适配纯 API 模式 |

### 删除文件

| 文件路径 | 原因 |
|---|---|
| `backend/app/api/routes/pages.py` | SSR 页面路由，已被 Vue 替代 |
| `backend/app/templates/` | Jinja2 模板，已被 Vue 替代 |
| `backend/app/static/` | 静态文件，已被 Vue 构建产物替代 |

---

## Task 1: 脚手架 — Vue3 + Vite + TypeScript 项目初始化

**Files:**
- Create: `package.json`
- Create: `vite.config.ts`
- Create: `tsconfig.json`
- Create: `tsconfig.node.json`
- Create: `index.html`
- Create: `src/main.ts`
- Create: `src/App.vue`
- Create: `src/vite-env.d.ts`

- [ ] **Step 1: 创建 package.json**

```json
{
  "name": "booktts-xm",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vue-tsc --noEmit && vite build",
    "preview": "vite preview",
    "tauri": "tauri"
  },
  "dependencies": {
    "vue": "^3.5.13",
    "vue-router": "^4.5.0",
    "pinia": "^2.3.0",
    "element-plus": "^2.9.1",
    "axios": "^1.7.9",
    "@element-plus/icons-vue": "^2.3.1"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.2.1",
    "typescript": "~5.7.0",
    "vite": "^6.0.0",
    "vue-tsc": "^2.2.0"
  }
}
```

- [ ] **Step 2: 创建 vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
  },
})
```

- [ ] **Step 3: 创建 tsconfig.json**

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "module": "ESNext",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "isolatedModules": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "preserve",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["src/**/*.ts", "src/**/*.tsx", "src/**/*.vue"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

- [ ] **Step 4: 创建 tsconfig.node.json**

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2023"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "isolatedModules": true,
    "moduleDetection": "force",
    "noEmit": true,
    "strict": true
  },
  "include": ["vite.config.ts"]
}
```

- [ ] **Step 5: 创建 index.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>BookTTS_XM</title>
  </head>
  <body>
    <div id="app"></div>
    <script type="module" src="/src/main.ts"></script>
  </body>
</html>
```

- [ ] **Step 6: 创建 src/vite-env.d.ts**

```typescript
/// <reference types="vite/client" />

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}
```

- [ ] **Step 7: 创建 src/main.ts**

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(ElementPlus)
app.mount('#app')
```

- [ ] **Step 8: 创建 src/App.vue（占位）**

```vue
<script setup lang="ts">
</script>

<template>
  <router-view />
</template>

<style>
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
</style>
```

- [ ] **Step 9: 安装依赖并验证构建**

```bash
cd /d/project/bookTTS_XM && npm install && npm run build
```

Expected: 构建成功，dist/ 目录生成

- [ ] **Step 10: 提交**

```bash
git add package.json vite.config.ts tsconfig.json tsconfig.node.json index.html src/
git commit -m "feat: 初始化 Vue3 + Vite + TypeScript 项目脚手架"
```

---

## Task 2: Vue Router 路由配置

**Files:**
- Create: `src/router/index.ts`

- [ ] **Step 1: 创建路由配置**

```typescript
import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'dashboard',
      component: () => import('@/views/Dashboard.vue'),
    },
    {
      path: '/books',
      name: 'book-list',
      component: () => import('@/views/BookList.vue'),
    },
    {
      path: '/books/:id',
      name: 'book-detail',
      component: () => import('@/views/BookDetail.vue'),
      props: true,
    },
    {
      path: '/jobs',
      name: 'job-list',
      component: () => import('@/views/JobList.vue'),
    },
    {
      path: '/jobs/:id',
      name: 'job-detail',
      component: () => import('@/views/JobDetail.vue'),
      props: true,
    },
    {
      path: '/settings',
      name: 'settings',
      component: () => import('@/views/Settings.vue'),
    },
  ],
})

export default router
```

- [ ] **Step 2: 创建占位页面组件**

创建 6 个占位 `.vue` 文件，每个只包含页面名称：

`src/views/Dashboard.vue`:
```vue
<template>
  <div>Dashboard</div>
</template>
```

`src/views/BookList.vue`:
```vue
<template>
  <div>BookList</div>
</template>
```

`src/views/BookDetail.vue`:
```vue
<template>
  <div>BookDetail</div>
</template>
```

`src/views/JobList.vue`:
```vue
<template>
  <div>JobList</div>
</template>
```

`src/views/JobDetail.vue`:
```vue
<template>
  <div>JobDetail</div>
</template>
```

`src/views/Settings.vue`:
```vue
<template>
  <div>Settings</div>
</template>
```

- [ ] **Step 3: 更新 App.vue 使用 AppLayout 占位**

```vue
<script setup lang="ts">
</script>

<template>
  <router-view />
</template>

<style>
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  background: #f5f6f8;
  color: #1f2937;
}
</style>
```

- [ ] **Step 4: 验证构建**

```bash
npm run build
```

Expected: 构建成功

- [ ] **Step 5: 提交**

```bash
git add src/router/ src/views/
git commit -m "feat: 添加 Vue Router 路由配置和占位页面"
```

---

## Task 3: API 客户端层

**Files:**
- Create: `src/api/client.ts`
- Create: `src/api/books.ts`
- Create: `src/api/jobs.ts`
- Create: `src/api/settings.ts`

- [ ] **Step 1: 创建 axios 客户端**

```typescript
// src/api/client.ts
import axios from 'axios'

const client = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export default client
```

- [ ] **Step 2: 创建书籍 API**

```typescript
// src/api/books.ts
import client from './client'

export interface BookSummary {
  id: number
  title: string
  status: string
  chapter_count: number
  created_at: string
}

export interface Chapter {
  id: number
  position: number
  title: string
  content: string
  char_count: number
  excluded: boolean
  needs_review: boolean
  split_confidence: number | null
}

export interface NarratorProfile {
  voice_mode: string
  reference_text: string
  instruct_text: string
  reference_audio_path: string | null
}

export interface BookDetail {
  id: number
  title: string
  status: string
  chapters: Chapter[]
  narrator: NarratorProfile | null
}

export async function listBooks(): Promise<BookSummary[]> {
  const { data } = await client.get('/books')
  return data
}

export async function getBook(bookId: number): Promise<BookDetail> {
  const { data } = await client.get(`/books/${bookId}`)
  return data
}

export async function createBook(title: string, file: File, referenceAudio?: File, referenceText?: string): Promise<{ book_id: number }> {
  const form = new FormData()
  form.append('title', title)
  form.append('book_file', file)
  if (referenceAudio) form.append('reference_audio', referenceAudio)
  if (referenceText) form.append('reference_text', referenceText)
  const { data } = await client.post('/books', form)
  return data
}

export async function deleteBook(bookId: number): Promise<void> {
  await client.delete(`/books/${bookId}`)
}

export async function getChapters(bookId: number): Promise<Chapter[]> {
  const { data } = await client.get(`/books/${bookId}/chapters`)
  return data
}

export async function updateChapter(bookId: number, chapterId: number, payload: { title?: string; content?: string; excluded?: boolean; needs_review?: boolean }): Promise<void> {
  await client.patch(`/books/${bookId}/chapters/${chapterId}`, payload)
}

export async function mergeChapters(bookId: number, chapterIds: number[], title?: string): Promise<void> {
  await client.post(`/books/${bookId}/chapters/merge`, { chapter_ids: chapterIds, title })
}

export async function splitChapter(bookId: number, chapterId: number, splitIndex: number, titleFirst?: string, titleSecond?: string): Promise<void> {
  await client.post(`/books/${bookId}/chapters/split`, {
    chapter_id: chapterId,
    split_index: splitIndex,
    new_title_first: titleFirst,
    new_title_second: titleSecond,
  })
}

export async function updateVoiceConfig(bookId: number, payload: { voice_mode: string; reference_text?: string; instruct_text?: string }): Promise<void> {
  await client.patch(`/books/${bookId}/voice`, payload)
}

export async function uploadReferenceAudio(bookId: number, audio: File, text?: string): Promise<void> {
  const form = new FormData()
  form.append('reference_audio', audio)
  if (text) form.append('reference_text', text)
  await client.post(`/books/${bookId}/reference-audio`, form)
}
```

- [ ] **Step 3: 创建任务 API**

```typescript
// src/api/jobs.ts
import client from './client'

export interface TTSJob {
  id: number
  book_id: number
  status: string
  selected_chapter_ids: number[]
  total_chapters: number
  completed_chapters: number
  total_segments: number
  completed_segments: number
  current_chapter_id: number | null
  error_message: string | null
  started_at: string | null
  finished_at: string | null
}

export interface JobListItem {
  job: TTSJob
  book: { id: number; title: string }
}

export async function createJob(bookId: number, chapterIds?: number[]): Promise<{ job_id: number; status: string }> {
  const { data } = await client.post(`/books/${bookId}/jobs`, { chapter_ids: chapterIds })
  return data
}

export async function getJob(jobId: number): Promise<TTSJob> {
  const { data } = await client.get(`/jobs/${jobId}`)
  return data
}

export async function listJobs(): Promise<JobListItem[]> {
  const { data } = await client.get('/jobs')
  return data
}

export async function cancelJob(jobId: number): Promise<void> {
  await client.post(`/jobs/${jobId}/cancel`)
}

export async function deleteJob(jobId: number): Promise<void> {
  await client.delete(`/jobs/${jobId}`)
}

export function createJobEventSource(jobId: number): EventSource {
  return new EventSource(`/api/jobs/${jobId}/events`)
}

export async function getChapterAudioUrl(chapterId: number): Promise<string> {
  return `/api/chapters/${chapterId}/audio`
}

export async function getBookDownloadUrl(bookId: number): Promise<string> {
  return `/api/books/${bookId}/download`
}
```

- [ ] **Step 4: 创建设置 API**

```typescript
// src/api/settings.ts
import client from './client'

export interface AppSettings {
  omnivoice_model_id: string
  omnivoice_device: string
  omnivoice_dtype: string
  tts_num_steps: number
  tts_guidance_scale: number
  tts_speed: number
  segment_target_chars: number
  segment_max_chars: number
}

export async function getSettings(): Promise<AppSettings> {
  const { data } = await client.get('/settings')
  return data
}

export async function updateSettings(payload: Partial<AppSettings>): Promise<AppSettings> {
  const { data } = await client.patch('/settings', payload)
  return data
}
```

- [ ] **Step 5: 验证构建**

```bash
npm run build
```

- [ ] **Step 6: 提交**

```bash
git add src/api/
git commit -m "feat: 添加 API 客户端层（books, jobs, settings）"
```

---

## Task 4: Pinia 状态管理

**Files:**
- Create: `src/stores/books.ts`
- Create: `src/stores/jobs.ts`
- Create: `src/stores/settings.ts`

- [ ] **Step 1: 创建书籍 store**

```typescript
// src/stores/books.ts
import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '@/api/books'
import type { BookSummary, BookDetail, Chapter, NarratorProfile } from '@/api/books'

export const useBooksStore = defineStore('books', () => {
  const books = ref<BookSummary[]>([])
  const currentBook = ref<BookDetail | null>(null)
  const loading = ref(false)

  async function fetchBooks() {
    loading.value = true
    try {
      books.value = await api.listBooks()
    } finally {
      loading.value = false
    }
  }

  async function fetchBook(bookId: number) {
    loading.value = true
    try {
      currentBook.value = await api.getBook(bookId)
    } finally {
      loading.value = false
    }
  }

  async function uploadBook(title: string, file: File) {
    const result = await api.createBook(title, file)
    await fetchBooks()
    return result.book_id
  }

  async function removeBook(bookId: number) {
    await api.deleteBook(bookId)
    books.value = books.value.filter((b) => b.id !== bookId)
  }

  async function saveChapter(bookId: number, chapterId: number, payload: { title?: string; content?: string; excluded?: boolean; needs_review?: boolean }) {
    await api.updateChapter(bookId, chapterId, payload)
    if (currentBook.value?.id === bookId) {
      await fetchBook(bookId)
    }
  }

  async function saveVoiceConfig(bookId: number, payload: { voice_mode: string; reference_text?: string; instruct_text?: string }) {
    await api.updateVoiceConfig(bookId, payload)
    if (currentBook.value?.id === bookId) {
      await fetchBook(bookId)
    }
  }

  return { books, currentBook, loading, fetchBooks, fetchBook, uploadBook, removeBook, saveChapter, saveVoiceConfig }
})
```

- [ ] **Step 2: 创建任务 store**

```typescript
// src/stores/jobs.ts
import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '@/api/jobs'
import type { TTSJob, JobListItem } from '@/api/jobs'

export const useJobsStore = defineStore('jobs', () => {
  const jobs = ref<JobListItem[]>([])
  const currentJob = ref<TTSJob | null>(null)
  const loading = ref(false)
  let eventSource: EventSource | null = null

  async function fetchJobs() {
    loading.value = true
    try {
      jobs.value = await api.listJobs()
    } finally {
      loading.value = false
    }
  }

  async function fetchJob(jobId: number) {
    loading.value = true
    try {
      currentJob.value = await api.getJob(jobId)
    } finally {
      loading.value = false
    }
  }

  async function startJob(bookId: number, chapterIds?: number[]) {
    const result = await api.createJob(bookId, chapterIds)
    await fetchJobs()
    return result.job_id
  }

  function subscribeJobEvents(jobId: number, onUpdate: (data: TTSJob) => void, onDone: () => void) {
    closeJobEvents()
    eventSource = api.createJobEventSource(jobId)
    eventSource.addEventListener('progress', (event) => {
      const data = JSON.parse(event.data) as TTSJob
      currentJob.value = data
      onUpdate(data)
      if (['completed', 'failed', 'canceled'].includes(data.status)) {
        closeJobEvents()
        onDone()
      }
    })
    eventSource.addEventListener('error', () => {
      closeJobEvents()
      onDone()
    })
  }

  function closeJobEvents() {
    if (eventSource) {
      eventSource.close()
      eventSource = null
    }
  }

  async function cancelJob(jobId: number) {
    await api.cancelJob(jobId)
    if (currentJob.value?.id === jobId) {
      await fetchJob(jobId)
    }
  }

  async function removeJob(jobId: number) {
    await api.deleteJob(jobId)
    jobs.value = jobs.value.filter((j) => j.job.id !== jobId)
  }

  return { jobs, currentJob, loading, fetchJobs, fetchJob, startJob, subscribeJobEvents, closeJobEvents, cancelJob, removeJob }
})
```

- [ ] **Step 3: 创建设置 store**

```typescript
// src/stores/settings.ts
import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '@/api/settings'
import type { AppSettings } from '@/api/settings'

export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<AppSettings | null>(null)
  const loading = ref(false)

  async function fetchSettings() {
    loading.value = true
    try {
      settings.value = await api.getSettings()
    } finally {
      loading.value = false
    }
  }

  async function saveSettings(payload: Partial<AppSettings>) {
    settings.value = await api.updateSettings(payload)
  }

  return { settings, loading, fetchSettings, saveSettings }
})
```

- [ ] **Step 4: 验证构建**

```bash
npm run build
```

- [ ] **Step 5: 提交**

```bash
git add src/stores/
git commit -m "feat: 添加 Pinia 状态管理（books, jobs, settings）"
```

---

## Task 5: AppLayout 侧边栏布局组件

**Files:**
- Create: `src/components/AppLayout.vue`
- Modify: `src/App.vue`

- [ ] **Step 1: 创建 AppLayout 组件**

```vue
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
```

- [ ] **Step 2: 更新 App.vue 使用 AppLayout**

```vue
<!-- src/App.vue -->
<script setup lang="ts">
import AppLayout from '@/components/AppLayout.vue'
</script>

<template>
  <AppLayout>
    <router-view />
  </AppLayout>
</template>

<style>
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  background: #f5f6f8;
  color: #1f2937;
}
</style>
```

- [ ] **Step 3: 验证构建**

```bash
npm run build
```

- [ ] **Step 4: 提交**

```bash
git add src/components/AppLayout.vue src/App.vue
git commit -m "feat: 添加图标侧边栏布局组件"
```

---

## Task 6: UploadDialog 上传对话框

**Files:**
- Create: `src/components/UploadDialog.vue`

- [ ] **Step 1: 创建上传对话框组件**

```vue
<!-- src/components/UploadDialog.vue -->
<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useBooksStore } from '@/stores/books'
import { useRouter } from 'vue-router'

const props = defineProps<{ visible: boolean }>()
const emit = defineEmits<{ 'update:visible': [value: boolean] }>()

const booksStore = useBooksStore()
const router = useRouter()
const title = ref('')
const file = ref<File | null>(null)
const uploading = ref(false)

function handleClose() {
  emit('update:visible', false)
  title.value = ''
  file.value = null
}

function handleFileChange(uploadFile: { raw: File }) {
  file.value = uploadFile.raw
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
        <el-upload
          :auto-upload="false"
          :limit="1"
          accept=".txt"
          :on-change="handleFileChange"
          :file-list="file ? [{ name: file.name }] : []"
        >
          <el-button type="primary" plain>选择文件</el-button>
          <template #tip>
            <div class="el-upload__tip">仅支持 .txt 格式</div>
          </template>
        </el-upload>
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
```

- [ ] **Step 2: 验证构建**

```bash
npm run build
```

- [ ] **Step 3: 提交**

```bash
git add src/components/UploadDialog.vue
git commit -m "feat: 添加上传对话框组件"
```

---

## Task 7: Dashboard 首页

**Files:**
- Modify: `src/views/Dashboard.vue`

- [ ] **Step 1: 实现 Dashboard 页面**

```vue
<!-- src/views/Dashboard.vue -->
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useBooksStore } from '@/stores/books'
import { useJobsStore } from '@/stores/jobs'
import UploadDialog from '@/components/UploadDialog.vue'

const router = useRouter()
const booksStore = useBooksStore()
const jobsStore = useJobsStore()
const showUpload = ref(false)

onMounted(() => {
  booksStore.fetchBooks()
  jobsStore.fetchJobs()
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
```

- [ ] **Step 2: 验证构建**

```bash
npm run build
```

- [ ] **Step 3: 提交**

```bash
git add src/views/Dashboard.vue
git commit -m "feat: 实现 Dashboard 首页"
```

---

## Task 8: BookList 书籍列表页

**Files:**
- Modify: `src/views/BookList.vue`

- [ ] **Step 1: 实现书籍列表页**

```vue
<!-- src/views/BookList.vue -->
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessageBox, ElMessage } from 'element-plus'
import { useBooksStore } from '@/stores/books'
import UploadDialog from '@/components/UploadDialog.vue'

const router = useRouter()
const booksStore = useBooksStore()
const showUpload = ref(false)

onMounted(() => {
  booksStore.fetchBooks()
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
```

- [ ] **Step 2: 验证构建**

```bash
npm run build
```

- [ ] **Step 3: 提交**

```bash
git add src/views/BookList.vue
git commit -m "feat: 实现书籍列表页"
```

---

## Task 9: VoiceConfig 语音配置组件

**Files:**
- Create: `src/components/VoiceConfig.vue`

- [ ] **Step 1: 创建语音配置组件**

```vue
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
```

- [ ] **Step 2: 验证构建**

```bash
npm run build
```

- [ ] **Step 3: 提交**

```bash
git add src/components/VoiceConfig.vue
git commit -m "feat: 添加语音配置组件"
```

---

## Task 10: BookDetail 书籍详情页

**Files:**
- Modify: `src/views/BookDetail.vue`

- [ ] **Step 1: 实现书籍详情页**

```vue
<!-- src/views/BookDetail.vue -->
<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useBooksStore } from '@/stores/books'
import { useJobsStore } from '@/stores/jobs'
import VoiceConfig from '@/components/VoiceConfig.vue'
import { mergeChapters, splitChapter } from '@/api/books'

const route = useRoute()
const router = useRouter()
const booksStore = useBooksStore()
const jobsStore = useJobsStore()

const bookId = computed(() => Number(route.params.id))
const book = computed(() => booksStore.currentBook)
const selectedChapterIds = ref<number[]>([])
const editingChapter = ref<{ id: number; title: string; content: string } | null>(null)
const showChapterEditor = ref(false)

onMounted(async () => {
  await booksStore.fetchBook(bookId.value)
})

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
    await mergeChapters(bookId.value, selectedChapterIds.value)
    await booksStore.fetchBook(bookId.value)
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
    ElMessage.error('创建任务失败：' + (e.message || '未知错误'))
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
          <el-table-column prop="title" label="标题" />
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
```

- [ ] **Step 2: 验证构建**

```bash
npm run build
```

- [ ] **Step 3: 提交**

```bash
git add src/views/BookDetail.vue
git commit -m "feat: 实现书籍详情页（章节编辑+语音配置）"
```

---

## Task 11: JobList 任务列表页

**Files:**
- Modify: `src/views/JobList.vue`

- [ ] **Step 1: 实现任务列表页**

```vue
<!-- src/views/JobList.vue -->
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
```

- [ ] **Step 2: 验证构建**

```bash
npm run build
```

- [ ] **Step 3: 提交**

```bash
git add src/views/JobList.vue
git commit -m "feat: 实现任务列表页"
```

---

## Task 12: ProgressBar 进度条组件

**Files:**
- Create: `src/components/ProgressBar.vue`

- [ ] **Step 1: 创建进度条组件**

```vue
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
```

- [ ] **Step 2: 验证构建**

```bash
npm run build
```

- [ ] **Step 3: 提交**

```bash
git add src/components/ProgressBar.vue
git commit -m "feat: 添加进度条组件"
```

---

## Task 13: JobDetail 任务详情页

**Files:**
- Modify: `src/views/JobDetail.vue`

- [ ] **Step 1: 实现任务详情页**

```vue
<!-- src/views/JobDetail.vue -->
<script setup lang="ts">
import { computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useJobsStore } from '@/stores/jobs'
import ProgressBar from '@/components/ProgressBar.vue'
import { getBookDownloadUrl, getChapterAudioUrl } from '@/api/jobs'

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
```

- [ ] **Step 2: 验证构建**

```bash
npm run build
```

- [ ] **Step 3: 提交**

```bash
git add src/views/JobDetail.vue src/components/ProgressBar.vue
git commit -m "feat: 实现任务详情页（实时进度+取消+下载）"
```

---

## Task 14: Settings 设置页

**Files:**
- Modify: `src/views/Settings.vue`

- [ ] **Step 1: 实现设置页**

```vue
<!-- src/views/Settings.vue -->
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
```

- [ ] **Step 2: 验证构建**

```bash
npm run build
```

- [ ] **Step 3: 提交**

```bash
git add src/views/Settings.vue
git commit -m "feat: 实现设置页"
```

---

## Task 15: 后端 API 精简 — 移除 SSR

**Files:**
- Modify: `backend/app/main.py`
- Delete: `backend/app/api/routes/pages.py`
- Delete: `backend/app/templates/`
- Delete: `backend/app/static/`
- Modify: `backend/tests/conftest.py`

- [ ] **Step 1: 修改 main.py，移除 SSR 相关代码**

```python
# backend/app/main.py
from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import books, jobs
from app.core.config import get_settings
from app.db.session import init_db

worker_logger = logging.getLogger("app.workers.tts_worker")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_db()

    from app.workers.tts_worker import TTSWorker

    worker = TTSWorker()
    thread = threading.Thread(target=worker.run_forever, daemon=True, name="tts-worker")
    thread.start()
    worker_logger.info("TTS worker started in background thread")

    yield


def create_app() -> FastAPI:
    app = FastAPI(title="BookTTS_XM", lifespan=lifespan)
    settings = get_settings()
    settings.ensure_directories()

    app.include_router(books.router)
    app.include_router(jobs.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 2: 删除 pages.py**

```bash
rm backend/app/api/routes/pages.py
```

- [ ] **Step 3: 删除 templates 和 static 目录**

```bash
rm -rf backend/app/templates/ backend/app/static/
```

- [ ] **Step 4: 更新 routes/__init__.py（如需）**

检查 `backend/app/api/routes/__init__.py` 是否导入了 pages，如有则移除。

- [ ] **Step 5: 运行现有测试确认后端正常**

```bash
cd /d/project/bookTTS_XM && PYTHONPATH=backend pytest backend/tests/ -v
```

Expected: 所有测试通过（测试使用的是 API 端点，不依赖页面路由）

- [ ] **Step 6: 提交**

```bash
git add backend/app/main.py backend/app/api/routes/
git rm backend/app/api/routes/pages.py
git rm -r backend/app/templates/ backend/app/static/
git commit -m "refactor: 移除 SSR 相关代码，后端精简为纯 API"
```

---

## Task 16: 后端新增 Settings API

**Files:**
- Modify: `backend/app/core/config.py`
- Create: `backend/app/api/routes/settings.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: 创建 settings API 路由**

```python
# backend/app/api/routes/settings.py
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(prefix="/api", tags=["settings"])


class SettingsResponse(BaseModel):
    omnivoice_model_id: str
    omnivoice_device: str
    omnivoice_dtype: str
    tts_num_steps: int
    tts_guidance_scale: float
    tts_speed: float
    segment_target_chars: int
    segment_max_chars: int


class SettingsUpdatePayload(BaseModel):
    omnivoice_model_id: str | None = None
    omnivoice_device: str | None = None
    omnivoice_dtype: str | None = None
    tts_num_steps: int | None = None
    tts_guidance_scale: float | None = None
    tts_speed: float | None = None
    segment_target_chars: int | None = None
    segment_max_chars: int | None = None


@router.get("/settings", response_model=SettingsResponse)
def read_settings() -> SettingsResponse:
    s = get_settings()
    return SettingsResponse(
        omnivoice_model_id=s.omnivoice_model_id,
        omnivoice_device=s.omnivoice_device,
        omnivoice_dtype=s.omnivoice_dtype,
        tts_num_steps=s.tts_num_steps,
        tts_guidance_scale=s.tts_guidance_scale,
        tts_speed=s.tts_speed,
        segment_target_chars=s.segment_target_chars,
        segment_max_chars=s.segment_max_chars,
    )


@router.patch("/settings", response_model=SettingsResponse)
def update_settings(payload: SettingsUpdatePayload) -> SettingsResponse:
    import os

    env_map = {
        "omnivoice_model_id": "OMNIVOICE_MODEL_ID",
        "omnivoice_device": "OMNIVOICE_DEVICE",
        "omnivoice_dtype": "OMNIVOICE_DTYPE",
        "tts_num_steps": "TTS_NUM_STEPS",
        "tts_guidance_scale": "TTS_GUIDANCE_SCALE",
        "tts_speed": "TTS_SPEED",
        "segment_target_chars": "SEGMENT_TARGET_CHARS",
        "segment_max_chars": "SEGMENT_MAX_CHARS",
    }

    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        env_var = env_map.get(field)
        if env_var:
            os.environ[env_var] = str(value)

    get_settings.cache_clear()

    return read_settings()
```

- [ ] **Step 2: 在 main.py 中注册 settings 路由**

在 `backend/app/main.py` 的 `create_app()` 函数中添加：

```python
from app.api.routes import books, jobs, settings
# ...
app.include_router(settings.router)
```

- [ ] **Step 3: 运行测试**

```bash
cd /d/project/bookTTS_XM && PYTHONPATH=backend pytest backend/tests/ -v
```

- [ ] **Step 4: 提交**

```bash
git add backend/app/api/routes/settings.py backend/app/main.py
git commit -m "feat: 新增 Settings API 端点（GET/PATCH /api/settings）"
```

---

## Task 17: Tauri 项目初始化

**Files:**
- Create: `src-tauri/Cargo.toml`
- Create: `src-tauri/tauri.conf.json`
- Create: `src-tauri/build.rs`
- Create: `src-tauri/src/main.rs`
- Create: `src-tauri/src/lib.rs`
- Create: `src-tauri/capabilities/default.json`
- Create: `src-tauri/icons/icon.png`

- [ ] **Step 1: 安装 Tauri CLI**

```bash
npm install -D @tauri-apps/cli@latest
```

- [ ] **Step 2: 使用 Tauri CLI 初始化项目**

```bash
npx tauri init --app-name BookTTS_XM --window-title "BookTTS_XM" --dev-url http://localhost:5173 --before-dev-command "npm run dev" --before-build-command "npm run build" --frontend-dist ../dist
```

- [ ] **Step 3: 编辑 tauri.conf.json 确认配置**

确认 `src-tauri/tauri.conf.json` 中的配置：
- `build.devUrl`: `http://localhost:5173`
- `build.frontendDist`: `../dist`
- `app.windows[0].title`: `BookTTS_XM`
- `app.windows[0].width`: `1200`
- `app.windows[0].height`: `800`

- [ ] **Step 4: 验证 Tauri 开发模式**

```bash
npm run tauri dev
```

Expected: 窗口打开并显示 Vue 前端页面

- [ ] **Step 5: 提交**

```bash
git add src-tauri/ package.json
git commit -m "feat: 初始化 Tauri 项目"
```

---

## Task 18: Tauri 后端进程管理

**Files:**
- Modify: `src-tauri/src/lib.rs`
- Modify: `src-tauri/src/main.rs`

- [ ] **Step 1: 在 lib.rs 中实现后端进程管理**

```rust
// src-tauri/src/lib.rs
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use tauri::Manager;

pub struct BackendProcess(Mutex<Option<Child>>);

#[tauri::command]
fn start_backend(state: tauri::State<BackendProcess>) -> Result<u16, String> {
    let mut child_guard = state.0.lock().map_err(|e| e.to_string())?;
    if child_guard.is_some() {
        return Ok(8000);
    }

    let child = Command::new("python")
        .args(["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"])
        .current_dir("../backend")
        .env("PYTHONPATH", ".")
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("Failed to start backend: {}", e))?;

    *child_guard = Some(child);
    Ok(8000)
}

#[tauri::command]
fn stop_backend(state: tauri::State<BackendProcess>) -> Result<(), String> {
    let mut child_guard = state.0.lock().map_err(|e| e.to_string())?;
    if let Some(mut child) = child_guard.take() {
        child.kill().map_err(|e| e.to_string())?;
    }
    Ok(())
}

pub fn run() {
    tauri::Builder::default()
        .manage(BackendProcess(Mutex::new(None)))
        .invoke_handler(tauri::generate_handler![start_backend, stop_backend])
        .setup(|app| {
            let app_handle = app.handle().clone();
            app.listen("tauri://close-requested", move |_event| {
                let state = app_handle.state::<BackendProcess>();
                let mut guard = state.0.lock().unwrap();
                if let Some(mut child) = guard.take() {
                    let _ = child.kill();
                }
                app_handle.exit(0);
            });
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
```

- [ ] **Step 2: 更新 main.rs**

```rust
// src-tauri/src/main.rs
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    lib::run();
}
```

- [ ] **Step 3: 验证 Tauri 编译**

```bash
cd src-tauri && cargo check
```

- [ ] **Step 4: 提交**

```bash
git add src-tauri/src/
git commit -m "feat: 实现 Tauri 后端进程管理（启动/停止 FastAPI）"
```

---

## Task 19: 系统托盘

**Files:**
- Modify: `src-tauri/src/lib.rs`
- Modify: `src-tauri/tauri.conf.json`

- [ ] **Step 1: 在 tauri.conf.json 中启用托盘**

在 `app` 对象中添加：

```json
{
  "app": {
    "trayIcon": {
      "iconPath": "icons/icon.png",
      "iconAsTemplate": true
    }
  }
}
```

- [ ] **Step 2: 在 lib.rs 中配置托盘菜单和关闭行为**

在 `setup` 闭包中添加托盘逻辑：

```rust
use tauri::menu::{MenuBuilder, MenuItemBuilder};
use tauri::tray::TrayIconBuilder;

// 在 setup 中：
let show_item = MenuItemBuilder::with_id("show", "显示窗口").build(app)?;
let quit_item = MenuItemBuilder::with_id("quit", "退出").build(app)?;
let menu = MenuBuilder::new(app).items(&[&show_item, &quit_item]).build()?;

let _tray = TrayIconBuilder::new()
    .menu(&menu)
    .on_menu_event(move |app, event| {
        match event.id().as_ref() {
            "show" => {
                if let Some(window) = app.get_webview_window("main") {
                    let _ = window.show();
                    let _ = window.set_focus();
                }
            }
            "quit" => {
                let state = app.state::<BackendProcess>();
                let mut guard = state.0.lock().unwrap();
                if let Some(mut child) = guard.take() {
                    let _ = child.kill();
                }
                app.exit(0);
            }
            _ => {}
        }
    })
    .build(app)?;
```

- [ ] **Step 3: 配置关闭按钮最小化到托盘**

在 `tauri.conf.json` 的 `windows` 中添加：

```json
{
  "app": {
    "windows": [
      {
        "visible": true,
        "width": 1200,
        "height": 800
      }
    ]
  }
}
```

在 lib.rs 的 setup 中拦截关闭事件，改为隐藏窗口：

```rust
if let Some(window) = app.get_webview_window("main") {
    let window_clone = window.clone();
    window.on_window_event(move |event| {
        if let tauri::WindowEvent::CloseRequested { api, .. } = event {
            api.prevent_close();
            let _ = window_clone.hide();
        }
    });
}
```

- [ ] **Step 4: 验证**

```bash
npm run tauri dev
```

Expected: 点击关闭按钮窗口隐藏到托盘，托盘右键可显示窗口或退出

- [ ] **Step 5: 提交**

```bash
git add src-tauri/
git commit -m "feat: 实现系统托盘（最小化到托盘、右键菜单）"
```

---

## Task 20: 系统通知

**Files:**
- Modify: `src-tauri/Cargo.toml`
- Modify: `src-tauri/capabilities/default.json`

- [ ] **Step 1: 添加 notification 插件**

```bash
cd src-tauri && cargo add tauri-plugin-notification
```

- [ ] **Step 2: 在 lib.rs 中注册插件**

```rust
// 在 Builder 中添加：
.plugin(tauri_plugin_notification::init())
```

- [ ] **Step 3: 配置权限**

在 `src-tauri/capabilities/default.json` 中添加 `notification:default` 权限。

- [ ] **Step 4: 在 Vue 前端调用通知**

在 `src/stores/jobs.ts` 的 `subscribeJobEvents` 的 `onDone` 回调中：

```typescript
import { sendNotification } from '@tauri-apps/api/notification'

// 在 subscribeJobEvents 的 onDone 中：
if (data.status === 'completed') {
  sendNotification({ title: 'BookTTS_XM', body: 'TTS 任务已完成' })
} else if (data.status === 'failed') {
  sendNotification({ title: 'BookTTS_XM', body: 'TTS 任务失败' })
}
```

- [ ] **Step 5: 安装前端 Tauri API 包**

```bash
npm install @tauri-apps/api @tauri-apps/plugin-notification
```

- [ ] **Step 6: 验证构建**

```bash
npm run build
```

- [ ] **Step 7: 提交**

```bash
git add src-tauri/ src/stores/jobs.ts package.json
git commit -m "feat: 添加系统通知（任务完成/失败时通知）"
```

---

## Task 21: 文件关联

**Files:**
- Modify: `src-tauri/tauri.conf.json`
- Modify: `src-tauri/src/lib.rs`

- [ ] **Step 1: 配置文件关联**

在 `tauri.conf.json` 中添加 `fileAssociations`：

```json
{
  "bundle": {
    "fileAssociations": [
      {
        "ext": ["txt"],
        "mimeType": "text/plain",
        "description": "Text files"
      }
    ]
  }
}
```

- [ ] **Step 2: 处理 deep-link 事件**

在 lib.rs 中监听文件打开事件：

```rust
// 在 setup 中：
let app_handle = app.handle().clone();
app.listen("tauri://file-drop", move |event| {
    if let tauri::Event::FileDrop { paths, .. } = event {
        if let Some(window) = app_handle.get_webview_window("main") {
            let _ = window.show();
            let _ = window.set_focus();
            let _ = window.emit("file-opened", paths);
        }
    }
});
```

- [ ] **Step 3: 前端监听文件打开事件**

在 `src/App.vue` 或 `UploadDialog.vue` 中：

```typescript
import { listen } from '@tauri-apps/api/event'

onMounted(async () => {
  await listen('file-opened', (event) => {
    const paths = event.payload as string[]
    if (paths.length > 0) {
      // 自动打开上传对话框并填充文件路径
      showUpload.value = true
    }
  })
})
```

- [ ] **Step 4: 验证构建**

```bash
npm run build
```

- [ ] **Step 5: 提交**

```bash
git add src-tauri/ src/
git commit -m "feat: 添加 .txt 文件关联（双击打开）"
```

---

## Task 22: 端到端验证

- [ ] **Step 1: 启动完整应用**

```bash
npm run tauri dev
```

- [ ] **Step 2: 验证核心流程**

1. 上传 TXT 文件 → 自动拆章成功
2. 查看书籍详情 → 章节列表显示正确
3. 配置语音模式 → 保存成功
4. 创建 TTS 任务 → 进度实时更新
5. 任务完成 → 系统通知弹出
6. 下载音频 → 文件下载成功

- [ ] **Step 3: 验证桌面特性**

1. 点击关闭按钮 → 窗口最小化到托盘
2. 托盘右键 → 显示窗口/退出
3. 双击 .txt 文件 → 应用打开并跳转上传

- [ ] **Step 4: 运行后端测试**

```bash
PYTHONPATH=backend pytest backend/tests/ -v
```

- [ ] **Step 5: 构建生产版本**

```bash
npm run tauri build
```

- [ ] **Step 6: 最终提交**

```bash
git add -A
git commit -m "chore: 完成 Tauri + Vue 桌面客户端重构"
```
