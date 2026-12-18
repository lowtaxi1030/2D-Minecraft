from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame

    from asset_manager import AssetManager
    from entity.player import Player


class ArmorBar:
    def __init__(self, assets: AssetManager, player: Player):
        self.assets = assets
        self.player = player
        self.start_x = 0
        self.start_y = 0

    def update(self, player: Player):
        self.start_x = self.assets.hotbar_bg_rect.left
        self.start_y = self.assets.hotbar_bg_rect.top - 65

    def draw(self, screen: pygame.Surface):
        if self.player.mode != "survival":
            return

        armor_points = self.player.get_armor_points()
        if armor_points <= 0:
            return

        full_img = self.assets.armor_images["armor_full"]
        half_img = self.assets.armor_images["armor_half"]
        empty_img = self.assets.armor_images["armor_empty"]
        icon_width = 29

        for i in range(10):
            x = self.start_x + i * icon_width
            screen.blit(empty_img, (x, self.start_y))
            if armor_points >= (i + 1) * 2:
                screen.blit(full_img, (x, self.start_y))
            elif armor_points == i * 2 + 1:
                screen.blit(half_img, (x, self.start_y))
