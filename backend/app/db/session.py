from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.models import Base


@lru_cache(maxsize=1)
def get_engine():
    """
    获取全局 SQLAlchemy 引擎实例（单例模式）。

    使用 @lru_cache 确保整个应用只创建一个引擎实例。
    对于 SQLite 数据库，需要设置 check_same_thread=False，
    因为 FastAPI 的请求可能在不同线程中处理。
    """
    settings = get_settings()
    # SQLite 需要禁用线程检查，因为 FastAPI 使用线程池处理请求
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    return create_engine(settings.database_url, connect_args=connect_args, future=True)


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """
    获取全局会话工厂（单例模式）。

    配置说明：
    - autoflush=False: 禁用自动刷新，需要显式调用 flush() 或 commit()
    - autocommit=False: 禁用自动提交，需要显式调用 commit()
    - expire_on_commit=False: 提交后不自动过期对象属性，避免提交后访问延迟加载的属性
    """
    return sessionmaker(bind=get_engine(), autoflush=False, autocommit=False, expire_on_commit=False)


def init_db() -> None:
    """
    初始化数据库，创建所有表结构。

    如果表已存在则跳过。通常在应用启动时调用。
    """
    Base.metadata.create_all(bind=get_engine())


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI 依赖注入用的数据库会话生成器。

    用法：
        @app.get("/endpoint")
        def endpoint(db: Session = Depends(get_db)):
            ...

    使用 yield 语法，请求处理完成后自动关闭会话。
    """
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """
    带事务管理的数据库会话上下文管理器。

    用法：
        with session_scope() as db:
            db.add(obj)
            # 自动 commit，异常时自动 rollback

    与 get_db() 不同，此方法用于非请求上下文（如 TTS Worker 后台线程）。
    """
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def reset_session_state() -> None:
    """
    重置引擎和会话工厂的缓存状态。

    主要用于测试：当 monkeypatch 修改了环境变量（如 DATABASE_URL）后，
    需要调用此函数使新的配置生效。
    """
    get_session_factory.cache_clear()
    engine = None
    try:
        engine = get_engine()
    except Exception:
        engine = None
    get_engine.cache_clear()
    # 释放旧引擎的连接池资源
    if engine is not None:
        engine.dispose()
