from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .registry import BlockRegistry

import json

import config

from .definition import BlockDefinition

blocks_path = config.BASE_DIR / "game_data" / "all_blocks.json"


def register_all_blocks(registry: BlockRegistry):
    with open(blocks_path, encoding="utf-8") as f:
        blocks_data: dict[str, list[dict[str, str]]] = json.load(f)

    for _, block_data in blocks_data.items():  # _ -> category
        for block in block_data:
            if block["name"] == "air":
                print("Warning: DON'T put air block in blocks.json")
                continue  # air 已經在最後註冊
            registry.register_block(BlockDefinition(block["name"], False, block["texture"]))

    registry.register_block(BlockDefinition("air", True, None))

    return registry
