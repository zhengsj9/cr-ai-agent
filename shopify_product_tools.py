import json
from pathlib import Path


def find_shopify_product(product_id):

    json_file = Path("shopify_products.json")

    if not json_file.exists():
        raise FileNotFoundError(
            "请先采集 Shopify 商品数据"
        )

    with open(
        json_file,
        "r",
        encoding="utf-8"
    ) as file:

        products = json.load(file)

    if not isinstance(products, list):
        raise ValueError("商品数据格式错误")

    for product in products:

        if product.get("id") == product_id:
            return product

    raise ValueError("没有找到对应的 Shopify 商品")