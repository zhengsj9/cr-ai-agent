
from main3 import trim_conversation_history


def test_keep_latest_five_turns():

    messages = [
        {
            "role": "system",
            "content": "你是跨境电商AI助手"
        }
    ]

    # 模拟连续6轮对话，每轮包含工具调用
    for i in range(1, 7):

        messages.extend([
            {
                "role": "user",
                "content": f"问题{i}"
            },
            {
                "role": "assistant",
                "tool_calls": [
                    {"id": f"call_{i}"}
                ]
            },
            {
                "role": "tool",
                "tool_call_id": f"call_{i}",
                "content": f"工具结果{i}"
            },
            {
                "role": "assistant",
                "content": f"回答{i}"
            }
        ])

    # 清理历史，只保留最近5轮
    trim_conversation_history(
        messages,
        max_turns=5
    )

    # 验证系统提示词保留
    assert messages[0]["role"] == "system"

    # 获取保留的用户问题
    user_messages = [
        msg for msg in messages
        if msg["role"] == "user"
    ]

    # 验证只保留5轮
    assert len(user_messages) == 5

    # 验证最早保留的是第2轮
    assert user_messages[0]["content"] == "问题2"

    # 验证最新一轮是第6轮
    assert user_messages[-1]["content"] == "问题6"

    # 验证工具调用记录没有被截断
    assert len(messages) == 21


def test_keep_history_when_less_than_five_turns():

    messages = [
        {"role": "system", "content": "系统提示词"}
    ]

    for i in range(1, 4):
        messages.extend([
            {"role": "user", "content": f"问题{i}"},
            {"role": "assistant", "content": f"回答{i}"}
        ])

    original_length = len(messages)

    trim_conversation_history(
        messages,
        max_turns=5
    )

    # 不足5轮时，不删除历史
    assert len(messages) == original_length
