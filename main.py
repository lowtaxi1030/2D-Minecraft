import os
import random
import time

import opensimplex
import pygame

import asset_manager
import camera
import config
import save_manager
import tool
import world_manager
from blocks import register_blocks
from blocks.registry import BlockRegistry
from chunk_manager import ChunkManager
from craft_manager import CraftingManager
from entity.passive.animal import PassiveAnimal
from entity.player import Player
from environment_systems import EnvironmentSystems
from fluid_manager import FluidManager
from game_data import crafting_recipes
from ui import ui_manager

block_registry = BlockRegistry()
register_blocks.register_all_blocks(block_registry)

chunk_manager = ChunkManager()

save = save_manager.SaveManager(chunk_manager)
crafting_manager = CraftingManager()

# 告訴系統將下一個建立的視窗放在螢幕正中央
os.environ["SDL_VIDEO_CENTERED"] = "1"

pygame.init()
screen = pygame.display.set_mode((config.WIDTH, config.HEIGHT), pygame.RESIZABLE)
world_surface = pygame.Surface((config.current_width, config.current_height))
world_surface_storage = world_surface
clock = pygame.time.Clock()
# screen_text = f"2D Minecraft - {config.GAME_VERSION}"
pygame.display.set_caption(f"2D Minecraft - {config.GAME_VERSION}")  # 之後放screen_text


player = Player(0, 20)

asset = asset_manager.AssetManager()
asset.load()

ui = ui_manager.UI(asset, player)
world = world_manager.WorldManager(asset, chunk_manager, player, block_registry)

last_chunk = None

save.load_world(player, world)

game_camera = camera.Camera(asset, player, chunk_manager)
environment_systems = EnvironmentSystems(chunk_manager.chunks)
fluid_manager = FluidManager(chunk_manager.chunks)
for chunk_x, chunk in chunk_manager.chunks.items():
    fluid_manager.register_chunk_fluids(chunk_x, chunk)


def switch_world(world_name: str) -> None:
    global save, fluid_manager, environment_systems, last_chunk, autosave_timer

    save.save_world(player, world)
    config.CURRENT_WORLD = world_name
    chunk_manager.chunks.clear()
    chunk_manager.pending_chunk_changes.clear()
    world.animal_spawned_chunks.clear()
    world.animal_spawn_timer = 0.0
    world.entity_manager.entities = [
        entity for entity in world.entity_manager.entities if not isinstance(entity, PassiveAnimal)
    ]
    save = save_manager.SaveManager(chunk_manager)
    if not save.level_path().exists():
        config.WORLD_SEED = random.randint(0, 999999)
    save.load_world(player, world)

    fluid_manager = FluidManager(chunk_manager.chunks)
    for chunk_x, chunk in chunk_manager.chunks.items():
        fluid_manager.register_chunk_fluids(chunk_x, chunk)
    environment_systems = EnvironmentSystems(chunk_manager.chunks)

    game_camera.scroll_x = player.rect.centerx
    game_camera.scroll_y = 0
    game_camera.offset_x = 0
    game_camera.offset_y = 0
    last_chunk = None
    autosave_timer = 0.0
    config.pause_background = None
    config.game_state = "PLAYING"

crafting_recipes.register_recipes(crafting_manager)
# print("Recipes registered:", len(crafting_manager.recipes))
# print("Registered recipes:")
# for recipe in crafting_manager.recipes:
#     print(f"Ingredients: {recipe.ingredients}, Result: {recipe.result['type']} x{recipe.result['count']}")


frame_timers = {}
frame_count = 0
autosave_timer = 0.0
autosave_interval = 300.0

dt = 0
opensimplex.noise2(0, 0)  # 逼 numba 先暖機

while config.running:
    events = pygame.event.get()
    keys = pygame.key.get_pressed()
    mouse_buttons = pygame.mouse.get_pressed()
    mouse_pos = pygame.mouse.get_pos()
    screen.fill(tool.Colors.CYAN)

    fps = clock.get_fps()

    if config.game_state == "PLAYING":
        current_chunk = player.rect.centerx // (config.CHUNK_WIDTH * config.BLOCK_SIZE)
        t9 = time.perf_counter()
        game_camera.update(player, fluid_manager, dt)
        frame_timers["camera.update"] = frame_timers.get("camera.update", 0) + (time.perf_counter() - t9)

        t10 = time.perf_counter()
        surface_width = max(1, int(config.current_width / game_camera.zoom))
        surface_height = max(1, int(config.current_height / game_camera.zoom))
        storage_width, storage_height = world_surface_storage.get_size()
        if storage_width < surface_width or storage_height < surface_height:
            storage_width = max(storage_width, ((surface_width + 127) // 128) * 128)
            storage_height = max(storage_height, ((surface_height + 127) // 128) * 128)
            world_surface_storage = pygame.Surface((storage_width, storage_height))

        if world_surface.get_size() != (surface_width, surface_height):
            world_surface = world_surface_storage.subsurface((0, 0, surface_width, surface_height))
        world_surface.fill(tool.Colors.CYAN)
        frame_timers["world_surface"] = frame_timers.get("world_surface", 0) + (time.perf_counter() - t10)

        t0 = time.perf_counter()
        game_camera.draw_world(world_surface, mouse_pos, world)
        frame_timers["camera.draw_world"] = frame_timers.get("camera.draw_world", 0) + (time.perf_counter() - t0)

        t1 = time.perf_counter()
        for event in events:
            ui.handle_events(event, player, mouse_pos, world, crafting_manager)
            world.handle_event(event, keys, chunk_manager, fluid_manager)

        world.handle_input(mouse_buttons, mouse_pos, player, game_camera, fluid_manager, ui)
        ui.handle_input()

        frame_timers["event_loop"] = frame_timers.get("event_loop", 0) + (time.perf_counter() - t1)

        # 更新
        """任何一幀裡，只要牽涉到「滑鼠螢幕座標 → 世界座標」的換算，都必須使用「跟這一幀實際顯示畫面一致」的那個 zoom 值"""

        t3 = time.perf_counter()
        world.update(mouse_pos, player, game_camera, fluid_manager, environment_systems, dt)
        frame_timers["world.update"] = frame_timers.get("world.update", 0) + (time.perf_counter() - t3)

        t4 = time.perf_counter()
        ui.update(events, player, fps, mouse_pos, mouse_buttons, game_camera, world, chunk_manager)
        frame_timers["ui.update"] = frame_timers.get("ui.update", 0) + (time.perf_counter() - t4)

        t5 = time.perf_counter()
        asset.update()
        fluid_manager.update(pygame.time.get_ticks())
        frame_timers["asset_fluid_update"] = frame_timers.get("asset_fluid_update", 0) + (time.perf_counter() - t5)

        # frame_timers["all_updates"] = frame_timers.get("all_updates", 0) + (time.perf_counter() - t2_1)

        for item, reason in player.pending_drops:
            world.spawn_item_entity(item, player.rect.centerx, player.rect.top, reason, player)
        player.pending_drops.clear()

        autosave_timer += dt
        if autosave_timer >= autosave_interval and not player.dead:
            save.save_world(player, world)
            autosave_timer = 0.0

        # t3_1 = time.perf_counter()
        # 畫圖
        t6 = time.perf_counter()
        world.draw(world_surface, game_camera)
        frame_timers["draw_to_surface"] = frame_timers.get("draw_to_surface", 0) + (time.perf_counter() - t6)

        t7 = time.perf_counter()
        game_camera.draw(screen, world_surface)
        frame_timers["camera.draw(scale)"] = frame_timers.get("camera.draw(scale)", 0) + (time.perf_counter() - t7)

        t8 = time.perf_counter()
        ui.draw(screen, player)
        frame_timers["ui.draw"] = frame_timers.get("ui.draw", 0) + (time.perf_counter() - t8)

        # frame_timers["all_draws"] = frame_timers.get("all_draws", 0) + (time.perf_counter() - t3_1)

        # 不要顯示ui
        if player.dead:
            config.pause_background = screen.copy()

        if current_chunk != last_chunk:
            # t9 = time.perf_counter()
            # game_camera._load_visible_chunks(player, fluid_manager)
            # chunk_load_time = time.perf_counter() - t9
            # print(f"[chunk載入] 花了 {chunk_load_time*1000:.2f}ms")  # 獨立即時印出，不進平均
            last_chunk = current_chunk

    elif config.game_state in ui.menu_manager.menus:
        if config.pause_background is not None:
            screen.blit(config.pause_background, (0, 0))
        else:
            screen.fill(tool.Colors.CYAN)  # 或者用一個預設背景顏色
        ui.update(events, player, fps, mouse_pos, mouse_buttons, game_camera, world, chunk_manager)
        ui.draw(screen, player)
        if selected_world := ui.menu_manager.take_world_selection():
            switch_world(selected_world)

    for event in events:
        if event.type == pygame.VIDEORESIZE:
            config.current_width = event.w
            config.current_height = event.h
            screen = pygame.display.set_mode((event.w, event.h), screen.get_flags())

        if event.type == pygame.QUIT:
            config.running = False

        if event.type == pygame.KEYDOWN:
            if config.game_state == "PLAYING":
                if event.key == pygame.K_ESCAPE:
                    config.pause_background = screen.copy()
                    config.game_state = "PAUSE"
                if event.key == pygame.K_F3:
                    config.show_debug_screen = not config.show_debug_screen

    t10 = time.perf_counter()
    pygame.display.flip()
    frame_timers["flip"] = frame_timers.get("flip", 0) + (time.perf_counter() - t10)
    dt = clock.tick(60) / 1000.0

    frame_count += 1
    if frame_count >= 60 and config.fps_check:
        total = sum(frame_timers.values())
        breakdown = " | ".join(f"{k}: {v/frame_count*1000:.2f}ms" for k, v in frame_timers.items())
        print(f"[FPS:{clock.get_fps():.0f}] 平均每幀: {total/frame_count*1000:.2f}ms | {breakdown}")
        frame_timers = {}
        frame_count = 0

pygame.quit()

save.save_world(player, world)
