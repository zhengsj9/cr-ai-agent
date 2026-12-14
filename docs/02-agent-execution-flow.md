# CR AI Agent — AI Agent 核心执行流程设计

## 1. 文档目的

本文档介绍 CR AI Agent 智能体的核心执行机制，包括模型初始化、工具注册、Function Calling、多工具协同、多轮对话管理、Token 统计及 API 成本计算。

核心代码文件：main3.py

系统采用 OpenAI SDK 兼容客户端调用配置的大语言模型，通过 Function Calling 将模型的工具调用决策与 Python 业务逻辑连接，实现跨境电商业务智能分析。

## 2. 核心执行架构

系统采用以下执行流程：

用户输入
    ↓
初始化对话上下文
    ↓
调用大语言模型
    ↓
模型分析用户需求
    ↓
判断是否需要调用工具
    ↓
    ├── 不需要工具
    │       ↓
    │   返回 AI 最终回答
    │
    └── 需要调用工具
            ↓
        解析工具名称和参数
            ↓
        检查工具是否注册
            ↓
        执行对应 Python 函数
            ↓
        保存工具执行结果
            ↓
        将结果返回大语言模型
            ↓
        模型继续分析
            ↓
        返回最终回答

## 3. 模型客户端初始化

### 3.1 环境变量读取

代码位置：main3.py

使用 python-dotenv 加载项目根目录中的 .env 文件。

通过 os.getenv() 获取：

- OPENAI_API_KEY：模型 API 密钥。
- OPENAI_BASE_URL：模型 API 地址。
- OPENAI_MODEL：模型名称。

代码逻辑：

1. 加载环境变量。
2. 获取模型连接配置。
3. 检查必要配置是否完整。
4. 配置缺失时抛出异常，阻止程序继续运行。

### 3.2 初始化模型客户端

使用 OpenAI SDK 创建客户端。

关键配置：

- API Key：身份认证。
- Base URL：指定模型服务地址。
- Timeout：60 秒超时。
- Max Retries：最多重试 2 次。

这样可以统一管理模型调用配置，并使用兼容 OpenAI 接口格式的模型服务。

## 4. Function Calling 工具注册

### 4.1 工具注册设计

系统通过 tools 列表向大语言模型声明可以使用的工具。

当前注册五个业务工具：

| 工具名称 | 业务功能 |
|---|---|
| calculate_profit | 商品利润计算 |
| convert_currency | 美元与人民币换算 |
| analyze_margin | 商品利润率分析 |
| generate_product_listing | Amazon 商品 Listing 生成 |
| get_shopify_product | Shopify 商品查询 |

### 4.2 工具参数 Schema

每个工具都定义：

- name：工具名称。
- description：工具用途。
- parameters：参数结构。
- properties：具体参数及数据类型。
- required：必填参数。
- additionalProperties：是否允许额外参数。

例如 calculate_profit 需要：

- sale_price_usd
- exchange_rate
- purchase_cost_rmb
- shipping_cost_rmb
- commission_rate
- ad_cost_usd

工具 Schema 相当于模型与 Python 业务函数之间的调用契约。

### 4.3 为什么需要 Schema？

大语言模型需要知道：

1. 有哪些工具可以调用。
2. 每个工具分别能完成什么任务。
3. 调用工具需要提供哪些参数。
4. 参数应该使用什么数据类型。

通过 Schema，模型可以根据用户需求选择合适的工具，并生成符合约定的参数。

## 5. 工具执行映射

### 5.1 available_functions 设计

项目通过 Python 字典建立工具名称与实际函数之间的映射。

例如：

calculate_profit → calculate_profit 函数

convert_currency → convert_currency 函数

analyze_margin → analyze_margin 函数

generate_product_listing → generate_product_listing 函数

get_shopify_product → find_shopify_product 函数

### 5.2 为什么要建立映射？

模型返回的是工具名称和参数，而不是直接执行 Python 代码。

因此，程序需要通过映射关系找到真正的 Python 函数。

这样可以：

- 统一管理工具。
- 避免直接执行模型生成的任意代码。
- 控制允许调用的业务函数。
- 方便增加或替换业务工具。

## 6. Agent 核心执行函数 run_agent()

run_agent(messages) 是整个 Agent 的核心调度函数。

它负责模型调用、工具执行、结果回传和最终回答。

### 6.1 初始化 Token 统计变量

执行模型请求前，初始化统计变量：

- total_prompt_tokens：累计输入 Token。
- total_completion_tokens：累计输出 Token。
- total_tokens：累计总 Token。
- total_cache_hit_tokens：缓存命中 Token。
- total_cache_miss_tokens：缓存未命中 Token。

这些数据用于统计一次 Agent 任务的模型使用情况。

### 6.2 调用大语言模型

通过 client.chat.completions.create() 发送请求。

主要参数：

- model：指定模型。
- messages：完整对话历史。
- tools：可用工具列表。
- tool_choice：auto，允许模型自主决定是否调用工具。

模型会根据用户问题和工具描述判断是否需要执行业务函数。

### 6.3 判断是否需要调用工具

程序读取模型返回的 assistant_message。

判断：

如果 assistant_message.tool_calls 不存在或为空，说明模型不需要调用工具，可以直接返回最终回答。

如果存在 tool_calls，则进入 Function Calling 执行流程。

### 6.4 解析工具调用请求

程序读取：

- function.name：模型选择的工具名称。
- function.arguments：模型生成的 JSON 参数。

使用 json.loads() 将 JSON 参数转换为 Python 字典。

例如模型返回：

{
    "name": "calculate_profit",
    "arguments": {
        "sale_price_usd": 29.99,
        "exchange_rate": 7.2,
        "purchase_cost_rmb": 35,
        "shipping_cost_rmb": 12,
        "commission_rate": 0.15,
        "ad_cost_usd": 3
    }
}

转换后就可以通过 Python 函数执行。

### 6.5 工具白名单校验

程序首先检查工具名称是否存在于 available_functions 字典中。

如果工具不存在，抛出 ValueError。

这样可以限制模型只能调用程序明确注册的业务工具。

### 6.6 执行 Python 业务函数

根据工具名称获取对应函数。

使用：

function_to_call(**arguments)

将参数字典展开为关键字参数，执行对应 Python 函数。

例如：

calculate_profit(
    sale_price_usd=29.99,
    exchange_rate=7.2,
    purchase_cost_rmb=35,
    shipping_cost_rmb=12,
    commission_rate=0.15,
    ad_cost_usd=3
)

Python 负责执行实际计算，避免让大语言模型直接承担精确财务计算。

### 6.7 将工具结果返回模型

Python 函数执行完成后，将结果通过 messages.append() 添加到对话历史。

工具结果消息包含：

- role：tool。
- tool_call_id：对应的工具调用 ID。
- content：JSON 格式的工具执行结果。

通过 tool_call_id，模型可以识别工具结果对应哪一次调用。

使用 json.dumps() 将结果转换成 JSON 字符串，并设置 ensure_ascii=False，保留中文内容。

### 6.8 多轮工具协同

工具结果加入 messages 后，程序继续下一轮模型请求。

模型可以根据前一个工具的真实执行结果，决定是否调用其他工具。

例如：

第一步：计算商品利润。

第二步：根据利润结果分析利润率。

第三步：模型根据工具结果组织经营分析报告。

程序通过循环实现多轮模型请求。

当前代码最多允许五轮模型请求，超过限制会抛出 RuntimeError。

## 7. 多轮对话记忆管理

### 7.1 messages 对话历史

系统使用 messages 列表保存对话内容。

常见角色：

- system：系统提示词。
- user：用户问题。
- assistant：AI 回复。
- tool：Python 工具执行结果。

每次用户提问时，将用户消息加入 messages。

模型调用时，将完整对话历史传递给模型。

### 7.2 trim_conversation_history()

项目使用 trim_conversation_history() 控制历史对话长度。

当前配置：

max_turns=5

主要逻辑：

1. 检查消息列表是否为空。
2. 保留 system 系统提示词。
3. 查找所有 user 消息的位置。
4. 判断是否超过五轮。
5. 找到最近五轮对话的起始位置。
6. 删除更早的历史消息。

这样可以减少不必要的上下文输入，控制 Token 使用量。

### 7.3 reset 对话重置

用户输入 reset 后：

messages = [messages[0]]

保留 system 系统提示词，清空其他对话内容。

### 7.4 exit 退出

用户输入 exit 后，退出交互循环。

## 8. Token 统计与 API 成本计算

### 8.1 Token 统计

程序从模型返回的 usage 对象中读取：

- prompt_tokens
- completion_tokens
- total_tokens

并累计统计。

### 8.2 缓存统计

程序通过 read_usage_field() 兼容读取不同形式的 Usage 字段。

优先读取：

- prompt_cache_hit_tokens
- prompt_cache_miss_tokens

如果字段不存在，则尝试从 prompt_tokens_details.cached_tokens 读取缓存命中数量。

无法取得缓存命中明细时，将缺失部分按缓存未命中估算，并提示统计信息不完整。

### 8.3 API 成本计算

通过 calculate_api_cost() 计算：

输入成本：

缓存命中 Token × 缓存命中单价
+
缓存未命中 Token × 缓存未命中单价

输出成本：

输出 Token × 输出单价

总成本：

输入成本 + 输出成本

所有 Token 单价均按百万 Token 计价。

当前代码配置了 peak 和 off_peak 两套价格参数。这些是项目中的配置值，不应直接视为模型供应商当前的实时官方报价。

## 9. 异常与调用次数控制

当前代码主要通过以下方式控制异常：

1. 模型连接设置超时时间。
2. 模型请求配置重试次数。
3. 工具名称执行白名单校验。
4. 限制最多五轮模型请求。
5. 超过调用次数后抛出 RuntimeError。
6. 主程序通过 try/except 捕获执行异常。

需要注意：当前工具函数内部的异常如果没有在工具执行处单独捕获，会向上层传播。

## 10. Java 技术对照

对于熟悉 Java 的开发者，可以这样理解：

| Python Agent 组件 | Java 对应概念 |
|---|---|
| tools Schema | 接口参数契约 |
| available_functions | Map 工具注册表 |
| run_agent() | 业务编排 Service |
| calculate_profit() | 业务 Service 方法 |
| messages | 对话上下文对象 |
| trim_conversation_history() | 上下文生命周期管理 |
| try/except | try/catch |
| json.loads() | JSON 反序列化 |
| json.dumps() | JSON 序列化 |

核心思想：

将模型决策与具体业务执行分离，通过工具注册和统一调度实现可扩展的 Agent 系统。

## 11. 面试回答

### 问题一：你是如何实现 Function Calling 的？

回答：

我首先定义工具 Schema，描述工具名称、用途及参数结构，然后通过 available_functions 建立工具名称与 Python 函数的映射关系。

用户提出需求后，我将对话历史和工具列表发送给大语言模型，由模型判断是否需要调用工具。

如果模型返回工具调用请求，程序解析工具名称和 JSON 参数，通过白名单校验后执行对应 Python 函数，再将执行结果返回模型，由模型生成最终回答。

### 问题二：如何实现多工具协同？

回答：

通过 Agent 执行循环实现。

模型可以先调用利润计算工具，再根据工具返回的真实数据决定是否调用利润率分析工具。

每次工具执行结果都会加入 messages，并通过 tool_call_id 与对应调用关联。

这样模型就可以基于前一个工具的结果继续执行后续任务。

### 问题三：如何管理多轮对话？

回答：

使用 messages 列表保存 system、user、assistant 和 tool 消息。

每次请求模型之前，通过 trim_conversation_history() 保留系统提示词和最近五轮用户对话，避免历史消息无限增长，同时控制上下文 Token 消耗。

### 问题四：如何控制 Agent 的调用成本？

回答：

我在 Agent 中增加了 Token 统计与成本计算模块。

通过模型返回的 usage 统计输入 Token、输出 Token、缓存命中和缓存未命中数量，再根据配置的单价计算 API 调用成本。

另外通过限制对话历史长度和模型请求轮数，控制不必要的 Token 消耗。

## 12. 当前代码检查与待修复事项

## 13. 总结

CR AI Agent 通过 Function Calling 实现模型决策与 Python 业务逻辑的连接。

通过工具注册、工具映射、统一调度、多轮对话记忆及 Token 成本统计，形成了一个具备业务工具调用能力的 AI Agent。

核心设计思想：

模型负责理解和决策，Python 负责执行真实业务，Agent 负责协调整个执行流程。

**核心代码：** main3.py

**项目仓库：** https://github.com/zhengsj9/cr-ai-agent