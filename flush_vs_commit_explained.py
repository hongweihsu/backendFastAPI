"""
Flush vs Commit 詳解

這是 SQLAlchemy 中最容易混淆的概念之一！
讓我們用銀行轉帳的比喻來理解。

核心問題：Flush 和 Commit 到底有什麼區別？
"""

from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 設置資料庫
engine = create_engine("sqlite:///./flush_demo.db", echo=True)
Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)


class Account(Base):
    """銀行帳戶模型"""
    __tablename__ = "accounts"
    
    id = Column(Integer, primary_key=True)
    name = Column(String)
    balance = Column(Float)


Base.metadata.create_all(bind=engine)


# ============================================================
# 比喻：銀行轉帳流程
# ============================================================

"""
🏦 銀行轉帳比喻：

假設你要轉帳 1000 元給朋友：

1️⃣ 你填寫轉帳單（在 Python 中創建物件）
   account.balance -= 1000
   
2️⃣ Flush = 銀行櫃員檢查並準備轉帳單
   - 檢查餘額是否足夠
   - 計算手續費
   - 準備 SQL 語句
   - 但還沒有真正轉帳！
   
3️⃣ Commit = 銀行正式執行轉帳
   - 真正扣款
   - 永久記錄
   - 無法撤銷
   
如果在 Flush 後、Commit 前發現錯誤：
- 可以 Rollback（取消轉帳單）
- 錢還在你的帳戶裡
"""


# ============================================================
# 實際範例 1️⃣：Flush vs Commit 的區別
# ============================================================

def example_1_flush_vs_commit():
    """
    範例 1：理解 Flush 和 Commit 的區別
    """
    print("\n" + "="*60)
    print("範例 1：Flush vs Commit")
    print("="*60)
    
    db = SessionLocal()
    
    try:
        # 創建新帳戶
        account = Account(name="Alice", balance=1000.0)
        db.add(account)
        
        print("\n1️⃣ 創建帳戶物件（在 Python 記憶體中）")
        print(f"   account.id = {account.id}")  # None（還沒有 ID）
        print(f"   account.balance = {account.balance}")
        
        # Flush：發送到資料庫，但不提交
        print("\n2️⃣ 執行 Flush...")
        db.flush()
        
        print(f"   Flush 後 account.id = {account.id}")  # 有 ID 了！
        print(f"   account.balance = {account.balance}")
        print("   ✅ SQL 已發送到資料庫")
        print("   ⚠️ 但事務還沒提交（可以回滾）")
        
        # 在另一個會話中查詢（模擬其他用戶）
        print("\n3️⃣ 在另一個會話中查詢...")
        db2 = SessionLocal()
        other_account = db2.query(Account).filter(Account.name == "Alice").first()
        print(f"   其他會話看到的帳戶：{other_account}")
        print("   ❌ 看不到！因為還沒 Commit")
        db2.close()
        
        # Commit：提交事務
        print("\n4️⃣ 執行 Commit...")
        db.commit()
        print("   ✅ 事務已提交，永久保存")
        
        # 再次在另一個會話中查詢
        print("\n5️⃣ Commit 後，在另一個會話中查詢...")
        db3 = SessionLocal()
        other_account = db3.query(Account).filter(Account.name == "Alice").first()
        if other_account:
            print(f"   ✅ 其他會話看到了：{other_account.name}, 餘額：{other_account.balance}")
        db3.close()
        
    except Exception as e:
        db.rollback()
        print(f"錯誤：{e}")
    finally:
        db.close()


# ============================================================
# 實際範例 2️⃣：為什麼需要 Flush？
# ============================================================

def example_2_why_flush():
    """
    範例 2：為什麼需要 Flush？
    
    場景：創建訂單時，需要先獲取訂單 ID，才能創建訂單項目
    """
    print("\n" + "="*60)
    print("範例 2：為什麼需要 Flush？")
    print("="*60)
    
    # 定義訂單模型
    class Order(Base):
        __tablename__ = "orders"
        id = Column(Integer, primary_key=True)
        customer = Column(String)
        total = Column(Float)
    
    class OrderItem(Base):
        __tablename__ = "order_items"
        id = Column(Integer, primary_key=True)
        order_id = Column(Integer)  # 外鍵
        product = Column(String)
        price = Column(Float)
    
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # 創建訂單
        order = Order(customer="Bob", total=0)
        db.add(order)
        
        print("\n1️⃣ 創建訂單物件")
        print(f"   order.id = {order.id}")  # None
        
        # ❌ 問題：我們需要 order.id 來創建訂單項目！
        # order_item = OrderItem(order_id=order.id, ...)  # order.id 是 None！
        
        # ✅ 解決：使用 Flush 獲取 ID
        print("\n2️⃣ 使用 Flush 獲取訂單 ID")
        db.flush()
        print(f"   Flush 後 order.id = {order.id}")  # 有 ID 了！
        
        # 現在可以創建訂單項目
        print("\n3️⃣ 創建訂單項目")
        order_item1 = OrderItem(order_id=order.id, product="iPhone", price=999)
        order_item2 = OrderItem(order_id=order.id, product="AirPods", price=199)
        db.add_all([order_item1, order_item2])
        
        # 更新訂單總額
        order.total = 999 + 199
        
        print("\n4️⃣ 提交所有更改")
        db.commit()
        print("   ✅ 訂單和訂單項目都已保存")
        
    except Exception as e:
        db.rollback()
        print(f"錯誤：{e}")
    finally:
        db.close()


# ============================================================
# 實際範例 3️⃣：Flush 和 Rollback
# ============================================================

def example_3_flush_and_rollback():
    """
    範例 3：Flush 後仍然可以 Rollback
    
    這就是 Flush vs Commit 的關鍵區別！
    """
    print("\n" + "="*60)
    print("範例 3：Flush 後可以 Rollback")
    print("="*60)
    
    db = SessionLocal()
    
    try:
        # 創建帳戶
        account = Account(name="Charlie", balance=5000.0)
        db.add(account)
        db.flush()
        
        print(f"\n1️⃣ Flush 後，帳戶 ID：{account.id}")
        print(f"   餘額：{account.balance}")
        
        # 模擬轉帳
        print("\n2️⃣ 轉帳 6000 元...")
        account.balance -= 6000
        db.flush()
        
        # 檢查餘額
        print(f"   Flush 後餘額：{account.balance}")
        
        # 發現錯誤！餘額不足
        if account.balance < 0:
            print("\n3️⃣ ❌ 發現錯誤：餘額不足！")
            print("   執行 Rollback...")
            db.rollback()
            print("   ✅ 已回滾所有更改")
            
            # 重新查詢
            db.close()
            db = SessionLocal()
            account = db.query(Account).filter(Account.name == "Charlie").first()
            if account is None:
                print(f"   帳戶不存在（因為 Rollback 了）")
            else:
                print(f"   帳戶餘額已恢復：{account.balance}")
        
        """
        💡 關鍵理解：
        
        Flush 後：
        - SQL 已發送到資料庫
        - 資料庫已執行 SQL（但在臨時空間）
        - 其他會話看不到（因為事務未提交）
        - 可以 Rollback（撤銷所有更改）
        
        Commit 後：
        - 事務永久提交
        - 其他會話可見
        - 無法 Rollback
        """
        
    except Exception as e:
        db.rollback()
        print(f"錯誤：{e}")
    finally:
        db.close()


# ============================================================
# 完整對比表
# ============================================================

def comparison_table():
    """
    Flush vs Commit 完整對比
    """
    print("\n" + "="*60)
    print("Flush vs Commit 完整對比")
    print("="*60)
    
    comparison = """
    
    ┌─────────────────┬────────────────────┬────────────────────┐
    │   特性          │      Flush         │      Commit        │
    ├─────────────────┼────────────────────┼────────────────────┤
    │ SQL 發送        │ ✅ 是              │ ✅ 是              │
    │ 資料庫執行      │ ✅ 是（臨時）      │ ✅ 是（永久）      │
    │ 獲取自動生成的ID│ ✅ 可以            │ ✅ 可以            │
    │ 其他會話可見    │ ❌ 否              │ ✅ 是              │
    │ 可以 Rollback   │ ✅ 可以            │ ❌ 不可以          │
    │ 永久保存        │ ❌ 否              │ ✅ 是              │
    │ 何時使用        │ 需要 ID 或驗證    │ 確定要保存         │
    └─────────────────┴────────────────────┴────────────────────┘
    
    📝 使用場景：
    
    🔹 使用 Flush 的時機：
       1. 需要獲取自動生成的 ID（如訂單 ID）
       2. 需要資料庫驗證約束（如唯一性）
       3. 需要在 Commit 前檢查資料
       4. 創建有依賴關係的多個物件
    
    🔹 使用 Commit 的時機：
       1. 確定要永久保存更改
       2. 完成所有相關操作
       3. 不需要回滾的情況
       4. 操作完成，準備釋放鎖
    
    💡 記憶技巧：
    
    Flush = 「預覽」
    - 就像在 Word 裡按「預覽列印」
    - 可以看到結果，但還沒有真正列印
    - 可以取消
    
    Commit = 「確定」
    - 就像按「確定列印」
    - 真正列印出來
    - 無法撤銷
    """
    
    print(comparison)


# ============================================================
# 實際範例 4️⃣：autoflush 的影響
# ============================================================

def example_4_autoflush():
    """
    範例 4：autoflush 參數的影響
    
    回顧：SessionLocal = sessionmaker(autoflush=False, ...)
    """
    print("\n" + "="*60)
    print("範例 4：autoflush 的影響")
    print("="*60)
    
    # 創建兩個會話工廠
    SessionWithAutoflush = sessionmaker(bind=engine, autoflush=True)
    SessionNoAutoflush = sessionmaker(bind=engine, autoflush=False)
    
    print("\n🔸 場景 1：autoflush=True")
    print("-" * 60)
    db1 = SessionWithAutoflush()
    try:
        account = Account(name="David", balance=1000)
        db1.add(account)
        
        print("   添加帳戶（還沒 flush/commit）")
        print(f"   account.id = {account.id}")  # None
        
        # 執行查詢 - autoflush=True 會自動 flush
        print("   執行查詢...")
        count = db1.query(Account).filter(Account.name == "David").count()
        print(f"   查詢結果：{count}")
        print(f"   account.id = {account.id}")  # 自動獲得 ID！
        print("   ✅ autoflush=True 在查詢前自動執行了 flush")
        
        db1.rollback()  # 清理
    finally:
        db1.close()
    
    print("\n🔸 場景 2：autoflush=False")
    print("-" * 60)
    db2 = SessionNoAutoflush()
    try:
        account = Account(name="Eve", balance=2000)
        db2.add(account)
        
        print("   添加帳戶（還沒 flush/commit）")
        print(f"   account.id = {account.id}")  # None
        
        # 執行查詢 - autoflush=False 不會自動 flush
        print("   執行查詢...")
        count = db2.query(Account).filter(Account.name == "Eve").count()
        print(f"   查詢結果：{count}")  # 0
        print(f"   account.id = {account.id}")  # 仍然是 None！
        print("   ❌ autoflush=False 不會自動 flush")
        print("   📝 需要手動 db.flush() 才能獲取 ID")
        
        db2.rollback()  # 清理
    finally:
        db2.close()
    
    print("\n💡 為什麼推薦 autoflush=False？")
    print("   1. 更好的性能（減少不必要的資料庫操作）")
    print("   2. 更可預測（明確知道何時與資料庫通訊）")
    print("   3. 更好的控制（手動決定 flush 時機）")


# ============================================================
# 完整工作流程示範
# ============================================================

def example_5_complete_workflow():
    """
    範例 5：完整的工作流程（創建訂單）
    
    展示 Flush 在實際應用中的使用
    """
    print("\n" + "="*60)
    print("範例 5：完整的訂單創建流程")
    print("="*60)
    
    # 定義完整的模型
    class Customer(Base):
        __tablename__ = "customers"
        id = Column(Integer, primary_key=True)
        name = Column(String)
        email = Column(String, unique=True)
    
    class Product(Base):
        __tablename__ = "products"
        id = Column(Integer, primary_key=True)
        name = Column(String)
        price = Column(Float)
        stock = Column(Integer)
    
    class CompleteOrder(Base):
        __tablename__ = "complete_orders"
        id = Column(Integer, primary_key=True)
        customer_id = Column(Integer)
        total = Column(Float)
        status = Column(String)
    
    class CompleteOrderItem(Base):
        __tablename__ = "complete_order_items"
        id = Column(Integer, primary_key=True)
        order_id = Column(Integer)
        product_id = Column(Integer)
        quantity = Column(Integer)
        price = Column(Float)
    
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        print("\n📋 訂單創建流程：")
        
        # 1. 創建訂單
        print("\n1️⃣ 創建訂單物件")
        order = CompleteOrder(customer_id=1, total=0, status="pending")
        db.add(order)
        print(f"   order.id = {order.id}")  # None
        
        # 2. Flush 獲取訂單 ID
        print("\n2️⃣ Flush 獲取訂單 ID")
        db.flush()
        print(f"   ✅ order.id = {order.id}")  # 有 ID 了
        print(f"   ⚠️  但還沒 Commit（可以回滾）")
        
        # 3. 創建訂單項目（需要 order.id）
        print("\n3️⃣ 創建訂單項目")
        items = [
            CompleteOrderItem(order_id=order.id, product_id=1, quantity=2, price=999),
            CompleteOrderItem(order_id=order.id, product_id=2, quantity=1, price=299),
        ]
        db.add_all(items)
        db.flush()  # 再次 flush
        print(f"   ✅ 創建了 {len(items)} 個訂單項目")
        
        # 4. 計算總額
        print("\n4️⃣ 計算訂單總額")
        total = sum(item.quantity * item.price for item in items)
        order.total = total
        print(f"   訂單總額：${total}")
        
        # 5. 驗證庫存（模擬）
        print("\n5️⃣ 驗證庫存")
        # 這裡可以查詢產品庫存
        # 如果庫存不足，可以 rollback
        print("   ✅ 庫存充足")
        
        # 6. 最終提交
        print("\n6️⃣ 提交事務")
        db.commit()
        print("   ✅ 訂單創建成功！")
        print(f"   訂單 ID：{order.id}")
        print(f"   訂單總額：${order.total}")
        
        """
        💡 注意這個流程中的關鍵點：
        
        1. 第一次 Flush：獲取訂單 ID
           - 必須先有訂單 ID，才能創建訂單項目
           
        2. 第二次 Flush：保存訂單項目
           - 確保訂單項目已保存，才能計算總額
           
        3. 最終 Commit：永久保存
           - 所有操作都成功後才提交
           - 如果中間任何步驟失敗，可以 Rollback
        
        這就是為什麼我們需要 Flush！
        它讓我們能夠在一個事務中分步驟操作，
        同時保留回滾的能力。
        """
        
    except Exception as e:
        print(f"\n❌ 發生錯誤：{e}")
        print("   執行 Rollback...")
        db.rollback()
        print("   ✅ 所有更改已回滾")
    finally:
        db.close()


# ============================================================
# 總結
# ============================================================

def summary():
    """
    總結：Flush vs Commit
    """
    print("\n" + "="*60)
    print("📚 總結：Flush vs Commit")
    print("="*60)
    
    summary_text = """
    
    🎯 核心理解：
    
    Flush：
    ├─ 將更改發送到資料庫
    ├─ 資料庫執行 SQL（在事務中）
    ├─ 獲取自動生成的值（如 ID）
    ├─ 其他會話看不到
    └─ 可以回滾 ✅
    
    Commit：
    ├─ 提交事務
    ├─ 永久保存更改
    ├─ 其他會話可見
    └─ 無法回滾 ❌
    
    
    📝 實際應用建議：
    
    1. 創建有依賴關係的物件時使用 Flush
       例：訂單 → 訂單項目（需要訂單 ID）
    
    2. 需要資料庫驗證約束時使用 Flush
       例：檢查郵件是否唯一
    
    3. 多步驟操作完成後使用 Commit
       例：創建訂單、扣減庫存、發送郵件 → 全部完成後 Commit
    
    4. 設置 autoflush=False 獲得更好的控制
       手動決定何時 Flush，避免不必要的資料庫操作
    
    
    🔥 記憶口訣：
    
    Flush = 草稿
    - 寫在草稿紙上
    - 可以擦掉重寫
    - 別人看不到
    
    Commit = 正式提交
    - 寫在正式文件上
    - 無法塗改
    - 公開可見
    
    
    ⚠️ 常見錯誤：
    
    1. 忘記 Flush 就使用 ID
       order_item = OrderItem(order_id=order.id)  # order.id 是 None！
       
    2. Flush 後以為已經保存
       db.flush()  # 還沒有永久保存！需要 db.commit()
       
    3. 過度使用 Flush
       每個操作都 flush → 性能下降
       只在需要時 flush（如需要 ID）
    
    
    ✅ 最佳實踐：
    
    db = SessionLocal()
    try:
        # 1. 創建主要物件
        order = Order(...)
        db.add(order)
        db.flush()  # 獲取 ID
        
        # 2. 創建相關物件
        items = [OrderItem(order_id=order.id, ...)]
        db.add_all(items)
        
        # 3. 驗證和計算
        # ... 業務邏輯 ...
        
        # 4. 最終提交
        db.commit()
    except:
        db.rollback()  # 錯誤時回滾
    finally:
        db.close()  # 關閉會話
    """
    
    print(summary_text)


# ============================================================
# 運行所有範例
# ============================================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("🎓 Flush vs Commit 完整教程")
    print("="*60)
    
    # 運行所有範例
    example_1_flush_vs_commit()
    example_2_why_flush()
    example_3_flush_and_rollback()
    comparison_table()
    example_4_autoflush()
    example_5_complete_workflow()
    summary()
    
    print("\n" + "="*60)
    print("✅ 教程完成！")
    print("="*60)
    print("\n現在你應該完全理解 Flush 和 Commit 的區別了！")
    print("記住：Flush = 草稿，Commit = 正式提交")
