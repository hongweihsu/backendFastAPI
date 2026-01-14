"""
FastAPI 電商平台 - 主應用程式
這是一個完整的學習專案，涵蓋從基礎到高級的所有 FastAPI 概念
"""

from fastapi import FastAPI, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

# 建立 FastAPI 應用實例
app = FastAPI(
    title="智能電商平台 API",
    description="從零開始學習 FastAPI 的完整實戰專案",
    version="1.0.0",
    docs_url="/docs",  # Swagger UI
    redoc_url="/redoc",  # ReDoc
)

# CORS 中間件配置 (允許前端跨域請求)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生產環境應該指定特定域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# 資料模型定義 (Pydantic Models)
# ============================================================

class Item(BaseModel):
    """
    商品資料模型
    
    這個類別定義了商品的結構，FastAPI 會：
    1. 自動驗證傳入的資料
    2. 自動生成 API 文檔
    3. 提供類型提示和自動補全
    """
    name: str = Field(..., min_length=1, max_length=100, description="商品名稱")
    price: float = Field(..., gt=0, description="商品價格（必須大於 0）")
    description: Optional[str] = Field(None, description="商品描述（可選）")
    
    class Config:
        # 在 API 文檔中顯示的範例
        json_schema_extra = {
            "example": {
                "name": "iPhone 15 Pro",
                "price": 999.99,
                "description": "最新款 iPhone"
            }
        }


class ItemResponse(BaseModel):
    """API 響應模型"""
    message: str
    item: Item


# ============================================================
# 第一課：FastAPI 基礎與路由
# ============================================================

@app.get("/")
async def root():
    """
    根路徑 - 最簡單的 API endpoint
    
    學習重點：
    - @app.get() 裝飾器定義 GET 請求
    - async def 使用非同步函數（推薦，但非必須）
    - 自動返回 JSON 格式
    """
    return {
        "message": "歡迎來到 FastAPI 電商平台！",
        "docs": "/docs",
        "學習進度": "第一課：基礎路由"
    }


@app.get("/hello/{name}")
async def hello_name(name: str):
    """
    路徑參數 (Path Parameter)
    
    學習重點：
    - {name} 在路徑中定義變數
    - 自動進行類型轉換和驗證
    - 參數會傳入函數
    """
    return {"message": f"你好，{name}！"}


@app.get("/items/")
async def get_items(
    skip: int = 0,  # 查詢參數，預設值為 0
    limit: int = 10,  # 查詢參數，預設值為 10
    search: str | None = None  # 可選的查詢參數
):
    """
    查詢參數 (Query Parameters)
    
    範例請求：
    - /items/
    - /items/?skip=10&limit=20
    - /items/?search=手機&limit=5
    
    學習重點：
    - 函數參數自動成為查詢參數
    - 可以設定預設值
    - str | None 表示可選參數（Python 3.10+）
    """
    result = {
        "skip": skip,
        "limit": limit,
        "search": search,
        "message": f"查詢商品：跳過 {skip} 個，限制 {limit} 個"
    }
    if search:
        result["message"] += f"，搜尋關鍵字：{search}"
    
    return result


@app.post("/items/", response_model=ItemResponse)
async def create_item(item: Item):
    """
    POST 請求 - 創建商品（使用 Pydantic Model）
    
    學習重點：
    - @app.post() 處理 POST 請求
    - item: Item 表示請求體必須符合 Item 模型
    - FastAPI 自動驗證資料格式
    - response_model 確保響應格式一致
    
    前端發送請求範例：
    ```javascript
    fetch('http://127.0.0.1:8080/items/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            name: "iPhone 15 Pro",
            price: 999.99,
            description: "最新款 iPhone"
        })
    })
    ```
    
    或使用 axios:
    ```javascript
    axios.post('http://127.0.0.1:8080/items/', {
        name: "iPhone 15 Pro",
        price: 999.99,
        description: "最新款 iPhone"
    })
    ```
    """
    return ItemResponse(
        message="商品已創建",
        item=item
    )


@app.post("/items/form/")
async def create_item_form(name: str, price: float, description: str = ""):
    """
    POST 請求 - 使用表單數據創建商品（舊方式，不推薦）
    
    這種方式參數會被當作表單數據 (Form Data)，不是 JSON
    
    前端發送請求範例：
    ```javascript
    const formData = new URLSearchParams();
    formData.append('name', 'iPhone 15 Pro');
    formData.append('price', '999.99');
    formData.append('description', '最新款 iPhone');
    
    fetch('http://127.0.0.1:8080/items/form/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: formData
    })
    ```
    
    ⚠️ 注意：現代 API 更推薦使用 JSON 格式！
    """
    return {
        "message": "商品已創建（表單方式）",
        "item": {
            "name": name,
            "price": price,
            "description": description
        }
    }


# HTTP 方法示範
@app.put("/items/{item_id}")
async def update_item(item_id: int, name: str, price: float):
    """PUT 請求 - 更新商品"""
    return {"message": f"商品 {item_id} 已更新", "name": name, "price": price}


@app.delete("/items/{item_id}")
async def delete_item(item_id: int):
    """DELETE 請求 - 刪除商品"""
    return {"message": f"商品 {item_id} 已刪除"}


@app.patch("/items/{item_id}")
async def partial_update_item(item_id: int, price: float | None = None):
    """PATCH 請求 - 部分更新商品"""
    return {"message": f"商品 {item_id} 的價格已更新", "new_price": price}


# ============================================================
# 啟動說明與下一步
# ============================================================

"""
🚀 如何運行這個應用：

1. 在終端機執行：
   uvicorn main:app --reload

2. 打開瀏覽器訪問：
   - API 文檔：http://127.0.0.1:8000/docs
   - 替代文檔：http://127.0.0.1:8000/redoc
   - 測試 API：http://127.0.0.1:8000/

3. 參數說明：
   - main:app 表示 main.py 文件中的 app 變數
   - --reload 開發模式，代碼改變時自動重載

📚 第一課學習重點總結：

✅ FastAPI 基本結構
✅ 路徑參數 (Path Parameters)
✅ 查詢參數 (Query Parameters)  
✅ HTTP 方法 (GET, POST, PUT, DELETE, PATCH)
✅ 自動 API 文檔生成
✅ 類型提示與自動驗證

🎯 下一步：第二課 - Pydantic Models 與資料驗證
   我們將學習如何使用 Pydantic 建立結構化的請求/響應模型
"""
