# BookTTS_XM

基于 [OmniVoice](https://github.com/k2-fsa/OmniVoice) 的有声小说制作桌面工具。上传 TXT 小说文件，自动拆分章节，配置语音模式后批量合成 WAV 音频。

采用 **Tauri 2.x + Vue 3** 架构，前端为 TypeScript SPA，后端为 FastAPI 纯 API 服务，由 Tauri 统一管理进程生命周期。

## 功能特性

### 核心功能

- **TXT 上传与解析** — 支持 UTF-8 / UTF-16 / GB18030 / Big5 编码，自动清理 BOM、多余空行、页码标记
- **智能章节拆分** — 识别 `第X章`、`序章`、`楔子` 等中文标题模式；无标题时按段落字数自动分章
- **章节校对** — 在线编辑章节标题和正文，支持拆分 / 合并章节、排除不需要的章节
- **三种语音模式**：
  - **Voice Cloning** — 上传 3-10 秒参考音频，零样本克隆目标声音
  - **Voice Design** — 通过文本描述声音属性（如 `female, young adult, high pitch, british accent`）
  - **Auto Voice** — 模型自动选择声音，无需任何参考
- **后台批量合成** — 内置 Worker 后台线程，按章节逐段合成，段间自动插入停顿
- **实时进度** — SSE 推送任务进度（逐段更新已完成分段数）
- **音频下载** — 单章 WAV 下载或整书 ZIP 打包下载

### 桌面功能

- **系统托盘** — 关闭窗口时最小化到托盘，托盘右键菜单可显示窗口或退出
- **系统通知** — 任务完成或失败时弹出系统通知
- **文件关联** — 双击 `.txt` 文件直接在 BookTTS_XM 中打开
- **进程管理** — Tauri 自动管理 FastAPI 后端进程的启动和停止

## 技术栈

| 层级 | 技术 |
|------|------|
| 桌面壳 | Tauri 2.x（Rust） |
| 前端 | Vue 3 + TypeScript + Pinia + Element Plus + Vite 6 |
| 后端 | FastAPI + Uvicorn（纯 API） |
| 数据库 | SQLite + SQLAlchemy 2.0 |
| TTS 引擎 | OmniVoice（零样本，646+ 语言） |
| 音频输出 | 24kHz WAV（soundfile + numpy） |
| 配置管理 | pydantic-settings（`.env` 文件） |
| 测试 | pytest + httpx |

## 目录结构

```
bookTTS_XM/
├── package.json                      # 前端依赖与脚本
├── vite.config.ts                    # Vite 构建配置
├── tsconfig.json                     # TypeScript 配置
├── index.html                        # SPA 入口 HTML
├── .env.example                      # 环境变量示例
├── pyproject.toml                    # Python 项目配置
├── src/                              # Vue 前端源码
│   ├── main.ts                       # Vue 应用入口
│   ├── App.vue                       # 根组件（布局 + 文件关联监听）
│   ├── router/index.ts               # Vue Router 路由配置
│   ├── api/                          # API 客户端层
│   │   ├── client.ts                 # Axios 实例（自动切换 dev/prod baseURL）
│   │   ├── books.ts                  # 书籍 / 章节 / 语音配置 API
│   │   ├── jobs.ts                   # 任务管理 / SSE / 下载 API
│   │   └── settings.ts              # 设置 API
│   ├── stores/                       # Pinia 状态管理
│   │   ├── books.ts                  # 书籍 CRUD
│   │   ├── jobs.ts                   # 任务管理 + SSE 订阅
│   │   ├── settings.ts              # 应用设置
│   │   └── fileAssociation.ts       # .txt 文件关联桥接
│   ├── components/                   # 通用组件
│   │   ├── AppLayout.vue             # VS Code 风格图标侧边栏布局
│   │   ├── UploadDialog.vue          # 上传对话框
│   │   ├── VoiceConfig.vue           # 语音模式配置面板
│   │   └── ProgressBar.vue           # 进度条组件
│   ├── views/                        # 页面视图
│   │   ├── Dashboard.vue             # 首页（最近书籍 + 运行中任务）
│   │   ├── BookList.vue              # 书籍列表
│   │   ├── BookDetail.vue            # 书籍详情（章节编辑 + 语音配置）
│   │   ├── JobList.vue               # 任务列表
│   │   ├── JobDetail.vue             # 任务详情（SSE 实时进度）
│   │   └── Settings.vue              # 应用设置
│   └── utils/
│       └── status.ts                 # 状态文本/类型映射工具
├── src-tauri/                        # Tauri Rust 源码
│   ├── Cargo.toml                    # Rust 依赖
│   ├── tauri.conf.json               # Tauri 配置（窗口、托盘、文件关联）
│   ├── capabilities/default.json     # 权限声明
│   └── src/
│       ├── main.rs                   # Rust 入口
│       └── lib.rs                    # 核心逻辑（进程管理、托盘、通知、文件关联）
├── backend/                          # FastAPI 后端
│   └── app/
│       ├── main.py                   # FastAPI 应用入口（纯 API，含 Worker 启动）
│       ├── core/
│       │   └── config.py             # 配置（OmniVoice 参数）
│       ├── db/
│       │   ├── models.py             # ORM 模型
│       │   └── session.py            # SQLAlchemy 会话管理
│       ├── api/routes/
│       │   ├── books.py              # 书籍 / 章节 / Voice 配置 API
│       │   ├── jobs.py               # 任务创建、查询、取消、SSE 进度
│       │   └── settings.py           # 设置读取与更新 API
│       ├── services/
│       │   ├── file_parser.py        # TXT 解析与文本归一化
│       │   ├── chapter_splitter.py   # 章节拆分
│       │   ├── text_segmenter.py     # 文本分段（按标点拆成短句）
│       │   ├── tts_adapter.py        # OmniVoice TTS 适配器
│       │   └── storage.py            # 文件存储路径管理
│       └── workers/
│           └── tts_worker.py         # TTS 合成 Worker
└── backend/tests/                    # 测试
    ├── conftest.py
    ├── test_chapter_splitter.py
    ├── test_books_api.py
    └── test_jobs.py
```

## 快速开始

### 环境要求

- **Node.js** >= 18
- **Python** >= 3.10
- **Rust** >= 1.75（Tauri 2.x 要求）
- **CUDA**（可选，GPU 加速推理）

### 1. 安装前端依赖

```bash
npm install
```

### 2. 安装 Python 依赖

```bash
# 基础依赖（不含 OmniVoice）
pip install -e .

# 如需 OmniVoice TTS 引擎
pip install omnivoice

# 开发 / 测试依赖
pip install -e ".[dev]"
```

### 3. 下载 OmniVoice 模型

```bash
# 方式一：通过 huggingface-cli
huggingface-cli download k2-fsa/OmniVoice --local-dir E:/models/OmniVoice

# 方式二：国内镜像
export HF_ENDPOINT=https://hf-mirror.com
huggingface-cli download k2-fsa/OmniVoice --local-dir E:/models/OmniVoice
```

### 4. 配置环境变量

复制 `.env.example` 为 `.env`，按需修改：

```env
# 数据存储目录
DATA_ROOT=./data

# OmniVoice 模型路径（本地目录或 HuggingFace ID）
OMNIVOICE_MODEL_ID=E:/models/OmniVoice
OMNIVOICE_DEVICE=cuda:0          # 无 GPU 时设为 cpu
OMNIVOICE_DTYPE=float16          # CPU 推荐 float32

# TTS 推理参数
TTS_NUM_STEPS=32                 # 推理步数，越大质量越高但越慢
TTS_GUIDANCE_SCALE=2.0           # 引导强度
TTS_SPEED=1.0                    # 语速（1.0 为正常）
```

### 5. 启动开发模式

```bash
# 同时启动 Vite 前端 + FastAPI 后端 + Tauri 桌面壳
npm run tauri dev
```

Tauri 会自动：
- 启动 Vite 开发服务器（`localhost:5173`）
- 启动 FastAPI 后端（`localhost:8000`）
- 打开桌面窗口，加载前端页面

### 6. 构建生产版本

```bash
npm run tauri build
```

构建产物位于 `src-tauri/target/release/bundle/`，包含 Windows 安装包（`.msi` / `.exe`）。

## 使用流程

1. **启动应用** — 双击桌面图标，或运行 `npm run tauri dev`
2. **上传小说** — 点击首页"上传"按钮，输入书名，选择 TXT 文件
3. **配置语音** — 在书籍详情页选择语音模式（clone / design / auto），按需上传参考音频或输入声音描述
4. **校对章节** — 检查自动拆分的章节，可修改标题 / 正文、合并 / 排除章节
5. **开始合成** — 勾选需要合成的章节，点击"开始 TTS 合成"
6. **查看进度** — 跳转到任务详情页，实时查看合成进度
7. **试听下载** — 合成完成后，可在线试听或下载单章 WAV / 整书 ZIP

## API 接口

后端运行在 `http://127.0.0.1:8000`，提供以下 REST API：

### 书籍管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/books` | 获取书籍列表 |
| POST | `/api/books` | 上传 TXT 创建书籍（multipart form） |
| GET | `/api/books/{book_id}` | 获取书籍详情及章节列表 |
| DELETE | `/api/books/{book_id}` | 删除书籍及其全部关联数据 |
| PATCH | `/api/chapters/{chapter_id}` | 更新章节标题 / 正文 / 排除状态 |
| POST | `/api/books/{book_id}/chapters/merge` | 合并多个章节 |
| POST | `/api/books/{book_id}/chapters/split` | 拆分单个章节 |

### 语音配置

| 方法 | 路径 | 说明 |
|------|------|------|
| PATCH | `/api/books/{book_id}/voice` | 更新语音模式及参数 |
| POST | `/api/books/{book_id}/reference-audio` | 上传 / 替换参考音频 |

### 任务管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/jobs` | 获取任务列表 |
| POST | `/api/books/{book_id}/jobs` | 创建 TTS 任务 |
| GET | `/api/jobs/{job_id}` | 查询任务状态 |
| POST | `/api/jobs/{job_id}/cancel` | 取消任务 |
| DELETE | `/api/jobs/{job_id}` | 删除任务及其音频文件 |
| GET | `/api/jobs/{job_id}/events` | SSE 实时进度流 |
| GET | `/api/chapters/{chapter_id}/audio` | 下载 / 播放单章 WAV |
| GET | `/api/books/{book_id}/download` | 下载整书 ZIP |

### 设置

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/settings` | 获取当前配置 |
| PATCH | `/api/settings` | 更新配置（写入 `.env` 并刷新缓存） |

## 配置项一览

| 环境变量 | 默认值 | 说明 |
|----------|--------|------|
| `DATA_ROOT` | `./data` | 数据存储根目录 |
| `DATABASE_URL` | `sqlite:///data/app.db` | 数据库连接 URL |
| `OMNIVOICE_MODEL_ID` | `E:/models/OmniVoice` | 模型路径（本地目录或 HuggingFace ID） |
| `OMNIVOICE_DEVICE` | `cuda:0` | 推理设备（`cpu` / `cuda:0`） |
| `OMNIVOICE_DTYPE` | `float16` | 模型精度（`float16` / `bfloat16` / `float32`） |
| `TTS_NUM_STEPS` | `32` | 推理步数 |
| `TTS_GUIDANCE_SCALE` | `2.0` | 引导强度 |
| `TTS_SPEED` | `1.0` | 语速倍率 |
| `UPLOAD_MAX_MEGABYTES` | `256` | 上传文件大小限制（MB） |
| `WORKER_POLL_SECONDS` | `2.0` | Worker 轮询间隔（秒） |
| `SEGMENT_TARGET_CHARS` | `140` | 分段目标字数 |
| `SEGMENT_MAX_CHARS` | `220` | 分段最大字数 |

## 运行测试

```bash
# 设置 Python 路径
set PYTHONPATH=D:\project\bookTTS_XM\backend

# 运行全部测试
pytest
```

14 个测试用例覆盖：

- 章节拆分（标题识别、前言处理、回退拆分）
- 书籍 CRUD 流程（上传、更新、拆分、合并）
- Voice 配置 API（模式切换、参考音频上传）
- 任务创建验证（auto / clone / design 模式前置条件）
- Worker 合成流程（成功路径、失败路径）
- 任务取消（排队中取消、运行中取消）

## 架构说明

### 进程模型

```
┌─────────────────────────────────────────────────┐
│                  Tauri (Rust)                    │
│  ┌──────────────┐    ┌────────────────────────┐ │
│  │  系统托盘     │    │   WebView (Vue SPA)    │ │
│  │  文件关联     │    │   http://localhost:5173 │ │
│  │  系统通知     │    │         ↕ API          │ │
│  └──────────────┘    └────────────────────────┘ │
│         │                       │                │
│         │ 管理进程              │ HTTP            │
│         ↓                       ↓                │
│  ┌────────────────────────────────────────────┐ │
│  │          FastAPI (Python)                   │ │
│  │          http://127.0.0.1:8000              │ │
│  │  ┌─────────┐  ┌──────────┐  ┌──────────┐  │ │
│  │  │ Books   │  │ Jobs     │  │ Settings │  │ │
│  │  │ API     │  │ API+SSE  │  │ API      │  │ │
│  │  └────┬────┘  └────┬─────┘  └──────────┘  │ │
│  │       │            │                        │ │
│  │  ┌────┴────────────┴───────┐               │ │
│  │  │    TTS Worker (线程)     │               │ │
│  │  │    OmniVoice Engine     │               │ │
│  │  └─────────────────────────┘               │ │
│  └────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────┘
```

### 开发模式 vs 生产模式

| 方面 | 开发模式 (`npm run tauri dev`) | 生产模式 (`npm run tauri build`) |
|------|-------------------------------|----------------------------------|
| 前端 | Vite dev server (`localhost:5173`) | 内嵌在 Tauri WebView 中（`../dist`） |
| 后端 | 需手动启动 `uvicorn` | Tauri 自动启动/停止 `uvicorn` |
| API 代理 | Vite proxy → `localhost:8000` | 直连 `http://127.0.0.1:8000` |
| 热更新 | 前端热更新，后端需重启 | 无热更新 |

### 关键设计决策

- **模型懒加载** — `OmniVoiceAdapter.ensure_model_loaded()` 在首次调用 TTS 时才导入 torch 和加载模型，启动时不需要安装 OmniVoice
- **事务边界划分** — Worker 先开短会话领取任务（设为 "running"），关闭后执行耗时合成，再开新会话更新进度，避免长时间占用数据库连接
- **Settings 缓存** — `get_settings()` 使用 `@lru_cache`，Settings API 更新配置后自动清除缓存
- **SSE 进度推送** — 任务创建后通过 Server-Sent Events 实时推送合成进度，前端 Pinia store 自动管理订阅和清理

## 许可证

MIT
