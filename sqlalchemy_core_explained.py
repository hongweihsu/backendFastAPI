"""
SQLAlchemy 核心三大組件詳解

這三行代碼是 SQLAlchemy 的基石，理解它們至關重要！

1. Engine（引擎）- 資料庫連接的管理者
2. SessionLocal（會話工廠）- 創建資料庫會話的工廠
3. Base（基礎類）- 所有模型的父類

讓我們用生活中的比喻來理解這三個組件
"""

from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# ============================================================
# 組件 1️⃣：Engine（引擎）
# ============================================================

"""
🚗 比喻：Engine 就像是「汽車引擎」

作用：
- 管理資料庫連接池
- 負責與資料庫的底層通訊
- 處理 SQL 語句的執行

DATABASE_URL 格式：
- SQLite:   "sqlite:///./database.db"
- PostgreSQL: "postgresql://user:password@localhost/dbname"
- MySQL:    "mysql://user:password@localhost/dbname"
"""

DATABASE_URL = "sqlite:///./demo.db"

# 創建引擎
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # ← SQLite 專用參數
    echo=True  # ← 開啟後會印出所有 SQL 語句（學習時很有用）
)

"""
❓ 為什麼需要 check_same_thread=False？

SQLite 的預設行為：
- SQLite 預設只允許創建連接的線程訪問該連接
- FastAPI 是異步的，可能在不同線程處理請求
- 設置 check_same_thread=False 允許多線程訪問

⚠️ 注意：
- 這個參數只用於 SQLite
- PostgreSQL、MySQL 不需要這個參數
- 生產環境建議使用 PostgreSQL，不會有這個問題

完整範例：
"""

# SQLite（開發環境）
sqlite_engine = create_engine(
    "sqlite:///./dev.db",
    connect_args={"check_same_thread": False},
    echo=True  # 開發時開啟，可以看到執行的 SQL
)

# PostgreSQL（生產環境）
# postgresql_engine = create_engine(
#     "postgresql://user:password@localhost:5432/ecommerce",
#     pool_size=10,  # 連接池大小
#     max_overflow=20,  # 超過 pool_size 後最多再創建多少連接
#     pool_pre_ping=True  # 使用前先檢查連接是否有效
# )


# ============================================================
# 組件 2️⃣：SessionLocal（會話工廠）
# ============================================================

"""
🏭 比喻：SessionLocal 就像是「工廠」

作用：
- 創建資料庫會話（Session）
- 會話是你與資料庫互動的「工作空間」
- 每個請求應該有自己的會話

SessionLocal 不是會話本身，而是創建會話的工廠函數
"""

# 創建會話工廠
SessionLocal = sessionmaker(
    autocommit=False,  # ← 不自動提交
    autoflush=False,   # ← 不自動刷新
    bind=engine        # ← 綁定到哪個引擎
)

"""
❓ 參數詳解：

1️⃣ autocommit=False
   - False（推薦）：手動控制事務，需要調用 db.commit()
   - True：每個操作自動提交，無法回滾
   
   為什麼用 False？
   - 更安全：可以在發生錯誤時回滾
   - 更靈活：可以將多個操作組成一個事務
   
   範例：
   ```python
   db = SessionLocal()
   try:
       db.add(user1)
       db.add(user2)
       db.commit()  # 兩個操作一起提交
   except:
       db.rollback()  # 發生錯誤，全部回滾
   ```

2️⃣ autoflush=False
   - False（推薦）：手動控制何時將更改發送到資料庫
   - True：每次查詢前自動發送更改
   
   為什麼用 False？
   - 更好的性能：減少不必要的資料庫操作
   - 更可預測：明確知道何時與資料庫通訊
   
   Flush vs Commit 的區別：
   - Flush：將更改發送到資料庫，但不提交事務
   - Commit：提交事務，永久保存更改

3️⃣ bind=engine
   - 將會話綁定到特定的引擎
   - 告訴會話使用哪個資料庫
"""

# ============================================================
# 組件 3️⃣：Base（基礎類）
# ============================================================

"""
🏛️ 比喻：Base 就像是「建築藍圖的基礎」

作用：
- 所有資料庫模型的父類
- 提供 ORM 功能（物件關聯映射）
- 管理表的元數據（metadata）

所有的表模型都要繼承 Base
"""

# 創建基礎類
Base = declarative_base()

"""
❓ 什麼是 declarative_base？

Declarative（聲明式）：
- 通過類聲明來定義資料庫表
- 不需要手動寫 CREATE TABLE SQL 語句
- SQLAlchemy 自動將類轉換為資料庫表

範例：
"""

# 定義一個用戶模型
class User(Base):
    """繼承 Base 的模型類"""
    __tablename__ = "users"  # 表名
    
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True)
    email = Column(String(100))

# Base 會自動處理：
# - 追蹤所有模型
# - 生成 CREATE TABLE 語句
# - 管理表之間的關係

"""
Base.metadata 是什麼？

metadata（元數據）：
- 保存所有表的定義資訊
- 用於創建、刪除表
"""

# 創建所有表
Base.metadata.create_all(bind=engine)
# 這會執行：CREATE TABLE users (id INTEGER PRIMARY KEY, username VARCHAR(50), ...)

# 刪除所有表
# Base.metadata.drop_all(bind=engine)
# 這會執行：DROP TABLE users, products, orders, ...


# ============================================================
# 三者的關係和完整工作流程
# ============================================================

"""
🔄 完整工作流程：

┌─────────────┐
│   Engine    │ ← 管理資料庫連接
└──────┬──────┘
       │ bind
       ▼
┌─────────────┐
│ SessionLocal│ ← 創建會話的工廠
└──────┬──────┘
       │ create session
       ▼
┌─────────────┐
│   Session   │ ← 與資料庫互動
└──────┬──────┘
       │ query/add/commit
       ▼
┌─────────────┐
│   Models    │ ← 繼承自 Base
│  (User, etc)│
└─────────────┘

1. Engine：負責連接資料庫
2. SessionLocal：使用 Engine 創建 Session
3. Session：使用 Base 定義的模型操作資料庫
"""

# ============================================================
# 實際使用範例
# ============================================================

def demonstrate_usage():
    """演示如何使用這三個組件"""
    
    # 1️⃣ 使用 Base 定義模型
    class Product(Base):
        __tablename__ = "products"
        id = Column(Integer, primary_key=True)
        name = Column(String(100))
        price = Column(Integer)
    
    # 2️⃣ 使用 Engine 創建表
    Base.metadata.create_all(bind=engine)
    
    # 3️⃣ 使用 SessionLocal 創建會話
    db = SessionLocal()
    
    try:
        # 4️⃣ 使用 Session 操作資料庫
        
        # 創建新產品
        new_product = Product(name="iPhone 15", price=999)
        db.add(new_product)
        db.commit()  # 因為 autocommit=False，需要手動提交
        
        # 查詢產品
        products = db.query(Product).all()
        print(f"找到 {len(products)} 個產品")
        
        # 更新產品
        product = db.query(Product).filter(Product.id == 1).first()
        if product:
            product.price = 899
            db.commit()
        
        # 刪除產品
        db.query(Product).filter(Product.id == 1).delete()
        db.commit()
        
    except Exception as e:
        db.rollback()  # 發生錯誤，回滾所有更改
        print(f"錯誤：{e}")
    finally:
        db.close()  # ⚠️ 非常重要：關閉會話


# ============================================================
# FastAPI 中的依賴注入模式
# ============================================================

"""
在 FastAPI 中，我們使用依賴注入自動管理會話生命週期：
"""

def get_db():
    """
    依賴函數：自動創建和關閉會話
    
    好處：
    - 自動創建會話
    - 自動關閉會話（即使發生異常）
    - 每個請求都有獨立的會話
    """
    db = SessionLocal()  # 使用工廠創建會話
    try:
        yield db  # 提供會話給路由函數
    finally:
        db.close()  # 請求結束後自動關閉

# 在路由中使用：
# @app.get("/users/")
# async def get_users(db: Session = Depends(get_db)):
#     users = db.query(User).all()
#     return users


# ============================================================
# 常見錯誤和解決方案
# ============================================================

"""
❌ 錯誤 1：忘記 bind=engine

SessionLocal = sessionmaker(autocommit=False, autoflush=False)
# ❌ 沒有 bind，SessionLocal 不知道連接哪個資料庫

正確：
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
# ✅ 綁定到 engine


❌ 錯誤 2：忘記 db.commit()

db.add(user)
# ❌ 沒有 commit，更改不會保存

正確：
db.add(user)
db.commit()
# ✅ 提交事務


❌ 錯誤 3：忘記 db.close()

db = SessionLocal()
db.query(User).all()
# ❌ 沒有關閉會話，可能導致連接洩漏

正確：
db = SessionLocal()
try:
    db.query(User).all()
finally:
    db.close()
# ✅ 確保會話關閉

或者使用上下文管理器：
with SessionLocal() as db:
    db.query(User).all()
# ✅ 自動關閉


❌ 錯誤 4：模型沒有繼承 Base

class User:  # ❌ 沒有繼承 Base
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)

正確：
class User(Base):  # ✅ 繼承 Base
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)


❌ 錯誤 5：在創建模型前調用 create_all

Base.metadata.create_all(bind=engine)  # ❌ 此時還沒有定義模型

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)

正確：
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)

Base.metadata.create_all(bind=engine)  # ✅ 在定義模型後調用
"""


# ============================================================
# 進階：不同資料庫的配置
# ============================================================

"""
🗄️ SQLite（開發環境）
"""
sqlite_config = {
    "url": "sqlite:///./dev.db",
    "connect_args": {"check_same_thread": False},
    "echo": True  # 開發時開啟
}

"""
🐘 PostgreSQL（生產環境推薦）
"""
postgresql_config = {
    "url": "postgresql://user:password@localhost:5432/dbname",
    "pool_size": 10,  # 連接池大小
    "max_overflow": 20,  # 額外連接數
    "pool_pre_ping": True,  # 檢查連接有效性
    "echo": False  # 生產環境關閉
}

"""
🐬 MySQL
"""
mysql_config = {
    "url": "mysql+pymysql://user:password@localhost:3306/dbname",
    "pool_size": 10,
    "pool_recycle": 3600,  # 每小時回收連接
    "echo": False
}


# ============================================================
# 總結
# ============================================================

"""
📚 三大組件總結：

1️⃣ Engine（引擎）
   作用：管理資料庫連接
   創建：create_engine(DATABASE_URL, ...)
   參數：connect_args, echo, pool_size
   
2️⃣ SessionLocal（會話工廠）
   作用：創建資料庫會話
   創建：sessionmaker(bind=engine, ...)
   參數：autocommit, autoflush, bind
   
3️⃣ Base（基礎類）
   作用：所有模型的父類
   創建：declarative_base()
   用法：所有模型繼承它

🎯 最佳實踐：

1. 在應用啟動時創建 engine、SessionLocal、Base
2. 使用依賴注入管理會話生命週期
3. 始終在 finally 塊中關閉會話
4. 開發環境用 SQLite，生產環境用 PostgreSQL
5. autocommit=False 讓事務更可控
6. 使用 echo=True 學習 SQL（生產環境關閉）

🔗 工作流程記憶口訣：

Engine 連接資料庫 → 
SessionLocal 創建會話 → 
Base 定義模型 → 
Session 操作資料 → 
Commit 提交事務 → 
Close 關閉會話

理解這三個組件，你就掌握了 SQLAlchemy 的核心！
"""

if __name__ == "__main__":
    print("SQLAlchemy 核心三大組件詳解")
    print("\n1. Engine：資料庫連接管理者")
    print("2. SessionLocal：會話工廠")
    print("3. Base：模型基礎類")
    print("\n查看代碼中的詳細說明！")
