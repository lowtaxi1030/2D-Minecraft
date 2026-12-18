from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame

    from asset_manager import AssetManager
    from entity.player import Player


class AirBar:
    def __init__(self, assets: AssetManager, player: Player):
        self.assets = assets
        self.player = player
        self.start_x = 0
        self.start_y = 0

    def update(self, player: Player):
        self.start_x = self.assets.hotbar_bg_rect.right - 10 * 29 - 4
        self.start_y = self.assets.hotbar_bg_rect.top - 95

    def draw(self, screen: pygame.Surface):
        if self.player.mode != "survival" or not self.player.is_underwater:
            return

        full_img = self.assets.air_images["air"]
        empty_img = self.assets.air_images["air_empty"]
        for i in range(10):
            x = self.start_x + i * 29
            image = full_img if self.player.air >= (i + 1) * self.player.max_air / 10 else empty_img
            screen.blit(image, (x, self.start_y))
