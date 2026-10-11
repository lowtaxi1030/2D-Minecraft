# from __future__ import annotations

# from typing import TYPE_CHECKING

# if TYPE_CHECKING:
#     pass

import random

import pygame

import config
from game_data import block_drops


class BlockDefinition:
    """
    資料
    -> 貼圖、硬度、透明度、標籤

    行為規則
    -> 碰撞、渲染、放置、破壞
    """

    def __init__(self, block_name: str, is_passable: bool, texture: str | None):
        self.name = block_name
        self.is_passable = is_passable
        self.texture = texture

    def get_drop_item(self, tool_item: config.Item | None) -> tuple[str | None, int]:
        # 1. 若方塊不在 BLOCK_DROPS 中，預設掉落方塊自己本身 (數量 1)
        if self.name not in block_drops.BLOCK_DROPS:
            return self.name, 1

        if tool_item is not None:

            if tool_item["type"] == "shears" and "leav" in self.name:
                return self.name, 1

        raw_drops = block_drops.BLOCK_DROPS[self.name]

        def parse_drop_data(data):
            """解析掉落項目與數量"""
            if data is None:
                return None, 0

            # 特殊掉落配置 (例如包含 drop 與 count 的字典)
            if isinstance(data, dict) and "drop" in data:
                item_id = data["drop"]
                count_data = data.get("count", 1)

                # 處理 (2, 5) 這種隨機數量範圍
                if isinstance(count_data, (tuple, list)):
                    count = random.randint(count_data[0], count_data[1])
                else:
                    count = count_data

                return item_id, count

            # 帶有權重的機率抽取 (例如 {"apple": 1, "oak_sapling": 5, None: 100})
            if isinstance(data, dict):
                items = list(data.keys())
                weights = list(data.values())
                chosen = random.choices(items, weights=weights, k=1)[0]
                return parse_drop_data(chosen)

            # 等機率隨機抽取清單
            if isinstance(data, list):
                chosen = random.choice(data)
                return parse_drop_data(chosen)

            # 普通單一字串
            return data, 1

        return parse_drop_data(raw_drops)

    def get_render_bounds(self, position, state) -> pygame.Rect:
        return pygame.Rect(*position, config.BLOCK_SIZE, config.BLOCK_SIZE)

    def get_collision_shapes(self, position, state) -> list[pygame.Rect]:
        if self.is_passable:
            return []
        return [pygame.Rect(*position, config.BLOCK_SIZE, config.BLOCK_SIZE)]
