"""Deterministic, synthetic retail data used by the built-in demo."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

SEED = 20260618

# name, category, list price (CNY), unit cost ratio, typical units per order
PRODUCTS = [
    ("人体工学椅", "办公家具", 899.0, 0.58, 1.6),
    ("电动升降桌", "办公家具", 1499.0, 0.62, 1.2),
    ("桌面收纳架", "办公家具", 139.0, 0.43, 2.2),
    ("机械键盘", "数码配件", 459.0, 0.55, 1.8),
    ("降噪耳机", "数码配件", 799.0, 0.52, 1.6),
    ("桌面台灯", "数码配件", 239.0, 0.45, 2.0),
    ("便携显示器", "数码配件", 1099.0, 0.66, 1.2),
    ("移动电源", "数码配件", 169.0, 0.52, 2.3),
    ("无线鼠标", "数码配件", 129.0, 0.45, 2.4),
    ("香薰加湿器", "生活家居", 329.0, 0.48, 2.0),
    ("记忆棉枕", "生活家居", 259.0, 0.42, 2.1),
    ("保温杯", "生活家居", 159.0, 0.38, 2.5),
    ("空气炸锅", "生活家居", 499.0, 0.62, 1.7),
    ("床品四件套", "生活家居", 599.0, 0.56, 1.4),
]

REGIONS = {
    "华东": ["上海", "杭州", "南京", "苏州"],
    "华南": ["广州", "深圳", "厦门"],
    "华北": ["北京", "天津", "青岛"],
    "华中": ["武汉", "长沙", "郑州"],
    "西南": ["成都", "重庆", "昆明"],
    "东北": ["沈阳", "大连"],
}

CHANNELS = ["官方商城", "电商平台", "线下门店", "企业团购"]
CHANNEL_WEIGHTS = [0.31, 0.36, 0.23, 0.10]
CHANNEL_DISCOUNT = {"官方商城": 0.94, "电商平台": 0.89, "线下门店": 1.00, "企业团购": 0.84}
CHANNEL_SPREAD = {"官方商城": 0.025, "电商平台": 0.04, "线下门店": 0.03, "企业团购": 0.02}


def _season_factor(day: date, start: date) -> float:
    """Mild trend, weekend effect, festive dips and two shopping peaks."""
    offset = (day - start).days
    factor = 1.0 + offset * 0.0012
    if day.weekday() >= 5:
        factor *= 1.14
    if date(day.year, 1, 20) <= day <= date(day.year, 2, 5):
        factor *= 1.10
    if date(day.year, 2, 15) <= day <= date(day.year, 2, 23):
        factor *= 0.64
    if date(day.year, 5, 25) <= day <= date(day.year, 6, 18):
        factor *= 1.24
    if day == date(day.year, 6, 18):
        factor *= 1.35
    return factor


def generate_retail_data(seed: int = SEED, days: int = 180) -> pd.DataFrame:
    """Return synthetic order lines covering the first half of 2026."""
    if days < 1:
        raise ValueError("days must be at least 1")
    if days > 365:
        raise ValueError("days must not exceed 365 so that dates stay within 2026")

    rng = np.random.default_rng(seed)
    start = date(2026, 1, 1)
    rows: list[dict[str, object]] = []
    product_names = [item[0] for item in PRODUCTS]
    product_meta = {item[0]: item for item in PRODUCTS}
    region_names = list(REGIONS)

    for offset in range(days):
        day = start + timedelta(days=offset)
        expected_orders = 4.2 * _season_factor(day, start)
        n_orders = max(1, int(rng.poisson(expected_orders)))
        for _ in range(n_orders):
            region = str(rng.choice(region_names, p=[0.34, 0.24, 0.17, 0.10, 0.10, 0.05]))
            city = str(rng.choice(REGIONS[region]))
            channel = str(rng.choice(CHANNELS, p=CHANNEL_WEIGHTS))
            product = str(rng.choice(product_names, p=_product_weights()))
            _, category, list_price, cost_ratio, typical_units = product_meta[product]

            base_discount = CHANNEL_DISCOUNT[channel]
            if channel == "电商平台" and date(day.year, 6, 1) <= day <= date(day.year, 6, 18):
                base_discount -= 0.035
            discount = float(np.clip(rng.normal(base_discount, CHANNEL_SPREAD[channel]), 0.74, 1.04))
            discount = round(discount, 2)
            unit_price = round(list_price * discount, 2)

            if channel == "企业团购":
                quantity = max(1, min(16, int(round(rng.gamma(4.0, typical_units * 2.0)))))
            else:
                quantity = max(1, min(10, 1 + int(rng.poisson(typical_units * 0.8))))
            unit_cost = round(list_price * cost_ratio * float(rng.uniform(0.97, 1.03)), 2)
            revenue = round(quantity * unit_price, 2)
            cost = round(quantity * unit_cost, 2)
            profit = round(revenue - cost, 2)

            rating_mean = 4.25 + 0.20 * (1.0 - discount) / 0.16
            rating = int(np.clip(np.rint(rng.normal(rating_mean, 0.58)), 1, 5))
            rows.append(
                {
                    "订单日期": day.strftime("%Y-%m-%d"),
                    "订单编号": f"SO-2026-{len(rows) + 1:05d}",
                    "地区": region,
                    "城市": city,
                    "渠道": channel,
                    "品类": category,
                    "商品": product,
                    "销售数量": quantity,
                    "标价": list_price,
                    "单价": unit_price,
                    "折扣率": discount,
                    "销售额": revenue,
                    "成本": cost,
                    "利润": profit,
                    "客户评分": rating,
                }
            )

    frame = pd.DataFrame(rows)
    # Keep the demo visually comparable across months: weekend uplift alone
    # is noisy, so a light deterministic smoothing of daily totals is avoided.
    return frame


def _product_weights() -> np.ndarray:
    weights = np.array([1.05, 0.65, 1.15, 1.25, 0.9, 1.2, 0.55, 1.45, 1.6, 1.15, 1.1, 1.55, 0.8, 0.65])
    return weights / weights.sum()
