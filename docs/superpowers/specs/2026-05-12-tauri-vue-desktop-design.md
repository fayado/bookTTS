# BookTTS_XM 桌面客户端重构设计文档

## 概述

将 BookTTS_XM 从 FastAPI + Jinja2 SSR 网页应用重构为 Tauri + Vue3 桌面客户端。后端保留 FastAPI 作为纯 API 服务，前端用 Vue3 重写为 SPA，Tauri 提供桌面窗口壳和系统级功能。

## 技术栈

| 层 | 技术选型 |
|---|---|
| 桌面壳 | Tauri 2.x (Rust) |
| 前端框架 | Vue 3 + TypeScript + Composition API |
| 状态管理 | Pinia |
| 路由 | Vue Router 4 |
| UI 组件库 | Element Plus |
| 构建工具 | Vite 6 |
| 后端 | FastAPI（纯 API，移除 SSR） |
| 数据库 | SQLite + SQLAlchemy 2.0（不变） |
| TTS 引擎 | OmniVoice（不变） |

## 目录结构

```
bookTTS_XM/
├── src-tauri/              # Tauri Rust 代码
│   ├── src/
│   │   ├── main.rs         # 窗口管理、托盘、文件关联
│   │   └── lib.rs          # Tauri 命令
│   ├── Cargo.toml
│   └── tauri.conf.json
├── src/                    # Vue3 前端源码
│   ├── App.vue
│   ├── main.ts
│   ├── router/index.ts     # Vue Router 配置
│   ├── stores/             # Pinia 状态管理
│   │   ├── books.ts
│   │   ├── jobs.ts
│   │   └── settings.ts
│   ├── views/              # 页面组件
│   │   ├── Dashboard.vue
│   │   ├── BookList.vue
│   │   ├── BookDetail.vue
│   │   ├── JobList.vue
│   │   ├── JobDetail.vue
│   │   └── Settings.vue
│   ├── components/         # 通用组件
│   │   ├── AppLayout.vue   # 图标侧边栏布局
│   │   ├── ChapterEditor.vue
│   │   ├── VoiceConfig.vue
│   │   ├── ProgressBar.vue
│   │   └── UploadDialog.vue
│   └── api/                # 后端 API 调用封装
│       ├── client.ts       # axios 实例
│       ├── books.ts
│       ├── jobs.ts
│       └── settings.ts
├── backend/                # FastAPI 后端（精简）
│   └── app/
│       ├── main.py         # 纯 API，无页面路由
│       ├── api/routes/
│       │   ├── books.py    # 保留，纯 JSON
│       │   └── jobs.py     # 保留，纯 JSON
│       ├── services/       # 不变
│       ├── db/             # 不变
│       ├── core/           # 不变
│       └── workers/        # 不变
├── package.json
├── vite.config.ts
└── tsconfig.json
```

## 页面规划

| 路由 | 页面 | 功能 |
|---|---|---|
| `/` | Dashboard | 上传入口、最近书籍、进行中任务概览 |
| `/books` | 书籍列表 | 所有书籍列表、搜索、删除 |
| `/books/:id` | 书籍详情 | 章节列表编辑、语音配置、创建 TTS 任务 |
| `/jobs` | 任务列表 | 任务历史、按状态筛选 |
| `/jobs/:id` | 任务详情 | 实时进度（SSE）、取消任务、下载音频 |
| `/settings` | 设置 | 模型路径、推理设备、TTS 参数配置 |

## UI 布局

采用图标侧边栏布局（VS Code 风格）：

- **左侧**：60px 宽图标侧边栏，包含导航图标（首页、书籍、任务、设置）
- **右侧**：主内容区域，由 Vue Router 控制页面切换
- **侧边栏底部**：应用图标/logo

## 桌面特性

### 系统托盘

- 点击关闭按钮时最小化到系统托盘而非退出
- 托盘右键菜单：显示窗口 / 退出
- 托盘图标显示任务进行中状态（可选动态图标）

### 系统通知

- TTS 任务完成时弹出系统原生通知
- 任务失败时弹出错误通知
- 通过 Tauri `notification` 插件实现

### 文件关联

- 注册 `.txt` 文件类型关联
- 双击 `.txt` 文件用 BookTTS_XM 打开，自动填充到上传表单
- 通过 Tauri `deep-link` 或文件关联配置实现

## 后端 API 调整

### 移除

- `pages.py`（HTML 页面路由）
- `templates/` 目录（Jinja2 模板）
- `static/` 目录（CSS、JS）
- `main.py` 中的静态文件挂载和 Jinja2 相关代码

### 保留

- `books.py`：书籍 CRUD、章节操作、语音配置（纯 JSON API）
- `jobs.py`：任务管理、SSE 进度、音频下载（纯 JSON API）
- 所有 `services/`、`db/`、`workers/`、`core/` 不变

### 新增

- `GET /api/settings` — 读取当前 TTS 配置
- `PATCH /api/settings` — 更新 TTS 配置

### 调整

- 文件上传仍使用 `multipart/form-data`
- 文件下载改为返回文件路径，由前端通过 Tauri API 调用系统文件对话框保存
- 或保留 FileResponse 供 Tauri 的 WebView 直接下载

## 前端通信

- Vue 前端通过 `http://127.0.0.1:{port}` 访问 FastAPI 后端
- 后端端口由 Tauri 启动子进程时动态分配（或固定为 8000）
- SSE 进度推送保持不变，前端使用 `EventSource` 接收
- 文件上传使用 `FormData` + `fetch`

## 后端进程管理

Tauri 的 Rust 侧负责：

1. 应用启动时 spawn FastAPI 子进程（`uvicorn app.main:app --port {port}`）
2. 应用退出时 kill 子进程
3. 子进程崩溃时自动重启（可选）

## 数据存储

- SQLite 数据库路径不变（`data/app.db`）
- 书籍文件、音频文件存储路径不变（`data/books/`）
- 配置从 `.env` 文件读取，设置页面可修改并写回

## 不变的部分

以下模块保持不变，直接复用：

- `backend/app/services/chapter_splitter.py`
- `backend/app/services/text_segmenter.py`
- `backend/app/services/tts_adapter.py`
- `backend/app/services/storage.py`
- `backend/app/services/file_parser.py`
- `backend/app/db/models.py`
- `backend/app/db/session.py`
- `backend/app/core/config.py`
- `backend/app/workers/tts_worker.py`
- 所有测试文件（需适配 API 路径变更）
