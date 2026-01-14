"""
第二課：Pydantic Models 與資料驗證

Pydantic 是 FastAPI 的核心依賴，提供：
1. 資料驗證
2. 資料序列化/反序列化
3. 自動文檔生成
4. 類型安全

這一課我們將深入學習如何使用 Pydantic 建立強大的資料模型
"""

from fastapi import FastAPI, HTTPException, status, Body, Query
from pydantic import BaseModel, Field, EmailStr, validator, field_validator
from typing import Optional, List, Union
from datetime import datetime
from enum import Enum

app = FastAPI(
    title="第二課：Pydantic Models 完整教程",
    description="深入學習 Pydantic 的各種功能和最佳實踐",
    version="2.0.0"
)


# ============================================================
# 1. 基礎 Pydantic Model
# ============================================================

class Product(BaseModel):
    """
    最基本的 Pydantic 模型
    
    學習重點：
    - 使用類型提示定義欄位
    - 自動類型轉換和驗證
    - 可選欄位使用 Optional
    """
    name: str
    price: float
    is_available: bool = True  # 預設值
    description: Optional[str] = None  # 可選欄位


@app.post("/products/basic/", tags=["1. 基礎模型"])
async def create_basic_product(product: Product):
    """
    測試基本的 Pydantic 模型
    
    試試看：
    1. 發送正確的資料
    2. 發送錯誤的類型（例如 price: "abc"）- 會得到驗證錯誤
    3. 省略 description - 應該成功（因為是 Optional）
    4. 省略 name - 會得到錯誤（因為是必填）
    """
    return {
        "message": "產品創建成功",
        "product": product,
        "product_dict": product.model_dump()  # 轉換為字典
    }


# ============================================================
# 2. 使用 Field 添加驗證和元數據
# ============================================================

class ProductAdvanced(BaseModel):
    """
    使用 Field 添加詳細的驗證規則
    
    學習重點：
    - Field() 添加驗證約束
    - 為 API 文檔添加描述和範例
    - 各種驗證規則（長度、範圍、正則等）
    """
    name: str = Field(
        ...,  # ... 表示必填（等同於沒有預設值）
        min_length=1,
        max_length=100,
        description="產品名稱",
        example="iPhone 15 Pro Max"
    )
    price: float = Field(
        ...,
        gt=0,  # greater than 0
        le=1000000,  # less than or equal 1000000
        description="產品價格（美元）",
        example=1199.99
    )
    stock: int = Field(
        default=0,
        ge=0,  # greater than or equal 0
        description="庫存數量",
        example=100
    )
    discount: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,  # 折扣範圍 0-1
        description="折扣比例（0-1）",
        example=0.15
    )
    tags: List[str] = Field(
        default_factory=list,  # 預設為空列表
        max_length=10,  # 最多 10 個標籤
        description="產品標籤",
        example=["手機", "Apple", "旗艦"]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "MacBook Pro 16吋",
                "price": 2499.99,
                "stock": 50,
                "discount": 0.10,
                "tags": ["筆電", "Apple", "專業"]
            }
        }


@app.post("/products/advanced/", tags=["2. Field 驗證"])
async def create_advanced_product(product: ProductAdvanced):
    """
    測試進階驗證
    
    試試看：
    1. price 設為 -100 → 驗證失敗（必須 > 0）
    2. discount 設為 1.5 → 驗證失敗（必須 <= 1）
    3. name 設為空字串 → 驗證失敗（min_length=1）
    4. tags 超過 10 個 → 驗證失敗
    """
    # 計算最終價格
    final_price = product.price * (1 - product.discount)
    
    return {
        "message": "進階產品創建成功",
        "product": product,
        "final_price": round(final_price, 2)
    }


# ============================================================
# 3. 使用 Enum 限制選項
# ============================================================

class Category(str, Enum):
    """產品分類枚舉"""
    ELECTRONICS = "electronics"
    CLOTHING = "clothing"
    FOOD = "food"
    BOOKS = "books"
    SPORTS = "sports"


class Status(str, Enum):
    """訂單狀態枚舉"""
    PENDING = "pending"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class CategorizedProduct(BaseModel):
    """
    使用枚舉限制欄位值
    
    學習重點：
    - Enum 限制欄位只能是特定值
    - 在 API 文檔中自動顯示可選值
    - 類型安全
    """
    name: str
    category: Category  # 只能是 Category 中定義的值
    status: Status = Status.PENDING
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "iPhone 15",
                "category": "electronics",
                "status": "pending"
            }
        }


@app.post("/products/categorized/", tags=["3. Enum 枚舉"])
async def create_categorized_product(product: CategorizedProduct):
    """
    測試枚舉驗證
    
    試試看：
    1. category 設為 "electronics" → 成功
    2. category 設為 "invalid_category" → 驗證失敗
    3. 在 Swagger UI 中，category 會顯示下拉選單
    """
    return {
        "message": f"產品已加入 {product.category.value} 分類",
        "product": product,
        "status_name": product.status.value
    }


# ============================================================
# 4. 嵌套模型（Nested Models）
# ============================================================

class Address(BaseModel):
    """地址模型"""
    street: str = Field(..., min_length=1, example="123 Main St")
    city: str = Field(..., min_length=1, example="San Francisco")
    state: str = Field(..., min_length=2, max_length=2, example="CA")
    zip_code: str = Field(..., pattern=r"^\d{5}$", example="94102")
    country: str = Field(default="USA", example="USA")


class Customer(BaseModel):
    """客戶模型（包含嵌套的地址）"""
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr  # 自動驗證郵件格式
    phone: str = Field(..., pattern=r"^\+?1?\d{9,15}$")
    address: Address  # 嵌套模型
    shipping_address: Optional[Address] = None  # 可選的嵌套模型
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "張三",
                "email": "zhang@example.com",
                "phone": "+886912345678",
                "address": {
                    "street": "123 Main St",
                    "city": "Taipei",
                    "state": "TP",
                    "zip_code": "10001",
                    "country": "Taiwan"
                }
            }
        }


@app.post("/customers/", tags=["4. 嵌套模型"])
async def create_customer(customer: Customer):
    """
    測試嵌套模型
    
    學習重點：
    - 模型可以包含其他模型
    - 自動驗證所有層級的資料
    - EmailStr 自動驗證郵件格式
    
    試試看：
    1. 發送完整的客戶資料（包含 address）
    2. email 格式錯誤 → 驗證失敗
    3. zip_code 不是 5 位數字 → 驗證失敗
    """
    # 如果沒有提供 shipping_address，使用主地址
    if customer.shipping_address is None:
        shipping_addr = customer.address
    else:
        shipping_addr = customer.shipping_address
    
    return {
        "message": "客戶創建成功",
        "customer": customer,
        "will_ship_to": f"{shipping_addr.city}, {shipping_addr.state}"
    }


# ============================================================
# 5. 自定義驗證器（Custom Validators）
# ============================================================

class User(BaseModel):
    """
    使用自定義驗證器
    
    學習重點：
    - @field_validator 裝飾器
    - 自定義驗證邏輯
    - 驗證失敗拋出 ValueError
    """
    username: str = Field(..., min_length=3, max_length=20)
    password: str = Field(..., min_length=8)
    password_confirm: str = Field(..., min_length=8)
    email: EmailStr
    age: int = Field(..., ge=18, le=120)
    website: Optional[str] = None
    
    @field_validator('username')
    @classmethod
    def username_alphanumeric(cls, v):
        """驗證用戶名只包含字母和數字"""
        if not v.isalnum():
            raise ValueError('用戶名只能包含字母和數字')
        return v
    
    @field_validator('password')
    @classmethod
    def password_strength(cls, v):
        """驗證密碼強度"""
        if not any(char.isdigit() for char in v):
            raise ValueError('密碼必須包含至少一個數字')
        if not any(char.isupper() for char in v):
            raise ValueError('密碼必須包含至少一個大寫字母')
        if not any(char.islower() for char in v):
            raise ValueError('密碼必須包含至少一個小寫字母')
        return v
    
    @field_validator('website')
    @classmethod
    def website_url(cls, v):
        """驗證網址格式"""
        if v is not None and not v.startswith(('http://', 'https://')):
            raise ValueError('網址必須以 http:// 或 https:// 開頭')
        return v
    
    def model_post_init(self, __context):
        """模型初始化後的驗證（檢查兩次密碼是否一致）"""
        if self.password != self.password_confirm:
            raise ValueError('兩次輸入的密碼不一致')


@app.post("/users/register/", tags=["5. 自定義驗證器"])
async def register_user(user: User):
    """
    測試自定義驗證器
    
    試試看：
    1. username 包含特殊字符 → 驗證失敗
    2. password 沒有大寫字母 → 驗證失敗
    3. password 和 password_confirm 不一致 → 驗證失敗
    4. age < 18 → 驗證失敗
    5. website 格式錯誤 → 驗證失敗
    """
    return {
        "message": "用戶註冊成功",
        "username": user.username,
        "email": user.email,
        "age": user.age
    }


# ============================================================
# 6. 響應模型（Response Models）
# ============================================================

class UserIn(BaseModel):
    """用戶輸入模型（包含敏感資訊）"""
    username: str
    password: str
    email: EmailStr
    full_name: str


class UserOut(BaseModel):
    """用戶輸出模型（不包含敏感資訊）"""
    username: str
    email: EmailStr
    full_name: str
    created_at: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_schema_extra = {
            "example": {
                "username": "john_doe",
                "email": "john@example.com",
                "full_name": "John Doe",
                "created_at": "2026-01-05T10:30:00"
            }
        }


class UserInDB(UserOut):
    """資料庫中的用戶模型（包含加密後的密碼）"""
    hashed_password: str


# 模擬資料庫
fake_users_db = {}


def fake_hash_password(password: str) -> str:
    """模擬密碼加密（實際應使用 bcrypt）"""
    return f"hashed_{password}"


@app.post("/users/", response_model=UserOut, tags=["6. 響應模型"])
async def create_user(user: UserIn):
    """
    使用響應模型保護敏感資訊
    
    學習重點：
    - response_model 自動過濾響應資料
    - 即使返回包含密碼的資料，響應中也不會包含
    - 確保 API 安全性
    
    注意：
    - UserIn 包含 password（敏感）
    - UserOut 不包含 password
    - response_model=UserOut 確保密碼不會暴露
    """
    # 加密密碼
    hashed_password = fake_hash_password(user.password)
    
    # 創建資料庫模型
    user_in_db = UserInDB(
        **user.model_dump(exclude={'password'}),
        hashed_password=hashed_password
    )
    
    # 儲存到"資料庫"
    fake_users_db[user.username] = user_in_db
    
    # 即使這裡返回完整的 user_in_db，響應中也不會包含 hashed_password
    return user_in_db


@app.get("/users/{username}", response_model=UserOut, tags=["6. 響應模型"])
async def get_user(username: str):
    """獲取用戶資訊（不包含密碼）"""
    if username not in fake_users_db:
        raise HTTPException(status_code=404, detail="用戶不存在")
    return fake_users_db[username]


# ============================================================
# 7. 聯合類型（Union Types）
# ============================================================

class SuccessResponse(BaseModel):
    """成功響應"""
    success: bool = True
    data: dict
    message: str = "操作成功"


class ErrorResponse(BaseModel):
    """錯誤響應"""
    success: bool = False
    error: str
    code: int


@app.get(
    "/items/{item_id}",
    response_model=Union[SuccessResponse, ErrorResponse],
    tags=["7. 聯合類型"]
)
async def get_item(item_id: int):
    """
    響應可能是多種類型之一
    
    學習重點：
    - Union[A, B] 表示響應可能是 A 或 B
    - 根據不同情況返回不同的模型
    """
    if item_id < 0:
        return ErrorResponse(
            error="無效的商品 ID",
            code=400
        )
    
    if item_id > 1000:
        return ErrorResponse(
            error="商品不存在",
            code=404
        )
    
    return SuccessResponse(
        data={"id": item_id, "name": f"商品 {item_id}"},
        message="獲取商品成功"
    )


# ============================================================
# 8. 部分更新（Partial Updates）
# ============================================================

class ProductUpdate(BaseModel):
    """
    產品更新模型（所有欄位都是可選的）
    
    學習重點：
    - PATCH 請求通常只更新部分欄位
    - 所有欄位設為 Optional
    - 使用 exclude_unset 只處理實際提供的欄位
    """
    name: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)
    description: Optional[str] = None


# 模擬產品資料庫
fake_products_db = {
    1: {
        "id": 1,
        "name": "iPhone 15",
        "price": 999.99,
        "stock": 100,
        "description": "最新款 iPhone"
    }
}


@app.patch("/products/{product_id}", tags=["8. 部分更新"])
async def update_product(product_id: int, update: ProductUpdate):
    """
    部分更新產品
    
    學習重點：
    - exclude_unset=True 只獲取實際提供的欄位
    - 不會用 None 覆蓋現有資料
    
    試試看：
    1. 只更新 price
    2. 只更新 name 和 stock
    3. 不提供任何欄位 → 不會改變任何資料
    """
    if product_id not in fake_products_db:
        raise HTTPException(status_code=404, detail="產品不存在")
    
    # 獲取現有產品
    stored_product = fake_products_db[product_id]
    
    # 只獲取實際提供的欄位（exclude_unset=True）
    update_data = update.model_dump(exclude_unset=True)
    
    # 更新產品
    updated_product = {**stored_product, **update_data}
    fake_products_db[product_id] = updated_product
    
    return {
        "message": "產品更新成功",
        "updated_fields": list(update_data.keys()),
        "product": updated_product
    }


# ============================================================
# 9. 列表驗證
# ============================================================

class BulkProductCreate(BaseModel):
    """批量創建產品"""
    products: List[Product] = Field(..., min_length=1, max_length=100)


@app.post("/products/bulk/", tags=["9. 列表驗證"])
async def create_bulk_products(data: BulkProductCreate):
    """
    批量創建產品
    
    學習重點：
    - List[Model] 驗證列表中的每個項目
    - 可以限制列表長度
    - 自動驗證列表中所有元素
    
    試試看發送：
    ```json
    {
        "products": [
            {"name": "產品1", "price": 10.0},
            {"name": "產品2", "price": 20.0}
        ]
    }
    ```
    """
    return {
        "message": f"成功創建 {len(data.products)} 個產品",
        "products": data.products
    }


# ============================================================
# 總結與最佳實踐
# ============================================================

@app.get("/", tags=["課程總結"])
async def lesson_summary():
    """
    第二課總結：Pydantic Models 與資料驗證
    
    你已經學會了：
    
    ✅ 1. 基礎 Pydantic 模型定義
    ✅ 2. 使用 Field 添加驗證規則
    ✅ 3. 使用 Enum 限制欄位值
    ✅ 4. 嵌套模型處理複雜資料結構
    ✅ 5. 自定義驗證器實現業務邏輯
    ✅ 6. 響應模型保護敏感資訊
    ✅ 7. 聯合類型處理多種響應
    ✅ 8. 部分更新的正確方式
    ✅ 9. 列表驗證
    
    💡 最佳實踐：
    
    1. 始終使用 Pydantic 模型，不要直接用字典
    2. 使用 Field 添加描述和範例，改善 API 文檔
    3. 使用 response_model 確保響應格式一致
    4. 敏感資訊（密碼）永遠不要出現在響應中
    5. PATCH 更新使用 exclude_unset=True
    6. 使用 Enum 限制選項，避免無效值
    7. 郵件地址使用 EmailStr，自動驗證格式
    8. 複雜驗證邏輯使用 @field_validator
    
    🎯 下一步：第三課 - 資料庫整合
    
    我們將學習如何使用 SQLAlchemy 連接真實資料庫！
    """
    return {
        "lesson": "第二課：Pydantic Models 與資料驗證",
        "status": "已完成",
        "next": "第三課：資料庫整合 (SQLAlchemy)",
        "endpoints_covered": 12,
        "concepts": [
            "BaseModel",
            "Field 驗證",
            "Enum 枚舉",
            "嵌套模型",
            "自定義驗證器",
            "響應模型",
            "聯合類型",
            "部分更新",
            "列表驗證"
        ]
    }


"""
🚀 運行這個課程：

uvicorn lesson_02_pydantic:app --reload --port 8080

然後訪問 http://127.0.0.1:8080/docs

📚 學習建議：

1. 逐一測試每個 endpoint
2. 故意發送錯誤的資料，看驗證錯誤訊息
3. 在 Swagger UI 中查看自動生成的文檔
4. 修改模型，看文檔如何自動更新
5. 理解每個驗證規則的用途

⚠️ 常見錯誤：

1. 忘記使用 ... 表示必填欄位
2. Optional[str] 和 str = None 的區別
3. 響應包含敏感資訊（沒用 response_model）
4. PATCH 更新時沒用 exclude_unset
5. 自定義驗證器忘記 @classmethod

🎓 完成這一課後，你應該能夠：

- 設計結構良好的 API 資料模型
- 實現複雜的驗證邏輯
- 保護 API 的資料安全
- 創建清晰易懂的 API 文檔
"""
