from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame

    from asset_manager import AssetManager
    from entity.player import Player


import config
import tool

from . import death_menu, game_menu, home_menu, option_menu, pause_menu, save_select_menu, video_menu


class MenuManager:
    def __init__(self, assets: AssetManager):
        self.menus: dict = {
            "MENU": home_menu.HomeMenu(assets),
            "SAVE_SELECT": save_select_menu.SaveSelectMenu(assets),
            "PAUSE": pause_menu.PauseMenu(assets),
            "OPTION": option_menu.OptionMenu(assets),
            "VIDEO_OPTION": video_menu.VideoMenu(assets),
            # "CONTROLS_OPTION": controls_menu.ControlsMenu(assets),
            "GAME_OPTION": game_menu.GameMenu(assets),
            "DEATH": death_menu.DeathMenu(assets),
        }
        self.pending_world_name: str | None = None

    def update(self, events, mouse_pos: config.Pos, mouse_buttons, player: Player = None):
        menu = self.menus.get(config.game_state)
        # print("[DEBUG: from ui/menu/menu_manager.py] ", config.game_state, menu)
        if menu:
            menu.update(events, mouse_pos=mouse_pos, mouse_buttons=mouse_buttons, player=player)
            if isinstance(menu, save_select_menu.SaveSelectMenu) and menu.requested_world is not None:
                self.pending_world_name = menu.requested_world
                menu.requested_world = None

    def take_world_selection(self) -> str | None:
        world_name = self.pending_world_name
        self.pending_world_name = None
        return world_name

    def draw(self, screen: pygame.Surface):
        # 1. 🎯 鋪滿暗色泥土背景（Minecraft 經典風格）
        # for y_pos in range(config.current_height // 40 + 2):
        #     for x_pos in range(config.current_width // 40 + 2):
        #         screen.blit(self.assets.bg_dirt_img, (x_pos * 40, y_pos * 40))
        menu = self.menus.get(config.game_state)
        # print("[DEBUG: from ui/menu/menu_manager.py] ", config.game_state, menu)
        if menu:
            tool.screen_vague(screen, 20)
            menu.draw(screen)
