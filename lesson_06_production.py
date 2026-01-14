"""
第六課：生產環境準備與最佳實踐

在這一課中，我們將學習：
1. 測試（單元測試、集成測試、測試覆蓋率）
2. 性能優化（緩存、連接池、異步優化）
3. 配置管理（環境變數、配置文件）
4. 日誌與監控（結構化日誌、APM）
5. 安全最佳實踐（安全 headers、速率限制）
6. API 文檔優化（自定義文檔、API 版本管理）
7. 部署策略（Docker、CI/CD）
8. 性能測試與調優

這是成為 Senior FastAPI 開發者的最後一步！
"""

from fastapi import FastAPI, HTTPException, Depends, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta, timezone
from contextlib import asynccontextmanager
from functools import lru_cache, wraps
import time
import logging
import hashlib
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import select
import json

# ============================================================
# 配置管理（最佳實踐）
# ============================================================

class Settings(BaseSettings):
    """
    應用配置
    
    學習重點：
    - 使用 pydantic-settings 管理配置
    - 自動從環境變數讀取
    - 支持 .env 文件
    - 類型驗證和默認值
    
    使用方式：
    1. 創建 .env 文件：
       APP_NAME="我的 API"
       DEBUG=True
       DATABASE_URL="postgresql+asyncpg://..."
    
    2. 配置會自動載入
    """
    # 應用基本配置
    APP_NAME: str = "Production Ready API"
    VERSION: str = "6.0.0"
    DEBUG: bool = False
    
    # 數據庫配置
    DATABASE_URL: str = "sqlite+aiosqlite:///./production.db"
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10
    
    # Redis 配置
    REDIS_URL: str = "redis://localhost:6379"
    CACHE_TTL: int = 300  # 5 分鐘
    
    # 安全配置
    SECRET_KEY: str = "change-this-in-production"
    ALLOWED_HOSTS: List[str] = ["localhost", "127.0.0.1"]
    
    # 速率限制
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60  # 秒
    
    # 日誌配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # json 或 text
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    
    # API 文檔
    DOCS_ENABLED: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """
    獲取配置（單例模式）
    
    學習重點：
    - 使用 lru_cache 確保只創建一次
    - 配置對象可重用
    - 避免重複讀取環境變數
    """
    return Settings()


# ============================================================
# 結構化日誌
# ============================================================

class JSONFormatter(logging.Formatter):
    """
    JSON 格式日誌
    
    學習重點：
    - 結構化日誌便於解析和分析
    - 適合日誌聚合工具（如 ELK、Datadog）
    - 包含上下文信息
    """
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # 添加異常信息
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # 添加額外字段
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id
        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id
        
        return json.dumps(log_data, ensure_ascii=False)


def setup_logging(settings: Settings):
    """配置日誌系統"""
    logger = logging.getLogger()
    logger.setLevel(settings.LOG_LEVEL)
    
    handler = logging.StreamHandler()
    
    if settings.LOG_FORMAT == "json":
        handler.setFormatter(JSONFormatter())
    else:
        handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
    
    logger.addHandler(handler)
    return logger


# ============================================================
# 數據庫配置（異步）
# ============================================================

class Base(DeclarativeBase):
    """數據庫基類"""
    pass


class User(Base):
    """用戶模型"""
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True, index=True)
    email: Mapped[str] = mapped_column(unique=True, index=True)
    hashed_password: Mapped[str]
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))


# 全局變數（在 lifespan 中初始化）
async_engine = None
async_session_maker = None
redis_client = None


# ============================================================
# 應用生命週期
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    應用生命週期管理
    
    學習重點：
    - 初始化資源（數據庫、緩存、連接池）
    - 預熱緩存
    - 清理資源
    """
    global async_engine, async_session_maker, redis_client
    
    settings = get_settings()
    logger = logging.getLogger(__name__)
    
    # 啟動
    logger.info("🚀 應用啟動中...")
    
    # 1. 初始化異步數據庫引擎
    async_engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=settings.DATABASE_MAX_OVERFLOW,
        pool_pre_ping=True,  # 檢查連接是否存活
    )
    
    # 2. 創建表（生產環境應該使用 Alembic 遷移）
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # 3. 創建 session maker
    async_session_maker = async_sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    # 4. 初始化 Redis
    try:
        redis_client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
        await redis_client.ping()
        logger.info("✅ Redis 連接成功")
    except Exception as e:
        logger.warning(f"⚠️ Redis 連接失敗: {e}，將使用內存緩存")
        redis_client = None
    
    logger.info("✅ 應用啟動完成")
    
    # 應用運行
    yield
    
    # 關閉
    logger.info("🛑 應用關閉中...")
    
    # 1. 關閉 Redis
    if redis_client:
        await redis_client.close()
    
    # 2. 關閉數據庫引擎
    if async_engine:
        await async_engine.dispose()
    
    logger.info("✅ 資源清理完成")


# ============================================================
# FastAPI 應用
# ============================================================

settings = get_settings()
logger = setup_logging(settings)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="生產級 FastAPI 應用示例",
    docs_url="/docs" if settings.DOCS_ENABLED else None,
    redoc_url="/redoc" if settings.DOCS_ENABLED else None,
    lifespan=lifespan,
    # 自定義 OpenAPI
    openapi_tags=[
        {
            "name": "用戶",
            "description": "用戶管理相關操作",
        },
        {
            "name": "緩存",
            "description": "緩存示例",
        },
        {
            "name": "性能",
            "description": "性能優化示例",
        },
        {
            "name": "監控",
            "description": "健康檢查和指標",
        },
    ]
)


# ============================================================
# 依賴注入
# ============================================================

async def get_db() -> AsyncSession:
    """
    獲取數據庫 session
    
    學習重點：
    - 使用異步 session
    - 自動管理事務
    - 異常時自動回滾
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def get_redis():
    """獲取 Redis 客戶端"""
    return redis_client


# ============================================================
# 中間件：速率限制
# ============================================================

class RateLimiter:
    """
    速率限制器
    
    學習重點：
    - 防止 API 濫用
    - 基於 IP 或用戶限制
    - 使用滑動窗口算法
    """
    
    def __init__(self, redis_client, requests: int = 100, window: int = 60):
        self.redis_client = redis_client
        self.requests = requests
        self.window = window
        self.memory_cache: Dict[str, List[float]] = {}  # 內存緩存備份
    
    async def is_allowed(self, key: str) -> bool:
        """檢查是否允許請求"""
        if self.redis_client:
            return await self._check_redis(key)
        else:
            return self._check_memory(key)
    
    async def _check_redis(self, key: str) -> bool:
        """使用 Redis 檢查"""
        now = time.time()
        pipe = self.redis_client.pipeline()
        
        # 清理過期記錄
        await pipe.zremrangebyscore(key, 0, now - self.window)
        # 計算當前請求數
        await pipe.zcard(key)
        # 添加當前請求
        await pipe.zadd(key, {str(now): now})
        # 設置過期時間
        await pipe.expire(key, self.window)
        
        results = await pipe.execute()
        request_count = results[1]
        
        return request_count < self.requests
    
    def _check_memory(self, key: str) -> bool:
        """使用內存檢查（備用方案）"""
        now = time.time()
        
        if key not in self.memory_cache:
            self.memory_cache[key] = []
        
        # 清理過期記錄
        self.memory_cache[key] = [
            t for t in self.memory_cache[key]
            if now - t < self.window
        ]
        
        # 檢查限制
        if len(self.memory_cache[key]) >= self.requests:
            return False
        
        # 記錄請求
        self.memory_cache[key].append(now)
        return True


rate_limiter = None  # 在啟動時初始化


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """
    速率限制中間件
    
    學習重點：
    - 全局速率限制
    - 返回 429 Too Many Requests
    - 添加 Retry-After header
    """
    global rate_limiter
    
    if rate_limiter is None:
        rate_limiter = RateLimiter(
            redis_client,
            requests=settings.RATE_LIMIT_REQUESTS,
            window=settings.RATE_LIMIT_WINDOW
        )
    
    # 獲取客戶端 IP
    client_ip = request.client.host if request.client else "unknown"
    rate_limit_key = f"rate_limit:{client_ip}"
    
    # 檢查速率限制
    if not await rate_limiter.is_allowed(rate_limit_key):
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "error": "Too Many Requests",
                "message": f"超過速率限制。最多 {settings.RATE_LIMIT_REQUESTS} 請求/{settings.RATE_LIMIT_WINDOW}秒",
            },
            headers={
                "Retry-After": str(settings.RATE_LIMIT_WINDOW)
            }
        )
    
    response = await call_next(request)
    return response


# ============================================================
# 中間件：安全 Headers
# ============================================================

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """
    添加安全 headers
    
    學習重點：
    - X-Content-Type-Options: 防止 MIME 嗅探
    - X-Frame-Options: 防止點擊劫持
    - X-XSS-Protection: XSS 保護
    - Strict-Transport-Security: 強制 HTTPS
    - Content-Security-Policy: 內容安全策略
    """
    response = await call_next(request)
    
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    
    # 生產環境應該啟用
    if not settings.DEBUG:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    
    return response


# ============================================================
# Pydantic 模型
# ============================================================

class UserCreate(BaseModel):
    """創建用戶請求"""
    username: str = Field(..., min_length=3, max_length=50, pattern="^[a-zA-Z0-9_]+$")
    email: str = Field(..., pattern=r'^[\w\.-]+@[\w\.-]+\.\w+$')
    password: str = Field(..., min_length=8)
    
    @field_validator('password')
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        密碼強度驗證
        
        學習重點：
        - 自定義驗證規則
        - 提高安全性
        """
        if not any(c.isupper() for c in v):
            raise ValueError('密碼必須包含至少一個大寫字母')
        if not any(c.islower() for c in v):
            raise ValueError('密碼必須包含至少一個小寫字母')
        if not any(c.isdigit() for c in v):
            raise ValueError('密碼必須包含至少一個數字')
        return v


class UserResponse(BaseModel):
    """用戶響應"""
    id: int
    username: str
    email: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================
# 緩存裝飾器
# ============================================================

def cached(ttl: int = 300, key_prefix: str = ""):
    """
    緩存裝飾器
    
    學習重點：
    - 自動緩存函數結果
    - 減少數據庫查詢
    - 支持 Redis 和內存緩存
    
    使用方式：
    @cached(ttl=60, key_prefix="user")
    async def get_user(user_id: int):
        ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 生成緩存鍵
            cache_key = f"{key_prefix}:{func.__name__}:{hashlib.md5(str(args).encode() + str(kwargs).encode()).hexdigest()}"
            
            # 嘗試從緩存獲取
            if redis_client:
                cached_value = await redis_client.get(cache_key)
                if cached_value:
                    logger.debug(f"緩存命中: {cache_key}")
                    return json.loads(cached_value)
            
            # 執行函數
            result = await func(*args, **kwargs)
            
            # 存入緩存
            if redis_client:
                await redis_client.setex(
                    cache_key,
                    ttl,
                    json.dumps(result, default=str)
                )
                logger.debug(f"已緩存: {cache_key}")
            
            return result
        
        return wrapper
    return decorator


# ============================================================
# 路由：用戶管理（含緩存）
# ============================================================

@app.post("/users", response_model=UserResponse, status_code=201, tags=["用戶"])
async def create_user(user: UserCreate, db: AsyncSession = Depends(get_db)):
    """
    創建用戶
    
    學習重點：
    - 異步數據庫操作
    - 密碼哈希
    - 錯誤處理
    """
    # 檢查用戶名是否存在
    result = await db.execute(select(User).where(User.username == user.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="用戶名已存在")
    
    # 檢查郵件是否存在
    result = await db.execute(select(User).where(User.email == user.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="郵件已存在")
    
    # 創建用戶（實際應使用 bcrypt）
    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashlib.sha256(user.password.encode()).hexdigest()
    )
    
    db.add(db_user)
    await db.flush()
    await db.refresh(db_user)
    
    return db_user


@app.get("/users/{user_id}", response_model=UserResponse, tags=["用戶"])
@cached(ttl=60, key_prefix="user")
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    """
    獲取用戶（帶緩存）
    
    學習重點：
    - 使用緩存裝飾器
    - 減少數據庫負載
    - 提高響應速度
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="用戶不存在")
    
    # 轉換為字典（緩存需要）
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "is_active": user.is_active,
        "created_at": user.created_at
    }


@app.get("/users", response_model=List[UserResponse], tags=["用戶"])
async def list_users(
    skip: int = 0,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """獲取用戶列表"""
    result = await db.execute(
        select(User)
        .offset(skip)
        .limit(limit)
    )
    users = result.scalars().all()
    return users


# ============================================================
# 緩存示例
# ============================================================

@app.get("/cache/set", tags=["緩存"])
async def set_cache(key: str, value: str, ttl: int = 300):
    """
    設置緩存
    
    學習重點：
    - 手動管理緩存
    - 設置過期時間
    """
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis 不可用")
    
    await redis_client.setex(key, ttl, value)
    
    return {
        "message": "緩存已設置",
        "key": key,
        "ttl": ttl
    }


@app.get("/cache/get", tags=["緩存"])
async def get_cache(key: str):
    """獲取緩存"""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis 不可用")
    
    value = await redis_client.get(key)
    
    if value is None:
        raise HTTPException(status_code=404, detail="緩存不存在或已過期")
    
    return {
        "key": key,
        "value": value
    }


@app.delete("/cache/delete", tags=["緩存"])
async def delete_cache(key: str):
    """刪除緩存"""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis 不可用")
    
    deleted = await redis_client.delete(key)
    
    return {
        "message": "緩存已刪除" if deleted else "緩存不存在",
        "deleted": bool(deleted)
    }


# ============================================================
# 性能優化示例
# ============================================================

@app.get("/performance/batch-query", tags=["性能"])
async def batch_query(user_ids: List[int], db: AsyncSession = Depends(get_db)):
    """
    批量查詢（N+1 問題解決方案）
    
    學習重點：
    - 使用 IN 查詢替代多次單個查詢
    - 減少數據庫往返次數
    - 提高查詢效率
    
    ❌ 錯誤方式（N+1 問題）：
    for user_id in user_ids:
        user = await db.get(User, user_id)  # N 次查詢
    
    ✅ 正確方式：
    users = await db.execute(select(User).where(User.id.in_(user_ids)))  # 1 次查詢
    """
    result = await db.execute(
        select(User).where(User.id.in_(user_ids))
    )
    users = result.scalars().all()
    
    return [
        {
            "id": user.id,
            "username": user.username,
            "email": user.email
        }
        for user in users
    ]


@app.get("/performance/concurrent", tags=["性能"])
async def concurrent_operations():
    """
    並發操作
    
    學習重點：
    - 使用 asyncio.gather 並發執行
    - 減少總執行時間
    - 適合獨立的異步操作
    """
    import asyncio
    
    async def task1():
        await asyncio.sleep(1)
        return "任務 1 完成"
    
    async def task2():
        await asyncio.sleep(1)
        return "任務 2 完成"
    
    async def task3():
        await asyncio.sleep(1)
        return "任務 3 完成"
    
    start = time.time()
    
    # 並發執行（總時間約 1 秒）
    results = await asyncio.gather(task1(), task2(), task3())
    
    # 如果順序執行，需要 3 秒：
    # result1 = await task1()
    # result2 = await task2()
    # result3 = await task3()
    
    elapsed = time.time() - start
    
    return {
        "results": results,
        "elapsed_time": f"{elapsed:.2f}s",
        "note": "並發執行比順序執行快 3 倍"
    }


# ============================================================
# 監控和健康檢查
# ============================================================

@app.get("/health", tags=["監控"])
async def health_check():
    """
    健康檢查端點
    
    學習重點：
    - Kubernetes/Docker 健康探針
    - 檢查依賴服務狀態
    - 快速響應
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": settings.VERSION,
        "checks": {}
    }
    
    # 檢查數據庫
    try:
        async with async_session_maker() as session:
            await session.execute(select(1))
        health_status["checks"]["database"] = "healthy"
    except Exception as e:
        health_status["checks"]["database"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # 檢查 Redis
    if redis_client:
        try:
            await redis_client.ping()
            health_status["checks"]["redis"] = "healthy"
        except Exception as e:
            health_status["checks"]["redis"] = f"unhealthy: {str(e)}"
            health_status["status"] = "degraded"
    else:
        health_status["checks"]["redis"] = "not configured"
    
    status_code = 200 if health_status["status"] == "healthy" else 503
    return JSONResponse(content=health_status, status_code=status_code)


@app.get("/metrics", tags=["監控"])
async def get_metrics():
    """
    應用指標
    
    學習重點：
    - 暴露關鍵指標
    - 用於 Prometheus/Grafana
    - 性能監控
    """
    metrics = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "app": {
            "name": settings.APP_NAME,
            "version": settings.VERSION,
            "uptime": time.time()  # 簡化示例
        }
    }
    
    # 數據庫指標
    if async_engine:
        metrics["database"] = {
            "pool_size": async_engine.pool.size(),
            "checked_out": async_engine.pool.checkedout(),
            "overflow": async_engine.pool.overflow(),
        }
    
    # Redis 指標
    if redis_client:
        try:
            info = await redis_client.info()
            metrics["redis"] = {
                "connected_clients": info.get("connected_clients"),
                "used_memory_human": info.get("used_memory_human"),
            }
        except Exception:
            metrics["redis"] = {"status": "unavailable"}
    
    return metrics


# ============================================================
# API 版本管理
# ============================================================

from fastapi import APIRouter

# V1 API
v1_router = APIRouter(prefix="/api/v1", tags=["API v1"])

@v1_router.get("/info")
async def api_v1_info():
    """
    API v1 資訊
    
    學習重點：
    - 使用路由前綴管理版本
    - 可以同時運行多個版本
    - 平滑遷移
    """
    return {
        "version": "1.0.0",
        "status": "deprecated",
        "message": "請遷移到 v2"
    }


# V2 API
v2_router = APIRouter(prefix="/api/v2", tags=["API v2"])

@v2_router.get("/info")
async def api_v2_info():
    """API v2 資訊"""
    return {
        "version": "2.0.0",
        "status": "stable",
        "features": ["新功能A", "新功能B"]
    }


# 註冊路由
app.include_router(v1_router)
app.include_router(v2_router)


# ============================================================
# 課程總結
# ============================================================

@app.get("/", tags=["課程總結"])
async def lesson_summary():
    """
    第六課總結：生產環境準備
    
    🎓 恭喜！你已經完成了 FastAPI 從入門到精通的學習！
    
    ✅ 你已經掌握的技能：
    
    【第一課】基礎路由
    - HTTP 方法和路徑參數
    - 查詢參數和請求體
    - 路由組織和文檔
    
    【第二課】Pydantic 驗證
    - 數據模型定義
    - 自定義驗證器
    - 嵌套模型和響應模型
    
    【第三課】數據庫整合
    - SQLAlchemy ORM
    - CRUD 操作
    - 關聯關係和事務
    
    【第四課】認證授權
    - JWT Token
    - 密碼加密
    - RBAC 權限控制
    
    【第五課】高級主題
    - 中間件和異常處理
    - 背景任務和 WebSocket
    - 文件上傳下載
    
    【第六課】生產環境
    - 配置管理
    - 性能優化（緩存、並發）
    - 安全最佳實踐
    - 監控和日誌
    - API 版本管理
    
    💡 生產環境最佳實踐總結：
    
    1. 配置管理
       ✓ 使用環境變數
       ✓ 分離開發/生產配置
       ✓ 使用 pydantic-settings
    
    2. 安全
       ✓ 強密碼策略
       ✓ 速率限制
       ✓ 安全 headers
       ✓ HTTPS only
       ✓ 輸入驗證
    
    3. 性能
       ✓ 使用緩存（Redis）
       ✓ 數據庫連接池
       ✓ 異步操作
       ✓ 批量查詢
       ✓ 並發處理
    
    4. 可靠性
       ✓ 健康檢查
       ✓ 優雅關閉
       ✓ 錯誤處理
       ✓ 重試機制
       ✓ 斷路器模式
    
    5. 可觀測性
       ✓ 結構化日誌
       ✓ 指標暴露
       ✓ 分散式追踪
       ✓ 請求 ID
    
    6. 開發流程
       ✓ 單元測試
       ✓ 集成測試
       ✓ CI/CD
       ✓ 代碼審查
       ✓ API 文檔
    
    🚀 部署檢查清單：
    
    [ ] 配置文件和環境變數設置完成
    [ ] 數據庫遷移準備好（Alembic）
    [ ] 測試覆蓋率 > 80%
    [ ] 安全掃描通過
    [ ] 性能測試通過
    [ ] 日誌和監控配置完成
    [ ] 備份策略就緒
    [ ] 文檔完整且最新
    [ ] CI/CD 流程配置完成
    [ ] 錯誤追踪系統集成（如 Sentry）
    
    🎯 下一步建議：
    
    1. 實戰項目
       - 構建完整的應用
       - 部署到生產環境
       - 處理真實流量
    
    2. 進階學習
       - 微服務架構
       - 事件驅動架構
       - GraphQL
       - gRPC
    
    3. 生態系統
       - Celery（背景任務）
       - Elasticsearch（搜索）
       - RabbitMQ/Kafka（消息隊列）
       - Kubernetes（容器編排）
    
    4. 持續學習
       - 關注 FastAPI 更新
       - 閱讀源碼
       - 貢獻開源
       - 分享經驗
    
    📚 推薦資源：
    
    - FastAPI 官方文檔: https://fastapi.tiangolo.com
    - SQLAlchemy 文檔: https://docs.sqlalchemy.org
    - Pydantic 文檔: https://docs.pydantic.dev
    - Python 異步編程: https://docs.python.org/3/library/asyncio.html
    - 12-Factor App: https://12factor.net
    
    🌟 你現在已經具備 Senior FastAPI 開發者的技能！
    
    記住：
    - 持續學習和實踐
    - 關注安全和性能
    - 寫可維護的代碼
    - 完善的文檔和測試
    - 分享你的知識
    
    祝你在 FastAPI 開發之路上一帆風順！🚀
    """
    return {
        "lesson": "第六課：生產環境準備",
        "status": "✅ 已完成",
        "next_step": "實戰項目 + 持續學習",
        "congratulations": "🎉 恭喜你完成了 FastAPI 完整課程！",
        "level": "Senior FastAPI Developer",
        "skills_acquired": [
            "路由和參數處理",
            "數據驗證",
            "數據庫操作",
            "認證授權",
            "中間件和異常處理",
            "背景任務",
            "WebSocket",
            "文件處理",
            "緩存優化",
            "性能調優",
            "安全最佳實踐",
            "監控和日誌",
            "生產部署"
        ],
        "ready_for": [
            "構建生產級 API",
            "高並發系統",
            "微服務架構",
            "技術領導角色"
        ]
    }


"""
🚀 運行這個課程：

1. 安裝依賴：
pip install pydantic-settings redis aiosqlite sqlalchemy[asyncio]

2. 啟動 Redis（可選）：
docker run -d -p 6379:6379 redis

3. 運行應用：
uvicorn lesson_06_production:app --reload --port 8086

4. 訪問文檔：
http://127.0.0.1:8086/docs

📚 測試流程：

1. 健康檢查：
   GET /health

2. 創建用戶：
   POST /users
   {
     "username": "testuser",
     "email": "test@example.com",
     "password": "Test1234"
   }

3. 獲取用戶（觀察緩存）：
   GET /users/1
   - 第一次：查詢數據庫
   - 第二次：從緩存獲取（更快）

4. 緩存操作：
   GET /cache/set?key=test&value=hello&ttl=60
   GET /cache/get?key=test
   DELETE /cache/delete?key=test

5. 性能測試：
   GET /performance/batch-query?user_ids=1&user_ids=2
   GET /performance/concurrent

6. 監控指標：
   GET /metrics

7. API 版本：
   GET /api/v1/info
   GET /api/v2/info

8. 速率限制測試：
   - 快速連續發送請求
   - 觀察 429 錯誤

⚙️ 配置文件（.env）：

創建 .env 文件：

```
APP_NAME=我的生產應用
DEBUG=False
DATABASE_URL=sqlite+aiosqlite:///./production.db
REDIS_URL=redis://localhost:6379
SECRET_KEY=your-super-secret-key-change-this
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=60
LOG_LEVEL=INFO
LOG_FORMAT=json
DOCS_ENABLED=True
```

🐳 Docker 部署示例：

Dockerfile:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "lesson_06_production:app", "--host", "0.0.0.0", "--port", "8000"]
```

docker-compose.yml:
```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/mydb
      - REDIS_URL=redis://redis:6379
    depends_on:
      - db
      - redis

  db:
    image: postgres:15
    environment:
      - POSTGRES_PASSWORD=password

  redis:
    image: redis:7-alpine
```

🧪 測試示例（pytest）：

```python
import pytest
from httpx import AsyncClient
from lesson_06_production import app

@pytest.mark.asyncio
async def test_create_user():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/users", json={
            "username": "testuser",
            "email": "test@test.com",
            "password": "Test1234"
        })
        assert response.status_code == 201
        assert response.json()["username"] == "testuser"

@pytest.mark.asyncio
async def test_health_check():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] in ["healthy", "degraded"]
```

📊 性能測試（locust）：

```python
from locust import HttpUser, task, between

class APIUser(HttpUser):
    wait_time = between(1, 3)
    
    @task
    def get_users(self):
        self.client.get("/users")
    
    @task(3)
    def get_user(self):
        self.client.get("/users/1")
```

運行：
locust -f locustfile.py --host=http://localhost:8086

🎓 課程完成！

你現在已經：
✅ 掌握 FastAPI 核心概念
✅ 能夠構建生產級應用
✅ 理解性能優化策略
✅ 熟悉安全最佳實踐
✅ 具備部署和運維知識

繼續加油，成為優秀的後端工程師！🚀
"""
