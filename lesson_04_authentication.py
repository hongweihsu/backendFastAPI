"""
第四課：認證與授權 (JWT Authentication)

在這一課中，我們將學習：
1. 密碼加密與驗證（bcrypt / passlib）
2. JWT Token 的生成與驗證
3. 用戶登入與註冊
4. 受保護的路由（需要認證）
5. 獲取當前用戶資訊
6. Token 刷新機制
7. 權限控制（角色管理）

這是構建安全 API 的核心知識！
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, Field, EmailStr
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional, List
import enum

# ============================================================
# 配置
# ============================================================

# JWT 設定
SECRET_KEY = "your-secret-key-keep-it-secret"  # 在生產環境中使用環境變數！
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

# 資料庫設定
DATABASE_URL = "sqlite:///./auth_demo.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 密碼加密設定
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 設定（用於 Swagger UI 的登入按鈕）
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


# ============================================================
# 枚舉：用戶角色
# ============================================================

class UserRole(str, enum.Enum):
    """
    用戶角色枚舉
    
    學習重點：
    - ADMIN：管理員，擁有所有權限
    - USER：普通用戶，只能訪問自己的資源
    - GUEST：訪客，只能讀取公開資源
    """
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"


# ============================================================
# 資料庫模型
# ============================================================

class UserDB(Base):
    """
    用戶資料庫模型
    
    新增欄位：
    - role：用戶角色（權限控制）
    - is_verified：郵件是否已驗證
    - last_login：最後登入時間
    """
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    role = Column(SQLEnum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    last_login = Column(DateTime, nullable=True)


# 創建表
Base.metadata.create_all(bind=engine)


# ============================================================
# Pydantic 模型
# ============================================================

class UserRegister(BaseModel):
    """用戶註冊請求"""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8, description="至少 8 個字符")
    full_name: str


class UserLogin(BaseModel):
    """用戶登入請求（也可以用 OAuth2PasswordRequestForm）"""
    username: str
    password: str


class Token(BaseModel):
    """Token 響應"""
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Token 中包含的數據"""
    username: Optional[str] = None
    role: Optional[UserRole] = None


class UserResponse(BaseModel):
    """用戶響應模型"""
    id: int
    username: str
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    is_verified: bool
    created_at: datetime
    last_login: Optional[datetime]
    
    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    """用戶更新模型"""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = Field(None, min_length=8)


# ============================================================
# 密碼工具函數
# ============================================================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    驗證密碼
    
    學習重點：
    - 使用 bcrypt 進行密碼驗證
    - 不會洩露原始密碼
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    加密密碼
    
    學習重點：
    - 使用 bcrypt 進行單向加密
    - 每次加密結果都不同（因為有 salt）
    - 無法從 hash 還原原始密碼
    """
    return pwd_context.hash(password)


# ============================================================
# JWT Token 工具函數
# ============================================================

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    創建 Access Token
    
    學習重點：
    - 將用戶資訊編碼到 Token 中
    - 設置過期時間
    - 使用密鑰簽名（防止篡改）
    
    Token 結構：
    {
        "sub": "username",      # subject（用戶標識）
        "role": "user",         # 用戶角色
        "exp": 1234567890,      # expiration（過期時間）
        "iat": 1234567890       # issued at（簽發時間）
    }
    """
    to_encode = data.copy()
    
    # 設置過期時間
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow()
    })
    
    # 編碼並簽名
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def create_refresh_token(data: dict) -> str:
    """
    創建 Refresh Token
    
    學習重點：
    - Refresh Token 有效期更長
    - 用於獲取新的 Access Token
    - 不應該用於訪問受保護資源
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> TokenData:
    """
    解碼並驗證 Token
    
    學習重點：
    - 驗證簽名（確保未被篡改）
    - 檢查過期時間
    - 提取用戶資訊
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        role: str = payload.get("role")
        
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="無效的認證憑證",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return TokenData(username=username, role=role)
    
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="無效的認證憑證",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ============================================================
# 資料庫依賴
# ============================================================

def get_db():
    """獲取資料庫會話"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================
# 用戶相關函數
# ============================================================

def get_user_by_username(db: Session, username: str) -> Optional[UserDB]:
    """通過用戶名獲取用戶"""
    return db.query(UserDB).filter(UserDB.username == username).first()


def get_user_by_email(db: Session, email: str) -> Optional[UserDB]:
    """通過郵件獲取用戶"""
    return db.query(UserDB).filter(UserDB.email == email).first()


def authenticate_user(db: Session, username: str, password: str) -> Optional[UserDB]:
    """
    驗證用戶
    
    學習重點：
    - 查找用戶
    - 驗證密碼
    - 返回用戶或 None
    """
    user = get_user_by_username(db, username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


# ============================================================
# 認證依賴（重要！）
# ============================================================

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> UserDB:
    """
    獲取當前登入的用戶
    
    學習重點：
    - 這是一個依賴函數
    - 從 Token 中解析用戶資訊
    - 驗證用戶是否存在且活躍
    - 在需要認證的端點中使用 Depends(get_current_user)
    
    使用方式：
    @app.get("/me")
    async def get_me(current_user: UserDB = Depends(get_current_user)):
        return current_user
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="無法驗證憑證",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # 解碼 Token
    token_data = decode_token(token)
    
    # 從資料庫獲取用戶
    user = get_user_by_username(db, token_data.username)
    if user is None:
        raise credentials_exception
    
    # 檢查用戶是否活躍
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用戶已被停用"
        )
    
    return user


async def get_current_active_user(
    current_user: UserDB = Depends(get_current_user)
) -> UserDB:
    """
    獲取當前活躍用戶（額外檢查）
    
    這是一個組合依賴的例子
    """
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="用戶未激活")
    return current_user


# ============================================================
# 權限依賴
# ============================================================

class RoleChecker:
    """
    角色檢查器（權限控制）
    
    學習重點：
    - 使用類作為依賴
    - __call__ 方法使類實例可調用
    - 檢查用戶角色是否符合要求
    
    使用方式：
    @app.delete("/users/{user_id}", dependencies=[Depends(RoleChecker([UserRole.ADMIN]))])
    async def delete_user(user_id: int):
        ...
    """
    
    def __init__(self, allowed_roles: List[UserRole]):
        self.allowed_roles = allowed_roles
    
    def __call__(self, current_user: UserDB = Depends(get_current_user)) -> UserDB:
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"權限不足。需要角色：{', '.join([r.value for r in self.allowed_roles])}"
            )
        return current_user


# 快捷方式
require_admin = RoleChecker([UserRole.ADMIN])
require_user = RoleChecker([UserRole.USER, UserRole.ADMIN])


# ============================================================
# FastAPI 應用
# ============================================================

app = FastAPI(
    title="第四課：認證與授權",
    description="學習 JWT 認證、密碼加密、權限控制",
    version="4.0.0"
)


# ============================================================
# 公開端點（不需要認證）
# ============================================================

@app.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["認證"])
async def register(user: UserRegister, db: Session = Depends(get_db)):
    """
    用戶註冊
    
    學習重點：
    - 檢查用戶名和郵件是否已存在
    - 使用 bcrypt 加密密碼
    - 絕不儲存明文密碼！
    
    試試看：
    ```json
    {
        "username": "alice",
        "email": "alice@example.com",
        "password": "SecurePass123",
        "full_name": "Alice Wang"
    }
    ```
    """
    # 檢查用戶名是否已存在
    if get_user_by_username(db, user.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用戶名已被使用"
        )
    
    # 檢查郵件是否已存在
    if get_user_by_email(db, user.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="郵件已被使用"
        )
    
    # 創建新用戶
    db_user = UserDB(
        username=user.username,
        email=user.email,
        hashed_password=get_password_hash(user.password),  # ← 加密密碼
        full_name=user.full_name,
        role=UserRole.USER  # 新用戶預設為普通用戶
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user


@app.post("/login", response_model=Token, tags=["認證"])
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    用戶登入
    
    學習重點：
    - OAuth2PasswordRequestForm 是 FastAPI 提供的標準登入表單
    - 驗證用戶名和密碼
    - 生成並返回 JWT Token
    - Swagger UI 會自動識別並顯示登入按鈕
    
    試試看：
    - username: alice
    - password: SecurePass123
    
    成功後，點擊 Swagger UI 右上角的 "Authorize" 按鈕
    輸入獲得的 access_token，然後就可以訪問受保護的端點了！
    """
    # 驗證用戶
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用戶名或密碼錯誤",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 更新最後登入時間
    user.last_login = datetime.now()
    db.commit()
    
    # 創建 Token
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role.value}
    )
    refresh_token = create_refresh_token(
        data={"sub": user.username}
    )
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


@app.post("/refresh", response_model=Token, tags=["認證"])
async def refresh_token(refresh_token: str, db: Session = Depends(get_db)):
    """
    刷新 Access Token
    
    學習重點：
    - 使用 Refresh Token 獲取新的 Access Token
    - 不需要重新輸入密碼
    - Refresh Token 有效期更長
    """
    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        token_type: str = payload.get("type")
        
        if username is None or token_type != "refresh":
            raise HTTPException(status_code=401, detail="無效的 refresh token")
        
        user = get_user_by_username(db, username)
        if user is None:
            raise HTTPException(status_code=401, detail="用戶不存在")
        
        # 生成新的 Access Token
        new_access_token = create_access_token(
            data={"sub": user.username, "role": user.role.value}
        )
        
        return {
            "access_token": new_access_token,
            "refresh_token": refresh_token,  # 可以繼續使用舊的 refresh token
            "token_type": "bearer"
        }
    
    except JWTError:
        raise HTTPException(status_code=401, detail="無效的 refresh token")


# ============================================================
# 受保護端點（需要認證）
# ============================================================

@app.get("/me", response_model=UserResponse, tags=["用戶"])
async def get_me(current_user: UserDB = Depends(get_current_user)):
    """
    獲取當前用戶資訊
    
    學習重點：
    - 使用 Depends(get_current_user) 確保用戶已登入
    - 從 Token 中自動獲取用戶資訊
    - 如果未登入或 Token 無效，會返回 401 錯誤
    
    試試看：
    1. 先調用 /login 獲取 Token
    2. 點擊 Swagger UI 右上角的 "Authorize" 按鈕
    3. 輸入 Token（只需要 access_token 的值，不需要 "Bearer " 前綴）
    4. 現在可以調用這個端點了！
    """
    return current_user


@app.put("/me", response_model=UserResponse, tags=["用戶"])
async def update_me(
    user_update: UserUpdate,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新當前用戶資訊
    
    學習重點：
    - 用戶只能更新自己的資訊
    - 如果更改密碼，需要重新加密
    """
    # 更新郵件
    if user_update.email is not None:
        # 檢查郵件是否被其他用戶使用
        existing_user = get_user_by_email(db, user_update.email)
        if existing_user and existing_user.id != current_user.id:
            raise HTTPException(status_code=400, detail="郵件已被使用")
        current_user.email = user_update.email
    
    # 更新全名
    if user_update.full_name is not None:
        current_user.full_name = user_update.full_name
    
    # 更新密碼
    if user_update.password is not None:
        current_user.hashed_password = get_password_hash(user_update.password)
    
    db.commit()
    db.refresh(current_user)
    return current_user


@app.delete("/me", status_code=status.HTTP_204_NO_CONTENT, tags=["用戶"])
async def delete_me(
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    刪除當前用戶帳號（軟刪除）
    
    學習重點：
    - 用戶可以刪除自己的帳號
    - 使用軟刪除（設置 is_active = False）
    """
    current_user.is_active = False
    db.commit()
    return None


# ============================================================
# 管理員端點（需要管理員權限）
# ============================================================

@app.get("/users", response_model=List[UserResponse], tags=["管理員"])
async def get_all_users(
    skip: int = 0,
    limit: int = 100,
    current_user: UserDB = Depends(require_admin),  # ← 需要管理員權限
    db: Session = Depends(get_db)
):
    """
    獲取所有用戶（僅管理員）
    
    學習重點：
    - 使用 Depends(require_admin) 限制只有管理員能訪問
    - 如果非管理員訪問，會返回 403 Forbidden
    """
    users = db.query(UserDB).offset(skip).limit(limit).all()
    return users


@app.patch("/users/{user_id}/role", response_model=UserResponse, tags=["管理員"])
async def update_user_role(
    user_id: int,
    new_role: UserRole,
    current_user: UserDB = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    更改用戶角色（僅管理員）
    
    學習重點：
    - 管理員可以更改其他用戶的角色
    - 防止管理員降級自己
    """
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用戶不存在")
    
    # 防止管理員降級自己
    if user.id == current_user.id and new_role != UserRole.ADMIN:
        raise HTTPException(status_code=400, detail="不能降級自己的權限")
    
    user.role = new_role
    db.commit()
    db.refresh(user)
    return user


@app.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["管理員"])
async def delete_user(
    user_id: int,
    current_user: UserDB = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    刪除用戶（僅管理員）
    
    學習重點：
    - 只有管理員可以刪除其他用戶
    - 防止管理員刪除自己
    """
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="不能刪除自己")
    
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用戶不存在")
    
    user.is_active = False
    db.commit()
    return None


# ============================================================
# 測試端點
# ============================================================

@app.get("/public", tags=["測試"])
async def public_endpoint():
    """
    公開端點（無需認證）
    
    任何人都可以訪問
    """
    return {"message": "這是公開端點，無需登入即可訪問"}


@app.get("/protected", tags=["測試"])
async def protected_endpoint(current_user: UserDB = Depends(get_current_user)):
    """
    受保護端點（需要認證）
    
    必須登入才能訪問
    """
    return {
        "message": f"你好，{current_user.username}！這是受保護的端點",
        "user_role": current_user.role.value
    }


@app.get("/admin-only", tags=["測試"])
async def admin_only_endpoint(current_user: UserDB = Depends(require_admin)):
    """
    管理員專用端點
    
    只有管理員可以訪問
    """
    return {
        "message": "歡迎，管理員！",
        "admin_username": current_user.username
    }


# ============================================================
# 初始化數據
# ============================================================

@app.post("/init-admin", tags=["管理員"])
async def init_admin(db: Session = Depends(get_db)):
    """
    創建初始管理員帳號
    
    ⚠️ 僅用於開發！生產環境應該用環境變數或配置文件
    
    帳號：admin
    密碼：admin123456
    """
    # 檢查是否已存在管理員
    existing_admin = db.query(UserDB).filter(UserDB.username == "admin").first()
    if existing_admin:
        return {"message": "管理員帳號已存在"}
    
    # 創建管理員
    admin = UserDB(
        username="admin",
        email="admin@example.com",
        hashed_password=get_password_hash("admin123456"),
        full_name="系統管理員",
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True
    )
    
    db.add(admin)
    db.commit()
    
    return {
        "message": "管理員帳號已創建",
        "username": "admin",
        "password": "admin123456",
        "warning": "請立即更改密碼！"
    }


# ============================================================
# 課程總結
# ============================================================

@app.get("/", tags=["課程總結"])
async def lesson_summary():
    """
    第四課總結：認證與授權
    
    你已經學會了：
    
    ✅ 1. 密碼安全
       - 使用 bcrypt 加密密碼
       - 絕不儲存明文密碼
       - 驗證密碼的正確方式
    
    ✅ 2. JWT Token
       - 生成 Access Token
       - 生成 Refresh Token
       - 解碼和驗證 Token
       - Token 過期處理
    
    ✅ 3. 用戶認證
       - 註冊新用戶
       - 登入獲取 Token
       - 刷新 Token
       - OAuth2PasswordBearer
    
    ✅ 4. 依賴注入（高級）
       - get_current_user 依賴
       - 組合依賴
       - 使用類作為依賴（RoleChecker）
    
    ✅ 5. 權限控制
       - 角色系統（ADMIN, USER, GUEST）
       - 基於角色的訪問控制（RBAC）
       - 保護特定端點
    
    ✅ 6. 安全最佳實踐
       - 使用環境變數存儲密鑰
       - 設置合理的 Token 過期時間
       - 軟刪除用戶
       - 防止權限升級攻擊
    
    💡 關鍵概念：
    
    1. **認證（Authentication）**：驗證用戶身份
       - "你是誰？" → 通過用戶名和密碼驗證
    
    2. **授權（Authorization）**：驗證用戶權限
       - "你能做什麼？" → 通過角色和權限控制
    
    3. **Token 生命週期**：
       - Access Token：短期（30分鐘），用於 API 訪問
       - Refresh Token：長期（7天），用於獲取新的 Access Token
    
    🔐 安全注意事項：
    
    1. SECRET_KEY 必須保密（使用環境變數）
    2. 生產環境使用 HTTPS
    3. 實施速率限制（防止暴力破解）
    4. 記錄安全相關事件
    5. 定期更新依賴包
    6. 考慮實施 2FA（雙因素認證）
    
    🎯 下一步：第五課 - 依賴注入深入、中間件、背景任務
    """
    return {
        "lesson": "第四課：認證與授權",
        "status": "已完成",
        "key_technologies": [
            "JWT (JSON Web Token)",
            "bcrypt 密碼加密",
            "OAuth2PasswordBearer",
            "依賴注入（高級）",
            "RBAC（基於角色的訪問控制）"
        ],
        "security_features": [
            "密碼加密",
            "Token 認證",
            "權限控制",
            "防止權限升級",
            "軟刪除"
        ],
        "next": "第五課：高級主題",
        "practice_tasks": [
            "1. 註冊一個新用戶",
            "2. 登入獲取 Token",
            "3. 使用 Token 訪問 /me",
            "4. 創建管理員帳號（/init-admin）",
            "5. 用管理員登入",
            "6. 嘗試訪問管理員專用端點",
            "7. 嘗試用普通用戶訪問管理員端點（應該被拒絕）"
        ]
    }


"""
🚀 運行這個課程：

pip install python-jose[cryptography] passlib[bcrypt]

uvicorn lesson_04_authentication:app --reload --port 8084

然後訪問 http://127.0.0.1:8084/docs

📚 學習流程：

1. 創建管理員帳號（POST /init-admin）
2. 註冊普通用戶（POST /register）
3. 登入獲取 Token（POST /login）
4. 在 Swagger UI 中點擊 "Authorize" 按鈕，輸入 Token
5. 測試受保護的端點（GET /me, GET /protected）
6. 用管理員登入，測試管理員端點（GET /users, GET /admin-only）
7. 嘗試用普通用戶訪問管理員端點（應該返回 403）

🔑 Token 使用方式：

方法 1：Swagger UI
1. 調用 /login，複製返回的 access_token
2. 點擊右上角 "Authorize" 按鈕
3. 輸入 token（不需要 "Bearer " 前綴）
4. 點擊 "Authorize"

方法 2：curl
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" http://localhost:8084/me

方法 3：Python requests
headers = {"Authorization": f"Bearer {access_token}"}
response = requests.get("http://localhost:8084/me", headers=headers)

🧪 測試場景：

場景 1：普通用戶流程
1. POST /register（註冊）
2. POST /login（登入）
3. GET /me（查看自己的資料）
4. PUT /me（更新自己的資料）
5. GET /admin-only（應該被拒絕）

場景 2：管理員流程
1. POST /init-admin（創建管理員）
2. POST /login（用 admin/admin123456 登入）
3. GET /users（查看所有用戶）
4. PATCH /users/{user_id}/role（更改用戶角色）
5. DELETE /users/{user_id}（刪除用戶）

場景 3：Token 刷新
1. POST /login（獲取 access_token 和 refresh_token）
2. 等待 access_token 過期
3. POST /refresh（使用 refresh_token 獲取新的 access_token）

💡 常見問題：

Q: 為什麼需要 Access Token 和 Refresh Token？
A: Access Token 短期有效（安全），Refresh Token 長期有效（方便）

Q: 如何在 Swagger UI 中使用 Token？
A: 點擊右上角 "Authorize" 按鈕，輸入 access_token 的值

Q: Token 存儲在哪裡？
A: 前端通常存儲在 localStorage 或 httpOnly cookie 中

Q: 如何實現登出？
A: 前端刪除 Token 即可。如需更強安全性，可實現 Token 黑名單

Q: 密碼要求？
A: 目前只要求至少 8 個字符，生產環境應添加更多規則

🎓 完成這一課後，你應該能夠：

- 實現完整的用戶認證系統
- 理解 JWT 的工作原理
- 正確地加密和驗證密碼
- 實現基於角色的權限控制
- 使用依賴注入保護端點
- 處理 Token 刷新

📝 擴展練習：

1. 實現郵件驗證功能
2. 添加密碼重置功能
3. 實現 Token 黑名單（登出）
4. 添加更多角色（如 MODERATOR）
5. 實現細粒度權限（permissions）
6. 添加速率限制（防止暴力破解）
7. 記錄登入歷史
"""
