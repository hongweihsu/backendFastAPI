"""
FastAPI 列表請求體（List Request Body）詳解

問題：為什麼不能直接傳陣列？
答案：可以！有兩種方式。

這個文件將展示兩種處理列表資料的方法
"""

from fastapi import FastAPI, Body
from pydantic import BaseModel, Field
from typing import List

app = FastAPI(
    title="列表請求體詳解",
    description="理解 FastAPI 如何處理列表資料",
    version="1.0.0"
)


# ============================================================
# 基礎產品模型
# ============================================================

class Product(BaseModel):
    """產品模型"""
    name: str
    price: float
    is_available: bool = True
    description: str | None = None


# ============================================================
# 方法 1：使用包裝模型（原本的方式）
# ============================================================

class BulkProductCreate(BaseModel):
    """批量創建產品 - 包裝模型"""
    products: List[Product] = Field(..., min_length=1, max_length=100)


@app.post("/products/bulk-wrapped/", tags=["方法1：包裝模型"])
async def create_bulk_products_wrapped(data: BulkProductCreate):
    """
    使用包裝模型（原本的方式）
    
    ✅ 優點：
    - 可以添加其他相關欄位（例如：batch_id, created_by）
    - 模型結構清晰
    - 可以在模型層級添加驗證
    - API 文檔更詳細
    
    ❌ 缺點：
    - 需要多一層巢狀
    - 請求體稍微複雜一點
    
    📤 請求體格式：
    ```json
    {
        "products": [
            {"name": "產品1", "price": 10.0},
            {"name": "產品2", "price": 20.0}
        ]
    }
    ```
    
    注意：必須包在 "products" 屬性裡
    """
    return {
        "method": "包裝模型",
        "message": f"成功創建 {len(data.products)} 個產品",
        "products": data.products,
        "structure": "需要 products 屬性包裝"
    }


# ============================================================
# 方法 2：直接使用 List[Product]（你想要的方式）
# ============================================================

@app.post("/products/bulk-direct/", tags=["方法2：直接列表"])
async def create_bulk_products_direct(products: List[Product]):
    """
    直接使用 List[Product]（不需要包裝）
    
    ✅ 優點：
    - 請求體更簡潔
    - 直接傳陣列，不需要額外的屬性名稱
    - 程式碼更簡單
    
    ❌ 缺點：
    - 無法在模型層級添加其他欄位
    - 無法對整個列表添加 Field 驗證（例如 min_length）
    - 如果未來需要擴展，可能需要重構
    
    📤 請求體格式：
    ```json
    [
        {"name": "產品1", "price": 10.0},
        {"name": "產品2", "price": 20.0}
    ]
    ```
    
    注意：直接傳陣列，不需要 "products" 屬性
    """
    return {
        "method": "直接列表",
        "message": f"成功創建 {len(products)} 個產品",
        "products": products,
        "structure": "直接傳陣列"
    }


# ============================================================
# 方法 2 的改進版：使用 Body() 添加驗證
# ============================================================

@app.post("/products/bulk-direct-validated/", tags=["方法2：直接列表（改進）"])
async def create_bulk_products_direct_validated(
    products: List[Product] = Body(..., min_length=1, max_length=100)
):
    """
    直接使用 List[Product] + Body() 驗證
    
    這是方法 2 的改進版！
    
    ✅ 優點：
    - 請求體簡潔（直接傳陣列）
    - 可以使用 Body() 添加驗證（min_length, max_length）
    - 兼具兩種方法的優點
    
    📤 請求體格式：
    ```json
    [
        {"name": "產品1", "price": 10.0},
        {"name": "產品2", "price": 20.0}
    ]
    ```
    
    ⚠️ 驗證規則：
    - 至少 1 個產品（min_length=1）
    - 最多 100 個產品（max_length=100）
    
    試試看：
    1. 發送空陣列 [] → 驗證失敗（min_length=1）
    2. 發送超過 100 個產品 → 驗證失敗（max_length=100）
    """
    return {
        "method": "直接列表（帶驗證）",
        "message": f"成功創建 {len(products)} 個產品",
        "products": products,
        "validation": "使用 Body() 添加了 min_length 和 max_length 驗證"
    }


# ============================================================
# 方法 1 的擴展版：包裝模型的實際應用場景
# ============================================================

class BulkProductCreateAdvanced(BaseModel):
    """
    包裝模型的實際應用場景
    
    當你需要傳遞額外資訊時，包裝模型就很有用了！
    """
    products: List[Product] = Field(..., min_length=1, max_length=100)
    batch_id: str = Field(..., description="批次 ID")
    created_by: str = Field(..., description="創建者")
    notify_email: str | None = Field(None, description="完成後通知的郵件")
    auto_publish: bool = Field(default=False, description="是否自動發布")


@app.post("/products/bulk-advanced/", tags=["方法1：包裝模型（進階）"])
async def create_bulk_products_advanced(data: BulkProductCreateAdvanced):
    """
    包裝模型的實際應用場景
    
    這展示了為什麼有時候需要使用包裝模型！
    
    📤 請求體格式：
    ```json
    {
        "products": [
            {"name": "產品1", "price": 10.0},
            {"name": "產品2", "price": 20.0}
        ],
        "batch_id": "BATCH-2026-001",
        "created_by": "張三",
        "notify_email": "admin@example.com",
        "auto_publish": true
    }
    ```
    
    💡 看到了嗎？
    除了 products 列表，我們還需要傳遞：
    - batch_id（批次 ID）
    - created_by（創建者）
    - notify_email（通知郵件）
    - auto_publish（是否自動發布）
    
    這種情況下，包裝模型就非常有用！
    """
    return {
        "method": "包裝模型（進階）",
        "message": f"批次 {data.batch_id} 創建了 {len(data.products)} 個產品",
        "products": data.products,
        "metadata": {
            "batch_id": data.batch_id,
            "created_by": data.created_by,
            "notify_email": data.notify_email,
            "auto_publish": data.auto_publish
        }
    }


# ============================================================
# 總結對比
# ============================================================

@app.get("/", tags=["總結"])
async def summary():
    """
    列表請求體總結
    
    🎯 結論：
    
    1️⃣ 方法 1：包裝模型（BulkProductCreate）
       - 請求體：{"products": [...]}
       - 適用場景：需要傳遞額外資訊
       - 範例：批次處理、需要元數據
    
    2️⃣ 方法 2：直接列表（List[Product]）
       - 請求體：[...]
       - 適用場景：只需要列表資料
       - 建議：使用 Body() 添加驗證
    
    💡 選擇建議：
    
    ✅ 使用包裝模型，如果你需要：
       - 傳遞額外的元數據（batch_id, created_by 等）
       - 未來可能需要擴展更多欄位
       - 在模型層級添加複雜驗證
    
    ✅ 使用直接列表，如果你：
       - 只需要列表資料
       - 希望請求體更簡潔
       - 不需要額外的上下文資訊
    
    ⚠️ 重要：
    - 包裝模型：data.products（需要透過屬性訪問）
    - 直接列表：products（直接使用）
    """
    return {
        "lesson": "列表請求體詳解",
        "methods": {
            "wrapped_model": {
                "request_body": '{"products": [...]}',
                "parameter": "data: BulkProductCreate",
                "access": "data.products",
                "use_case": "需要額外元數據"
            },
            "direct_list": {
                "request_body": "[...]",
                "parameter": "products: List[Product]",
                "access": "products",
                "use_case": "只需要列表資料"
            }
        },
        "recommendation": "選擇最符合你業務需求的方式"
    }


# ============================================================
# 實際測試範例
# ============================================================

@app.get("/test-examples/", tags=["測試範例"])
async def test_examples():
    """
    測試範例
    
    複製以下範例到 Swagger UI 測試：
    """
    return {
        "method_1_wrapped": {
            "endpoint": "POST /products/bulk-wrapped/",
            "request_body": {
                "products": [
                    {"name": "iPhone 15", "price": 999.99},
                    {"name": "MacBook Pro", "price": 2499.99}
                ]
            }
        },
        "method_2_direct": {
            "endpoint": "POST /products/bulk-direct/",
            "request_body": [
                {"name": "iPhone 15", "price": 999.99},
                {"name": "MacBook Pro", "price": 2499.99}
            ]
        },
        "method_2_validated": {
            "endpoint": "POST /products/bulk-direct-validated/",
            "request_body": [
                {"name": "iPhone 15", "price": 999.99},
                {"name": "MacBook Pro", "price": 2499.99}
            ]
        },
        "method_1_advanced": {
            "endpoint": "POST /products/bulk-advanced/",
            "request_body": {
                "products": [
                    {"name": "iPhone 15", "price": 999.99},
                    {"name": "MacBook Pro", "price": 2499.99}
                ],
                "batch_id": "BATCH-2026-001",
                "created_by": "張三",
                "notify_email": "admin@example.com",
                "auto_publish": True
            }
        }
    }


"""
🚀 運行這個範例：

uvicorn list_body_explained:app --reload --port 8085

然後訪問 http://127.0.0.1:8085/docs

📚 測試步驟：

1. 測試 /products/bulk-wrapped/
   發送：{"products": [...]}
   
2. 測試 /products/bulk-direct/
   發送：[...]（直接陣列）
   
3. 測試 /products/bulk-direct-validated/
   發送：[]（空陣列）→ 應該失敗
   發送：[{"name": "A", "price": 1}]（單個產品）→ 應該成功
   
4. 測試 /products/bulk-advanced/
   發送：包含額外欄位的完整資料

💡 關鍵理解：

1. Pydantic Model 參數 = JSON 物件（需要屬性名稱）
2. List[Model] 參數 = JSON 陣列（直接傳陣列）
3. 使用 Body() 可以為 List 添加驗證

🎯 選擇建議：

- 簡單場景：用 List[Product]
- 複雜場景：用包裝模型
- 需要驗證：用 Body(..., min_length=1, max_length=100)
"""
