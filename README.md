# 🚀 FastAPI 完整學習專案 - 從入門到精通

## 📖 專案介紹

這是一個完整的 FastAPI 學習課程，從基礎到生產環境部署，涵蓋所有核心概念和最佳實踐。每一課都是獨立的完整示例，可以直接運行學習。

## 🎯 學習路徑（六課完整課程）

### ✅ 第一課：FastAPI 基礎與路由 (`lesson_01_fastAPI.py`)
**端口：8080** | [查看代碼](lesson_01_fastAPI.py)

- [x] FastAPI 應用結構
- [x] 路徑參數 (Path Parameters)
- [x] 查詢參數 (Query Parameters)
- [x] HTTP 方法 (GET, POST, PUT, DELETE, PATCH)
- [x] 自動 API 文檔生成 (Swagger UI / ReDoc)
- [x] Pydantic 基礎模型
- [x] CORS 中間件配置

**啟動方式：** `uvicorn lesson_01_fastAPI:app --reload --port 8080`

---

### ✅ 第二課：Pydantic Models 與資料驗證 (`lesson_02_pydantic.py`)
**端口：8081** | [查看代碼](lesson_02_pydantic.py)

- [x] Pydantic BaseModel 深入
- [x] Field 驗證（範圍、長度、正則）
- [x] Enum 枚舉類型
- [x] 嵌套模型 (Nested Models)
- [x] 自定義驗證器 (@field_validator)
- [x] 響應模型與數據保護
- [x] 聯合類型 (Union Types)
- [x] 部分更新 (exclude_unset)
- [x] 列表驗證

**啟動方式：** `uvicorn lesson_02_pydantic:app --reload --port 8081`

---

### ✅ 第三課：資料庫整合 (SQLAlchemy) (`lesson_03_database.py`)
**端口：8082** | [查看代碼](lesson_03_database.py)

- [x] SQLAlchemy ORM 基礎
- [x] 資料庫模型定義 (Column, 類型, 約束)
- [x] CRUD 操作（創建、讀取、更新、刪除）
- [x] 關聯關係（一對多：User-Orders, Product-OrderItems）
- [x] Pydantic 與 SQLAlchemy 整合
- [x] 查詢技巧（filter, offset, limit, order_by）
- [x] 軟刪除 vs 硬刪除
- [x] 聚合查詢 (count, sum, group_by)
- [x] 依賴注入管理資料庫會話

**資料庫文件：** `ecommerce.db` (自動創建)  
**啟動方式：** `uvicorn lesson_03_database:app --reload --port 8082`

---

### ✅ 第四課：認證與授權 (JWT) (`lesson_04_authentication.py`)
**端口：8084** | [查看代碼](lesson_04_authentication.py)

- [x] 密碼加密與驗證 (bcrypt / passlib)
- [x] JWT Token 生成與驗證
- [x] Access Token + Refresh Token 機制
- [x] OAuth2PasswordBearer 標準流程
- [x] 用戶註冊與登入
- [x] 受保護的路由 (Depends)
- [x] RBAC 權限控制（ADMIN, USER, GUEST）
- [x] RoleChecker 依賴類
- [x] 安全最佳實踐

**依賴安裝：** `pip install python-jose[cryptography] passlib[bcrypt]`  
**資料庫文件：** `auth_demo.db` (自動創建)  
**啟動方式：** `uvicorn lesson_04_authentication:app --reload --port 8084`

---

### ✅ 第五課：高級主題 (`lesson_05_advanced.py`)
**端口：8085** | [查看代碼](lesson_05_advanced.py)

- [x] 依賴注入深入（全局依賴、子依賴、依賴緩存）
- [x] 中間件 (CORS, 計時, 請求ID, 安全Headers)
- [x] 背景任務 (Background Tasks)
- [x] WebSocket 實時通信（聊天室示例）
- [x] 文件上傳與下載（驗證、流式傳輸）
- [x] 自定義異常處理器
- [x] 應用生命週期管理 (lifespan)
- [x] 請求和響應處理
- [x] Cookie 和 Header 操作

**依賴安裝：** `pip install aiofiles python-multipart websockets`  
**啟動方式：** `uvicorn lesson_05_advanced:app --reload --port 8085`  
**WebSocket 測試：** 訪問 `http://localhost:8085/ws-test`

---

### ✅ 第六課：生產環境準備與最佳實踐 (`lesson_06_production.py`)
**端口：8086** | [查看代碼](lesson_06_production.py)

- [x] 配置管理 (pydantic-settings, 環境變數)
- [x] 結構化日誌 (JSON 格式)
- [x] 性能優化（Redis 緩存、連接池、並發操作）
- [x] 緩存裝飾器實現
- [x] 速率限制中間件
- [x] 安全 Headers 和密碼強度驗證
- [x] 異步數據庫操作 (SQLAlchemy Async)
- [x] 健康檢查和指標監控
- [x] API 版本管理
- [x] N+1 查詢優化
- [x] 生產環境檢查清單

**依賴安裝：** `pip install pydantic-settings redis aiosqlite sqlalchemy[asyncio]`  
**可選服務：** Redis (Docker: `docker run -d -p 6379:6379 redis`)  
**配置文件：** 創建 `.env` 文件（參考課程文件）  
**啟動方式：** `uvicorn lesson_06_production:app --reload --port 8086`

---

## 🛠️ 技術棧

- **框架**: FastAPI 0.115+
- **Web 伺服器**: Uvicorn
- **ORM**: SQLAlchemy 2.0+ (同步 + 異步)
- **資料驗證**: Pydantic 2.0+
- **認證**: Python-JOSE, Passlib, bcrypt
- **緩存**: Redis (可選)
- **資料庫**: SQLite (學習) / PostgreSQL (生產)
- **WebSocket**: websockets
- **文件處理**: aiofiles, python-multipart
- **配置管理**: pydantic-settings

## 🚀 快速開始

### 安裝依賴

```bash
# 基礎依賴（第1-3課）
pip install fastapi uvicorn sqlalchemy pydantic

# 認證依賴（第4課）
pip install python-jose[cryptography] passlib[bcrypt]

# 高級功能依賴（第5課）
pip install aiofiles python-multipart websockets

# 生產環境依賴（第6課）
pip install pydantic-settings redis aiosqlite sqlalchemy[asyncio]

# 或一次安裝所有
pip install fastapi uvicorn sqlalchemy pydantic python-jose[cryptography] passlib[bcrypt] aiofiles python-multipart websockets pydantic-settings redis
```

### 啟動各課程

```bash
# 第一課：基礎路由
uvicorn lesson_01_fastAPI:app --reload --port 8080

# 第二課：Pydantic 驗證
uvicorn lesson_02_pydantic:app --reload --port 8081

# 第三課：資料庫整合
uvicorn lesson_03_database:app --reload --port 8082

# 第四課：認證授權
uvicorn lesson_04_authentication:app --reload --port 8084

# 第五課：高級主題
uvicorn lesson_05_advanced:app --reload --port 8085

# 第六課：生產環境
uvicorn lesson_06_production:app --reload --port 8086
```

### 訪問 API 文檔

每個課程啟動後，訪問對應端口的文檔頁面：

- **Swagger UI**: http://127.0.0.1:808X/docs
- **ReDoc**: http://127.0.0.1:808X/redoc

（將 `X` 替換為對應課程的端口號）

## 📁 專案結構

```
FastAPI/
├── lesson_01_fastAPI.py          # 第一課：基礎路由
├── lesson_02_pydantic.py          # 第二課：Pydantic 驗證
├── lesson_03_database.py          # 第三課：資料庫整合
├── lesson_04_authentication.py    # 第四課：認證授權
├── lesson_05_advanced.py          # 第五課：高級主題
├── lesson_06_production.py        # 第六課：生產環境
├── README.md                      # 專案說明
├── .env.example                   # 環境變數範例（第6課）
├── ecommerce.db                   # SQLite 資料庫（第3課自動生成）
├── auth_demo.db                   # 認證資料庫（第4課自動生成）
├── production.db                  # 生產資料庫（第6課自動生成）
└── uploads/                       # 上傳文件目錄（第5課自動生成）
```

## 📚 學習資源

- [FastAPI 官方文檔](https://fastapi.tiangolo.com/)
- [Pydantic 文檔](https://docs.pydantic.dev/)
- [SQLAlchemy 文檔](https://docs.sqlalchemy.org/)
- [JWT 介紹](https://jwt.io/)
- [WebSocket 協議](https://developer.mozilla.org/zh-CN/docs/Web/API/WebSocket)

## 💡 學習建議

1. **循序漸進**：按照課程順序學習，每課都有前課的基礎
2. **動手實踐**：不要只看代碼，親手運行並測試每個端點
3. **查看文檔**：使用 `/docs` 頁面理解 API 結構
4. **實驗修改**：嘗試修改代碼，觀察結果
5. **閱讀註釋**：每個文件都有詳細的中文註釋和說明
6. **測試錯誤**：故意發送錯誤數據，理解驗證機制

## 🎯 學習路線圖

```
第一課（基礎）
    ↓
第二課（數據驗證）
    ↓
第三課（數據庫）
    ↓
第四課（認證授權）← 結合第2、3課知識
    ↓
第五課（高級功能）← 結合前面所有知識
    ↓
第六課（生產環境）← 整合所有內容
```

## 🏆 完成課程後你將掌握

✅ FastAPI 核心概念和最佳實踐  
✅ RESTful API 設計原則  
✅ 數據驗證和序列化  
✅ 數據庫 ORM 操作  
✅ JWT 認證和授權系統  
✅ WebSocket 實時通信  
✅ 文件上傳下載  
✅ 中間件和異常處理  
✅ 性能優化（緩存、異步）  
✅ 生產環境部署準備  
✅ 安全最佳實踐  
✅ 監控和日誌系統  

## 🔧 常見問題

### Q: 需要什麼基礎？
**A:** 基本的 Python 知識（函數、類、裝飾器）和 HTTP 協議基礎。

### Q: 課程需要多久完成？
**A:** 建議每課花 2-4 小時，總共約 15-25 小時。

### Q: 可以跳過某些課程嗎？
**A:** 不建議。每課都建立在前課的基礎上，跳過會導致理解困難。

### Q: 資料庫文件在哪裡？
**A:** SQLite 資料庫文件會在第一次運行時自動創建在專案根目錄。

### Q: Redis 是必需的嗎？
**A:** 第6課中 Redis 是可選的。沒有 Redis，應用會使用內存緩存作為備用方案。

### Q: 如何重置資料庫？
**A:** 刪除對應的 `.db` 文件，重新運行應用即可。

## 🎓 課程完成檢查清單

- [ ] 第一課：能夠創建基本的 API 路由
- [ ] 第二課：理解 Pydantic 驗證機制
- [ ] 第三課：能夠設計和操作資料庫
- [ ] 第四課：實現完整的用戶認證系統
- [ ] 第五課：掌握 WebSocket 和背景任務
- [ ] 第六課：理解生產環境最佳實踐

## 🚀 下一步

完成所有課程後，你可以：

1. **構建實戰項目**：電商平台、社交網絡、內容管理系統
2. **學習部署**：Docker、Kubernetes、CI/CD
3. **深入主題**：微服務架構、GraphQL、gRPC
4. **貢獻社區**：參與開源項目、撰寫技術文章

## 📝 反饋與改進

如果你在學習過程中遇到問題或有改進建議，歡迎提出！

---

**🌟 現在開始你的 FastAPI 學習之旅吧！**

Made with ❤️ for FastAPI learners
