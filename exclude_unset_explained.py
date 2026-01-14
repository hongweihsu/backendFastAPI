"""
深入理解：exclude_unset 与字典合并更新

这个文件详细解释：
1. exclude_unset=True 的作用
2. {**dict1, **dict2} 字典合并
3. 为什么 PATCH 更新需要 exclude_unset
"""

from pydantic import BaseModel, Field
from fastapi import FastAPI
from typing import Optional

app = FastAPI(title="exclude_unset 与 PATCH 更新详解")


# ============================================================
# 1. exclude_unset 基础概念
# ============================================================

class ProductUpdate(BaseModel):
    """产品更新模型"""
    name: Optional[str] = None
    price: Optional[float] = None
    stock: Optional[int] = None
    description: Optional[str] = None


@app.post("/demo/exclude-unset-basics")
async def exclude_unset_basics():
    """
    演示 exclude_unset 的作用
    
    exclude_unset 的含义：
    - exclude = 排除
    - unset = 未设置的（没有提供值的）
    - exclude_unset = 排除用户没有设置的字段
    """
    # 用户只提供了 name 和 price
    update = ProductUpdate(
        name="iPhone 16",
        price=1099.99
        # stock 和 description 没有提供
    )
    
    # 方式 1: 不使用 exclude_unset（包含所有字段）
    all_fields = update.model_dump()
    
    # 方式 2: 使用 exclude_unset（只包含设置的字段）
    set_fields = update.model_dump(exclude_unset=True)
    
    return {
        "用户提供的数据": {
            "name": "iPhone 16",
            "price": 1099.99
            # 只提供了这两个字段
        },
        
        "方式 1: model_dump()": {
            "结果": all_fields,
            "说明": "包含所有字段，未设置的是 None",
            "输出": {
                "name": "iPhone 16",
                "price": 1099.99,
                "stock": None,  # ← 包含 None
                "description": None  # ← 包含 None
            }
        },
        
        "方式 2: model_dump(exclude_unset=True)": {
            "结果": set_fields,
            "说明": "只包含用户实际设置的字段",
            "输出": {
                "name": "iPhone 16",
                "price": 1099.99
                # stock 和 description 被排除了
            }
        },
        
        "关键区别": {
            "不用 exclude_unset": "返回 4 个字段（包含 None）",
            "用 exclude_unset": "只返回 2 个字段（用户提供的）"
        }
    }


# ============================================================
# 2. 为什么 PATCH 更新需要 exclude_unset？
# ============================================================

# 模拟数据库
fake_db = {
    1: {
        "id": 1,
        "name": "iPhone 15",
        "price": 999.99,
        "stock": 100,
        "description": "最新款 iPhone"
    }
}


@app.patch("/wrong-update/{product_id}")
async def wrong_update(product_id: int, update: ProductUpdate):
    """
    ❌ 错误方式：不使用 exclude_unset
    
    问题：会把所有字段都更新，包括 None
    """
    if product_id not in fake_db:
        return {"error": "产品不存在"}
    
    # 获取现有产品
    stored_product = fake_db[product_id].copy()
    
    # ❌ 不使用 exclude_unset
    update_data = update.model_dump()  # 包含所有字段（包括 None）
    
    print(f"\n❌ 错误方式")
    print(f"原始产品: {stored_product}")
    print(f"update_data: {update_data}")
    
    # 更新产品
    updated_product = {**stored_product, **update_data}
    
    print(f"更新后: {updated_product}")
    print("问题：stock 和 description 被覆盖成 None 了！\n")
    
    return {
        "方式": "❌ 错误（不用 exclude_unset）",
        "原始产品": stored_product,
        "update_data": update_data,
        "更新后": updated_product,
        "问题": "未提供的字段被设为 None，覆盖了原有数据！"
    }


@app.patch("/correct-update/{product_id}")
async def correct_update(product_id: int, update: ProductUpdate):
    """
    ✅ 正确方式：使用 exclude_unset=True
    
    好处：只更新用户提供的字段
    """
    if product_id not in fake_db:
        return {"error": "产品不存在"}
    
    # 获取现有产品
    stored_product = fake_db[product_id].copy()
    
    # ✅ 使用 exclude_unset=True
    update_data = update.model_dump(exclude_unset=True)
    
    print(f"\n✅ 正确方式")
    print(f"原始产品: {stored_product}")
    print(f"update_data: {update_data}")
    
    # 更新产品
    updated_product = {**stored_product, **update_data}
    
    print(f"更新后: {updated_product}")
    print("完美：只更新了用户提供的字段！\n")
    
    return {
        "方式": "✅ 正确（用 exclude_unset=True）",
        "原始产品": stored_product,
        "update_data": update_data,
        "更新后": updated_product,
        "优点": "只更新提供的字段，保留其他字段的原值"
    }


# ============================================================
# 3. {**dict1, **dict2} 字典合并详解
# ============================================================

@app.get("/dict-merge-explanation")
async def dict_merge_explanation():
    """
    详细解释 {**dict1, **dict2} 字典合并
    
    这是 Python 的字典合并语法（Python 3.5+）
    """
    # 原始产品数据
    stored_product = {
        "id": 1,
        "name": "iPhone 15",
        "price": 999.99,
        "stock": 100,
        "description": "最新款"
    }
    
    # 用户要更新的数据
    update_data = {
        "name": "iPhone 16",
        "price": 1099.99
    }
    
    # 方式 1: 使用 {**dict1, **dict2}
    merged_way1 = {**stored_product, **update_data}
    
    # 方式 2: 使用 update() 方法（传统方式）
    merged_way2 = stored_product.copy()
    merged_way2.update(update_data)
    
    # 方式 3: 使用 | 运算符（Python 3.9+）
    merged_way3 = stored_product | update_data
    
    return {
        "原始产品": stored_product,
        "更新数据": update_data,
        
        "方式 1: {**dict1, **dict2}": {
            "代码": "{**stored_product, **update_data}",
            "结果": merged_way1,
            "解释": "先展开 stored_product，再展开 update_data，相同键后者覆盖前者"
        },
        
        "方式 2: .update()": {
            "代码": "result = stored_product.copy(); result.update(update_data)",
            "结果": merged_way2,
            "解释": "传统方式，需要先复制再更新"
        },
        
        "方式 3: | 运算符": {
            "代码": "stored_product | update_data",
            "结果": merged_way3,
            "解释": "Python 3.9+ 的新语法，更简洁"
        },
        
        "推荐": "方式 1（{**dict1, **dict2}），兼容性好且简洁"
    }


# ============================================================
# 4. 逐步演示：完整的 PATCH 更新流程
# ============================================================

@app.patch("/step-by-step/{product_id}")
async def step_by_step_update(product_id: int, update: ProductUpdate):
    """
    逐步演示完整的 PATCH 更新流程
    
    发送测试数据（只更新 name 和 price）：
    {
        "name": "iPhone 16 Pro",
        "price": 1199.99
    }
    """
    print("\n" + "="*60)
    print("步骤演示：PATCH 更新流程")
    print("="*60)
    
    # 步骤 1: 获取现有产品
    stored_product = fake_db.get(product_id)
    if not stored_product:
        return {"error": "产品不存在"}
    
    stored_product = stored_product.copy()
    print(f"\n步骤 1: 从数据库获取现有产品")
    print(f"stored_product = {stored_product}")
    
    # 步骤 2: 获取用户提供的更新数据（使用 exclude_unset）
    print(f"\n步骤 2: update.model_dump(exclude_unset=True)")
    update_data = update.model_dump(exclude_unset=True)
    print(f"update_data = {update_data}")
    print(f"注意：只包含用户提供的字段（name 和 price）")
    
    # 步骤 3: 合并字典
    print(f"\n步骤 3: {{**stored_product, **update_data}}")
    print(f"展开过程：")
    print(f"  第一步：**stored_product 展开为：")
    print(f"    id=1, name='iPhone 15', price=999.99, stock=100, description='最新款'")
    print(f"  第二步：**update_data 展开为：")
    print(f"    name='iPhone 16 Pro', price=1199.99")
    print(f"  第三步：相同的键（name, price）被后者覆盖")
    
    updated_product = {**stored_product, **update_data}
    print(f"\n最终结果：")
    print(f"updated_product = {updated_product}")
    
    # 步骤 4: 保存到数据库
    fake_db[product_id] = updated_product
    print(f"\n步骤 4: 保存到数据库")
    print("="*60 + "\n")
    
    return {
        "步骤总结": {
            "1. 获取现有数据": stored_product,
            "2. 提取更新数据": update_data,
            "3. 合并字典": updated_product,
            "4. 保存到数据库": "完成"
        },
        "更新的字段": list(update_data.keys()),
        "最终产品": updated_product
    }


# ============================================================
# 5. 对比：不同场景的选择
# ============================================================

@app.get("/when-to-use")
async def when_to_use():
    """
    什么时候用 exclude_unset？
    """
    return {
        "PATCH 请求（部分更新）": {
            "使用": "exclude_unset=True",
            "原因": "只更新用户提供的字段",
            "示例": "只更新价格，不影响其他字段"
        },
        
        "PUT 请求（完整替换）": {
            "使用": "exclude_unset=False（或不指定）",
            "原因": "需要完整的数据，未提供的字段应设为默认值",
            "示例": "完全替换产品信息"
        },
        
        "POST 请求（创建）": {
            "使用": "exclude_unset=False（或不指定）",
            "原因": "创建新资源，需要所有字段",
            "示例": "创建新产品"
        },
        
        "GET 响应": {
            "使用": "通常不需要（直接返回模型）",
            "原因": "返回完整数据给客户端"
        }
    }


# ============================================================
# 6. 实战对比
# ============================================================

class FullProduct(BaseModel):
    """完整产品模型（用于 POST/PUT）"""
    name: str
    price: float
    stock: int = 0
    description: str = ""


class PartialProduct(BaseModel):
    """部分产品模型（用于 PATCH）"""
    name: Optional[str] = None
    price: Optional[float] = None
    stock: Optional[int] = None
    description: Optional[str] = None


@app.post("/products/")
async def create_product(product: FullProduct):
    """
    POST - 创建产品（不需要 exclude_unset）
    
    所有字段都必须提供或有默认值
    """
    product_dict = product.model_dump()  # 不需要 exclude_unset
    return {
        "action": "创建",
        "data": product_dict,
        "说明": "创建时需要完整数据，不用 exclude_unset"
    }


@app.put("/products/{product_id}")
async def replace_product(product_id: int, product: FullProduct):
    """
    PUT - 完整替换（不需要 exclude_unset）
    
    替换整个资源，所有字段都要提供
    """
    product_dict = product.model_dump()  # 不需要 exclude_unset
    return {
        "action": "替换",
        "product_id": product_id,
        "data": product_dict,
        "说明": "完整替换时需要所有数据，不用 exclude_unset"
    }


@app.patch("/products/{product_id}")
async def update_product_partial(product_id: int, update: PartialProduct):
    """
    PATCH - 部分更新（需要 exclude_unset=True）
    
    只更新提供的字段，其他字段保持不变
    """
    # ✅ 必须使用 exclude_unset=True
    update_dict = update.model_dump(exclude_unset=True)
    
    return {
        "action": "部分更新",
        "product_id": product_id,
        "更新字段": update_dict,
        "说明": "PATCH 必须用 exclude_unset=True，只更新提供的字段"
    }


# ============================================================
# 7. 常见错误与解决方案
# ============================================================

@app.get("/common-mistakes")
async def common_mistakes():
    """
    常见错误与解决方案
    """
    return {
        "错误 1: PATCH 不用 exclude_unset": {
            "代码": "update_data = update.model_dump()",
            "问题": "未提供的字段被设为 None，覆盖原数据",
            "解决": "update_data = update.model_dump(exclude_unset=True)",
            "示例": {
                "只想更新价格": {"price": 1099.99},
                "不用 exclude_unset": "所有其他字段变成 None ❌",
                "用 exclude_unset": "只更新价格，其他字段不变 ✅"
            }
        },
        
        "错误 2: 字典合并顺序错误": {
            "代码": "{**update_data, **stored_product}",
            "问题": "顺序反了，新数据被旧数据覆盖",
            "解决": "{**stored_product, **update_data}",
            "记忆": "后者覆盖前者，所以新数据放后面"
        },
        
        "错误 3: 忘记复制原数据": {
            "代码": "stored_product.update(update_data)",
            "问题": "直接修改了原数据，可能影响其他地方",
            "解决": "new_product = {**stored_product, **update_data}",
            "记忆": "总是创建新字典，不要修改原数据"
        }
    }


# ============================================================
# 总结
# ============================================================

@app.get("/")
async def summary():
    """
    总结：exclude_unset 与字典合并
    """
    return {
        "问题 1: 什么是 exclude_unset？": {
            "完整名称": "exclude_unset=True",
            "含义": "排除用户没有设置的字段",
            "作用": "只获取用户实际提供的数据",
            
            "示例": {
                "用户提供": {"name": "iPhone 16"},
                "不用 exclude_unset": {"name": "iPhone 16", "price": None, "stock": None},
                "用 exclude_unset": {"name": "iPhone 16"}  # 只有这个
            },
            
            "何时使用": "PATCH 部分更新时必须使用！"
        },
        
        "问题 2: {**dict1, **dict2} 是什么意思？": {
            "名称": "字典解包合并",
            "语法": "{**字典1, **字典2, **字典3, ...}",
            "作用": "合并多个字典，后者覆盖前者",
            
            "示例": {
                "dict1": {"a": 1, "b": 2},
                "dict2": {"b": 3, "c": 4},
                "结果": "{**dict1, **dict2} = {'a': 1, 'b': 3, 'c': 4}",
                "说明": "b 的值被 dict2 覆盖了"
            }
        },
        
        "完整代码解析": {
            "代码": "updated_product = {**stored_product, **update_data}",
            
            "假设": {
                "stored_product": {
                    "id": 1,
                    "name": "iPhone 15",
                    "price": 999.99,
                    "stock": 100
                },
                "update_data": {
                    "name": "iPhone 16",
                    "price": 1099.99
                }
            },
            
            "执行过程": {
                "1": "展开 stored_product",
                "2": "展开 update_data",
                "3": "相同的键（name, price）被 update_data 覆盖",
                "4": "其他键（id, stock）保持不变"
            },
            
            "结果": {
                "id": 1,  # 来自 stored_product
                "name": "iPhone 16",  # 被 update_data 覆盖 ✅
                "price": 1099.99,  # 被 update_data 覆盖 ✅
                "stock": 100  # 来自 stored_product，保持不变 ✅
            }
        },
        
        "为什么这样设计": {
            "PATCH 语义": "PATCH 请求表示「部分更新」",
            "用户期望": "我只想改价格，其他别动",
            "实现方式": "exclude_unset=True 获取用户真正想改的字段",
            "合并策略": "用新值覆盖旧值，保留未更新的字段"
        },
        
        "记忆口诀": {
            "exclude_unset": "排除未设，只取实设",
            "字典合并": "后来居上，相同覆盖"
        }
    }


"""
🚀 运行这个示范：

uvicorn exclude_unset_explained:app --reload --port 8084

然后访问：
- http://127.0.0.1:8084/docs
- 特别测试这些 endpoint：
  * /wrong-update/1 - 看错误方式的问题
  * /correct-update/1 - 看正确方式的效果
  * /step-by-step/1 - 查看终端输出，逐步理解

📚 核心要点：

1. exclude_unset=True
   - 只获取用户实际提供的字段
   - PATCH 更新必须使用！
   - 避免 None 覆盖原有数据

2. {**dict1, **dict2}
   - 合并两个字典
   - 相同键，后者覆盖前者
   - 不同键，都保留

3. 完整流程
   stored = 数据库的数据
   update = 用户提供的数据（exclude_unset）
   result = {**stored, **update}  # 合并

💡 实战示例：

发送到 /step-by-step/1：
{
    "name": "iPhone 16 Pro"
}

查看终端输出，理解整个更新过程！
"""
