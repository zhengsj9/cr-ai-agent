import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

log_dir = Path(__file__).resolve().parent / "logs"

logger = logging.getLogger("rotation_test")
logger.setLevel(logging.INFO)
logger.propagate = False

handler = RotatingFileHandler(
    log_dir / "rotation_test.log",
    maxBytes=1024,
    backupCount=3,
    encoding="utf-8"
)

logger.addHandler(handler)

for i in range(100):
    logger.info("Day48 日志轮转测试 %s | %s", i, "测试数据" * 20)

handler.close()
logger.removeHandler(handler)

print("日志轮转测试完成！")