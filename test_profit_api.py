
import pytest
from fastapi.testclient import TestClient

import profit_api


# 创建测试客户端
client = TestClient(profit_api.app)


# 测试专用 API Key
TEST_API_KEY = "test-profit-api-key"


# 正常测试数据
VALID_PAYLOAD = {
    "sale_price_usd": 29.99,
    "exchange_rate": 7.2,
    "purchase_cost_rmb": 35,
    "shipping_cost_rmb": 12,
    "commission_rate": 0.15,
    "ad_cost_usd": 3
}


# 每次测试前设置测试密钥
@pytest.fixture(autouse=True)
def configure_test_api_key(monkeypatch):

    monkeypatch.setattr(
        profit_api,
        "PROFIT_API_KEY",
        TEST_API_KEY
    )


# 1. 测试健康检查接口
def test_health_check():

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# 2. 测试正常利润计算
def test_profit_calculate_success():

    response = client.post(
        "/profit/calculate",
        headers={"X-API-Key": TEST_API_KEY},
        json=VALID_PAYLOAD
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["analysis"]["profit_rmb"] == 114.94
    assert data["analysis"]["profit_margin"] == 53.23


# 3. 测试缺少 API Key
def test_missing_api_key():

    response = client.post(
        "/profit/calculate",
        json=VALID_PAYLOAD
    )

    assert response.status_code == 401


# 4. 测试错误 API Key
def test_invalid_api_key():

    response = client.post(
        "/profit/calculate",
        headers={"X-API-Key": "wrong-api-key"},
        json=VALID_PAYLOAD
    )

    assert response.status_code == 401


# 5. 测试非法请求参数
def test_invalid_request_data():

    invalid_payload = {
        **VALID_PAYLOAD,
        "sale_price_usd": 0
    }

    response = client.post(
        "/profit/calculate",
        headers={"X-API-Key": TEST_API_KEY},
        json=invalid_payload
    )

    assert response.status_code == 422


# 6. 测试服务器没有配置 API Key
def test_server_without_api_key(monkeypatch):

    monkeypatch.setattr(
        profit_api,
        "PROFIT_API_KEY",
        None
    )

    response = client.post(
        "/profit/calculate",
        headers={"X-API-Key": TEST_API_KEY},
        json=VALID_PAYLOAD
    )

    assert response.status_code == 500
