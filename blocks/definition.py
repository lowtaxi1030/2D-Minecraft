# from __future__ import annotations

# from typing import TYPE_CHECKING

# if TYPE_CHECKING:
#     pass


import pygame

import config
from game_data import block_drops

from .behaviors.drop import DropBehavior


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
        if self.name not in block_drops.BLOCK_DROPS:
            return self.name, 1

        raw_drops = block_drops.BLOCK_DROPS[self.name]

        # 1. 若方塊不在 BLOCK_DROPS 中，預設掉落方塊自己本身 (數量 1)
        if self.name not in block_drops.BLOCK_DROPS:
            raw_drops = self.name

        if tool_item is not None:

            if tool_item["type"] == "shears" and "leav" in self.name:
                raw_drops = self.name

        return DropBehavior.parse_drop_data(raw_drops)

    def get_render_bounds(self, position, state) -> pygame.Rect:
        return pygame.Rect(*position, config.BLOCK_SIZE, config.BLOCK_SIZE)

    def get_collision_shapes(self, position, state) -> list[pygame.Rect]:
        if self.is_passable:
            return []
        return [pygame.Rect(*position, config.BLOCK_SIZE, config.BLOCK_SIZE)]
