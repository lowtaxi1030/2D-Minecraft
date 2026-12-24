from __future__ import annotations

from typing import TypeAlias

ItemStack: TypeAlias = dict[str, str | int]
CraftShape: TypeAlias = list[list[str | None]]


class CraftingGrid:
    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self.grid: list[list[ItemStack | None]] = [[None for _ in range(width)] for _ in range(height)]

    def get(self, index: int) -> ItemStack | None:
        row, col = divmod(index, self.width)
        return self.grid[row][col]

    def set(self, index: int, item: ItemStack | None) -> None:
        row, col = divmod(index, self.width)
        self.grid[row][col] = item

    def get_ingredients(self) -> dict[str, int]:
        ingredients: dict[str, int] = {}
        for row in self.grid:
            for item in row:
                if item is not None:
                    item_type = str(item["type"])
                    ingredients[item_type] = ingredients.get(item_type, 0) + int(item["count"])
        return ingredients

    def get_trimmed_shape(self) -> CraftShape:
        occupied = [
            (row_index, col_index)
            for row_index, row in enumerate(self.grid)
            for col_index, item in enumerate(row)
            if item is not None
        ]
        if not occupied:
            return []

        min_row = min(row for row, _ in occupied)
        max_row = max(row for row, _ in occupied)
        min_col = min(col for _, col in occupied)
        max_col = max(col for _, col in occupied)
        return [
            [
                str(item["type"]) if item is not None else None
                for item in self.grid[row][min_col : max_col + 1]
            ]
            for row in range(min_row, max_row + 1)
        ]

    def consume_recipe_materials(self) -> None:
        for row_index, row in enumerate(self.grid):
            for col_index, item in enumerate(row):
                if item is None:
                    continue
                item["count"] = int(item["count"]) - 1
                if int(item["count"]) <= 0:
                    self.grid[row_index][col_index] = None


class ShapeRecipe:
    def __init__(
        self,
        ingredients: dict[str, int],
        shape: CraftShape,
        result_type: str,
        result_count: int,
    ) -> None:
        self.ingredients = ingredients
        self.shape = self._trim_shape(shape)
        self.result: ItemStack = {"type": result_type, "count": result_count}

    def can_craft(self, crafting_grid: CraftingGrid) -> bool:
        grid_ingredients = crafting_grid.get_ingredients()
        return (
            grid_ingredients.keys() == self.ingredients.keys()
            and all(grid_ingredients[item] >= count for item, count in self.ingredients.items())
            and crafting_grid.get_trimmed_shape() == self.shape
        )

    def craft(self, crafting_grid: CraftingGrid) -> ItemStack | None:
        if not self.can_craft(crafting_grid):
            return None
        crafting_grid.consume_recipe_materials()
        return self.result.copy()

    @staticmethod
    def _trim_shape(shape: CraftShape) -> CraftShape:
        occupied = [
            (row, col)
            for row, values in enumerate(shape)
            for col, value in enumerate(values)
            if value is not None
        ]
        if not occupied:
            return []
        min_row = min(row for row, _ in occupied)
        max_row = max(row for row, _ in occupied)
        min_col = min(col for _, col in occupied)
        max_col = max(col for _, col in occupied)
        return [
            shape[row][min_col : max_col + 1]
            for row in range(min_row, max_row + 1)
        ]


class ShapelessRecipe:
    def __init__(self, ingredients: dict[str, int], result_type: str, result_count: int) -> None:
        self.ingredients = ingredients
        self.result: ItemStack = {"type": result_type, "count": result_count}

    def can_craft(self, crafting_grid: CraftingGrid) -> bool:
        available = crafting_grid.get_ingredients()
        return all(available.get(item, 0) >= count for item, count in self.ingredients.items())

    def craft(self, crafting_grid: CraftingGrid) -> ItemStack | None:
        if not self.can_craft(crafting_grid):
            return None
        crafting_grid.consume_recipe_materials()
        return self.result.copy()


Recipe: TypeAlias = ShapeRecipe | ShapelessRecipe


class CraftingManager:
    def __init__(self) -> None:
        self.recipes: list[Recipe] = []

    def add_recipe(self, recipe: Recipe) -> None:
        self.recipes.append(recipe)

    def get_recipe(self, ingredients: dict[str, int], crafting_grid: CraftingGrid) -> Recipe | None:
        for recipe in self.recipes:
            if recipe.ingredients.keys() != ingredients.keys():
                continue
            if recipe.can_craft(crafting_grid):
                return recipe
        return None

    def craft(
        self,
        ingredients: dict[str, int],
        crafting_grid: CraftingGrid,
        is_preview: bool = False,
    ) -> ItemStack | None:
        recipe = self.get_recipe(ingredients, crafting_grid)
        if recipe is None:
            return None
        if is_preview:
            counts = [int(item["count"]) for row in crafting_grid.grid for item in row if item is not None]
            result = recipe.result.copy()
            result["count"] = min(64, int(result["count"]) * (min(counts) if counts else 1))
            return result
        return recipe.craft(crafting_grid)
