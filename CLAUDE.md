# CLAUDE.md

本文件为 Claude Code (claude.ai/code) 在本仓库中工作提供指引。

## 项目简介

BookTTS_XM 是一个基于 OmniVoice 的有声小说制作工具，采用服务端渲染（FastAPI + Jinja2）。用户上传 TXT 小说，系统自动拆分章节，然后批量合成 WAV 音频，支持三种语音模式（clone/design/auto）。

## 常用命令

```bash
# 启动开发服务器（TTS Worker 作为守护线程一同启动）
set PYTHONPATH=D:\project\bookTTS_XM\backend
uvicorn app.main:app --reload --port 8000

# 运行全部测试
pytest

# 运行单个测试文件
pytest backend/tests/test_books_api.py

# 运行单个测试用例
pytest backend/tests/test_books_api.py::test_name
```

## 架构概览

**技术栈**：FastAPI + Jinja2（SSR）+ SQLite / SQLAlchemy 2.0 + OmniVoice TTS

**入口**：`backend/app/main.py` — 创建 FastAPI 应用，挂载静态文件，注册路由，通过 `lifespan` 在后台线程启动 TTS Worker。

**路由组织**（3 个路由模块，位于 `backend/app/api/routes/`）：
- `pages.py` — HTML 页面路由（Jinja2 模板渲染，`include_in_schema=False`）
- `books.py` — `/api` 前缀的 REST API，负责书籍、章节、语音配置
- `jobs.py` — `/api` 前缀的 REST API，负责 TTS 任务、SSE 进度推送、音频下载

**核心服务**（`backend/app/services/`）：
- `chapter_splitter.py` — 通过正则识别中文标题模式，将原始文本拆分为章节草稿
- `text_segmenter.py` — 将章节内容按标点拆分为短段落供 TTS 合成（目标约 140 字）
- `tts_adapter.py` — 封装 OmniVoice 模型，懒加载，处理三种语音模式
- `storage.py` — 管理 `data/books/{book_id}/` 下的文件存储路径

**TTS Worker**（`backend/app/workers/tts_worker.py`）：轮询数据库中的排队任务，逐章节合成，通过回调函数按段落更新进度。以守护线程运行，非独立进程。

**模板**（`backend/app/templates/`）：6 个 Jinja2 HTML 文件，页面 JS 均为内联脚本，无前端构建步骤。

## 关键设计模式

- **模型懒加载**：`OmniVoiceAdapter.ensure_model_loaded()` — 模型和 torch 在首次调用 TTS 时才导入和加载，启动时不需要安装 OmniVoice。
- **事务边界划分**：Worker 先开短会话领取任务（设为 "running"），关闭后执行耗时合成，再开新会话更新进度。避免长时间占用数据库连接。
- **Settings 缓存**：`get_settings()` 使用 `@lru_cache`。测试中 monkeypatch 环境变量后必须调用 `get_settings.cache_clear()`（见 `conftest.py`）。
- **测试隔离**：测试通过 `tmp_path` 创建独立的 `DATA_ROOT`，`app_env` fixture 为每个测试创建全新的 SQLite 数据库。

## 环境变量

所有配置通过 `.env` 文件管理（参见 `.env.example`），关键变量：
- `OMNIVOICE_MODEL_ID` — 模型本地路径或 HuggingFace ID
- `OMNIVOICE_DEVICE` — 推理设备（`cuda:0` 或 `cpu`）
- `OMNIVOICE_DTYPE` — 模型精度（`float16` / `bfloat16` / `float32`）
- `SEGMENT_TARGET_CHARS` / `SEGMENT_MAX_CHARS` — 控制 TTS 分段字数
