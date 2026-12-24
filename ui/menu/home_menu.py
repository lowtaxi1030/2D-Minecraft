from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from asset_manager import AssetManager

import config
import tool
from ui.element import ui_widgets as ui

from .base_menu import BaseMenu


class HomeMenu(BaseMenu):
    def __init__(self, assets: AssetManager):
        super().__init__(assets)

        self.title = ui.Text(
            name="title",
            text="2D Minecraft",
            pos=(0, config.current_height // 2 - 100),
            colors=tool.Colors.WHITE,
            size=56,
            screen_center=True,
        )
        self.start_button = ui.ImageTextButton(
            name="start_game",
            text="Start Game",
            image=self.assets.setting_button_img,
            pos=(self.center_x, config.current_height // 2 + 10),
            text_colors=ui.StateGroup(tool.Colors.WHITE, tool.Colors.MC_YELLOW),
        )
        self.select_world_button = ui.ImageTextButton(
            name="select_world",
            text="Select World",
            image=self.assets.setting_button_img,
            pos=(self.center_x, config.current_height // 2 + 70),
            text_colors=ui.StateGroup(tool.Colors.WHITE, tool.Colors.MC_YELLOW),
        )
        self.all_uis = [self.title, self.start_button, self.select_world_button]

    def layout(self):
        self.title.pos = (0, config.current_height // 2 - 100)
        self.start_button.rect.center = (self.center_x, config.current_height // 2 + 10)
        self.select_world_button.rect.center = (self.center_x, config.current_height // 2 + 70)

    def _handle_event(self, events, **kwargs):
        if self.start_button.is_clicked:
            config.game_state = "PLAYING"
        if self.select_world_button.is_clicked:
            config.game_state = "SAVE_SELECT"
