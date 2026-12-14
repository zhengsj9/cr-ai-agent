# CR AI Agent 系统总体架构设计

## 1. 文档目的

本文档介绍 CR AI Agent 跨境电商智能体系统的总体架构、核心模块、技术选型及模块间的数据流转关系。

系统采用 Python 作为主要开发语言，结合大语言模型、Function Calling、RAG、FastAPI 和 LangGraph 等技术，实现跨境电商业务分析与智能工具调用。

## 2. 系统架构

系统按照业务职责划分为以下模块：

1. Agent 智能体模块
2. 商品利润分析模块
3. Shopify 商品数据模块
4. RAG 知识库模块
5. FastAPI 服务模块
6. LangGraph 工作流模块
7. MCP 工具通信模块

各模块通过 Python 函数调用、API 接口及数据文件协作。

## 3. 核心技术架构

| 架构层 | 技术组件 | 主要职责 |
|---|---|---|
| 模型层 | DeepSeek / OpenAI 兼容 API | 自然语言理解与回答 |
| Agent 层 | Function Calling | 工具识别、调用及结果整合 |
| 工作流层 | LangGraph | 状态管理、条件路由、异常处理 |
| 检索层 | Sentence Transformers | 文本向量化 |
| 向量存储层 | ChromaDB | 商品知识向量存储与检索 |
| 服务层 | FastAPI | 提供 HTTP API |
| 数据层 | JSON、CSV | 商品数据存储 |
| 安全层 | API Key、环境变量 | 接口身份验证与密钥管理 |
| 测试层 | Pytest | 自动化功能测试 |

## 4. 核心模块设计

### 4.1 Agent 智能体模块

核心文件：main3.py

主要职责：

- 初始化 OpenAI 兼容模型客户端。
- 读取环境变量中的模型配置。
- 定义 Function Calling 工具 Schema。
- 根据模型返回的工具调用请求执行 Python 函数。
- 将工具执行结果返回给模型。
- 管理多轮对话历史。
- 控制历史对话长度。
- 统计 Token 使用量和 API 调用成本。

核心执行流程：

用户输入 → 模型请求 → 工具判断 → 工具执行 → 结果返回 → AI 最终回答。

### 4.2 商品利润分析模块

核心文件：profit_tools.py

提供三个核心业务能力：

- calculate_profit：计算商品利润、总成本及利润率。
- convert_currency：实现 USD 与 RMB 双向换算。
- analyze_margin：分析商品实际利润率是否达到目标。

利润计算考虑商品售价、汇率、采购成本、物流成本、平台佣金和广告费用。

该模块可以被 Agent 直接调用，也可以被 FastAPI 服务复用。

### 4.3 Shopify 商品数据模块

核心文件：

- shopify_products.py
- shopify_product_tools.py

主要职责：

- 通过 Shopify Admin GraphQL API 获取商品数据。
- 使用 Access Token 进行 API 请求认证。
- 支持商品分页读取。
- 将商品数据保存为 JSON 和 CSV。
- 通过商品 ID 查询本地保存的商品快照。

其中，shopify_products.py 负责远程数据采集，shopify_product_tools.py 负责从本地 JSON 数据中查询商品。

### 4.4 RAG 知识库模块

核心文件：

- vector_store.py
- rag_vector_chat.py

技术组件：

- Embedding：sentence-transformers/all-MiniLM-L6-v2
- 向量数据库：ChromaDB
- 相似度算法：Cosine Similarity

主要流程：

1. 读取商品 CSV 数据。
2. 将商品属性组合成文本。
3. 使用 Embedding 模型生成向量。
4. 将向量、商品文本及 Metadata 写入 ChromaDB。
5. 用户提出问题后生成查询向量。
6. 检索最相关的商品资料。
7. 将检索结果构建成上下文。
8. 调用大语言模型生成回答。

当前检索逻辑最多返回 3 条相关商品记录。

### 4.5 FastAPI 服务模块

核心文件：profit_api.py

提供两个 HTTP 接口：

| 接口 | 方法 | 作用 |
|---|---|---|
| /health | GET | 服务健康检查 |
| /profit/calculate | POST | 商品利润计算 |

主要设计：

- 使用 Pydantic 定义请求数据模型。
- 使用 APIKeyHeader 获取请求头中的 API Key。
- 使用 Depends 实现接口依赖认证。
- 使用 hmac.compare_digest 比较密钥。
- 使用 RotatingFileHandler 实现日志轮转。
- 对参数错误和服务器异常进行处理。

其中，利润计算接口需要通过 API Key 认证，健康检查接口不要求 API Key。

### 4.6 LangGraph 工作流模块

核心文件：error_handling.py

使用 StateGraph 管理商品分析流程。

主要节点：

1. clean：清理用户输入。
2. classify：识别商品分类。
3. process：执行业务处理。
4. error_handler：处理异常。
5. format：统一输出结果。

通过 add_conditional_edges 根据 State 中的 status 决定后续执行路径。

正常流程进入结果输出节点，异常流程进入错误处理节点。

### 4.7 MCP 工具通信模块

核心文件：

- mcp_server.py
- mcp_client.py
- mcp_ai_client.py

用于实现 MCP Server、Client 及 AI 客户端之间的工具通信能力。

## 5. 模块关系与数据流

### 5.1 Agent 工具调用

用户输入
→ OpenAI 兼容模型客户端
→ Function Calling
→ Python 业务工具
→ 工具执行结果
→ 模型组织最终回答

### 5.2 RAG 检索

商品 CSV
→ Embedding 模型
→ 向量生成
→ ChromaDB
→ 相似度检索
→ 上下文构建
→ 大语言模型回答

### 5.3 API 调用

客户端请求
→ FastAPI
→ API Key 验证
→ Pydantic 参数校验
→ 利润计算工具
→ JSON 响应

## 6. 安全设计

1. API Key 和 Shopify Secret 通过环境变量管理。
2. 不在源代码中硬编码真实密钥。
3. `.env` 文件加入 Git 忽略规则。
4. API 接口执行身份验证。
5. 请求参数执行数据校验。
6. 记录关键业务日志。
7. 使用日志轮转控制日志文件大小。

## 7. 异常处理设计

系统针对不同业务场景进行异常处理：

- 参数错误：使用 ValueError 或 Pydantic 校验。
- API 认证失败：返回 HTTP 401。
- 服务端密钥缺失：返回 HTTP 500。
- 利润业务参数错误：返回 HTTP 422。
- 未预期服务异常：记录异常日志并返回 HTTP 500。
- LangGraph 节点异常：更新 State 并进入错误处理节点。

## 8. 当前项目状态与后续规划

当前已实现：

- AI Agent 工具注册及调用。
- 多轮对话历史管理。
- Token 使用量和成本统计。
- 商品利润分析。
- Shopify 商品数据读取及本地查询。
- RAG 商品知识库检索。
- FastAPI 利润分析接口。
- LangGraph 条件路由和异常处理。
- MCP Server 与 Client。
- 核心自动化测试。

当前项目以本地开发和功能验证为主，尚未完成公网部署。

后续规划：

- 完善模块之间的统一集成。
- 增加端到端业务测试。
- 完善服务部署和运行监控。
- 完善项目演示与技术文档。

---

**项目名称：** CR AI Agent

**代码仓库：** https://github.com/zhengsj9/cr-ai-agent

**主要开发语言：** Python