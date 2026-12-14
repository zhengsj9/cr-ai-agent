# CR AI Agent — 跨境电商 AI 智能体系统

## 1. 项目简介

CR AI Agent 是一个面向跨境电商业务场景开发的 AI 智能体系统，基于 Python 构建，集成大语言模型、Function Calling、RAG 知识检索、Shopify 商品数据处理及自动化业务分析能力。

项目通过 Agent 工具调用，将商品利润计算、商品信息查询、Listing 处理和知识库检索等业务能力整合到统一的智能体工作流中。

## 2. 核心功能

### 2.1 AI Agent 智能工具调用

- 基于 OpenAI 兼容接口接入大语言模型。
- 使用 Function Calling 实现工具注册、识别与调用。
- 支持多个业务工具协同执行。
- 实现多轮对话历史管理。
- 对历史对话进行上下文裁剪，控制模型输入长度。
- 统计模型 Token 使用量及 API 调用成本。

### 2.2 商品利润分析

开发独立的商品利润计算工具，综合考虑：

- 商品销售价格（USD）
- 商品采购成本（RMB）
- 国际物流成本（RMB）
- 平台佣金
- 广告费用（USD）
- 汇率转换

自动计算商品收入、总成本、利润及利润率。

### 2.3 Shopify 商品数据集成

- 集成 Shopify 商品数据读取能力。
- 使用 API 获取商品信息。
- 支持商品数据保存为 JSON 和 CSV。
- 将商品查询能力封装为 Agent 工具。

### 2.4 RAG 知识库检索

- 使用 Sentence Transformers 生成文本 Embedding。
- 使用 ChromaDB 存储和检索向量数据。
- 基于语义相似度检索相关商品信息。
- 将检索结果作为上下文交给大语言模型生成回答。

### 2.5 FastAPI 服务

将利润计算能力封装为 REST API：

- 提供健康检查接口。
- 提供商品利润计算接口。
- 使用 API Key 进行身份认证。
- 使用 Pydantic 进行请求数据校验。
- 使用 RotatingFileHandler 实现日志记录与自动轮转。
- 对业务异常和服务器异常进行处理。

### 2.6 LangGraph 工作流与异常处理

- 使用 StateGraph 管理工作流状态。
- 使用条件路由控制节点执行路径。
- 通过 try-except 捕获节点异常。
- 使用统一错误处理节点处理异常状态。
- 实现正常业务流程与异常业务流程分离。

### 2.7 MCP 工具通信

- 实现 MCP Server。
- 实现 MCP Client。
- 支持通过 MCP 协议组织工具调用。

## 3. 技术架构

| 技术分类 | 使用技术 |
|---|---|
| 开发语言 | Python |
| 大语言模型 | DeepSeek / OpenAI 兼容 API |
| Agent 框架 | LangChain、LangGraph |
| 工具调用 | Function Calling |
| 知识检索 | RAG、Embedding |
| 向量数据库 | ChromaDB |
| Embedding | Sentence Transformers |
| API 服务 | FastAPI、Pydantic、Uvicorn |
| 工具通信 | MCP |
| 自动化测试 | Pytest |
| 版本管理 | Git、GitHub |

## 4. 项目目录

```text
cr-ai-agent/
├── main.py
├── main2.py
├── main3.py
├── profit_tools.py
├── profit_api.py
├── listing_tools.py
├── batch_listing.py
├── product_analysis.py
├── shopify_products.py
├── shopify_product_tools.py
├── shopify_approval_records.json
├── vector_store.py
├── vector_search.py
├── rag_chat.py
├── rag_vector_chat.py
├── embedding_search.py
├── retriever.py
├── mcp_server.py
├── mcp_client.py
├── mcp_ai_client.py
├── error_handling.py
├── conditional_routing.py
├── test_profit_api.py
├── test_conversation_history.py
├── products.csv
├── requirements.txt
└── .gitignore
```

## 5. 环境配置

### 5.1 环境要求

- Python 3.14（当前开发环境）
- pip
- Git

### 5.2 克隆项目

```bash
git clone https://github.com/zhengsj9/cr-ai-agent.git
cd cr-ai-agent
```

### 5.3 创建虚拟环境

```bash
python -m venv .venv
```

Windows PowerShell：

```powershell
.\.venv\Scripts\Activate.ps1
```

### 5.4 安装依赖

```bash
python -m pip install -r requirements.txt
```

### 5.5 配置环境变量

在项目根目录创建 `.env` 文件，并填写自己的服务配置：

```env
OPENAI_API_KEY=your_api_key
OPENAI_BASE_URL=your_api_base_url
OPENAI_MODEL=your_model_name

SHOPIFY_SHOP=your_shop_name
SHOPIFY_CLIENT_ID=your_shopify_client_id
SHOPIFY_CLIENT_SECRET=your_shopify_client_secret

PROFIT_API_KEY=your_profit_api_key
```

注意：以上均为配置占位符，请根据实际服务填写。不要将真实 API Key、Shopify Secret 或 `.env` 文件提交到 GitHub。

## 6. 项目运行

### 6.1 启动 AI Agent

```bash
python main3.py
```

### 6.2 运行 LangGraph 异常处理示例

```bash
python error_handling.py
```

### 6.3 启动利润分析 API

```bash
python -m uvicorn profit_api:app --reload
```

接口文档：

```text
http://127.0.0.1:8000/docs
```

健康检查：

```text
http://127.0.0.1:8000/health
```

利润计算接口：

```text
POST /profit/calculate
```

请求头需要提供：

```text
X-API-Key: your_profit_api_key
```

## 7. 自动化测试

运行利润 API 和对话历史测试：

```bash
python -m pytest -v test_profit_api.py test_conversation_history.py
```

已验证的测试内容：

- API 健康检查。
- 利润计算结果。
- API Key 缺失及错误处理。
- 非法请求数据校验。
- 服务器密钥配置异常。
- 多轮对话历史裁剪。
- 历史记录不足时的处理。

当前已完成 8 项相关自动化测试。

## 8. 项目业务验证

利润计算测试案例：

| 参数 | 数值 |
|---|---:|
| 商品售价 | $29.99 |
| 汇率 | 7.2 |
| 采购成本 | ¥35 |
| 物流成本 | ¥12 |
| 平台佣金率 | 15% |
| 广告费用 | $3 |

测试结果：

| 指标 | 结果 |
|---|---:|
| 商品利润 | ¥114.94 |
| 利润率 | 53.23% |

以上为项目测试案例，不代表实际经营收益。

## 9. 项目安全设计

- 通过环境变量管理 API 密钥。
- 使用 API Key 验证接口调用身份。
- 对请求参数进行数据校验。
- 对异常进行日志记录。
- 使用日志轮转限制日志文件增长。
- 通过 `.gitignore` 排除虚拟环境、密钥文件和本地运行数据。

## 10. 项目状态

项目已完成核心功能开发及本地测试，代码托管于 GitHub。

当前以本地开发和功能验证为主，尚未完成公网部署。

GitHub：

https://github.com/zhengsj9/cr-ai-agent
