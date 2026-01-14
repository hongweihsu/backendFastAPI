"""
深入理解：Enum 與 str 的組合

這個文件詳細解釋 class Category(str, Enum) 的含義和用途
"""

from enum import Enum
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Enum 深入解析")


# ============================================================
# 對比：不繼承 str vs 繼承 str
# ============================================================

# 方式 1: 只繼承 Enum（不推薦用於 FastAPI）
class ColorEnum(Enum):
    """只繼承 Enum"""
    RED = "red"
    GREEN = "green"
    BLUE = "blue"


# 方式 2: 繼承 str 和 Enum（推薦用於 FastAPI）
class ColorStrEnum(str, Enum):
    """繼承 str 和 Enum"""
    RED = "red"
    GREEN = "green"
    BLUE = "blue"


# ============================================================
# 測試：看看兩者的差異
# ============================================================

@app.get("/test/enum-comparison")
async def test_enum_comparison():
    """
    對比兩種 Enum 的行為差異
    """
    # 創建實例
    color1 = ColorEnum.RED
    color2 = ColorStrEnum.RED
    
    return {
        "只繼承 Enum": {
            "值": color1.value,
            "類型": str(type(color1)),
            "是否是字符串": isinstance(color1, str),  # False
            "JSON 序列化": str(color1),  # ColorEnum.RED
            "訪問值需要": ".value"
        },
        "繼承 str + Enum": {
            "值": color2.value,
            "類型": str(type(color2)),
            "是否是字符串": isinstance(color2, str),  # True
            "JSON 序列化": str(color2),  # red
            "可以直接當字符串用": color2 == "red"  # True
        },
        "關鍵差異": {
            "ColorEnum.RED == 'red'": ColorEnum.RED.value == "red",  # 需要 .value
            "ColorStrEnum.RED == 'red'": ColorStrEnum.RED == "red",  # 直接比較
            "為什麼繼承 str": "讓枚舉值本身就是字符串，不需要 .value"
        }
    }


# ============================================================
# 實際應用：FastAPI 中的差異
# ============================================================

class Product1(BaseModel):
    """使用普通 Enum"""
    name: str
    color: ColorEnum  # 只繼承 Enum


class Product2(BaseModel):
    """使用 str Enum（推薦）"""
    name: str
    color: ColorStrEnum  # 繼承 str + Enum


@app.post("/products/normal-enum")
async def create_product_normal_enum(product: Product1):
    """
    使用普通 Enum
    
    發送請求：
    {
        "name": "T恤",
        "color": "red"
    }
    """
    # 需要使用 .value 來獲取字符串
    color_string = product.color.value
    
    return {
        "product": product,
        "color_value": color_string,
        "需要注意": "處理時需要用 .value 來獲取實際的字符串值"
    }


@app.post("/products/str-enum")
async def create_product_str_enum(product: Product2):
    """
    使用 str Enum（推薦）
    
    發送請求：
    {
        "name": "T恤",
        "color": "red"
    }
    """
    # 可以直接當字符串使用！
    color_string = product.color  # 不需要 .value
    
    # 可以直接比較
    if product.color == "red":
        message = "這是紅色產品"
    else:
        message = f"這是 {product.color} 顏色的產品"
    
    return {
        "product": product,
        "color_直接使用": product.color,  # 直接就是 "red"
        "message": message,
        "優點": "可以直接當字符串使用，不需要 .value"
    }


# ============================================================
# 為什麼要繼承 str？
# ============================================================

@app.get("/why-inherit-str")
async def why_inherit_str():
    """
    解釋為什麼要讓 Enum 繼承 str
    
    class Category(str, Enum):
        ^^^ 這裡的 str 是什麼意思？
    """
    return {
        "繼承 str 的含義": {
            "1. 類型身份": "讓枚舉值本身就是字符串類型",
            "2. 直接使用": "不需要 .value 就能獲取字符串值",
            "3. JSON 友好": "序列化時自動是字符串，不是枚舉對象",
            "4. 比較方便": "可以直接和字符串比較：color == 'red'"
        },
        
        "技術原理": {
            "多重繼承": "Python 支持多重繼承",
            "MRO (方法解析順序)": "先查找 str 的方法，再查找 Enum 的方法",
            "類型檢查": "isinstance(ColorStrEnum.RED, str) 返回 True"
        },
        
        "實際效果": {
            "普通 Enum": "ColorEnum.RED 是一個 ColorEnum 對象",
            "str Enum": "ColorStrEnum.RED 既是 ColorStrEnum 對象，也是 str"
        },
        
        "FastAPI 的優勢": {
            "1": "自動 JSON 序列化為字符串",
            "2": "Swagger UI 中顯示為下拉選單",
            "3": "請求驗證自動轉換",
            "4": "響應自動是字符串格式"
        }
    }


# ============================================================
# 其他類型的 Enum 繼承
# ============================================================

class Priority(int, Enum):
    """繼承 int 的枚舉"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4


class Percentage(float, Enum):
    """繼承 float 的枚舉"""
    QUARTER = 0.25
    HALF = 0.5
    THREE_QUARTERS = 0.75
    FULL = 1.0


@app.get("/other-enum-types")
async def other_enum_types():
    """
    其他類型的 Enum 繼承
    
    不只是 str，Enum 可以繼承其他基本類型
    """
    return {
        "str Enum 範例": {
            "定義": "class Color(str, Enum): RED = 'red'",
            "用途": "字符串枚舉，最常用於 FastAPI"
        },
        "int Enum 範例": {
            "定義": "class Priority(int, Enum): HIGH = 3",
            "用途": "數字枚舉，可以做數值比較",
            "示範": {
                "值": Priority.HIGH,
                "可以比較": Priority.HIGH > Priority.LOW,
                "可以運算": Priority.HIGH + 1
            }
        },
        "float Enum 範例": {
            "定義": "class Percentage(float, Enum): HALF = 0.5",
            "用途": "浮點數枚舉",
            "示範": {
                "值": Percentage.HALF,
                "可以運算": Percentage.HALF * 100
            }
        }
    }


# ============================================================
# 實戰示範：訂單狀態管理
# ============================================================

class OrderStatus(str, Enum):
    """訂單狀態（繼承 str）"""
    PENDING = "pending"          # 待處理
    CONFIRMED = "confirmed"      # 已確認
    PROCESSING = "processing"    # 處理中
    SHIPPED = "shipped"          # 已出貨
    DELIVERED = "delivered"      # 已送達
    CANCELLED = "cancelled"      # 已取消


class Order(BaseModel):
    order_id: int
    status: OrderStatus
    customer_name: str


# 模擬訂單資料庫
orders_db = {
    1: Order(order_id=1, status=OrderStatus.PENDING, customer_name="張三")
}


@app.get("/orders/{order_id}")
async def get_order(order_id: int):
    """獲取訂單"""
    if order_id not in orders_db:
        return {"error": "訂單不存在"}
    return orders_db[order_id]


@app.patch("/orders/{order_id}/status")
async def update_order_status(order_id: int, new_status: OrderStatus):
    """
    更新訂單狀態
    
    因為 OrderStatus 繼承了 str，所以：
    1. 可以直接比較：if new_status == "shipped"
    2. JSON 序列化自動是字符串
    3. Swagger UI 自動顯示下拉選單
    
    試試看發送：
    - new_status: "shipped"
    - new_status: "delivered"
    - new_status: "invalid" (會驗證失敗)
    """
    if order_id not in orders_db:
        return {"error": "訂單不存在"}
    
    order = orders_db[order_id]
    old_status = order.status
    
    # 因為繼承了 str，可以直接比較和使用！
    if new_status == OrderStatus.CANCELLED and old_status == OrderStatus.DELIVERED:
        return {"error": "已送達的訂單無法取消"}
    
    # 直接賦值，不需要 .value
    order.status = new_status
    
    return {
        "message": "狀態更新成功",
        "order_id": order_id,
        "old_status": old_status,  # 自動序列化為 "pending"
        "new_status": new_status,  # 自動序列化為新狀態
        "優點": "整個過程不需要使用 .value"
    }


# ============================================================
# 總結
# ============================================================

@app.get("/")
async def summary():
    """
    總結：class Category(str, Enum) 的含義
    """
    return {
        "問題": "class Category(str, Enum) 是什麼意思？",
        
        "答案": {
            "是多重繼承嗎": "是的",
            "繼承順序": "先 str，後 Enum",
            "作用": "讓枚舉值本身就是字符串類型"
        },
        
        "繼承 str 的好處": {
            "1": "不需要 .value 就能獲取字符串值",
            "2": "可以直接和字符串比較",
            "3": "JSON 序列化自動是字符串",
            "4": "isinstance(值, str) 返回 True",
            "5": "FastAPI 處理更方便"
        },
        
        "對比": {
            "不繼承 str": "ColorEnum.RED.value == 'red'",
            "繼承 str": "ColorStrEnum.RED == 'red'"
        },
        
        "最佳實踐": "在 FastAPI 中，Enum 總是應該繼承對應的基本類型（str, int, float）",
        
        "記憶技巧": {
            "想象": "把枚舉值『打扮成』字符串",
            "結果": "它既保留了枚舉的特性（限制值），又擁有字符串的特性（可以直接當字符串用）"
        }
    }


"""
🚀 運行這個示範：

uvicorn enum_explained:app --reload --port 8081

然後訪問：
- http://127.0.0.1:8081/docs
- 測試每個 endpoint，理解差異

📚 核心要點：

class Category(str, Enum):
         ^^^       ^^^^
         |         |
         |         └─ 提供枚舉功能（限制值的範圍）
         └─ 讓值本身就是字符串（不需要 .value）

就像給枚舉穿上了「字符串外衣」！
"""
