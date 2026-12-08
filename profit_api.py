
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

# 复用已有的利润计算工具
from profit_tools import calculate_profit


# ==============================
# 日志系统配置
# ==============================

# 创建日志目录
LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# 创建日志记录器
logger = logging.getLogger("profit_api")
logger.setLevel(logging.INFO)
logger.propagate = False

# 配置日志格式
if not logger.handlers:
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    # 日志文件：支持自动轮转
    file_handler = RotatingFileHandler(
        LOG_DIR / "profit_api.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    # 同时输出到终端
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

# 1. 创建 FastAPI 应用
app = FastAPI(
    title="Cross-border E-commerce Profit API",
    description="跨境电商商品利润分析接口",
    version="1.0.0"
)


# 2. 定义请求数据模型
class ProfitRequest(BaseModel):

    sale_price_usd: float = Field(gt=0)
    exchange_rate: float = Field(gt=0)
    purchase_cost_rmb: float = Field(ge=0)
    shipping_cost_rmb: float = Field(ge=0)
    commission_rate: float = Field(ge=0, le=1)
    ad_cost_usd: float = Field(ge=0)


# 3. 健康检查接口
@app.get("/health")
def health_check():

    return {
        "status": "ok",
        "message": "Profit API is running"
    }


# 4. 商品利润计算接口
@app.post("/profit/calculate")
def profit_calculate(request: ProfitRequest):
    logger.info("收到商品利润计算请求")
    try:
        result = calculate_profit(
            **request.model_dump()
        )
        logger.info(
            "利润计算成功 | 利润：%s 元 | 利润率：%s%%",
            result.get("profit_rmb"),
            result.get("profit_margin")
        )
        return {
            "status": "success",
            "analysis": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

