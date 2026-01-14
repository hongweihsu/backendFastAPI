"""
第五課：高級主題

在這一課中，我們將學習：
1. 依賴注入深入（全局依賴、子依賴、依賴覆蓋）
2. 中間件（Middleware）
3. 背景任務（Background Tasks）
4. WebSocket 實時通信
5. 文件上傳與下載
6. CORS 跨域配置
7. 自定義異常處理器
8. 請求生命週期和事件處理

這些是構建生產級應用的必備技能！
"""

from fastapi import (
    FastAPI, HTTPException, Depends, BackgroundTasks, 
    UploadFile, File, WebSocket, WebSocketDisconnect,
    Request, Response, status
)
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Callable
from datetime import datetime
from contextlib import asynccontextmanager
import time
import asyncio
import aiofiles
import os
import logging
from pathlib import Path

# ============================================================
# 配置日誌
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================
# 應用生命週期管理
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    應用生命週期管理器
    
    學習重點：
    - 使用 asynccontextmanager 管理應用生命週期
    - yield 之前的代碼在啟動時執行
    - yield 之後的代碼在關閉時執行
    - 替代已棄用的 @app.on_event("startup") 和 @app.on_event("shutdown")
    """
    # 啟動時執行
    logger.info("🚀 應用正在啟動...")
    
    # 創建上傳目錄
    os.makedirs("uploads", exist_ok=True)
    
    logger.info("✅ 初始化完成")
    
    # yield 讓應用開始運行
    yield
    
    # 關閉時執行
    logger.info("🛑 應用正在關閉...")
    logger.info("✅ 清理完成")


# ============================================================
# FastAPI 應用
# ============================================================

app = FastAPI(
    title="第五課：高級主題",
    description="學習中間件、背景任務、WebSocket、文件處理等高級功能",
    version="5.0.0",
    lifespan=lifespan,  # ← 使用 lifespan 參數
    dependencies=[Depends(log_request)]  # ← 全局依賴：所有路由都會執行
)


# ============================================================
# CORS 中間件配置
# ============================================================

# CORS（Cross-Origin Resource Sharing）跨域資源共享
# 當前端（如 React）和後端在不同域名/端口時需要配置

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # React 開發伺服器
        "http://localhost:5173",  # Vite 開發伺服器
        "https://yourdomain.com"  # 生產環境域名
    ],
    allow_credentials=True,  # 允許 cookies
    allow_methods=["*"],     # 允許所有 HTTP 方法（GET, POST, PUT, DELETE 等）
    allow_headers=["*"],     # 允許所有 headers
)

# 如果要允許所有來源（僅開發環境！）：
# allow_origins=["*"]


# ============================================================
# 可信主機中間件（安全）
# ============================================================

# 防止 HTTP Host Header 攻擊
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "*.yourdomain.com"]
)


# ============================================================
# 自定義中間件 1：請求計時
# ============================================================

@app.middleware("http")
async def add_process_time_header(request: Request, call_next: Callable):
    """
    計時中間件
    
    學習重點：
    - 中間件可以在請求前後執行代碼
    - call_next(request) 調用下一個中間件或路由處理器
    - 可以修改請求和響應
    - 用於日誌、性能監控、錯誤處理等
    
    執行順序：
    請求 → 中間件前置處理 → 路由處理器 → 中間件後置處理 → 響應
    """
    start_time = time.time()
    
    # 調用下一個處理器
    response = await call_next(request)
    
    # 計算處理時間
    process_time = time.time() - start_time
    
    # 添加自定義 header
    response.headers["X-Process-Time"] = str(process_time)
    
    # 記錄日誌
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time:.3f}s"
    )
    
    return response


# ============================================================
# 自定義中間件 2：請求 ID
# ============================================================

@app.middleware("http")
async def add_request_id(request: Request, call_next: Callable):
    """
    為每個請求添加唯一 ID
    
    學習重點：
    - 可以在請求上下文中存儲數據
    - 用於追踪和調試
    """
    import uuid
    request_id = str(uuid.uuid4())
    
    # 將 request_id 存儲到請求狀態中
    request.state.request_id = request_id
    
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    
    return response


# ============================================================
# 自定義異常處理器
# ============================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    自定義驗證錯誤處理器
    
    學習重點：
    - 統一錯誤響應格式
    - 提供更友好的錯誤信息
    - 記錄錯誤日誌
    """
    logger.error(f"驗證錯誤: {exc.errors()}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "code": "VALIDATION_ERROR",
            "message": "請求數據驗證失敗",
            "details": exc.errors(),
            "request_id": getattr(request.state, "request_id", None)
        }
    )


class CustomException(Exception):
    """自定義異常"""
    def __init__(self, message: str, code: str = "CUSTOM_ERROR"):
        self.message = message
        self.code = code


@app.exception_handler(CustomException)
async def custom_exception_handler(request: Request, exc: CustomException):
    """自定義異常處理器"""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "code": exc.code,
            "message": exc.message,
            "request_id": getattr(request.state, "request_id", None)
        }
    )


# ============================================================
# Pydantic 模型
# ============================================================

class EmailModel(BaseModel):
    """郵件模型"""
    to: EmailStr
    subject: str = Field(..., min_length=1, max_length=200)
    body: str


class NotificationModel(BaseModel):
    """通知模型"""
    user_id: int
    message: str
    priority: str = Field(default="normal", pattern="^(low|normal|high|urgent)$")


# ============================================================
# 依賴注入：高級用法
# ============================================================

# --- 1. 全局依賴 ---

async def log_request(request: Request):
    """
    全局依賴：請求日誌記錄
    
    學習重點：
    - 在 FastAPI(dependencies=[...]) 中添加後，所有路由都會自動執行
    - 每個請求都會記錄日誌
    - 適合用於日誌、認證、速率限制等跨領域需求
    - 不需要在每個路由中重複添加 Depends(log_request)
    """
    logger.info(f"📝 [全局依賴] 收到請求: {request.method} {request.url.path}")
    return {"logged": True}


# --- 2. 帶參數的依賴 ---

class Pagination:
    """
    分頁依賴（可重用）
    
    學習重點：
    - 使用類作為依賴
    - 可以有默認值
    - 可以重用於多個端點
    """
    def __init__(
        self,
        skip: int = 0,
        limit: int = Field(default=10, ge=1, le=100)
    ):
        self.skip = skip
        self.limit = limit


# --- 3. 子依賴 ---

async def get_current_time():
    """子依賴：獲取當前時間"""
    return datetime.now()


async def get_timestamp(current_time: datetime = Depends(get_current_time)):
    """
    依賴於其他依賴
    
    學習重點：
    - 依賴可以嵌套
    - 形成依賴鏈
    - FastAPI 會自動解析和注入
    """
    return current_time.timestamp()


# --- 4. 依賴緩存 ---

cache = {}

async def expensive_computation():
    """
    模擬昂貴的計算
    
    學習重點：
    - 默認情況下，同一請求中多次使用的依賴只會執行一次
    - 使用 use_cache=False 可以禁用緩存
    """
    if "result" not in cache:
        logger.info("執行昂貴的計算...")
        await asyncio.sleep(2)  # 模擬耗時操作
        cache["result"] = {"data": "computed_value"}
    return cache["result"]


# ============================================================
# 背景任務
# ============================================================

async def send_email_background(email: str, subject: str, body: str):
    """
    背景發送郵件
    
    學習重點：
    - 不會阻塞響應
    - 適合耗時操作（發郵件、生成報告、清理資料）
    - 在響應返回後執行
    """
    logger.info(f"開始發送郵件到 {email}...")
    await asyncio.sleep(3)  # 模擬發送郵件
    logger.info(f"✅ 郵件已發送到 {email}")


async def write_log_background(message: str):
    """背景寫入日誌"""
    await asyncio.sleep(1)
    logger.info(f"📝 背景日誌: {message}")


async def process_data_background(data: dict):
    """背景處理數據"""
    logger.info(f"開始處理數據: {data}")
    await asyncio.sleep(5)  # 模擬數據處理
    logger.info(f"✅ 數據處理完成")


# ============================================================
# 路由：背景任務示例
# ============================================================

@app.post("/send-email", tags=["背景任務"])
async def send_email(email_data: EmailModel, background_tasks: BackgroundTasks):
    """
    發送郵件（使用背景任務）
    
    學習重點：
    - BackgroundTasks 是內置的背景任務管理器
    - add_task() 添加任務到佇列
    - 可以添加多個任務
    - 響應會立即返回，任務在背景執行
    
    試試看：
    ```json
    {
        "to": "user@example.com",
        "subject": "歡迎！",
        "body": "感謝您註冊我們的服務"
    }
    ```
    """
    # 添加背景任務
    background_tasks.add_task(
        send_email_background,
        email_data.to,
        email_data.subject,
        email_data.body
    )
    
    # 可以添加多個任務
    background_tasks.add_task(write_log_background, f"發送郵件到 {email_data.to}")
    
    # 立即返回響應（不等待郵件發送完成）
    return {
        "message": "郵件已加入發送佇列",
        "status": "processing"
    }


@app.post("/notify", tags=["背景任務"])
async def send_notification(
    notification: NotificationModel,
    background_tasks: BackgroundTasks
):
    """發送通知（背景任務）"""
    background_tasks.add_task(
        process_data_background,
        notification.model_dump()
    )
    
    return {
        "message": "通知已加入處理佇列",
        "notification_id": f"notif_{notification.user_id}_{int(time.time())}"
    }


# ============================================================
# 文件上傳
# ============================================================

@app.post("/upload", tags=["文件處理"])
async def upload_file(
    file: UploadFile = File(..., description="要上傳的文件"),
    background_tasks: BackgroundTasks = None
):
    """
    上傳文件
    
    學習重點：
    - UploadFile 處理文件上傳
    - 使用 aiofiles 異步寫入文件
    - 驗證文件類型和大小
    - 生成唯一文件名
    
    試試看：
    1. 在 Swagger UI 中點擊 "Try it out"
    2. 選擇一個文件上傳
    3. 文件會保存到 ./uploads/ 目錄
    """
    # 驗證文件類型
    allowed_types = ["image/jpeg", "image/png", "image/gif", "application/pdf"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件類型。允許的類型：{', '.join(allowed_types)}"
        )
    
    # 驗證文件大小（最大 5MB）
    max_size = 5 * 1024 * 1024  # 5MB
    contents = await file.read()
    if len(contents) > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"文件太大。最大允許 {max_size / 1024 / 1024}MB"
        )
    
    # 生成唯一文件名
    import uuid
    file_extension = Path(file.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = f"uploads/{unique_filename}"
    
    # 異步寫入文件
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(contents)
    
    logger.info(f"文件已上傳: {file_path}")
    
    return {
        "filename": file.filename,
        "saved_as": unique_filename,
        "content_type": file.content_type,
        "size": len(contents),
        "path": file_path
    }


@app.post("/upload-multiple", tags=["文件處理"])
async def upload_multiple_files(files: List[UploadFile] = File(...)):
    """
    上傳多個文件
    
    學習重點：
    - 使用 List[UploadFile] 接收多個文件
    - 批量處理文件
    """
    uploaded_files = []
    
    for file in files:
        # 驗證文件大小
        contents = await file.read()
        if len(contents) > 5 * 1024 * 1024:
            continue  # 跳過過大的文件
        
        # 生成唯一文件名
        import uuid
        file_extension = Path(file.filename).suffix
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = f"uploads/{unique_filename}"
        
        # 保存文件
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(contents)
        
        uploaded_files.append({
            "original_name": file.filename,
            "saved_as": unique_filename,
            "size": len(contents)
        })
    
    return {
        "total": len(files),
        "uploaded": len(uploaded_files),
        "files": uploaded_files
    }


# ============================================================
# 文件下載
# ============================================================

@app.get("/download/{filename}", tags=["文件處理"])
async def download_file(filename: str):
    """
    下載文件
    
    學習重點：
    - FileResponse 返回文件
    - 設置適當的 Content-Type
    - 安全檢查（防止路徑遍歷攻擊）
    """
    # 安全檢查：防止路徑遍歷
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="無效的文件名")
    
    file_path = f"uploads/{filename}"
    
    # 檢查文件是否存在
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="文件不存在")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream"
    )


@app.get("/stream-large-file", tags=["文件處理"])
async def stream_large_file():
    """
    流式傳輸大文件
    
    學習重點：
    - StreamingResponse 用於大文件
    - 避免一次性載入整個文件到記憶體
    - 適合視頻、大型下載等
    """
    async def file_generator():
        """異步文件生成器"""
        # 模擬大文件（實際應該讀取真實文件）
        for i in range(100):
            yield f"數據塊 {i}\n".encode()
            await asyncio.sleep(0.01)  # 模擬IO延遲
    
    return StreamingResponse(
        file_generator(),
        media_type="text/plain",
        headers={"Content-Disposition": "attachment; filename=large_file.txt"}
    )


# ============================================================
# WebSocket 實時通信
# ============================================================

class ConnectionManager:
    """
    WebSocket 連接管理器
    
    學習重點：
    - 管理多個 WebSocket 連接
    - 廣播消息到所有客戶端
    - 處理連接和斷開
    """
    
    def __init__(self):
        # 存儲所有活躍連接
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        """接受新連接"""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"新連接建立。當前連接數: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        """移除連接"""
        self.active_connections.remove(websocket)
        logger.info(f"連接已斷開。當前連接數: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """發送私人消息"""
        await websocket.send_text(message)
    
    async def broadcast(self, message: str):
        """廣播消息到所有連接"""
        for connection in self.active_connections:
            await connection.send_text(message)


# 創建連接管理器實例
manager = ConnectionManager()


@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """
    WebSocket 端點
    
    學習重點：
    - WebSocket 提供雙向實時通信
    - 適合聊天室、實時通知、遊戲等
    - 需要處理連接、消息、斷開三個階段
    
    測試方式：
    使用 WebSocket 客戶端（如 wscat）：
    wscat -c ws://localhost:8085/ws/user123
    
    或使用 JavaScript：
    const ws = new WebSocket('ws://localhost:8085/ws/user123');
    ws.onmessage = (event) => console.log(event.data);
    ws.send('Hello!');
    """
    # 1. 接受連接
    await manager.connect(websocket)
    
    # 廣播新用戶加入
    await manager.broadcast(f"用戶 {client_id} 已加入聊天室")
    
    try:
        # 2. 處理消息
        while True:
            # 接收消息
            data = await websocket.receive_text()
            
            # 發送個人確認
            await manager.send_personal_message(
                f"你說: {data}",
                websocket
            )
            
            # 廣播給所有人
            await manager.broadcast(f"{client_id}: {data}")
    
    except WebSocketDisconnect:
        # 3. 處理斷開
        manager.disconnect(websocket)
        await manager.broadcast(f"用戶 {client_id} 已離開聊天室")


@app.get("/ws-test", tags=["WebSocket"], response_class=Response)
async def websocket_test_page():
    """
    WebSocket 測試頁面
    
    訪問這個端點會返回一個 HTML 頁面，可以直接測試 WebSocket
    """
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>WebSocket 測試</title>
        <style>
            body { font-family: Arial; max-width: 800px; margin: 50px auto; }
            #messages { border: 1px solid #ccc; height: 300px; overflow-y: scroll; padding: 10px; }
            input { width: 70%; padding: 10px; }
            button { width: 25%; padding: 10px; }
        </style>
    </head>
    <body>
        <h1>WebSocket 聊天室</h1>
        <div id="messages"></div>
        <br>
        <input type="text" id="messageInput" placeholder="輸入消息...">
        <button onclick="sendMessage()">發送</button>
        
        <script>
            const clientId = "user_" + Math.random().toString(36).substr(2, 9);
            const ws = new WebSocket(`ws://localhost:8085/ws/${clientId}`);
            
            ws.onmessage = function(event) {
                const messages = document.getElementById('messages');
                const message = document.createElement('div');
                message.textContent = event.data;
                messages.appendChild(message);
                messages.scrollTop = messages.scrollHeight;
            };
            
            function sendMessage() {
                const input = document.getElementById('messageInput');
                ws.send(input.value);
                input.value = '';
            }
            
            document.getElementById('messageInput').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') sendMessage();
            });
        </script>
    </body>
    </html>
    """
    return Response(content=html, media_type="text/html")


# ============================================================
# 依賴注入示例
# ============================================================

@app.get("/dependency-demo", tags=["依賴注入"])
async def dependency_demo(
    pagination: Pagination = Depends(),
    timestamp: float = Depends(get_timestamp),
    expensive_data: dict = Depends(expensive_computation)
):
    """
    依賴注入綜合示例
    
    學習重點：
    - 多個依賴可以組合使用
    - 依賴可以是函數、類或其他可調用對象
    - FastAPI 自動解析依賴鏈
    - log_request 是全局依賴，不需要在這裡添加（所有路由都會自動執行）
    
    💡 注意：查看控制台日誌，你會看到 log_request 仍然被執行了！
    """
    return {
        "pagination": {
            "skip": pagination.skip,
            "limit": pagination.limit
        },
        "timestamp": timestamp,
        "expensive_data": expensive_data,
        "note": "log_request 作為全局依賴已自動執行，無需在參數中聲明"
    }


# ============================================================
# 請求和響應處理
# ============================================================

@app.get("/request-info", tags=["請求處理"])
async def request_info(request: Request):
    """
    獲取請求詳細資訊
    
    學習重點：
    - Request 對象包含所有請求信息
    - 可以訪問 headers, cookies, query params 等
    - request.state 可以存儲請求相關數據
    """
    return {
        "method": request.method,
        "url": str(request.url),
        "headers": dict(request.headers),
        "query_params": dict(request.query_params),
        "path_params": request.path_params,
        "client": {
            "host": request.client.host if request.client else None,
            "port": request.client.port if request.client else None
        },
        "request_id": getattr(request.state, "request_id", None)
    }


@app.get("/set-cookie", tags=["響應處理"])
async def set_cookie(response: Response):
    """
    設置 Cookie
    
    學習重點：
    - Response 對象可以設置 cookies 和 headers
    - 可以在路由函數中直接操作響應
    """
    response.set_cookie(
        key="session_id",
        value="abc123xyz",
        max_age=3600,  # 1 小時
        httponly=True,  # 防止 JavaScript 訪問
        secure=False,   # HTTPS only（生產環境應該為 True）
        samesite="lax"  # CSRF 保護
    )
    return {"message": "Cookie 已設置"}


@app.get("/custom-response", tags=["響應處理"])
async def custom_response():
    """
    自定義響應
    
    學習重點：
    - 可以返回自定義的 Response 對象
    - 設置自定義 headers 和狀態碼
    """
    return JSONResponse(
        content={
            "message": "自定義響應",
            "timestamp": datetime.now().isoformat()
        },
        status_code=200,
        headers={
            "X-Custom-Header": "CustomValue",
            "Cache-Control": "no-cache"
        }
    )


# ============================================================
# 錯誤處理示例
# ============================================================

@app.get("/trigger-error", tags=["錯誤處理"])
async def trigger_error(error_type: str = "custom"):
    """
    觸發不同類型的錯誤
    
    學習重點：
    - 測試自定義異常處理器
    - 不同錯誤類型的處理方式
    
    試試看：
    - /trigger-error?error_type=custom
    - /trigger-error?error_type=http
    - /trigger-error?error_type=validation
    """
    if error_type == "custom":
        raise CustomException(
            message="這是一個自定義錯誤",
            code="DEMO_ERROR"
        )
    elif error_type == "http":
        raise HTTPException(
            status_code=400,
            detail="這是一個 HTTP 異常"
        )
    elif error_type == "validation":
        # 這會觸發驗證錯誤處理器
        from pydantic import ValidationError
        raise RequestValidationError([])
    
    return {"message": "沒有錯誤"}


# ============================================================
# 生命週期測試
# ============================================================

@app.get("/health", tags=["健康檢查"])
async def health_check():
    """
    健康檢查端點
    
    學習重點：
    - 生產環境必備
    - 用於負載均衡器和容器編排
    - 檢查應用和依賴服務的狀態
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "uptime": time.time(),
        "version": "5.0.0"
    }


# ============================================================
# 課程總結
# ============================================================

@app.get("/", tags=["課程總結"])
async def lesson_summary():
    """
    第五課總結：高級主題
    
    你已經學會了：
    
    ✅ 1. 中間件（Middleware）
       - CORS 跨域配置
       - 自定義中間件（計時、請求 ID）
       - 可信主機中間件
       - 中間件執行順序
    
    ✅ 2. 異常處理
       - 自定義異常處理器
       - 統一錯誤響應格式
       - 驗證錯誤處理
    
    ✅ 3. 背景任務
       - BackgroundTasks 使用
       - 異步任務處理
       - 不阻塞響應
    
    ✅ 4. 文件處理
       - 文件上傳（單個/多個）
       - 文件下載
       - 流式傳輸大文件
       - 文件類型和大小驗證
    
    ✅ 5. WebSocket
       - 實時雙向通信
       - 連接管理
       - 廣播消息
       - 聊天室示例
    
    ✅ 6. 依賴注入（高級）
       - 子依賴和依賴鏈
       - 使用類作為依賴
       - 依賴緩存
       - 全局依賴
    
    ✅ 7. 請求和響應
       - Request 對象詳解
       - Response 對象操作
       - Cookie 和 Header 設置
       - 自定義響應
    
    ✅ 8. 應用生命週期
       - lifespan 事件處理器（新方式）
       - asynccontextmanager 用法
       - 健康檢查端點
    
    💡 最佳實踐：
    
    1. 使用中間件處理跨領域關注點（日誌、認證、CORS）
    2. 背景任務用於耗時操作（發郵件、生成報告）
    3. 文件上傳要驗證類型和大小
    4. WebSocket 要處理異常斷開
    5. 統一異常處理格式
    6. 實施健康檢查端點
    7. 使用 Request ID 追踪請求
    8. 生產環境啟用 HTTPS 和安全 Cookie
    
    🔧 生產環境檢查清單：
    
    ✓ CORS 只允許特定域名
    ✓ 使用環境變數配置敏感信息
    ✓ 啟用 HTTPS
    ✓ 設置適當的文件上傳限制
    ✓ 實施速率限制
    ✓ 添加日誌和監控
    ✓ 健康檢查端點
    ✓ 錯誤追踪（如 Sentry）
    
    🎯 下一步：部署與最佳實踐
    
    - Docker 容器化
    - 使用 Gunicorn + Uvicorn
    - 反向代理（Nginx）
    - CI/CD 流程
    - 監控和日誌
    - 性能優化
    """
    return {
        "lesson": "第五課：高級主題",
        "status": "已完成",
        "key_technologies": [
            "Middleware",
            "Background Tasks",
            "WebSocket",
            "File Upload/Download",
            "CORS",
            "Custom Exception Handlers",
            "Dependency Injection (Advanced)"
        ],
        "features_covered": [
            "請求計時中間件",
            "請求 ID 追踪",
            "自定義異常處理",
            "背景郵件發送",
            "文件上傳驗證",
            "流式文件傳輸",
            "WebSocket 聊天室",
            "依賴注入模式",
            "應用生命週期管理"
        ],
        "next": "部署到生產環境",
        "practice_tasks": [
            "1. 測試文件上傳功能",
            "2. 訪問 /ws-test 測試 WebSocket",
            "3. 發送郵件測試背景任務",
            "4. 觀察中間件添加的 headers（X-Process-Time, X-Request-ID）",
            "5. 測試錯誤處理（/trigger-error）",
            "6. 檢查健康檢查端點（/health）"
        ]
    }


"""
🚀 運行這個課程：

pip install aiofiles python-multipart websockets

uvicorn lesson_05_advanced:app --reload --port 8085

然後訪問 http://127.0.0.1:8085/docs

📚 學習流程：

1. 文件上傳測試：
   - POST /upload（上傳單個文件）
   - POST /upload-multiple（上傳多個文件）
   - GET /download/{filename}（下載文件）

2. WebSocket 測試：
   - 訪問 GET /ws-test（在瀏覽器中測試聊天室）
   - 或使用 wscat: wscat -c ws://localhost:8085/ws/user123

3. 背景任務測試：
   - POST /send-email（觀察控制台日誌，郵件在背景發送）
   - POST /notify（觀察背景任務執行）

4. 中間件測試：
   - 調用任何端點，觀察響應 headers（X-Process-Time, X-Request-ID）
   - 查看控制台的請求日誌

5. 錯誤處理測試：
   - GET /trigger-error?error_type=custom
   - GET /trigger-error?error_type=http

6. 依賴注入測試：
   - GET /dependency-demo（觀察多個依賴如何組合）

🧪 WebSocket 測試工具：

方法 1：瀏覽器
訪問 http://localhost:8085/ws-test

方法 2：wscat（命令行）
npm install -g wscat
wscat -c ws://localhost:8085/ws/yourname

方法 3：Python
```python
import asyncio
import websockets

async def test():
    uri = "ws://localhost:8085/ws/test_user"
    async with websockets.connect(uri) as websocket:
        await websocket.send("Hello!")
        response = await websocket.recv()
        print(response)

asyncio.run(test())
```

📁 文件上傳測試：

使用 curl：
curl -X POST "http://localhost:8085/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@yourfile.jpg"

或直接在 Swagger UI 中上傳

💡 觀察重點：

1. 中間件執行順序：
   - 請求進入時從上到下執行
   - 響應返回時從下到上執行

2. 背景任務：
   - 響應立即返回
   - 任務在背景執行
   - 觀察控制台日誌的時間差

3. WebSocket：
   - 打開多個瀏覽器標籤
   - 在一個標籤發送消息
   - 所有標籤都會收到（廣播）

4. 請求追踪：
   - 每個請求都有唯一的 Request ID
   - 可用於日誌關聯和調試

🎓 完成這一課後，你應該能夠：

- 配置和使用中間件
- 處理文件上傳和下載
- 實現 WebSocket 實時通信
- 使用背景任務處理耗時操作
- 自定義異常處理
- 理解 FastAPI 的請求生命週期
- 實施健康檢查和監控
- 構建生產級應用

📝 擴展練習：

1. 實現文件分片上傳（大文件）
2. 添加 WebSocket 認證
3. 實現速率限制中間件
4. 添加 Redis 用於背景任務佇列
5. 實現更複雜的 WebSocket 功能（私聊、房間）
6. 添加文件預覽功能（圖片縮略圖）
7. 實現請求重試機制
8. 添加分散式追踪（OpenTelemetry）
"""
