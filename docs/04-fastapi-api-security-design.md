# CR AI Agent — FastAPI 接口与安全设计

## 1. 文档目的

本文档介绍 CR AI Agent 商品利润分析 API 的设计与实现。

系统使用 FastAPI 构建 HTTP 服务，将已有的商品利润计算能力封装为 REST API。

核心代码：

- profit_api.py
- profit_tools.py
- test_profit_api.py

主要技术：

- FastAPI
- Pydantic
- APIKeyHeader
- Depends
- python-dotenv
- RotatingFileHandler
- Pytest

## 2. API 整体架构

系统采用接口层与业务层分离的设计。

### 2.1 接口层

核心文件：profit_api.py

主要负责：

1. 接收 HTTP 请求。
2. 验证 API Key。
3. 校验请求参数。
4. 调用业务计算函数。
5. 返回 JSON 响应。
6. 记录运行日志。
7. 处理业务异常和服务器异常。

### 2.2 业务层

核心文件：profit_tools.py

主要负责：

- 商品利润计算。
- USD 与 RMB 汇率换算。
- 商品利润率分析。

API 不重复实现利润计算公式，而是直接复用业务层的 calculate_profit() 函数。

这种设计可以提高业务代码复用率，并降低模块之间的耦合。

## 3. FastAPI 应用初始化

核心代码：

```python
app = FastAPI(
    title="Cross-border E-commerce Profit API",
    description="跨境电商商品利润分析接口",
    version="1.0.0"
)
```

主要参数：

- title：接口项目名称。
- description：接口描述。
- version：接口版本。

FastAPI 根据路由和数据模型自动生成 OpenAPI 接口文档。

默认文档地址：

http://127.0.0.1:8000/docs

可以通过 Swagger UI 查看接口、填写请求参数并执行测试。

## 4. Pydantic 请求数据模型

### 4.1 定义请求模型

使用 Pydantic BaseModel 定义 ProfitRequest。

请求字段：

| 字段 | 类型 | 校验规则 |
|---|---|---|
| sale_price_usd | float | 大于 0 |
| exchange_rate | float | 大于 0 |
| purchase_cost_rmb | float | 大于或等于 0 |
| shipping_cost_rmb | float | 大于或等于 0 |
| commission_rate | float | 0 到 1 |
| ad_cost_usd | float | 大于或等于 0 |

### 4.2 参数校验

使用 Field 定义字段约束：

- gt：大于。
- ge：大于或等于。
- le：小于或等于。

例如：

```python
commission_rate: float = Field(
    ge=0,
    le=1
)
```

确保佣金比例处于合理范围。

当请求数据不满足模型约束时，FastAPI 自动返回 HTTP 422，不会进入接口函数的业务执行逻辑。

### 4.3 为什么使用 Pydantic？

1. 自动验证请求参数。
2. 降低手动校验代码量。
3. 提供清晰的数据结构。
4. 支持 OpenAPI 文档自动生成。
5. 在进入业务层前拦截非法数据。

## 5. API Key 身份认证

### 5.1 环境变量管理

使用 python-dotenv 读取项目根目录下的 .env 文件。

通过：

```python
PROFIT_API_KEY = os.getenv("PROFIT_API_KEY")
```

获取服务器配置的 API Key。

不将真实密钥写入 Python 源代码。

### 5.2 定义请求头

使用 APIKeyHeader：

```python
api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)
```

客户端需要在 HTTP 请求头中传递：

```text
X-API-Key: your_profit_api_key
```

auto_error=False 表示缺失请求头时不直接使用组件的默认错误，而是交给自定义验证函数处理。

### 5.3 依赖注入验证

核心函数：

```python
def verify_api_key(
    api_key: str | None = Depends(api_key_header)
):
```

Depends 自动从请求头获取 API Key，并注入验证函数。

验证逻辑分为三步：

第一步：检查服务器是否配置 API Key。

如果服务器没有配置密钥，记录错误日志并返回 HTTP 500。

第二步：检查客户端密钥。

如果客户端没有提供密钥，返回 HTTP 401。

第三步：比较密钥。

使用：

```python
hmac.compare_digest(
    api_key,
    PROFIT_API_KEY
)
```

进行安全字符串比较。

认证成功后记录日志并返回密钥。

### 5.4 接口级权限控制

通过：

```python
@app.post(
    "/profit/calculate",
    dependencies=[Depends(verify_api_key)]
)
```

将认证依赖绑定到利润计算接口。

请求执行顺序：

HTTP 请求
→ API Key 验证
→ 请求参数验证
→ 执行业务函数
→ 返回结果。

当前 /health 健康检查接口不要求 API Key。

## 6. REST API 接口设计

当前实现两个接口。

### 6.1 健康检查

接口：

GET /health

功能：

检查服务是否正常运行。

响应示例：

```json
{
    "status": "ok",
    "message": "Profit API is running"
}
```

该接口不需要 API Key。

### 6.2 商品利润计算

接口：

POST /profit/calculate

请求头：

```text
X-API-Key: your_profit_api_key
```

请求 JSON：

```json
{
    "sale_price_usd": 29.99,
    "exchange_rate": 7.2,
    "purchase_cost_rmb": 35,
    "shipping_cost_rmb": 12,
    "commission_rate": 0.15,
    "ad_cost_usd": 3
}
```

内部通过：

```python
result = calculate_profit(
    **request.model_dump()
)
```

将 Pydantic 请求模型转换为字典，再通过 ** 解包为关键字参数，调用利润计算业务函数。

### 6.3 成功响应

响应结构：

```json
{
    "status": "success",
    "analysis": {
        "revenue_rmb": 215.93,
        "purchase_cost_rmb": 35,
        "shipping_cost_rmb": 12,
        "commission_rmb": 32.39,
        "ad_cost_rmb": 21.6,
        "total_cost_rmb": 100.99,
        "profit_rmb": 114.94,
        "profit_margin": 53.23
    }
}
```

以上为项目测试案例的计算结果。

## 7. 日志系统设计

### 7.1 创建日志目录

使用 pathlib：

```python
LOG_DIR = Path(__file__).resolve().parent / "logs"

LOG_DIR.mkdir(
    parents=True,
    exist_ok=True
)
```

作用：

- 获取当前 Python 文件所在目录。
- 创建 logs 文件夹。
- 文件夹已存在时不报错。

### 7.2 日志级别

使用：

```python
logger.setLevel(logging.INFO)
```

记录 INFO 及更高级别的日志。

项目主要记录：

- API Key 认证成功。
- API Key 认证失败。
- 收到商品利润计算请求。
- 利润计算成功。
- 参数错误。
- 未预期异常。

### 7.3 日志格式

使用：

```python
"%(asctime)s | %(levelname)s | %(name)s | %(message)s"
```

记录：

- 时间。
- 日志级别。
- Logger 名称。
- 日志内容。

### 7.4 日志自动轮转

使用 RotatingFileHandler：

```python
file_handler = RotatingFileHandler(
    LOG_DIR / "profit_api.log",
    maxBytes=5 * 1024 * 1024,
    backupCount=5,
    encoding="utf-8"
)
```

配置：

- 单个日志文件最大 5 MB。
- 最多保留 5 个备份。
- UTF-8 编码。

当日志文件超过指定大小时，自动轮转，避免单个日志文件无限增长。

### 7.5 双通道日志输出

项目配置两个 Handler：

1. FileHandler：将日志写入文件。
2. StreamHandler：将日志输出到终端。

通过 logger.handlers 判断是否已经添加 Handler，避免重复注册。

通过 logger.propagate=False 避免日志继续向父 Logger 传播而产生重复输出。

## 8. 异常处理设计

系统主要处理以下异常。

| 场景 | HTTP 状态码 | 处理方式 |
|---|---:|---|
| API Key 缺失 | 401 | 拒绝请求 |
| API Key 错误 | 401 | 拒绝请求 |
| 服务器未配置 API Key | 500 | 记录错误日志 |
| Pydantic 参数校验失败 | 422 | FastAPI 自动返回校验错误 |
| 利润计算 ValueError | 422 | 返回业务参数错误 |
| 其他未预期异常 | 500 | 记录完整异常日志 |

### 8.1 ValueError 处理

使用 try-except 捕获业务计算过程中的 ValueError。

记录警告日志，并通过 HTTPException 返回 422。

### 8.2 未预期异常处理

使用 logger.exception() 记录异常堆栈。

对客户端只返回通用错误信息：

服务器内部错误，请稍后重试。

避免向客户端暴露内部程序细节。

需要注意：

API Key 依赖验证和 Pydantic 请求模型验证发生在接口函数的业务执行之前，因此不会被接口内部的 try-except 捕获。

## 9. 自动化测试设计

核心文件：test_profit_api.py

使用 Pytest 和 FastAPI TestClient 进行接口测试。

### 9.1 测试客户端

```python
client = TestClient(profit_api.app)
```

通过 TestClient 模拟 HTTP 请求，不需要启动真实网络服务器。

### 9.2 测试 API Key

使用 monkeypatch 临时替换服务器 API Key。

测试用例：

- 缺少 API Key。
- API Key 错误。
- 服务器未配置 API Key。

### 9.3 测试业务计算

使用固定测试数据：

售价：29.99 USD

汇率：7.2

采购成本：35 RMB

物流成本：12 RMB

佣金率：15%

广告费用：3 USD

验证：

- HTTP 状态码为 200。
- 利润为 114.94 RMB。
- 利润率为 53.23%。

### 9.4 测试非法参数

将 sale_price_usd 设置为 0。

预期：

HTTP 422。

说明 Pydantic 请求参数校验能够正常拦截非法数据。

### 9.5 当前测试结果

当前 test_profit_api.py 包含 6 个测试用例：

1. test_health_check
2. test_profit_calculate_success
3. test_missing_api_key
4. test_invalid_api_key
5. test_invalid_request_data
6. test_server_without_api_key

项目此前的综合测试中，利润 API 和对话历史测试共 8 项全部通过。

## 10. Java 技术对照

| Python 技术 | Java 对应概念 |
|---|---|
| FastAPI | Spring MVC / Spring Boot Web |
| Pydantic BaseModel | DTO |
| Field | Bean Validation |
| Depends | 依赖注入 |
| APIKeyHeader | 请求头认证组件 |
| HTTPException | HTTP 异常响应 |
| logging | SLF4J / Logback |
| RotatingFileHandler | RollingFileAppender |
| TestClient | MockMvc 类似的接口测试工具 |
| pytest | JUnit / 测试框架 |

### 重点理解

FastAPI 通过类型注解和依赖注入简化接口开发。

Java 开发中通常需要 Controller、Service、DTO、拦截器等多个组件。

Python 项目也可以按照类似的职责划分实现清晰的工程结构。

## 11. 项目安全设计与改进方向

### 11.1 当前已经实现

- API Key 从环境变量读取。
- 不在源代码中硬编码真实密钥。
- 使用 hmac.compare_digest 比较密钥。
- 通过 Depends 控制利润计算接口访问。
- Pydantic 校验请求数据。
- 对客户端隐藏未预期异常的内部细节。
- 通过日志记录关键事件。
- 使用日志轮转限制文件增长。

### 11.2 后续改进方向

当前 API Key 属于共享密钥认证，后续可以考虑：

1. 增加 API Key 定期轮换机制。
2. 为不同客户端配置独立密钥。
3. 增加调用频率限制。
4. 增加 HTTPS 部署。
5. 增加请求追踪 ID。
6. 增加接口访问审计。
7. 增加日志敏感信息脱敏。
8. 使用专门的密钥管理服务管理生产密钥。

以上为后续改进方向，不代表当前项目已经实现。

## 12. 面试常见问题

### 问题一：为什么使用 FastAPI？

回答：

FastAPI 基于 Python 类型注解，可以快速开发 REST API，支持 Pydantic 参数校验、依赖注入及 OpenAPI 文档自动生成。

在我的跨境电商 AI Agent 项目中，我使用 FastAPI 将商品利润计算功能封装成独立接口，使 Agent 和外部客户端都可以复用利润分析能力。

### 问题二：什么是依赖注入？

回答：

依赖注入是将一个组件需要使用的对象或功能交由框架提供，而不是在业务函数内部自行创建。

在项目中，我通过 Depends 注入 API Key 请求头解析逻辑，在利润计算接口执行前完成身份认证。

### 问题三：为什么需要 Pydantic？

回答：

Pydantic 用于定义请求数据结构和参数约束。

例如商品售价必须大于零，佣金比例必须在零到一之间。

当请求数据不符合约束时，FastAPI 会自动返回 422，防止非法数据进入业务层。

### 问题四：如何保证 API 安全？

回答：

当前主要采用 API Key 身份认证。

密钥通过环境变量配置，客户端通过 X-API-Key 请求头传递。

服务端使用 hmac.compare_digest 进行比较，并通过 FastAPI Depends 在业务执行之前完成认证。

同时使用 Pydantic 校验请求数据，并通过异常处理避免将内部错误细节暴露给客户端。

### 问题五：为什么需要日志轮转？

回答：

如果服务持续运行，日志文件会不断增长。

因此项目使用 RotatingFileHandler，设置单个日志文件最大 5 MB，保留 5 个备份文件，控制日志占用空间，并保留必要的故障排查信息。

### 问题六：如何进行 API 自动化测试？

回答：

使用 Pytest 和 FastAPI TestClient 模拟 HTTP 请求，不需要启动实际服务器。

通过 monkeypatch 临时设置测试 API Key，覆盖正常请求、认证失败、非法参数及服务器配置异常等场景。

## 13. 总结

CR AI Agent 使用 FastAPI 将跨境电商商品利润计算能力封装为 REST API。

通过 Pydantic 实现请求参数校验，通过 Depends 实现 API Key 身份认证，通过 RotatingFileHandler 实现日志轮转，并通过异常处理和 Pytest 保证接口运行质量。

核心设计思想：

接口层负责请求处理和安全控制，业务层负责利润计算，日志系统负责运行记录，测试模块负责验证接口行为。

**核心代码：** profit_api.py

**业务代码：** profit_tools.py

**测试代码：** test_profit_api.py

**项目仓库：**

https://github.com/zhengsj9/cr-ai-agent