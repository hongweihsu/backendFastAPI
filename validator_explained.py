"""
深入理解：Pydantic 驗證器的裝飾器與方法

這個文件詳細解釋：
1. @classmethod 是什麼？
2. cls 參數的作用
3. 為什麼 model_post_init 不需要裝飾器
4. __context 參數的用途
"""

from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional
from fastapi import FastAPI

app = FastAPI(title="驗證器深入解析")


# ============================================================
# 1. @classmethod 基礎概念
# ============================================================

class PythonClassMethodDemo:
    """
    Python @classmethod 基礎示範
    
    在理解 Pydantic 之前，先理解 Python 的 @classmethod
    """
    
    name = "示範類別"
    
    # 普通實例方法
    def instance_method(self):
        """
        普通方法：第一個參數是 self（實例本身）
        必須通過實例調用：obj.instance_method()
        """
        return f"我是實例方法，可以訪問實例：{self}"
    
    # 類方法
    @classmethod
    def class_method(cls):
        """
        類方法：第一個參數是 cls（類本身）
        可以通過類或實例調用：Class.class_method() 或 obj.class_method()
        """
        return f"我是類方法，可以訪問類：{cls.name}"
    
    # 靜態方法
    @staticmethod
    def static_method():
        """
        靜態方法：沒有特殊的第一個參數
        可以通過類或實例調用，但無法訪問 self 或 cls
        """
        return "我是靜態方法，不能訪問類或實例"


@app.get("/python-classmethod-demo")
async def python_classmethod_demo():
    """
    演示 Python 的三種方法類型
    """
    obj = PythonClassMethodDemo()
    
    return {
        "普通方法 (instance method)": {
            "調用方式": "obj.instance_method()",
            "第一個參數": "self (實例)",
            "結果": obj.instance_method()
        },
        "類方法 (class method)": {
            "調用方式": "Class.class_method() 或 obj.class_method()",
            "第一個參數": "cls (類)",
            "裝飾器": "@classmethod",
            "結果": PythonClassMethodDemo.class_method()
        },
        "靜態方法 (static method)": {
            "調用方式": "Class.static_method() 或 obj.static_method()",
            "第一個參數": "無",
            "裝飾器": "@staticmethod",
            "結果": PythonClassMethodDemo.static_method()
        }
    }


# ============================================================
# 2. Pydantic 為什麼要用 @classmethod？
# ============================================================

@app.get("/why-classmethod-in-pydantic")
async def why_classmethod_in_pydantic():
    """
    解釋為什麼 Pydantic 驗證器需要 @classmethod
    """
    return {
        "問題": "為什麼 @field_validator 需要 @classmethod？",
        
        "答案": {
            "驗證時機": "欄位驗證發生在實例創建『之前』",
            "沒有實例": "此時還沒有 self（實例還不存在）",
            "需要類信息": "但需要訪問類的資訊（如其他欄位定義）",
            "所以用 cls": "cls 代表類本身，不是實例"
        },
        
        "執行流程": {
            "1": "用戶發送資料：{'username': 'john123'}",
            "2": "Pydantic 開始驗證（實例還不存在）",
            "3": "調用 @field_validator（用 cls，不是 self）",
            "4": "驗證通過後，才創建實例",
            "5": "實例創建後，調用 model_post_init（用 self）"
        },
        
        "類比": {
            "工廠比喻": "cls 是工廠（可以製造產品），self 是產品",
            "驗證器": "在工廠階段檢查原料（用 cls）",
            "model_post_init": "產品製造完成後的最後檢查（用 self）"
        }
    }


# ============================================================
# 3. cls 參數詳解
# ============================================================

class UserWithValidation(BaseModel):
    """演示 cls 參數的用途"""
    username: str = Field(..., min_length=3)
    email: str
    age: int
    
    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        """
        cls 參數詳解
        
        cls = UserWithValidation 這個類本身
        v = 要驗證的值（username 的值）
        """
        print(f"cls 是什麼？ {cls}")  # <class 'UserWithValidation'>
        print(f"v 是什麼？ {v}")      # 用戶輸入的 username 值
        
        # cls 可以訪問類的屬性和方法
        print(f"類名：{cls.__name__}")  # UserWithValidation
        
        # 驗證邏輯
        if not v.isalnum():
            raise ValueError('用戶名只能包含字母和數字')
        
        return v


@app.post("/users/with-cls-demo")
async def create_user_with_cls_demo(user: UserWithValidation):
    """
    測試 cls 參數
    
    在終端可以看到 print 輸出，理解 cls 的作用
    """
    return {
        "message": "用戶創建成功",
        "user": user,
        "說明": "查看終端輸出，看 cls 和 v 分別是什麼"
    }


# ============================================================
# 4. @field_validator vs model_post_init 的差異
# ============================================================

class PasswordValidationDemo(BaseModel):
    """
    演示兩種驗證方式的差異
    """
    username: str
    password: str
    password_confirm: str
    email: str
    
    @field_validator('password')
    @classmethod
    def validate_password_strength(cls, v):
        """
        @field_validator：驗證單個欄位
        
        特點：
        1. 需要 @classmethod 裝飾器
        2. 參數是 cls（類）和 v（欄位值）
        3. 只能訪問當前欄位的值
        4. 在實例創建之前執行
        5. 不能訪問其他欄位的值
        """
        if len(v) < 8:
            raise ValueError('密碼至少 8 個字符')
        if not any(char.isdigit() for char in v):
            raise ValueError('密碼必須包含數字')
        
        # ❌ 不能這樣做：無法訪問其他欄位
        # if v != cls.password_confirm:  # 這時 password_confirm 還不存在
        
        return v
    
    def model_post_init(self, __context):
        """
        model_post_init：實例創建後的驗證
        
        特點：
        1. 不需要裝飾器（Pydantic 自動識別）
        2. 參數是 self（實例）和 __context
        3. 可以訪問所有欄位的值
        4. 在實例創建之後執行
        5. 可以比較多個欄位
        """
        # ✅ 可以訪問所有欄位
        if self.password != self.password_confirm:
            raise ValueError('兩次密碼輸入不一致')
        
        # ✅ 可以訪問任何欄位
        if self.username in self.password:
            raise ValueError('密碼不能包含用戶名')


@app.post("/demo/validation-types")
async def demo_validation_types(user: PasswordValidationDemo):
    """
    測試兩種驗證方式
    
    試試看：
    1. password 太短 → @field_validator 攔截
    2. password 沒有數字 → @field_validator 攔截
    3. 兩次密碼不一致 → model_post_init 攔截
    4. 密碼包含用戶名 → model_post_init 攔截
    """
    return {
        "message": "驗證通過",
        "user": user
    }


# ============================================================
# 5. __context 參數的用途
# ============================================================

class ContextDemo(BaseModel):
    """演示 __context 參數"""
    name: str
    value: int
    
    def model_post_init(self, __context):
        """
        __context 參數的用途
        
        __context 包含驗證上下文資訊，但在大多數情況下用不到
        """
        print(f"__context 的值：{__context}")
        
        # 大多數情況下 __context 是 None
        # 只有在特殊情況下（如自定義驗證上下文）才會有值
        
        # 這就是為什麼你看到它「沒用到」
        # 但 Pydantic 要求這個參數必須存在


@app.post("/demo/context")
async def demo_context(data: ContextDemo):
    """
    測試 __context 參數
    
    查看終端輸出，看 __context 的實際值
    """
    return {"message": "查看終端，看 __context 是什麼"}


# ============================================================
# 6. 完整對比總結
# ============================================================

@app.get("/validation-comparison")
async def validation_comparison():
    """
    完整對比：三種驗證方法
    """
    return {
        "@field_validator (欄位驗證器)": {
            "裝飾器": "@field_validator('欄位名') + @classmethod",
            "參數": "cls, v",
            "cls 含義": "類本身（不是實例）",
            "v 含義": "要驗證的欄位值",
            "執行時機": "實例創建之前",
            "能訪問": "只能訪問當前欄位",
            "用途": "驗證單個欄位的格式/值",
            "範例": "驗證密碼強度、郵件格式"
        },
        
        "model_post_init (模型初始化後)": {
            "裝飾器": "不需要（Pydantic 自動識別）",
            "參數": "self, __context",
            "self 含義": "實例本身（已創建）",
            "__context 含義": "驗證上下文（通常是 None）",
            "執行時機": "實例創建之後",
            "能訪問": "所有欄位",
            "用途": "跨欄位驗證、比較多個欄位",
            "範例": "檢查兩次密碼是否一致"
        },
        
        "@model_validator (模型驗證器)": {
            "裝飾器": "@model_validator(mode='after')",
            "參數": "self (mode='after') 或 cls (mode='before')",
            "執行時機": "可選 before 或 after",
            "能訪問": "所有欄位（mode='after'）",
            "用途": "複雜的跨欄位驗證",
            "與 model_post_init 區別": "更靈活，可以選擇執行時機"
        }
    }


# ============================================================
# 7. 實戰示範：三種驗證方法的配合使用
# ============================================================

class CompleteValidationExample(BaseModel):
    """完整示範：三種驗證方法配合使用"""
    
    username: str = Field(..., min_length=3)
    email: str
    password: str = Field(..., min_length=8)
    password_confirm: str
    age: int
    
    # 方法 1：單欄位驗證
    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        """
        用途：驗證用戶名格式
        時機：username 欄位被賦值時
        """
        if not v.isalnum():
            raise ValueError('用戶名只能包含字母和數字')
        return v
    
    # 方法 1：另一個單欄位驗證
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        """
        用途：驗證密碼強度
        時機：password 欄位被賦值時
        """
        if not any(char.isdigit() for char in v):
            raise ValueError('密碼必須包含數字')
        return v
    
    # 方法 2：模型初始化後驗證（常用）
    def model_post_init(self, __context):
        """
        用途：跨欄位驗證
        時機：所有欄位都賦值完成後
        """
        # 檢查兩次密碼
        if self.password != self.password_confirm:
            raise ValueError('兩次密碼不一致')
        
        # 檢查密碼不能包含用戶名
        if self.username.lower() in self.password.lower():
            raise ValueError('密碼不能包含用戶名')


@app.post("/complete-validation")
async def complete_validation_example(user: CompleteValidationExample):
    """
    測試完整的驗證流程
    
    執行順序：
    1. @field_validator('username') - 驗證用戶名格式
    2. @field_validator('password') - 驗證密碼強度
    3. model_post_init - 驗證兩次密碼是否一致
    
    試試看：
    1. username 有特殊字符 → 第 1 步攔截
    2. password 沒數字 → 第 2 步攔截
    3. 兩次密碼不一致 → 第 3 步攔截
    """
    return {
        "message": "所有驗證通過！",
        "user": user
    }


# ============================================================
# 總結
# ============================================================

@app.get("/")
async def summary():
    """
    總結：驗證器的裝飾器與參數
    """
    return {
        "問題 1: @classmethod 是什麼？": {
            "答案": "Python 的類方法裝飾器",
            "作用": "讓方法接收類（cls）而不是實例（self）",
            "為什麼需要": "因為驗證發生在實例創建之前，還沒有 self"
        },
        
        "問題 2: cls 是什麼？": {
            "答案": "cls 代表類本身",
            "類比": "cls = 工廠，self = 產品",
            "在 Pydantic 中": "cls 就是你的 Model 類，如 UserModel"
        },
        
        "問題 3: 為什麼 model_post_init 不需要裝飾器？": {
            "答案": "Pydantic 自動識別這個特殊方法名",
            "時機": "在實例創建『之後』調用",
            "參數": "self（實例已存在）+ __context",
            "用途": "可以訪問所有欄位，做跨欄位驗證"
        },
        
        "問題 4: __context 沒用到？": {
            "答案": "大多數情況下確實用不到",
            "實際值": "通常是 None",
            "為什麼存在": "Pydantic 的方法簽名要求",
            "可以省略嗎": "不能，必須寫上（但可以用 _ 代替）",
            "正確寫法": "def model_post_init(self, __context): ..."
        },
        
        "最佳實踐": {
            "單欄位驗證": "用 @field_validator + @classmethod",
            "跨欄位驗證": "用 model_post_init",
            "複雜驗證": "用 @model_validator",
            "參數命名": "cls 代表類，v 代表值，self 代表實例"
        },
        
        "記憶口訣": {
            "field_validator": "欄位驗證用 cls，還沒 self 要記住",
            "model_post_init": "實例完成用 self，__context 帶著別忘記"
        }
    }


"""
🚀 運行這個示範：

uvicorn validator_explained:app --reload --port 8082

然後訪問：
- http://127.0.0.1:8082/docs
- 測試每個 endpoint，理解驗證器的工作原理

📚 關鍵理解：

1. @classmethod 是 Python 的類方法裝飾器
2. cls = 類本身，在實例創建前就存在
3. self = 實例，只在創建後存在
4. @field_validator 在創建前執行（用 cls）
5. model_post_init 在創建後執行（用 self）
6. __context 通常用不到，但必須寫上

💡 何時用哪個？

- 驗證單個欄位格式 → @field_validator
- 比較兩個欄位 → model_post_init
- 複雜的業務邏輯 → @model_validator
"""
