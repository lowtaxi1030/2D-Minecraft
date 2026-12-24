from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame

    from asset_manager import AssetManager
    from entity.player import Player

import ui.element.ui_core as ui_core


class AirBar:
    def __init__(self, assets: AssetManager, player: Player) -> None:
        self.assets = assets
        self.player = player
        self.start_x = 0
        self.start_y = 0
        self.value_font = ui_core.get_font(ui_core.DEFAULT_FONT, 16)

    def update(self, player: Player) -> None:
        self.start_x = self.assets.hotbar_bg_rect.right - 10 * 29 - 4
        self.start_y = self.assets.hotbar_bg_rect.top - 95

    def draw(self, screen: pygame.Surface) -> None:
        if self.player.mode != "survival" or (not self.player.is_underwater and self.player.air >= self.player.max_air):
            return

        full_img = self.assets.air_images["air"]
        empty_img = self.assets.air_images["air_empty"]
        for i in range(10):
            x = self.start_x + i * 29
            image = full_img if self.player.air >= (i + 1) * self.player.max_air / 10 else empty_img
            screen.blit(image, (x, self.start_y))

        value_text = f"Air: {self.player.air:.1f} / {self.player.max_air:.1f}"
        value_image = self.value_font.render(value_text, True, (255, 255, 255))
        value_rect = value_image.get_rect(midbottom=(self.start_x + 145, self.start_y - 3))
        shadow_image = self.value_font.render(value_text, True, (0, 0, 0))
        screen.blit(shadow_image, value_rect.move(1, 1))
        screen.blit(value_image, value_rect)
