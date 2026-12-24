from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from asset_manager import AssetManager

import pygame

import config
import tool
from ui.element import ui_widgets as ui

from .base_menu import BaseMenu


class SaveSelectMenu(BaseMenu):
    MAX_VISIBLE_WORLDS = 5
    ROW_HEIGHT = 68

    def __init__(self, assets: AssetManager) -> None:
        super().__init__(assets)
        self.world_root = config.BASE_DIR / "saves"
        self.world_names: list[str] = []
        self.selected_world: str | None = None
        self.requested_world: str | None = None
        self.scroll_offset = 0
        self.row_buttons: list[ui.Button] = []
        self.world_labels: list[ui.Text] = []

        self.title = ui.Text(
            name="save_select_title",
            text="Select World",
            pos=(0, 52),
            colors=tool.Colors.WHITE,
            size=40,
            screen_center=True,
        )
        self.play_button = self._make_button("play_selected", "Play Selected", 230)
        self.create_button = self._make_button("create_world", "Create New World", 500)
        self.back_button = self._make_button("back", "Back", 770)

        self._refresh_worlds()

    def _make_button(self, name: str, text: str, center_x: int) -> ui.TextButton:
        return ui.TextButton(
            name=name,
            text=text,
            rect=pygame.Rect(center_x - 110, config.current_height - 58, 220, 38),
            text_colors=tool.Colors.WHITE,
            rect_colors=(65, 65, 65),
            rect_on_colors=(95, 95, 95),
            size=18,
        )

    def _refresh_worlds(self) -> None:
        self.world_root.mkdir(parents=True, exist_ok=True)
        self.world_names = sorted(
            (
                path.name
                for path in self.world_root.iterdir()
                if path.is_dir()
                and not path.name.startswith(".")
                and ((path / "level.json").is_file() or (path / "chunks").is_dir())
            ),
            key=str.casefold,
        )
        if self.selected_world not in self.world_names:
            self.selected_world = config.CURRENT_WORLD if config.CURRENT_WORLD in self.world_names else None
        if self.selected_world is None and self.world_names:
            self.selected_world = self.world_names[0]
        self.scroll_offset = min(self.scroll_offset, max(0, len(self.world_names) - self.MAX_VISIBLE_WORLDS))

        self.row_buttons = []
        self.world_labels = []
        visible_names = self.world_names[self.scroll_offset : self.scroll_offset + self.MAX_VISIBLE_WORLDS]
        for index, world_name in enumerate(visible_names):
            row_y = 112 + index * self.ROW_HEIGHT
            self.row_buttons.append(
                ui.Button(
                    name=f"world_{world_name}",
                    rect=pygame.Rect(150, row_y, 700, self.ROW_HEIGHT - 4),
                    colors=(38, 38, 38),
                    on_colors=(65, 65, 65),
                )
            )
            self.world_labels.append(
                ui.Text(
                    name=f"world_name_{world_name}",
                    text=world_name,
                    pos=(252, row_y + 17),
                    colors=tool.Colors.WHITE,
                    size=20,
                    anchor="topleft",
                    align="left",
                    screen_center=False,
                )
            )

        self.all_uis = [self.title, *self.row_buttons, *self.world_labels, self.play_button, self.create_button, self.back_button]

    def _handle_event(self, events: list[pygame.event.Event], **kwargs: object) -> None:
        for event in events:
            if event.type == pygame.MOUSEWHEEL:
                max_offset = max(0, len(self.world_names) - self.MAX_VISIBLE_WORLDS)
                self.scroll_offset = max(0, min(max_offset, self.scroll_offset - event.y))
                self._refresh_worlds()
                break

        for index, row_button in enumerate(self.row_buttons):
            if row_button.is_clicked:
                visible_index = self.scroll_offset + index
                if visible_index < len(self.world_names):
                    self.selected_world = self.world_names[visible_index]

        if self.play_button.is_clicked and self.selected_world is not None:
            self.requested_world = self.selected_world
        elif self.create_button.is_clicked:
            self.requested_world = self._create_world()
        elif self.back_button.is_clicked:
            config.game_state = "MENU"

    def _create_world(self) -> str:
        base_name = "New World"
        world_name = base_name
        index = 2
        while (self.world_root / world_name).exists():
            world_name = f"{base_name} ({index})"
            index += 1
        (self.world_root / world_name / "chunks").mkdir(parents=True, exist_ok=True)
        self.selected_world = world_name
        self._refresh_worlds()
        return world_name

    def layout(self) -> None:
        self.center_x = config.current_width // 2
        self.title.pos = (0, 52)
        self.play_button.rect.center = (self.center_x - 260, config.current_height - 58)
        self.create_button.rect.center = (self.center_x, config.current_height - 58)
        self.back_button.rect.center = (self.center_x + 260, config.current_height - 58)

        for index, (button, label) in enumerate(zip(self.row_buttons, self.world_labels)):
            row_y = max(105, (config.current_height - 488) // 2 + index * self.ROW_HEIGHT)
            button.rect = pygame.Rect(self.center_x - 350, row_y, 700, self.ROW_HEIGHT - 4)
            label.pos = (self.center_x - 248, row_y + 17)

    def draw(self, screen: pygame.Surface) -> None:
        super().draw(screen)
        for index, row_button in enumerate(self.row_buttons):
            if self.world_names[self.scroll_offset + index] == self.selected_world:
                pygame.draw.rect(screen, tool.Colors.MC_YELLOW, row_button.rect, 2)
            thumbnail_rect = pygame.Rect(row_button.rect.x + 10, row_button.rect.y + 6, 76, 52)
            pygame.draw.rect(screen, (18, 18, 18), thumbnail_rect)
            pygame.draw.rect(screen, (120, 120, 120), thumbnail_rect, 1)
