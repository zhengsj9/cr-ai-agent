from profit_api import logger

try:
    raise ValueError("Day48异常日志测试")
except ValueError as error:
    logger.exception("利润计算失败 | 错误：%s", error)