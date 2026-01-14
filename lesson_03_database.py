"""
第三課：資料庫整合 (SQLAlchemy)

在這一課中，我們將學習：
1. SQLAlchemy ORM 基礎
2. 定義資料庫模型
3. 資料庫連接和會話管理
4. CRUD 操作（創建、讀取、更新、刪除）
5. Pydantic 與 SQLAlchemy 的整合
6. 關聯關係（一對多、多對多）
7. 資料庫遷移基礎

這是進入真實後端開發的關鍵一課！
"""

from fastapi import FastAPI, HTTPException, Depends, Query
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime
import os

# ============================================================
# 資料庫配置
# ============================================================

# SQLite 資料庫（適合學習和開發）
# 在生產環境中，你會使用 PostgreSQL 或 MySQL
DATABASE_URL = "sqlite:///./ecommerce.db"

# 創建資料庫引擎
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}  # SQLite 需要這個參數
)

# 創建會話工廠
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 創建基礎類
Base = declarative_base()


# ============================================================
# SQLAlchemy 模型（資料庫表結構）
# ============================================================

class UserDB(Base):
    """
    用戶資料庫模型
    
    學習重點：
    - __tablename__ 指定表名
    - Column 定義欄位
    - relationship 定義關聯
    """
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(EmailStr, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    
    # 關聯：一個用戶可以有多個訂單
    orders = relationship("OrderDB", back_populates="user")


class ProductDB(Base):
    """產品資料庫模型"""
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    description = Column(String, nullable=True)
    price = Column(Float, nullable=False)
    stock = Column(Integer, default=0)
    category = Column(String, index=True)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 關聯：一個產品可以在多個訂單項目中
    order_items = relationship("OrderItemDB", back_populates="product")


class OrderDB(Base):
    """訂單資料庫模型"""
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    total_amount = Column(Float, nullable=False)
    status = Column(String, default="pending")  # pending, processing, shipped, delivered, cancelled
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 關聯
    user = relationship("UserDB", back_populates="orders")
    order_items = relationship("OrderItemDB", back_populates="order")


class OrderItemDB(Base):
    """訂單項目資料庫模型（訂單和產品的中間表）"""
    __tablename__ = "order_items"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)  # 購買時的價格（可能與當前價格不同）
    
    # 關聯
    order = relationship("OrderDB", back_populates="order_items")
    product = relationship("ProductDB", back_populates="order_items")


# ============================================================
# 創建所有表
# ============================================================

# 這會創建所有定義的表（如果不存在）
Base.metadata.create_all(bind=engine)


# ============================================================
# Pydantic 模型（API 請求/響應）
# ============================================================

# --- 用戶模型 ---

class UserCreate(BaseModel):
    """創建用戶的請求模型"""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str


class UserResponse(BaseModel):
    """用戶響應模型（不包含密碼）"""
    id: int
    username: str
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True  # 允許從 ORM 模型創建


# --- 產品模型 ---

class ProductCreate(BaseModel):
    """創建產品的請求模型"""
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    price: float = Field(..., gt=0)
    stock: int = Field(default=0, ge=0)
    category: str


class ProductUpdate(BaseModel):
    """更新產品的請求模型"""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)
    category: Optional[str] = None
    is_available: Optional[bool] = None


class ProductResponse(BaseModel):
    """產品響應模型"""
    id: int
    name: str
    description: Optional[str]
    price: float
    stock: int
    category: str
    is_available: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# --- 訂單模型 ---

class OrderItemCreate(BaseModel):
    """創建訂單項目"""
    product_id: int
    quantity: int = Field(..., gt=0)


class OrderCreate(BaseModel):
    """創建訂單的請求模型"""
    items: List[OrderItemCreate] = Field(..., min_length=1)


class OrderItemResponse(BaseModel):
    """訂單項目響應"""
    id: int
    product_id: int
    quantity: int
    price: float
    
    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    """訂單響應模型"""
    id: int
    user_id: int
    total_amount: float
    status: str
    created_at: datetime
    order_items: List[OrderItemResponse]
    
    class Config:
        from_attributes = True


# ============================================================
# 依賴注入：獲取資料庫會話
# ============================================================

def get_db():
    """
    獲取資料庫會話的依賴函數
    
    學習重點：
    - 使用 yield 確保會話正確關閉
    - 每個請求都有獨立的會話
    - 自動處理會話的生命週期
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================
# FastAPI 應用
# ============================================================

app = FastAPI(
    title="第三課：資料庫整合",
    description="學習 FastAPI 與 SQLAlchemy 的整合",
    version="3.0.0"
)


# ============================================================
# 用戶相關 API
# ============================================================

def fake_hash_password(password: str) -> str:
    """模擬密碼加密（實際應使用 bcrypt 或 passlib）"""
    return f"hashed_{password}"


@app.post("/users/", response_model=UserResponse, status_code=201, tags=["用戶管理"])
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """
    創建新用戶
    
    學習重點：
    - Depends(get_db) 自動注入資料庫會話
    - 檢查用戶是否已存在
    - 創建 SQLAlchemy 模型實例
    - db.add() 添加到會話
    - db.commit() 提交事務
    - db.refresh() 刷新實例以獲取自動生成的值（如 ID）
    
    試試看：
    ```json
    {
        "username": "john_doe",
        "email": "john@example.com",
        "password": "SecurePass123",
        "full_name": "John Doe"
    }
    ```
    """
    # 檢查用戶名是否已存在
    existing_user = db.query(UserDB).filter(UserDB.username == user.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="用戶名已存在")
    
    # 檢查郵件是否已存在
    existing_email = db.query(UserDB).filter(UserDB.email == user.email).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="郵件已被使用")
    
    # 創建資料庫模型實例
    db_user = UserDB(
        username=user.username,
        email=user.email,
        hashed_password=fake_hash_password(user.password),
        full_name=user.full_name
    )
    
    # 添加到會話並提交
    db.add(db_user)
    db.commit()
    db.refresh(db_user)  # 刷新以獲取自動生成的 ID 和時間戳
    
    return db_user


@app.get("/users/", response_model=List[UserResponse], tags=["用戶管理"])
async def get_users(
    skip: int = Query(0, ge=0, description="跳過的記錄數"),
    limit: int = Query(10, ge=1, le=100, description="返回的記錄數"),
    db: Session = Depends(get_db)
):
    """
    獲取用戶列表（分頁）
    
    學習重點：
    - db.query() 查詢
    - .offset() 和 .limit() 實現分頁
    - .all() 獲取所有結果
    
    試試看：
    - GET /users/?skip=0&limit=5
    - GET /users/?skip=5&limit=5
    """
    users = db.query(UserDB).offset(skip).limit(limit).all()
    return users


@app.get("/users/{user_id}", response_model=UserResponse, tags=["用戶管理"])
async def get_user(user_id: int, db: Session = Depends(get_db)):
    """
    獲取單個用戶
    
    學習重點：
    - .filter() 添加條件
    - .first() 獲取第一個結果
    - 處理不存在的情況
    """
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用戶不存在")
    return user


# ============================================================
# 產品相關 API
# ============================================================

@app.post("/products/", response_model=ProductResponse, status_code=201, tags=["產品管理"])
async def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    """
    創建新產品
    
    試試看：
    ```json
    {
        "name": "iPhone 15 Pro",
        "description": "最新款 iPhone",
        "price": 999.99,
        "stock": 100,
        "category": "electronics"
    }
    ```
    """
    db_product = ProductDB(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


@app.get("/products/", response_model=List[ProductResponse], tags=["產品管理"])
async def get_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    category: Optional[str] = Query(None, description="按分類篩選"),
    min_price: Optional[float] = Query(None, ge=0, description="最低價格"),
    max_price: Optional[float] = Query(None, ge=0, description="最高價格"),
    db: Session = Depends(get_db)
):
    """
    獲取產品列表（支持篩選）
    
    學習重點：
    - 動態構建查詢條件
    - 多個 .filter() 可以鏈式調用
    - 實現搜索和篩選功能
    
    試試看：
    - GET /products/?category=electronics
    - GET /products/?min_price=100&max_price=1000
    - GET /products/?category=electronics&min_price=500
    """
    query = db.query(ProductDB)
    
    # 動態添加篩選條件
    if category:
        query = query.filter(ProductDB.category == category)
    if min_price is not None:
        query = query.filter(ProductDB.price >= min_price)
    if max_price is not None:
        query = query.filter(ProductDB.price <= max_price)
    
    # 只顯示可用的產品
    query = query.filter(ProductDB.is_available == True)
    
    products = query.offset(skip).limit(limit).all()
    return products


@app.get("/products/{product_id}", response_model=ProductResponse, tags=["產品管理"])
async def get_product(product_id: int, db: Session = Depends(get_db)):
    """獲取單個產品"""
    product = db.query(ProductDB).filter(ProductDB.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="產品不存在")
    return product


@app.patch("/products/{product_id}", response_model=ProductResponse, tags=["產品管理"])
async def update_product(
    product_id: int,
    product_update: ProductUpdate,
    db: Session = Depends(get_db)
):
    """
    更新產品（部分更新）
    
    學習重點：
    - 使用 exclude_unset=True 只更新提供的欄位
    - setattr() 動態設置屬性
    - 自動更新 updated_at 時間戳
    
    試試看只更新價格：
    ```json
    {
        "price": 899.99
    }
    ```
    """
    # 查詢產品
    db_product = db.query(ProductDB).filter(ProductDB.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="產品不存在")
    
    # 只更新提供的欄位
    update_data = product_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_product, field, value)
    
    db_product.updated_at = datetime.now()
    db.commit()
    db.refresh(db_product)
    return db_product


@app.delete("/products/{product_id}", status_code=204, tags=["產品管理"])
async def delete_product(product_id: int, db: Session = Depends(get_db)):
    """
    刪除產品（軟刪除）
    
    學習重點：
    - 軟刪除 vs 硬刪除
    - 軟刪除：設置 is_available = False
    - 硬刪除：db.delete() 真正刪除記錄
    
    這裡使用軟刪除，保留歷史記錄
    """
    db_product = db.query(ProductDB).filter(ProductDB.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="產品不存在")
    
    # 軟刪除（推薦）
    db_product.is_available = False
    db.commit()
    
    # 硬刪除（不推薦，會影響已有訂單）
    # db.delete(db_product)
    # db.commit()
    
    return None


# ============================================================
# 訂單相關 API（關聯關係示例）
# ============================================================

@app.post("/users/{user_id}/orders/", response_model=OrderResponse, status_code=201, tags=["訂單管理"])
async def create_order(
    user_id: int,
    order: OrderCreate,
    db: Session = Depends(get_db)
):
    """
    創建訂單
    
    學習重點：
    - 處理一對多關聯（一個訂單有多個訂單項目）
    - 事務處理（所有操作要麼全部成功，要麼全部失敗）
    - 庫存檢查和扣減
    - 計算訂單總金額
    
    試試看：
    ```json
    {
        "items": [
            {"product_id": 1, "quantity": 2},
            {"product_id": 2, "quantity": 1}
        ]
    }
    ```
    """
    # 驗證用戶存在
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用戶不存在")
    
    # 創建訂單
    db_order = OrderDB(user_id=user_id, total_amount=0)
    db.add(db_order)
    db.flush()  # 獲取訂單 ID，但不提交事務
    
    total_amount = 0
    order_items = []
    
    # 處理每個訂單項目
    for item in order.items:
        # 獲取產品
        product = db.query(ProductDB).filter(ProductDB.id == item.product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail=f"產品 ID {item.product_id} 不存在")
        
        if not product.is_available:
            raise HTTPException(status_code=400, detail=f"產品 {product.name} 已下架")
        
        # 檢查庫存
        if product.stock < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"產品 {product.name} 庫存不足（庫存：{product.stock}，需要：{item.quantity}）"
            )
        
        # 扣減庫存
        product.stock -= item.quantity
        
        # 創建訂單項目
        order_item = OrderItemDB(
            order_id=db_order.id,
            product_id=product.id,
            quantity=item.quantity,
            price=product.price  # 記錄購買時的價格
        )
        order_items.append(order_item)
        total_amount += product.price * item.quantity
    
    # 添加所有訂單項目
    db.add_all(order_items)
    
    # 更新訂單總金額
    db_order.total_amount = total_amount
    
    # 提交事務
    db.commit()
    db.refresh(db_order)
    
    return db_order


@app.get("/users/{user_id}/orders/", response_model=List[OrderResponse], tags=["訂單管理"])
async def get_user_orders(
    user_id: int,
    db: Session = Depends(get_db)
):
    """
    獲取用戶的所有訂單
    
    學習重點：
    - 使用關聯關係自動加載相關數據
    - order.order_items 會自動獲取訂單項目
    """
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用戶不存在")
    
    orders = db.query(OrderDB).filter(OrderDB.user_id == user_id).all()
    return orders


@app.get("/orders/{order_id}", response_model=OrderResponse, tags=["訂單管理"])
async def get_order(order_id: int, db: Session = Depends(get_db)):
    """獲取訂單詳情"""
    order = db.query(OrderDB).filter(OrderDB.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="訂單不存在")
    return order


# ============================================================
# 統計和分析
# ============================================================

@app.get("/stats/", tags=["統計分析"])
async def get_stats(db: Session = Depends(get_db)):
    """
    獲取系統統計資訊
    
    學習重點：
    - .count() 計數
    - SQLAlchemy 的聚合函數
    """
    from sqlalchemy import func
    
    # 統計用戶數
    total_users = db.query(UserDB).count()
    
    # 統計產品數
    total_products = db.query(ProductDB).filter(ProductDB.is_available == True).count()
    
    # 統計訂單數
    total_orders = db.query(OrderDB).count()
    
    # 統計總銷售額
    total_revenue = db.query(func.sum(OrderDB.total_amount)).scalar() or 0
    
    # 獲取最暢銷的產品
    best_selling = db.query(
        ProductDB.name,
        func.sum(OrderItemDB.quantity).label('total_sold')
    ).join(OrderItemDB).group_by(ProductDB.id).order_by(func.sum(OrderItemDB.quantity).desc()).first()
    
    return {
        "total_users": total_users,
        "total_products": total_products,
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "best_selling_product": {
            "name": best_selling[0] if best_selling else None,
            "total_sold": best_selling[1] if best_selling else 0
        }
    }


# ============================================================
# 資料庫管理
# ============================================================

@app.post("/admin/reset-database/", tags=["管理員"])
async def reset_database():
    """
    重置資料庫（僅用於開發/學習）
    
    ⚠️ 警告：這會刪除所有資料！
    在生產環境中絕對不要暴露這個端點！
    """
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return {"message": "資料庫已重置"}


# ============================================================
# 課程總結
# ============================================================

@app.get("/", tags=["課程總結"])
async def lesson_summary():
    """
    第三課總結：資料庫整合
    
    你已經學會了：
    
    ✅ 1. SQLAlchemy ORM 基礎
       - 定義模型（Column, relationship）
       - 資料類型和約束
    
    ✅ 2. 資料庫會話管理
       - 創建引擎和會話
       - 使用依賴注入（Depends）
       - 正確關閉會話
    
    ✅ 3. CRUD 操作
       - Create: db.add() + db.commit()
       - Read: db.query().filter().first/all()
       - Update: setattr() + db.commit()
       - Delete: 軟刪除 vs 硬刪除
    
    ✅ 4. 查詢技巧
       - 分頁（offset, limit）
       - 篩選（filter）
       - 排序（order_by）
       - 聚合（count, sum）
    
    ✅ 5. 關聯關係
       - 一對多（User -> Orders）
       - 多對一（Order -> User）
       - relationship 和 ForeignKey
    
    ✅ 6. Pydantic 與 SQLAlchemy 整合
       - from_attributes = True
       - 分離請求/響應模型
       - 保護敏感資訊
    
    💡 最佳實踐：
    
    1. 使用依賴注入管理資料庫會話
    2. 分離 SQLAlchemy 模型和 Pydantic 模型
    3. 使用軟刪除保留歷史記錄
    4. 在事務中處理多個相關操作
    5. 使用索引提升查詢效能
    6. 驗證外鍵引用的存在性
    7. 使用 exclude_unset 進行部分更新
    
    ⚠️ 常見錯誤：
    
    1. 忘記 db.commit() - 更改不會保存
    2. 忘記 db.refresh() - 無法獲取自動生成的值
    3. 忘記關閉會話 - 可能導致連接洩漏
    4. 在 Pydantic 模型中忘記 from_attributes = True
    5. 硬刪除有外鍵引用的記錄 - 會導致錯誤
    
    🎯 下一步：第四課 - 認證與授權 (JWT)
    
    我們將學習如何實現用戶登入、JWT Token、權限控制！
    """
    return {
        "lesson": "第三課：資料庫整合",
        "status": "已完成",
        "database": "SQLite (ecommerce.db)",
        "tables": ["users", "products", "orders", "order_items"],
        "endpoints_covered": 15,
        "next": "第四課：認證與授權 (JWT)",
        "key_concepts": [
            "SQLAlchemy ORM",
            "資料庫會話",
            "CRUD 操作",
            "關聯關係",
            "依賴注入",
            "事務處理"
        ]
    }


"""
🚀 運行這個課程：

uvicorn lesson_03_database:app --reload --port 8082

然後訪問 http://127.0.0.1:8082/docs

📚 學習流程：

1. 創建幾個用戶（POST /users/）
2. 創建幾個產品（POST /products/）
3. 為用戶創建訂單（POST /users/{user_id}/orders/）
4. 查看統計資訊（GET /stats/）
5. 嘗試各種查詢和篩選
6. 測試部分更新（PATCH /products/{product_id}）

💾 資料庫文件：

- 資料庫文件會創建在：./ecommerce.db
- 可以使用 DB Browser for SQLite 查看
- 如果需要重新開始，調用 POST /admin/reset-database/

🔍 查看資料庫：

方法 1：使用 DB Browser for SQLite（推薦）
- 下載：https://sqlitebrowser.org/
- 打開 ecommerce.db 檔案

方法 2：使用 Python
```python
import sqlite3
conn = sqlite3.connect('ecommerce.db')
cursor = conn.cursor()
cursor.execute("SELECT * FROM users")
print(cursor.fetchall())
```

🎓 完成這一課後，你應該能夠：

- 設計關聯式資料庫結構
- 使用 SQLAlchemy 操作資料庫
- 實現完整的 CRUD API
- 處理資料庫事務
- 優化資料庫查詢
- 理解 ORM 的優缺點

📝 練習建議：

1. 添加產品評論功能（Product -> Reviews）
2. 實現購物車功能
3. 添加產品圖片上傳
4. 實現訂單狀態更新
5. 添加更多統計分析端點
"""
