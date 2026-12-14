import os
import json

from dotenv import load_dotenv
from openai import OpenAI

from profit_tools import calculate_profit, convert_currency, analyze_margin
from listing_tools import generate_product_listing


from shopify_product_tools import find_shopify_product

# ==================================
# 第一部分：加载环境配置
# ==================================

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
base_url = os.getenv("OPENAI_BASE_URL")
model_name = os.getenv("OPENAI_MODEL")

if not api_key or not base_url or not model_name:
    raise ValueError("请检查.env配置")


# ==================================
# 第二部分：创建AI客户端
# ==================================

client = OpenAI(api_key=api_key, base_url=base_url, timeout=60.0, max_retries=2)


# ==================================
# 第三部分：定义AI可以使用的工具
# ==================================

tools = [
    # ==================================
    # 工具一：商品利润计算
    # ==================================
    {
        "type": "function",
        "function": {
            "name": "calculate_profit",
            "description": "计算跨境电商商品利润、总成本和利润率",
            "parameters": {
                "type": "object",
                "properties": {
                    "sale_price_usd": {"type": "number", "description": "商品美元售价"},
                    "exchange_rate": {
                        "type": "number",
                        "description": "美元兑人民币汇率",
                    },
                    "purchase_cost_rmb": {
                        "type": "number",
                        "description": "人民币采购成本",
                    },
                    "shipping_cost_rmb": {
                        "type": "number",
                        "description": "人民币物流成本",
                    },
                    "commission_rate": {
                        "type": "number",
                        "description": "平台佣金比例，例如15%填写0.15",
                    },
                    "ad_cost_usd": {"type": "number", "description": "美元广告费用"},
                },
                "required": [
                    "sale_price_usd",
                    "exchange_rate",
                    "purchase_cost_rmb",
                    "shipping_cost_rmb",
                    "commission_rate",
                    "ad_cost_usd",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_shopify_product",
            "description": "根据商品ID查询Shopify商品信息",
            "parameters": {
                "type": "object",
                "properties": {"product_id": {"type": "string"}},
                "required": ["product_id"],
                "additionalProperties": False,
            },
        },
    },
    # ==================================
    # 工具二：货币换算
    # ==================================
    {
        "type": "function",
        "function": {
            "name": "convert_currency",
            "description": "将美元和人民币相互换算",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {"type": "number", "description": "需要换算的金额"},
                    "exchange_rate": {
                        "type": "number",
                        "description": "美元兑人民币汇率",
                    },
                    "from_currency": {
                        "type": "string",
                        "enum": ["USD", "RMB"],
                        "description": "原始货币",
                    },
                    "to_currency": {
                        "type": "string",
                        "enum": ["USD", "RMB"],
                        "description": "目标货币",
                    },
                },
                "required": ["amount", "exchange_rate", "from_currency", "to_currency"],
                "additionalProperties": False,
            },
        },
    },
    # ==================================
    # 工具三：利润率分析
    # ==================================
    {
        "type": "function",
        "function": {
            "name": "analyze_margin",
            "description": "分析商品实际利润率，并判断是否达到目标",
            "parameters": {
                "type": "object",
                "properties": {
                    "profit_rmb": {"type": "number", "description": "商品利润，人民币"},
                    "revenue_rmb": {
                        "type": "number",
                        "description": "商品销售收入，人民币",
                    },
                    "target_margin_percent": {
                        "type": "number",
                        "description": "目标利润率，例如20代表20%",
                    },
                },
                "required": ["profit_rmb", "revenue_rmb"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_product_listing",
            "description": (
                "根据商品编号生成美国Amazon商品Listing。"
                "当用户要求生成、优化Amazon商品标题、"
                "五点描述或关键词时调用。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "string",
                        "description": "商品编号，例如P001、P002、P003",
                    }
                },
                "required": ["product_id"],
                "additionalProperties": False,
            },
        },
    },
]


# ==================================
# 第四部分：工具执行映射
# ==================================

available_functions = {
    "calculate_profit": calculate_profit,
    "convert_currency": convert_currency,
    "analyze_margin": analyze_margin,
    "generate_product_listing": generate_product_listing,
    # Shopify 商品查询
    "get_shopify_product": find_shopify_product,
}

# ==================================
# DeepSeek API 成本配置
# ==================================

# 默认使用高峰价格，避免低估成本
# 空闲时段可改为 "off_peak"
DEEPSEEK_PRICE_PERIOD = "peak"

DEEPSEEK_PRICES = {
    "peak": {"cache_hit": 0.006, "cache_miss": 0.30, "output": 1.20},
    "off_peak": {"cache_hit": 0.003, "cache_miss": 0.15, "output": 0.60},
}


# 兼容读取 DeepSeek Usage 对象中的字段
def read_usage_field(obj, field_name):

    if obj is None:
        return None

    value = getattr(obj, field_name, None)

    if value is not None:
        return value

    if hasattr(obj, "model_dump"):
        data = obj.model_dump()
        return data.get(field_name)

    return None


# ==================================
# API 成本计算函数
# ==================================


def calculate_api_cost(cache_hit_tokens, cache_miss_tokens, output_tokens):

    prices = DEEPSEEK_PRICES[DEEPSEEK_PRICE_PERIOD]

    input_cost = (
        cache_hit_tokens * prices["cache_hit"]
        + cache_miss_tokens * prices["cache_miss"]
    ) / 1_000_000

    output_cost = (output_tokens * prices["output"]) / 1_000_000

    return {
        "input_cost": input_cost,
        "output_cost": output_cost,
        "total_cost": input_cost + output_cost,
    }


# ==================================
# 对话历史管理
# ==================================

def get_message_role(message):

    if isinstance(message, dict):
        return message.get("role")

    return getattr(message, "role", None)


def trim_conversation_history(messages, max_turns=5):

    # 保留系统提示词
    if not messages:
        return

    if get_message_role(messages[0]) != "system":
        return

    # 找到所有用户消息的位置
    user_positions = [
        i
        for i, message in enumerate(messages)
        if get_message_role(message) == "user"
    ]

    # 不超过指定轮数，不需要清理
    if len(user_positions) <= max_turns:
        return

    # 找到最近5轮对话的起始位置
    start_index = user_positions[-max_turns]

    # 删除旧对话，保留系统提示词
    del messages[1:start_index]

    print(
        f"\n历史对话已优化，保留最近 {max_turns} 轮。"
    )


# ==================================
# 第五部分：Agent运行函数
# ==================================


def run_agent(messages):

    # ==============================
    # Token 累计统计
    # ==============================

    total_prompt_tokens = 0
    total_completion_tokens = 0
    total_tokens = 0

    total_cache_hit_tokens = 0
    total_cache_miss_tokens = 0

    cache_details_available = True

    # 最多允许5轮模型请求
    for step in range(5):

        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            extra_body={
                "thinking": {
                    "type": "disabled"
                }
            }
        )

        # ==============================
        # 统计本轮 Token
        # ==============================

        usage = response.usage

        if usage:

            prompt_tokens = usage.prompt_tokens or 0
            completion_tokens = usage.completion_tokens or 0

            total_prompt_tokens += prompt_tokens
            total_completion_tokens += completion_tokens

            total_tokens += (
                usage.total_tokens
                or prompt_tokens + completion_tokens
            )

            # 获取缓存命中 Token
            cache_hit = read_usage_field(
                usage,
                "prompt_cache_hit_tokens"
            )

            if cache_hit is None:

                details = read_usage_field(
                    usage,
                    "prompt_tokens_details"
                )

                cache_hit = read_usage_field(
                    details,
                    "cached_tokens"
                )

            if cache_hit is None:

                cache_details_available = False
                cache_hit = 0

            cache_hit = int(cache_hit)

            # 获取缓存未命中 Token
            cache_miss = read_usage_field(
                usage,
                "prompt_cache_miss_tokens"
            )

            if cache_miss is None:
                cache_miss = max(
                    prompt_tokens - cache_hit,
                    0
                )

            total_cache_hit_tokens += cache_hit
            total_cache_miss_tokens += int(cache_miss)

        assistant_message = response.choices[0].message

        # AI回答完成
        if not assistant_message.tool_calls:

            answer = assistant_message.content or ""

            messages.append({
                "role": "assistant",
                "content": answer
            })
            trim_conversation_history(
            messages,
            max_turns=5
                )

            # ==============================
            # 计算本次任务 API 成本
            # ==============================

            cost = calculate_api_cost(
                total_cache_hit_tokens,
                total_cache_miss_tokens,
                total_completion_tokens
            )

            print("\n========== AI Agent 成本统计 ==========")

            print("模型：", model_name)

            print("计价时段：", DEEPSEEK_PRICE_PERIOD)

            print("输入 Token：", total_prompt_tokens)

            print("缓存命中 Token：", total_cache_hit_tokens)

            print("缓存未命中 Token：", total_cache_miss_tokens)

            print("输出 Token：", total_completion_tokens)

            print("总 Token：", total_tokens)

            print("--------------------------------")

            print(
                f"输入成本：${cost['input_cost']:.10f}"
            )

            print(
                f"输出成本：${cost['output_cost']:.10f}"
            )

            print("--------------------------------")

            print(
                f"本次 API 总成本：${cost['total_cost']:.10f}"
            )

            if not cache_details_available:
                print(
                    "注意：缓存明细未完整返回，"
                    "缺少明细的输入按缓存未命中估算。"
                )

            return answer

        # ==============================
        # 执行 Function Calling
        # ==============================

        messages.append(assistant_message)

        for tool_call in assistant_message.tool_calls:

            function_name = tool_call.function.name

            arguments = json.loads(
                tool_call.function.arguments
            )

            print(f"\nAI决定调用工具：{function_name}")
            print("工具参数：", arguments)

            if function_name not in available_functions:
                raise ValueError("不允许调用该工具")

            function_to_call = available_functions[
                function_name
            ]

            function_result = function_to_call(
                **arguments
            )

            print("Python计算结果：", function_result)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(
                    function_result,
                    ensure_ascii=False
                )
            })

    raise RuntimeError("Agent工具调用次数超过限制")

# ==================================
# 第六部分：程序入口
# ==================================


def main():

    print("==============================")
    print("跨境电商 AI 智能助手")
    print("==============================")

    print("输入 exit 可以退出程序")
    print("输入 reset 可以清空当前对话")

    # 创建对话历史
    messages = [
        {
            "role": "system",
            "content": """
你是一个专业的跨境电商AI经营分析助手。

你拥有五个Python工具：

1. calculate_profit：计算商品利润。
2. convert_currency：进行货币换算。
3. analyze_margin：分析利润率。
4. generate_product_listing：生成Amazon商品Listing。
5. get_shopify_product：
   根据 Shopify 商品 ID 查询商品信息。

工作规则：

1. 理解用户需求。
2. 缺少必要参数时，主动询问用户。
3. 不允许猜测缺失的业务数据。
4. 用户补充参数后，结合之前的对话继续分析。
5. 需要计算时调用对应Python工具。
6. 后续工具使用前面工具返回的真实结果。
7. 最终使用中文生成经营分析报告。
8. 明确说明没有纳入计算的成本。
8. 当用户要求生成Amazon Listing时，调用
   generate_product_listing工具。

9. 当用户只提供商品编号时，使用该编号生成Listing。

10. 如果用户询问利润，则调用利润分析工具。

11. 如果用户同时要求生成Listing和计算利润，

9. 不得编造行业平均利润率或市场数据。
10. 如果没有行业数据，不得声称商品利润率高于行业平均水平。
11. 所有利润计算必须以Python工具返回结果为准。
12. 用户明确表示不考虑某些成本时，
    按用户指定的计算范围进行分析。
13. 不得将理论利润等同于实际净利润。
14. 如果建议增加广告预算或降低售价，
    必须说明这是经营建议，不能直接保证利润增长。
15. 缺少必要参数时必须主动询问，
    不得擅自假设。

""",
        }
    ]

    # 持续接收用户输入
    while True:

        question = input("\n请输入你的问题：")

        # 去除首尾空格
        question = question.strip()

        # 判断是否为空
        if not question:
            print("问题不能为空，请重新输入。")
            continue

        # 输入exit退出
        if question.lower() == "exit":
            print("感谢使用，再见！")
            break

        # 输入reset清空对话
        if question.lower() == "reset":

            messages = [messages[0]]

            print("当前对话已经清空。")
            continue



        # 保存用户本次输入
        messages.append({
            "role": "user",
            "content": question
        })

        # 请求模型之前，先优化对话历史
        trim_conversation_history(
            messages,
            max_turns=5
        )

        print("\nAI正在思考，请稍候...\n")


        # 将优化后的对话历史交给Agent
        answer = run_agent(messages)

        try:

            # 把完整对话历史交给Agent
            answer = run_agent(messages)

            print("\n========== AI回答 ==========")
            print(answer)

        except Exception as error:

            print("\n程序执行失败：", error)


if __name__ == "__main__":
    main()
