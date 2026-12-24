from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame

    from asset_manager import AssetManager
    from entity.player import Player
    from world_manager import WorldManager

import pygame

import config
import tool
from ui.element import ui_core
from ui.element import ui_widgets as ui


class CreativeInventoryUI:
    interface_name = "creative_inventory"
    SCALE = 3.5
    TAB_ICONS = ("bricks", "cyan_wool", "grass", "oak_sign", "redstone", "crafting_table", "compass")
    TAB_CATEGORIES = (
        "building_blocks",
        "colored_blocks",
        "natural_blocks",
        "functional_blocks",
        "redstone_blocks",
        "tools_and_utilities",
        None,
    )
    TAB_LABELS = (
        "Building Blocks",
        "Colored Blocks",
        "Natural Blocks",
        "Functional Blocks",
        "Redstone Blocks",
        "Tools & Utilities",
        "Search Items",
    )
    CATEGORY_ORDER = (
        "building_blocks",
        "colored_blocks",
        "natural_blocks",
        "functional_blocks",
        "redstone_blocks",
        "tools_and_utilities",
        "combat",
        "food_and_drinks",
        "ingredients",
        "spawn_eggs",
    )

    def __init__(self, assets: AssetManager) -> None:
        self.assets = assets
        self.font = ui_core.get_font(ui_core.DEFAULT_FONT, 18)
        texture_root = config.BASE_DIR / "textures" / "gui"
        background_source = pygame.image.load(
            str(texture_root / "container" / "creative_inventory" / "tab_item_search.png")
        ).convert_alpha()
        self.background = background_source.subsurface(pygame.Rect(0, 0, 195, 136)).copy()
        self.background = pygame.transform.scale_by(self.background, self.SCALE)

        tab_root = texture_root / "sprites" / "container" / "creative_inventory"
        self.tabs: list[tuple[pygame.Surface, pygame.Surface]] = []
        for index in range(1, 8):
            selected_path = tab_root / f"tab_top_selected_{index}.png"
            unselected_path = tab_root / f"tab_top_unselected_{index}.png"
            selected = pygame.image.load(str(selected_path)).convert_alpha()
            unselected = pygame.image.load(str(unselected_path)).convert_alpha()
            self.tabs.append(
                (
                    pygame.transform.scale_by(selected, self.SCALE),
                    pygame.transform.scale_by(unselected, self.SCALE),
                )
            )

        self.scrollbar = pygame.image.load(str(tab_root / "scroller_disabled.png")).convert_alpha()
        self.scrollbar = pygame.transform.scale_by(self.scrollbar, self.SCALE)
        self.panel_rect = self.background.get_rect()
        self.slot_size = int(18 * self.SCALE)
        self.held_item: config.Item | None = None
        self.catalog_scroll_row = 0
        self.selected_tab = 6

    def handle_input(self) -> None:
        pass

    def handle_events(self, event, player: Player, mouse_pos, world_manager: WorldManager, crafting_manager) -> None:
        if event.type == pygame.MOUSEWHEEL:
            grid_rect = self._get_catalog_rect()
            if grid_rect.collidepoint(mouse_pos):
                max_scroll = max(0, (len(self._get_visible_items()) - 1) // 9 - 4)
                self.catalog_scroll_row = max(0, min(max_scroll, self.catalog_scroll_row - event.y))
            return

        if event.type != pygame.MOUSEBUTTONDOWN or event.button not in (1, 3):
            return

        for index in range(len(self.tabs)):
            if self._get_tab_rect(index).collidepoint(mouse_pos):
                self.selected_tab = index
                self.catalog_scroll_row = 0
                return

        catalog_item = self._get_catalog_item_at(mouse_pos)
        if catalog_item is not None:
            self.held_item = {
                "type": catalog_item,
                "count": config.MAX_STACK if event.button == 1 else 1,
            }
            return

        hotbar_index = self._get_hotbar_slot_at(mouse_pos)
        if hotbar_index is not None:
            self._handle_hotbar_click(player, hotbar_index, event.button)

    def clear_grid_and_drop(self, player: Player, world_manager: WorldManager) -> None:
        if self.held_item is not None:
            remaining = player.give_item(self.held_item["type"], self.held_item["count"])
            if remaining > 0:
                world_manager.spawn_item_entity(
                    {"type": self.held_item["type"], "count": remaining},
                    player.rect.centerx,
                    player.rect.top,
                    "inv_drop",
                    player,
                )
        self.held_item = None

    def update(self, player: Player) -> None:
        self.panel_rect.center = (config.current_width // 2, config.current_height // 2 + 58)

    def draw(self, screen: pygame.Surface, player: Player) -> None:
        tool.screen_vague(screen, 0, alpha=80)
        screen.blit(self.background, self.panel_rect)

        tab_x = self.panel_rect.left - 1
        tab_y = self.panel_rect.top - self.tabs[0][0].get_height() + 11
        for index, tab_pair in enumerate(self.tabs):
            tab = tab_pair[0] if index == self.selected_tab else tab_pair[1]
            screen.blit(tab, (tab_x + index * (self.slot_size + 26), tab_y))
            icon_name = self.TAB_ICONS[index]
            try:
                icon = pygame.transform.scale(self.assets.block(icon_name), (self.slot_size - 12, self.slot_size - 12))
                screen.blit(icon, (tab_x + index * (self.slot_size + 26) + 18, tab_y + 25))
            except KeyError:
                pass

        search_text = self.font.render(self.TAB_LABELS[self.selected_tab], True, (55, 55, 55))
        screen.blit(search_text, (self.panel_rect.left + 22, self.panel_rect.top + 13))
        self._draw_catalog(screen)
        hotbar_x = self.panel_rect.left + int(15 * self.SCALE)
        hotbar_y = self.panel_rect.top + int(123 * self.SCALE)
        for index, item in enumerate(player.hotbar):
            if item is not None:
                ui.draw_item(screen, self.assets, item, hotbar_x + index * self.slot_size, hotbar_y)
        if self.held_item is not None:
            ui.draw_item(screen, self.assets, self.held_item, *pygame.mouse.get_pos())

    def _draw_catalog(self, screen: pygame.Surface) -> None:
        items = self._get_visible_items()
        grid_x = self.panel_rect.left + int(6 * self.SCALE) + self.slot_size // 2
        grid_y = self.panel_rect.top + int(18 * self.SCALE) + self.slot_size // 2
        columns = 9
        rows = 5
        first_index = self.catalog_scroll_row * columns
        visible_items = items[first_index : first_index + columns * rows]
        old_clip = screen.get_clip()
        screen.set_clip(self._get_catalog_rect())
        for index, item_name in enumerate(visible_items):
            row, column = divmod(index, columns)
            try:
                icon = self.assets.block(item_name)
            except KeyError:
                continue
            ui.draw_item(
                screen,
                self.assets,
                {"type": item_name, "count": 1},
                grid_x + column * self.slot_size,
                grid_y + row * self.slot_size,
            )
        screen.set_clip(old_clip)

    def _get_catalog_rect(self) -> pygame.Rect:
        return pygame.Rect(
            self.panel_rect.left + int(6 * self.SCALE),
            self.panel_rect.top + int(18 * self.SCALE),
            self.slot_size * 9,
            self.slot_size * 5,
        )

    def _get_tab_rect(self, index: int) -> pygame.Rect:
        tab = self.tabs[index][1]
        tab_x = self.panel_rect.left - 1 + index * (self.slot_size + 26)
        tab_y = self.panel_rect.top - tab.get_height() + 11
        return pygame.Rect(tab_x, tab_y, *tab.get_size())

    def _get_visible_items(self) -> list[str]:
        category = self.TAB_CATEGORIES[self.selected_tab]
        items = self._get_catalog_items()
        if category is None:
            return items
        return [item for item in items if self._get_item_category(item) == category]

    def _get_catalog_item_at(self, mouse_pos: tuple[int, int]) -> str | None:
        items = self._get_visible_items()
        columns = 9
        if not self._get_catalog_rect().collidepoint(mouse_pos):
            return None

        column = (mouse_pos[0] - self._get_catalog_rect().left) // self.slot_size
        row = (mouse_pos[1] - self._get_catalog_rect().top) // self.slot_size
        index = (self.catalog_scroll_row + row) * columns + column
        return items[index] if 0 <= index < len(items) else None

    def _get_hotbar_slot_at(self, mouse_pos: tuple[int, int]) -> int | None:
        hotbar_x = self.panel_rect.left + int(15 * self.SCALE)
        hotbar_y = self.panel_rect.top + int(123 * self.SCALE)
        for index in range(9):
            slot_rect = pygame.Rect(0, 0, self.slot_size, self.slot_size)
            slot_rect.center = (hotbar_x + index * self.slot_size, hotbar_y)
            if slot_rect.collidepoint(mouse_pos):
                return index
        return None

    def _handle_hotbar_click(self, player: Player, index: int, button: int) -> None:
        slot_item = player.hotbar[index]
        if self.held_item is None:
            if slot_item is not None:
                self.held_item = slot_item
                player.hotbar[index] = None
            return

        if slot_item is None:
            if button == 1:
                player.hotbar[index] = self.held_item
                self.held_item = None
            else:
                player.hotbar[index] = {"type": self.held_item["type"], "count": 1}
                self.held_item["count"] -= 1
                if self.held_item["count"] <= 0:
                    self.held_item = None
            return

        if slot_item["type"] == self.held_item["type"] and slot_item["count"] < config.MAX_STACK:
            amount = min(config.MAX_STACK - slot_item["count"], self.held_item["count"])
            if button == 3:
                amount = 1
            slot_item["count"] += amount
            self.held_item["count"] -= amount
            if self.held_item["count"] <= 0:
                self.held_item = None
        elif button == 1:
            player.hotbar[index], self.held_item = self.held_item, slot_item

    @staticmethod
    def _get_catalog_items() -> list[str]:
        blocks = config.BASE_DIR / "images" / "blocks"
        items = config.BASE_DIR / "images" / "items"
        item_names = {path.stem for folder in (blocks, items) for path in folder.glob("*.png")}
        item_names = {
            name
            for name in item_names
            if name != "rick"
            and not name.startswith(("bamboo_", "cherry_", "crimson_", "mangrove_", "pale_oak_", "warped_"))
            if not name.endswith(("_on", "_rev", "_fast", "_in_hand", "_top", "_flow", "_source"))
            and not name.startswith(("water_", "lava_"))
            and name != "copper_golem_spawn_egg"
        }
        category_positions = {category: index for index, category in enumerate(CreativeInventoryUI.CATEGORY_ORDER)}
        return sorted(
            item_names,
            key=lambda name: (category_positions[CreativeInventoryUI._get_item_category(name)], name),
        )

    @staticmethod
    def _get_item_category(name: str) -> str:
        if name.endswith("_wool"):
            return "colored_blocks"

        if name.endswith("_spawn_egg"):
            return "spawn_eggs"

        if name in {"apple", "golden_apple", "beef", "chicken", "cod", "mutton", "porkchop", "rabbit", "salmon"}:
            return "food_and_drinks"
        if name.startswith("cooked_"):
            return "food_and_drinks"

        if name in {"redstone", "redstone_block", "redstone_ore", "deepslate_redstone_ore", "redstone_torch"}:
            return "redstone_blocks"

        if name.endswith(("_axe", "_hoe", "_pickaxe", "_shovel")) or name in {"shears", "compass", "clock", "fishing_rod"}:
            return "tools_and_utilities"

        if name.endswith(("_sword", "_spear", "_spear_in_hand", "_helmet", "_chestplate", "_leggings", "_boots", "_horse_armor", "_nautilus_armor")) or name == "copper_chain":
            return "combat"

        if name in {"coal", "charcoal", "stick", "feather", "leather", "diamond", "emerald", "lapis_lazuli", "iron_ingot", "gold_ingot", "copper_ingot", "iron_nugget", "gold_nugget", "copper_nugget", "raw_iron", "raw_gold", "raw_copper"}:
            return "ingredients"

        if name in {"crafting_table", "furnace", "blast_furnace", "smoker", "chest", "torch", "soul_torch", "copper_lantern"} or name.endswith("_door"):
            return "functional_blocks"

        if name in {"grass", "dirt", "sand", "bedrock", "cactus", "cactus_flower", "stone", "smooth_stone", "glass"}:
            return "natural_blocks"
        if name.endswith(("_log", "_leaves", "_sapling", "_ore")):
            return "natural_blocks"
        if name in {"coal_block", "iron_block", "gold_block", "diamond_block", "emerald_block", "copper_block", "lapis_block", "raw_iron_block", "raw_gold_block", "raw_copper_block"}:
            return "natural_blocks"

        return "building_blocks"
