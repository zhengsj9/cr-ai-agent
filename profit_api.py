
import os
import hmac
import logging

from pathlib import Path
from logging.handlers import RotatingFileHandler

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

# 复用已有的利润计算工具
from profit_tools import calculate_profit


# ==============================
# 1. 日志系统配置
# ==============================

LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("profit_api")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    # 文件日志：支持自动轮转
    file_handler = RotatingFileHandler(
        LOG_DIR / "profit_api.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )

    file_handler.setFormatter(formatter)

    # 终端日志
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


# ==============================
# 2. API Key 身份认证
# ==============================

# 读取项目根目录下的 .env
load_dotenv(
    dotenv_path=Path(__file__).resolve().parent / ".env"
)

# 获取 API Key
PROFIT_API_KEY = os.getenv("PROFIT_API_KEY")

# 定义请求头
api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


# 验证 API Key
def verify_api_key(
    api_key: str | None = Depends(api_key_header)
):

    # 检查服务器是否配置密钥
    if not PROFIT_API_KEY:

        logger.error("服务器未配置 PROFIT_API_KEY")

        raise HTTPException(
            status_code=500,
            detail="服务器未配置 API Key"
        )

    # 验证客户端密钥
    if not api_key or not hmac.compare_digest(
        api_key,
        PROFIT_API_KEY
    ):

        logger.warning("API Key 认证失败")

        raise HTTPException(
            status_code=401,
            detail="API Key 缺失或无效"
        )

    logger.info("API Key 认证成功")

    return api_key


# ==============================
# 3. 创建 FastAPI 应用
# ==============================

app = FastAPI(
    title="Cross-border E-commerce Profit API",
    description="跨境电商商品利润分析接口",
    version="1.0.0"
)


# ==============================
# 4. 定义请求数据模型
# ==============================

class ProfitRequest(BaseModel):

    sale_price_usd: float = Field(gt=0)
    exchange_rate: float = Field(gt=0)
    purchase_cost_rmb: float = Field(ge=0)
    shipping_cost_rmb: float = Field(ge=0)
    commission_rate: float = Field(ge=0, le=1)
    ad_cost_usd: float = Field(ge=0)


# ==============================
# 5. 健康检查接口
# ==============================

@app.get("/health")
def health_check():

    return {
        "status": "ok",
        "message": "Profit API is running"
    }


# ==============================
# 6. 商品利润计算接口
# ==============================

@app.post(
    "/profit/calculate",
    dependencies=[Depends(verify_api_key)]
)
def profit_calculate(request: ProfitRequest):

    logger.info("收到商品利润计算请求")

    try:

        # 调用利润计算工具
        result = calculate_profit(
            **request.model_dump()
        )

        # 记录成功日志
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

        # 参数及业务数据异常
        logger.warning(
            "利润计算参数错误 | 错误：%s",
            error
        )

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:

        # 未预期异常
        logger.exception(
            "利润计算发生未预期异常"
        )

        raise HTTPException(
            status_code=500,
            detail="服务器内部错误，请稍后重试"
        )
