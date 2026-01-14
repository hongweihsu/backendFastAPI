"""
深入理解：response_model 和 ** 字典解包

这个文件详细解释：
1. response_model 的作用
2. ** 字典解包运算符
3. model_dump() 方法
4. exclude 参数的用途
"""

from pydantic import BaseModel, Field, EmailStr
from fastapi import FastAPI
from datetime import datetime
from typing import Optional

app = FastAPI(title="response_model 与字典解包详解")


# ============================================================
# 1. ** 字典解包运算符基础
# ============================================================

@app.get("/python-unpacking-basics")
async def python_unpacking_basics():
    """
    Python ** 字典解包基础
    
    ** 是 Python 的字典解包运算符
    """
    # 示例 1：最简单的解包
    user_data = {
        "name": "张三",
        "age": 25,
        "city": "台北"
    }
    
    # 不使用解包（传统方式）
    def create_user_old(name, age, city):
        return f"{name}, {age}岁, 来自{city}"
    
    result_old = create_user_old(
        name=user_data["name"],
        age=user_data["age"],
        city=user_data["city"]
    )
    
    # 使用 ** 解包（简洁方式）
    def create_user_new(name, age, city):
        return f"{name}, {age}岁, 来自{city}"
    
    result_new = create_user_new(**user_data)
    # 等同于：create_user_new(name="张三", age=25, city="台北")
    
    # 示例 2：在字典创建中使用
    base_info = {"name": "李四", "age": 30}
    extra_info = {"city": "台中", "job": "工程师"}
    
    # 合并字典
    complete_info = {**base_info, **extra_info}
    # 等同于：{"name": "李四", "age": 30, "city": "台中", "job": "工程师"}
    
    # 示例 3：添加额外字段
    user = {"username": "john", "email": "john@example.com"}
    user_with_id = {**user, "id": 123, "created_at": "2026-01-05"}
    # 等同于：{"username": "john", "email": "john@example.com", "id": 123, "created_at": "2026-01-05"}
    
    return {
        "** 的作用": "将字典解包为关键字参数",
        
        "示例 1: 函数调用": {
            "字典": user_data,
            "不用 **": result_old,
            "使用 **": result_new,
            "说明": "**user_data 自动展开为 name='张三', age=25, city='台北'"
        },
        
        "示例 2: 合并字典": {
            "字典 1": base_info,
            "字典 2": extra_info,
            "合并结果": complete_info,
            "说明": "{**dict1, **dict2} 合并两个字典"
        },
        
        "示例 3: 添加字段": {
            "原始": user,
            "添加后": user_with_id,
            "说明": "{**原字典, 新字段: 值} 保留原有字段并添加新字段"
        }
    }


# ============================================================
# 2. Pydantic model_dump() 方法
# ============================================================

class SimpleUser(BaseModel):
    username: str
    email: str
    age: int
    is_active: bool = True


@app.post("/demo/model-dump")
async def demo_model_dump(user: SimpleUser):
    """
    演示 model_dump() 方法
    
    model_dump() 将 Pydantic 模型转换为字典
    """
    # 1. 基本用法
    user_dict = user.model_dump()
    
    # 2. 排除某些字段
    user_without_age = user.model_dump(exclude={'age'})
    
    # 3. 只包含某些字段
    user_only_username = user.model_dump(include={'username', 'email'})
    
    # 4. 排除未设置的字段
    user_set_only = user.model_dump(exclude_unset=True)
    
    return {
        "原始模型": user,
        
        "1. model_dump()": {
            "结果": user_dict,
            "类型": str(type(user_dict)),
            "说明": "转换为普通 Python 字典"
        },
        
        "2. model_dump(exclude={'age'})": {
            "结果": user_without_age,
            "说明": "排除 age 字段"
        },
        
        "3. model_dump(include={'username', 'email'})": {
            "结果": user_only_username,
            "说明": "只包含 username 和 email"
        },
        
        "4. model_dump(exclude_unset=True)": {
            "结果": user_set_only,
            "说明": "只包含实际设置的字段（排除默认值）"
        }
    }


# ============================================================
# 3. 完整示例：理解代码逻辑
# ============================================================

class UserIn(BaseModel):
    """用户输入模型（包含密码）"""
    username: str
    email: EmailStr
    full_name: str
    password: str  # ⚠️ 敏感信息


class UserOut(BaseModel):
    """用户输出模型（不包含密码）"""
    username: str
    email: EmailStr
    full_name: str
    created_at: datetime = Field(default_factory=datetime.now)


class UserInDB(UserOut):
    """数据库模型（包含加密密码）"""
    hashed_password: str


fake_db = {}


@app.post("/step-by-step/create-user")
async def create_user_step_by_step(user: UserIn):
    """
    逐步解释代码执行过程
    """
    print("\n" + "="*50)
    print("步骤 1: 接收用户输入")
    print(f"user = {user}")
    print(f"user.password = {user.password}")  # 明文密码
    
    # 步骤 2: 模拟密码加密
    hashed_password = f"hashed_{user.password}"
    print(f"\n步骤 2: 加密密码")
    print(f"hashed_password = {hashed_password}")
    
    # 步骤 3: 将 Pydantic 模型转为字典，排除密码
    print(f"\n步骤 3: user.model_dump(exclude={{'password'}})")
    user_dict = user.model_dump(exclude={'password'})
    print(f"结果 = {user_dict}")
    print("注意：password 字段被排除了")
    
    # 步骤 4: 使用 ** 解包字典创建数据库模型
    print(f"\n步骤 4: UserInDB(**user_dict, hashed_password=hashed_password)")
    print("等同于：")
    print(f"UserInDB(")
    print(f"    username='{user_dict['username']}',")
    print(f"    email='{user_dict['email']}',")
    print(f"    full_name='{user_dict['full_name']}',")
    print(f"    hashed_password='{hashed_password}'")
    print(f")")
    
    user_in_db = UserInDB(
        **user.model_dump(exclude={'password'}),
        hashed_password=hashed_password
    )
    
    print(f"\n最终结果: {user_in_db}")
    print("="*50 + "\n")
    
    return {
        "说明": "查看终端输出，理解代码执行流程",
        "user_in_db": user_in_db
    }


# ============================================================
# 4. 为什么需要 response_model？
# ============================================================

# 场景 1: 没有 response_model（❌ 不安全）
@app.post("/unsafe/create-user")
async def create_user_unsafe(user: UserIn):
    """
    ❌ 危险！没有使用 response_model
    
    问题：会返回包含敏感信息的数据
    """
    hashed_password = f"hashed_{user.password}"
    
    user_in_db = UserInDB(
        **user.model_dump(exclude={'password'}),
        hashed_password=hashed_password
    )
    
    # ❌ 直接返回数据库模型
    # 问题：hashed_password 会暴露在 API 响应中！
    return user_in_db


# 场景 2: 使用 response_model（✅ 安全）
@app.post("/safe/create-user", response_model=UserOut)
async def create_user_safe(user: UserIn):
    """
    ✅ 安全！使用 response_model=UserOut
    
    好处：自动过滤 hashed_password，只返回 UserOut 的字段
    """
    hashed_password = f"hashed_{user.password}"
    
    user_in_db = UserInDB(
        **user.model_dump(exclude={'password'}),
        hashed_password=hashed_password
    )
    
    # 保存到数据库
    fake_db[user.username] = user_in_db
    
    # ✅ 即使返回 user_in_db（包含 hashed_password）
    # FastAPI 会自动过滤，只返回 UserOut 定义的字段
    return user_in_db


@app.get("/compare-responses")
async def compare_responses():
    """
    对比两种方式的响应差异
    """
    return {
        "没有 response_model": {
            "返回内容": {
                "username": "john",
                "email": "john@example.com",
                "full_name": "John Doe",
                "created_at": "2026-01-05T10:00:00",
                "hashed_password": "hashed_MyPassword123"  # ❌ 密码泄露！
            },
            "问题": "hashed_password 暴露在 API 响应中"
        },
        
        "使用 response_model=UserOut": {
            "返回内容": {
                "username": "john",
                "email": "john@example.com",
                "full_name": "John Doe",
                "created_at": "2026-01-05T10:00:00"
                # ✅ hashed_password 被自动过滤
            },
            "好处": "敏感信息自动被过滤，API 更安全"
        }
    }


# ============================================================
# 5. response_model 的其他用途
# ============================================================

class ProductFull(BaseModel):
    """完整的产品模型（包含内部信息）"""
    id: int
    name: str
    price: float
    cost: float  # ⚠️ 内部成本，不应暴露
    margin: float  # ⚠️ 利润率，不应暴露
    stock: int


class ProductPublic(BaseModel):
    """公开的产品模型（只包含公开信息）"""
    id: int
    name: str
    price: float
    stock: int


@app.get("/products/{product_id}", response_model=ProductPublic)
async def get_product(product_id: int):
    """
    使用 response_model 保护商业机密
    
    即使内部使用 ProductFull，API 只返回 ProductPublic 的字段
    """
    # 模拟从数据库获取完整产品信息
    product_full = ProductFull(
        id=product_id,
        name="iPhone 15",
        price=999.99,
        cost=500.00,  # 成本价（机密）
        margin=0.50,  # 50% 利润率（机密）
        stock=100
    )
    
    # ✅ 返回完整模型，但 FastAPI 自动过滤
    # 只返回 ProductPublic 定义的字段
    return product_full


# ============================================================
# 6. 完整代码解析
# ============================================================

@app.get("/code-explanation")
async def code_explanation():
    """
    完整解析这段代码：
    
    user_in_db = UserInDB(
        **user.model_dump(exclude={'password'}),
        hashed_password=hashed_password
    )
    """
    return {
        "代码": "user_in_db = UserInDB(**user.model_dump(exclude={'password'}), hashed_password=hashed_password)",
        
        "逐步分解": {
            "第 1 步": {
                "代码": "user.model_dump(exclude={'password'})",
                "作用": "将 user 模型转为字典，排除 password 字段",
                "结果示例": {
                    "username": "john",
                    "email": "john@example.com",
                    "full_name": "John Doe"
                }
            },
            
            "第 2 步": {
                "代码": "**user.model_dump(...)",
                "作用": "将字典解包为关键字参数",
                "等同于": "username='john', email='john@example.com', full_name='John Doe'"
            },
            
            "第 3 步": {
                "代码": "hashed_password=hashed_password",
                "作用": "添加额外的 hashed_password 参数"
            },
            
            "第 4 步": {
                "代码": "UserInDB(...所有参数...)",
                "作用": "创建 UserInDB 实例",
                "完整展开": """
UserInDB(
    username='john',
    email='john@example.com',
    full_name='John Doe',
    hashed_password='hashed_MyPassword123'
)
                """
            }
        },
        
        "为什么这样写": {
            "问题": "UserIn 有 password（明文），UserInDB 需要 hashed_password",
            "解决方案": "排除 password，添加 hashed_password",
            "优雅之处": "一行代码完成：排除、解包、添加、创建"
        },
        
        "等价的传统写法": """
# 传统方式（啰嗦）
user_in_db = UserInDB(
    username=user.username,
    email=user.email,
    full_name=user.full_name,
    hashed_password=hashed_password
)

# 使用 ** 解包（优雅）
user_in_db = UserInDB(
    **user.model_dump(exclude={'password'}),
    hashed_password=hashed_password
)
        """
    }


# ============================================================
# 7. response_model 的其他功能
# ============================================================

@app.get("/response-model-features")
async def response_model_features():
    """
    response_model 的其他强大功能
    """
    return {
        "功能 1: 数据过滤": {
            "说明": "自动过滤不在模型中的字段",
            "用途": "保护敏感信息（密码、内部数据等）"
        },
        
        "功能 2: 数据验证": {
            "说明": "确保返回的数据符合模型定义",
            "用途": "防止返回错误格式的数据"
        },
        
        "功能 3: 自动文档": {
            "说明": "Swagger UI 自动显示响应格式",
            "用途": "让 API 使用者知道会收到什么数据"
        },
        
        "功能 4: 类型转换": {
            "说明": "自动将数据转换为模型定义的类型",
            "用途": "确保数据类型一致性"
        },
        
        "功能 5: 列表响应": {
            "说明": "response_model=List[UserOut] 返回列表",
            "用途": "处理多个对象的响应"
        }
    }


# ============================================================
# 总结
# ============================================================

@app.get("/")
async def summary():
    """
    总结：response_model 和 ** 字典解包
    """
    return {
        "问题 1: 为什么要写 response_model=UserOut？": {
            "核心原因": "保护敏感信息，确保安全",
            
            "具体作用": {
                "1": "自动过滤不该返回的字段（如密码）",
                "2": "确保响应格式与文档一致",
                "3": "提供更好的 API 文档",
                "4": "数据验证和类型转换"
            },
            
            "实际场景": {
                "输入模型": "UserIn（包含 password）",
                "数据库模型": "UserInDB（包含 hashed_password）",
                "输出模型": "UserOut（不包含任何密码）",
                "response_model": "确保只返回 UserOut 的字段"
            }
        },
        
        "问题 2: ** 是什么意思？": {
            "名称": "字典解包运算符（Dictionary Unpacking）",
            
            "作用": "将字典展开为关键字参数",
            
            "示例": {
                "字典": "{'a': 1, 'b': 2}",
                "函数调用": "func(**{'a': 1, 'b': 2})",
                "等同于": "func(a=1, b=2)"
            },
            
            "在代码中的作用": {
                "原始": "user.model_dump(exclude={'password'})",
                "结果": "{'username': 'john', 'email': '...', 'full_name': '...'}",
                "使用 **": "UserInDB(**字典, hashed_password=...)",
                "展开后": "UserInDB(username='john', email='...', full_name='...', hashed_password='...')"
            }
        },
        
        "完整流程": {
            "1": "user.model_dump(exclude={'password'}) → 转为字典，排除密码",
            "2": "** 解包字典 → 变成关键字参数",
            "3": "添加 hashed_password → 加入加密后的密码",
            "4": "创建 UserInDB 实例 → 准备存入数据库",
            "5": "response_model=UserOut → 返回时过滤敏感字段"
        },
        
        "为什么优雅": {
            "传统方式": "需要一个个字段手动赋值，10 行代码",
            "使用 ** 解包": "一行代码搞定，简洁清晰",
            "配合 response_model": "安全性和便利性兼得"
        }
    }


"""
🚀 运行这个示范：

uvicorn dict_unpacking_explained:app --reload --port 8083

然后访问：
- http://127.0.0.1:8083/docs
- 测试每个 endpoint，特别注意终端输出

📚 核心要点：

1. ** 字典解包
   - 将 {'a': 1, 'b': 2} 展开为 a=1, b=2
   - 用于函数调用和字典合并

2. model_dump()
   - 将 Pydantic 模型转为普通字典
   - exclude 参数排除字段
   - include 参数只包含字段

3. response_model
   - 自动过滤响应中的敏感字段
   - 确保 API 安全性
   - 改善 API 文档

💡 记忆技巧：

** = 解包 = 打开包裹，把里面的东西拿出来
response_model = 过滤器 = 只让该出去的数据出去
"""
