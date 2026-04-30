# BookTTS_XM

基于 [OmniVoice](https://github.com/k2-fsa/OmniVoice) 的有声小说制作工具。上传 TXT 小说文件，自动拆分章节，配置语音模式后批量合成 WAV 音频。

## 功能概述

- **Dashboard 首页**：首页展示最近书籍和最近任务概览，支持快速上传，一目了然掌握系统全貌
- **TXT 上传与解析**：支持 UTF-8 / UTF-16 / GB18030 / Big5 编码，自动清理 BOM、多余空行、页码标记
- **智能章节拆分**：识别 `第X章`、`序章`、`楔子` 等中文标题模式；无标题时按段落字数自动分章
- **章节校对**：在线编辑章节标题和正文，支持拆分 / 合并章节、排除不需要的章节；章节列表支持分页浏览（每页 20 章）
- **章节试听**：已合成音频的章节旁显示播放按钮，点击即可在线试听，支持互斥播放（同时只播放一个）
- **三种语音模式**：
  - **Voice Cloning**：上传 3-10 秒参考音频，克隆目标声音
  - **Voice Design**：通过文本描述声音属性（如 `female, young adult, high pitch, british accent`）
  - **Auto Voice**：模型自动选择声音，无需任何参考
- **后台批量合成**：内置 Worker 后台线程，按章节逐段合成，段间自动插入停顿
- **实时进度**：SSE 推送任务进度（逐段更新已完成分段数）
- **音频下载**：单章 WAV 下载或整书 ZIP 打包下载

## 技术栈

| 组件 | 技术 |
|------|------|
| 后端框架 | FastAPI + Uvicorn |
| 模板引擎 | Jinja2（服务端渲染） |
| 数据库 | SQLite + SQLAlchemy 2.0 |
| TTS 引擎 | OmniVoice（零样本，646+ 语言） |
| 音频输出 | 24kHz WAV（soundfile + numpy） |
| 配置管理 | pydantic-settings（`.env` 文件） |
| 测试 | pytest + httpx |

## 目录结构

```
bookTTS_XM/
├── pyproject.toml                    # 项目配置与依赖
├── .env.example                      # 环境变量示例
├── .gitignore
├── data/                             # 运行时数据（SQLite、书籍、音频）
├── backend/
│   └── app/
│       ├── main.py                   # FastAPI 应用入口（含 Worker 启动）
│       ├── core/
│       │   └── config.py             # 配置（OmVoice 参数）
│       ├── db/
│       │   ├── models.py             # ORM 模型（Book, Chapter, NarratorProfile, TTSJob, AudioAsset）
│       │   └── session.py            # SQLAlchemy 会话管理
│       ├── api/routes/
│       │   ├── pages.py              # 页面路由（Jinja2 渲染）
│       │   ├── books.py              # 书籍 / 章节 / Voice 配置 API
│       │   └── jobs.py               # 任务创建、查询、取消、SSE 进度
│       ├── services/
│       │   ├── file_parser.py        # TXT 解析与文本归一化
│       │   ├── chapter_splitter.py   # 章节拆分
│       │   ├── text_segmenter.py     # 文本分段（按标点拆成短句）
│       │   ├── tts_adapter.py        # OmniVoice TTS 适配器
│       │   └── storage.py            # 文件存储路径管理
│       ├── workers/
│       │   └── tts_worker.py         # TTS 合成 Worker（随 Web 服务一同启动）
│       ├── templates/                # Jinja2 HTML 模板
│       │   ├── home.html             # 首页 Dashboard（快速上传 + 最近书籍/任务）
│       │   ├── upload.html           # 上传页（旧版，已迁移至 home.html）
│       │   ├── book_list.html
│       │   ├── book_detail.html      # 章节校对（分页） + 音频试听 + Voice 配置 UI
│       │   ├── job_list.html
│       │   └── job_detail.html       # SSE 实时进度
│       └── static/
│           ├── styles.css
│           └── app.js
└── backend/tests/                    # 测试
    ├── conftest.py
    ├── test_chapter_splitter.py
    ├── test_books_api.py
    └── test_jobs.py
```

## 快速开始

### 1. 安装依赖

```bash
cd D:\project\bookTTS_XM

# 基础依赖（不含 OmniVoice）
pip install -e .

# 如需 OmniVoice TTS 引擎
pip install omnivoice

# 开发 / 测试依赖
pip install -e ".[dev]"
```

### 2. 下载 OmniVoice 模型

模型已下载到本地目录 `E:\models\OmniVoice`。如需从 HuggingFace 重新下载：

```bash
# 方式一：通过 huggingface-cli
huggingface-cli download k2-fsa/OmniVoice --local-dir E:/models/OmniVoice

# 方式二：国内镜像
export HF_ENDPOINT=https://hf-mirror.com
huggingface-cli download k2-fsa/OmniVoice --local-dir E:/models/OmniVoice
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env`，按需修改：

```bash
cp .env.example .env
```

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

### 4. 启动服务

```bash
# 设置 Python 路径（确保从项目根目录运行）
set PYTHONPATH=D:\project\bookTTS_XM\backend

# 启动服务（Web + TTS Worker 一体化）
uvicorn app.main:app --reload --port 8000
```

访问 http://localhost:8000 进入首页 Dashboard。TTS Worker 作为守护线程随服务一同启动，无需单独启动。

## 使用流程

1. **上传小说**：在首页 Dashboard 顶部输入书名，选择 TXT 文件，点击"上传并拆章"；上传后自动跳转到书籍详情页
2. **配置语音**：在书籍详情页顶部选择语音模式
   - Voice Cloning：上传参考音频 + 填写对应文本
   - Voice Design：输入声音描述（如 `male, deep voice, slow pace`）
   - Auto Voice：直接使用，无需配置
3. **校对章节**：检查自动拆分的章节，可修改标题 / 正文、拆分 / 合并、排除不需要的章节；章节较多时通过底部页码翻页浏览
4. **创建任务**：勾选需要合成的章节，点击"创建 TTS 任务"
5. **查看进度**：跳转到任务详情页，通过 SSE 实时查看合成进度
6. **试听与下载**：合成完成后，章节列表"音频"列出现播放按钮，点击即可在线试听；也可下载单章 WAV 或整书 ZIP

## API 接口

### 书籍管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/books` | 上传 TXT 创建书籍（multipart form） |
| GET | `/api/books/{book_id}` | 获取书籍信息及章节列表 |
| GET | `/api/books/{book_id}/chapters` | 获取书籍全部章节（含正文） |
| PATCH | `/api/chapters/{chapter_id}` | 更新章节标题 / 正文 / 排除状态 |
| POST | `/api/books/{book_id}/chapters/merge` | 合并多个章节 |
| POST | `/api/books/{book_id}/chapters/split` | 拆分单个章节 |
| DELETE | `/api/books/{book_id}` | 删除书籍及其全部关联数据（章节、任务、音频文件） |

### 页面路由（非 API，供浏览器访问）

| 路径 | 说明 |
|------|------|
| `/` | 首页 Dashboard（快速上传 + 最近书籍 / 任务概览） |
| `/books` | 书籍列表页 |
| `/books/{book_id}` | 书籍详情页，支持 `?page=N` 分页（每页 20 章） |
| `/jobs` | 任务列表页 |
| `/jobs/{job_id}` | 任务详情页（SSE 实时进度） |

### 语音配置

| 方法 | 路径 | 说明 |
|------|------|------|
| PATCH | `/api/books/{book_id}/voice` | 更新语音模式及参数 |
| POST | `/api/books/{book_id}/reference-audio` | 上传 / 替换参考音频 |

`PATCH /api/books/{book_id}/voice` 请求体：

```json
{
  "voice_mode": "clone | design | auto",
  "reference_text": "参考音频对应的文本（clone 模式可选）",
  "instruct_text": "声音描述（design 模式必填）"
}
```

### 任务管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/books/{book_id}/jobs` | 创建 TTS 任务 |
| GET | `/api/jobs/{job_id}` | 查询任务状态 |
| POST | `/api/jobs/{job_id}/cancel` | 取消任务 |
| DELETE | `/api/jobs/{job_id}` | 删除任务及其音频文件（运行中的任务需先取消） |
| GET | `/api/jobs/{job_id}/events` | SSE 实时进度流 |
| GET | `/api/chapters/{chapter_id}/audio` | 下载 / 播放单章 WAV |
| GET | `/api/books/{book_id}/download` | 下载整书 ZIP |

## 数据模型

### NarratorProfile（核心变更）

相比原始 bookTTS 项目，`NarratorProfile` 表新增了两个字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `voice_mode` | String(32) | `"clone"` / `"design"` / `"auto"`，默认 `"auto"` |
| `instruct_text` | Text (nullable) | Voice Design 模式的声音描述文本 |

移除了 `embedding_path` 字段（OmniVoice 零样本克隆不需要预计算 embedding）。

### 其他模型

- **Book**：书籍元数据（标题、源文件路径、状态）
- **Chapter**：章节内容（标题、正文、字数、拆分置信度、排除标记）
- **TTSJob**：合成任务（状态、选中章节、进度计数器、错误信息）
- **AudioAsset**：音频资产（文件路径、时长、关联章节和任务）

## 语音模式详解

### Voice Cloning（声音克隆）

- 需要上传一段 3-10 秒的参考音频（WAV 格式推荐）
- 可选填写参考音频对应的文本，有助于提高克隆质量
- OmniVoice 通过零样本方式从参考音频中提取声音特征，无需预训练
- 适合需要复现特定人声的场景

### Voice Design（声音设计）

- 通过自然语言描述目标声音的属性
- 描述示例：
  - `female, young adult, high pitch, british accent`
  - `male, deep voice, slow pace, calm tone`
  - `elderly woman, warm voice, gentle speaking`
- 适合没有参考音频但对声音有明确要求的场景

### Auto Voice（自动语音）

- 无需任何参考，模型自动选择适合的声音
- 适合快速预览或对声音无特殊要求的场景

## 运行测试

```bash
pytest
```

全部 14 个测试用例覆盖：

- 章节拆分（标题识别、前言处理、回退拆分）
- 书籍 CRUD 流程（上传、更新、拆分、合并）
- Voice 配置 API（模式切换、参考音频上传）
- 任务创建验证（auto / clone / design 模式前置条件）
- Worker 合成流程（成功路径、失败路径）
- 任务取消（排队中取消、运行中取消）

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

## 与 bookTTS（Qwen3-TTS 版）的主要差异

| 项目 | bookTTS（Qwen3-TTS） | bookTTS_XM（OmniVoice） |
|------|----------------------|--------------------------|
| TTS 引擎 | Qwen3-TTS（本地模型） | OmniVoice（本地模型 / HuggingFace） |
| 语音模式 | 固定为模型类型决定 | 运行时切换 clone / design / auto |
| 克隆方式 | 预计算 speaker embedding | 零样本，直接传音频路径 |
| 启动时校验 | 需要本地模型目录存在 | 模型懒加载，无需启动校验 |
| 输出采样率 | 依模型而定 | 固定 24kHz |
| 语言支持 | 中文为主 | 646+ 语言 |
| 服务架构 | Web + Worker 分别启动 | Web + Worker 一体化（后台线程） |
