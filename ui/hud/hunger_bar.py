from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame

    from asset_manager import AssetManager
    from entity.player import Player


class HungerBar:
    def __init__(self, assets: AssetManager, player: Player):
        self.assets = assets
        self.player = player
        self.hotbar_rect = assets.hotbar_bg_rect
        self.start_x = 0
        self.start_y = 0

    def update(self):
        self.start_x = self.hotbar_rect.right - 10 * 29 - 4
        self.start_y = self.hotbar_rect.top - 35

    def draw(self, screen: pygame.Surface):
        if self.player.mode != "survival":
            return

        full_img = self.assets.hunger_images["food_full"]
        half_img = self.assets.hunger_images["food_half"]
        empty_img = self.assets.hunger_images["food_empty"]
        icon_width = 29
        hunger = self.player.hunger

        for i in range(10):
            x = self.start_x + i * icon_width
            screen.blit(empty_img, (x, self.start_y))
            if hunger >= (i + 1) * 2:
                screen.blit(full_img, (x, self.start_y))
            elif hunger == i * 2 + 1:
                screen.blit(half_img, (x, self.start_y))
