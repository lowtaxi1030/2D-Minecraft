from __future__ import annotations

from typing import Any

import config
from game_data import materials as m

RAW_FURNACE_RECIPES: list[dict[str, Any]] = [
    {
        "input": "raw_iron",
        "category": "ore",
        "result_type": "iron_ingot",
        "result_count": 1,
        "cook_time": 600,
    },
    {
        "input": "raw_gold",
        "category": "ore",
        "result_type": "gold_ingot",
        "result_count": 1,
        "cook_time": 600,
    },
    {
        "input": "raw_copper",
        "category": "ore",
        "result_type": "copper_ingot",
        "result_count": 1,
        "cook_time": 600,
    },
    {
        "input": "cobblestone",
        "result_type": "stone",
        "result_count": 1,
        "cook_time": 600,
    },
    {
        "input": "stone",
        "result_type": "smooth_stone",
        "result_count": 1,
        "cook_time": 600,
    },
    {
        "material_group": "wood_planks",
        "input": "$material_log",
        "result_type": "charcoal",
        "result_count": 1,
        "cook_time": 600,
    },
    {
        "input": "sand",
        "result_type": "glass",
        "result_count": 1,
        "cook_time": 600,
    },
    {"input": "beef", "category": "food", "result_type": "cooked_beef", "result_count": 1, "cook_time": 600},
    {"input": "porkchop", "category": "food", "result_type": "cooked_porkchop", "result_count": 1, "cook_time": 600},
    {"input": "chicken", "category": "food", "result_type": "cooked_chicken", "result_count": 1, "cook_time": 600},
    {"input": "mutton", "category": "food", "result_type": "cooked_mutton", "result_count": 1, "cook_time": 600},
    {"input": "rabbit", "category": "food", "result_type": "cooked_rabbit", "result_count": 1, "cook_time": 600},
    {"input": "cod", "category": "food", "result_type": "cooked_cod", "result_count": 1, "cook_time": 600},
    {"input": "salmon", "category": "food", "result_type": "cooked_salmon", "result_count": 1, "cook_time": 600},
]

def expand_furnace_recipe(recipe: dict[str, Any]) -> list[dict[str, Any]]:
    group_name = recipe["material_group"]
    materials = m.MATERIAL_GROUPS[group_name]  #[cite: 6]

    expanded_recipes = []

    for item_key, mat_value in materials.items():
        # 提取底層材料名稱 (例如 "oak_planks" -> "oak"[cite: 6])
        clean_mat = item_key.replace("_planks", "").replace("_log", "")

        # 1. 處理輸入物品 (支援 $material 與自訂字串)
        input_item = recipe["input"].replace("$material", clean_mat)

        # 2. 處理輸出物品 (支援 $material 與對應群組 value[cite: 6])
        result_type = recipe["result_type"].replace("$material", mat_value)

        expanded_recipes.append(
            {
                "input": input_item,
                "result_type": result_type,
                "result_count": recipe["result_count"],
                "cook_time": recipe.get("cook_time", 600),
                "category": recipe.get("category", "misc"),
            }
        )

    return expanded_recipes

FURNACE_RECIPES: dict[str, dict[str, Any]] = {}

for recipe in RAW_FURNACE_RECIPES:
    if "material_group" in recipe:
        # 展開群組配方
        for expanded in expand_furnace_recipe(recipe):
            FURNACE_RECIPES[expanded["input"]] = expanded
    else:
        # 一般單一配方 (例如 stone -> smooth_stone)
        FURNACE_RECIPES[recipe["input"]] = recipe

FURNACE_FUELS: dict[str, int] = {
    "coal": 4800,
    "charcoal": 4800,
    "stick": 30,
    **dict.fromkeys([f"{wood}_planks" for wood in config.TYPES_OF_WOOD], 900),
    **dict.fromkeys([f"{wood}_log" for wood in config.TYPES_OF_WOOD], 900),
}


def get_recipe(item_type: str, machine_type: str = "furnace") -> dict[str, Any] | None:
    """根據輸入物品類型，取得對應的熔爐配方；若無配方則回傳 None"""
    recipe = FURNACE_RECIPES.get(item_type)
    if recipe is None:
        return None

    category = recipe.get("category", "misc")
    if machine_type == "blast_furnace":
        return {**recipe, "cook_time": max(1, recipe.get("cook_time", 600) // 2)} if category == "ore" else None
    if machine_type == "smoker":
        return {**recipe, "cook_time": max(1, recipe.get("cook_time", 600) // 2)} if category == "food" else None
    return recipe
