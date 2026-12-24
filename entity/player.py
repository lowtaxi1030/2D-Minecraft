from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    # from camera import Camera
    from contextes import DrawContext, EventContext, UpdateContext

# import math

import pygame

import config
import tool
from game_data.foods import FOODS

from .living_entity import LivingEntity


class Player(LivingEntity):
    ARMOR_SLOTS = ("helmet", "chestplate", "leggings", "boots")
    ARMOR_POINTS = {
        "leather": {"helmet": 1, "chestplate": 3, "leggings": 2, "boots": 1},
        "golden": {"helmet": 2, "chestplate": 5, "leggings": 3, "boots": 1},
        "iron": {"helmet": 2, "chestplate": 6, "leggings": 5, "boots": 2},
        "copper": {"helmet": 2, "chestplate": 5, "leggings": 4, "boots": 1},
        "diamond": {"helmet": 3, "chestplate": 8, "leggings": 6, "boots": 3},
    }
    ARMOR_DURABILITY = {
        "leather": {"helmet": 55, "chestplate": 80, "leggings": 75, "boots": 65},
        "golden": {"helmet": 77, "chestplate": 112, "leggings": 105, "boots": 91},
        "iron": {"helmet": 165, "chestplate": 240, "leggings": 225, "boots": 195},
        "copper": {"helmet": 165, "chestplate": 240, "leggings": 225, "boots": 195},
        "diamond": {"helmet": 363, "chestplate": 528, "leggings": 495, "boots": 429},
    }

    def __init__(self, spawn_x: int, spawn_y: int):

        self.spawn_x = spawn_x * config.BLOCK_SIZE
        self.spawn_y = spawn_y * config.BLOCK_SIZE

        # 1. 初始化玩家的形狀與位置 (先用 Rect 方塊代替)
        self.width, self.height = config.BLOCK_SIZE * 0.6, config.BLOCK_SIZE * 1.8
        self.rect = pygame.Rect(
            self.spawn_x,
            self.spawn_y,
            self.width,
            self.height,
        )

        self.display_width, self.display_height = config.BLOCK_SIZE * 0.875, config.BLOCK_SIZE * 1.8
        self.display_rect = pygame.Rect(
            self.rect.x,
            self.rect.y,
            self.display_width,
            self.display_height,
        )  # 用於顯示的矩形

        super().__init__(self.rect)

        # 2. 物理相關變數
        self.jump_strength = -10  # 1.2522 blocks per second
        self.is_grounded = False
        self.all_modes = ["survival", "creative", "spectator"]  # , "adventure" 之後再用
        self.mode_index = 0
        self.mode = self.all_modes[self.mode_index]
        self.current_speed = 4.317  # blocks per second
        self.jump_buffer = 0

        self.walk_speed = 4.317  # blocks per second
        self.cheat_speed = 30  # blocks per second
        self.run_speed = 5.612  # blocks per second  10 or 5.612
        self.ground_acceleration = 14.0  # blocks per second squared
        self.ground_deceleration = 20.0  # blocks per second squared
        self.flying_speed = 10.0  # blocks per second
        self.flying_run_speed = 20.0  # blocks per second

        self.buoyancy = 37
        self.swim_rise_accel = -20
        self.swim_sink_accel = 20
        self.water_drag = 0.5
        self.swim_speed = 4.3  # blocks per second
        self.swim_accel_x = self.swim_speed / 0.5
        self.is_submerged = False
        self.max_swim_speed = 10.0  # blocks per second

        self.wants_to_rise = False
        self.wants_to_sink = False
        self.wants_to_swim = False

        self.is_stuck = False
        self.is_running = False
        self.auto_jump = True
        self.is_flying = False

        self.desired_swimming = False
        self.is_swimming = False

        self.inv_type = None
        # self.crafting_types = [None, "inventory", "crafting_table"]
        self.hit_box_open = False

        # 記錄格式： { pygame.K_d: 上次按下的時間(毫秒), pygame.K_a: 上次按下的時間(毫秒) }
        self.last_press_time = {}
        self.DOUBLE_DELAY = 250

        # 背包程式
        # 格式：{"type": "方塊名稱", "count": 數量}
        # 如果格子是空的，就直接用 None 表示
        self.hotbar = [None] * 9  # 熱鍵列，長度為 9
        self.inventory = [None] * 27  # 主背包長度為 9X3=27

        self.selected_hotbar_index = 0
        # self.held_item = self.hotbar[self.selected_hotbar_index]

        self.move_direction = 0
        self.water_current_x = 0.0
        self.water_current_y = 0.0

        # 掉落傷害
        self.fall_distance = 0  # 玩家從空中掉落的距離，單位是像素
        self.safe_fall_distance = 4  # 安全掉落距離

        self.pending_drops: list[tuple[config.Item, str]] = []
        self.armor: dict[str, config.Item | None] = dict.fromkeys(self.ARMOR_SLOTS)
        self.air = 15.0
        self.max_air = 15.0
        self.drowning_cooldown = 0.0
        self.lava_damage_cooldown = 0.0
        self.is_underwater = False
        self.hunger = 20
        self.saturation = 5.0
        self.exhaustion = 0.0
        self.hunger_tick = 0.0
        self.starvation_tick = 0.0
        self.handled_item_click = False
        self.cactus_damage_cooldown = 0.0

    @property
    def held_item(self):
        return self.hotbar[self.selected_hotbar_index]

    @held_item.setter
    def held_item(self, value):
        self.hotbar[self.selected_hotbar_index] = value

    def check_double_press(self, key):
        current_time = pygame.time.get_ticks()
        is_double = False

        # 如果這個按鍵之前被按過，就計算時差
        if key in self.last_press_time:
            time_diff = current_time - self.last_press_time[key]
            # 💡 提示：如果時差在 250 毫秒內，且大於 10 毫秒（防止同一幀重複觸發）
            if 10 < time_diff <= self.DOUBLE_DELAY:
                is_double = True

        # 💡 提示：記得更新這一次按下的時間，留給下一次判斷用
        self.last_press_time[key] = current_time
        return is_double

    def handle_event(self, event, context: EventContext):

        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 3
            and not self.inv_type
            and config.game_state == "PLAYING"
            and not self.dead
        ):
            self.handled_item_click = self.use_held_item()

        if event.type == pygame.KEYDOWN:
            if not self.inv_type:
                if pygame.K_1 <= event.key <= pygame.K_9:
                    self.selected_hotbar_index = event.key - pygame.K_1

                # for _key in [pygame.K_d, pygame.K_RIGHT, pygame.K_a, pygame.K_LEFT]:
                #     is_double = self.check_double_press(_key)
                #     self._handle_run_and_swim(is_double)

                watched_keys = [pygame.K_d, pygame.K_RIGHT, pygame.K_a, pygame.K_LEFT]
                if event.key in watched_keys:
                    is_double = self.check_double_press(event.key)
                    self._handle_run_and_swim(is_double, context)

                if self.mode == "creative":
                    if event.key == pygame.K_SPACE:
                        if self.check_double_press(pygame.K_SPACE):
                            self.is_flying = not self.is_flying
                    if event.key == pygame.K_w:
                        if self.check_double_press(pygame.K_w):
                            self.is_flying = not self.is_flying
                    if event.key == pygame.K_UP:
                        if self.check_double_press(pygame.K_UP):
                            self.is_flying = not self.is_flying

                if self.can_drop_item():
                    if context.keys[pygame.K_LCTRL] or context.keys[pygame.K_RCTRL]:
                        if event.key == pygame.K_q:
                            self.pending_drops.append((self.drop_selected_item(drop_all=True), "drop"))
                    elif event.key == pygame.K_q:
                        self.pending_drops.append((self.drop_selected_item(), "drop"))

            if event.key == pygame.K_e:
                if self.inv_type is None:
                    self.inv_type = "creative_inventory" if self.mode == "creative" else "inventory"
                else:
                    self.inv_type = None

        if event.type == pygame.KEYUP:
            if event.key in [pygame.K_d, pygame.K_RIGHT, pygame.K_a, pygame.K_LEFT]:
                self.is_running = False

        if event.type == pygame.MOUSEWHEEL:
            self.selected_hotbar_index -= event.y
            if self.selected_hotbar_index >= 9:
                self.selected_hotbar_index = 0

            if self.selected_hotbar_index <= -1:
                self.selected_hotbar_index = 8

    def _handle_run_and_swim(self, is_double: bool, context: EventContext):
        water_surface_y = self._get_water_surface_y(context)
        if self.is_submerged and water_surface_y is not None and self.rect.top > water_surface_y:
            self.wants_to_swim = is_double
            self.is_running = False
        else:
            self.is_running = is_double
            self.wants_to_swim = False

    def handle_input(self):
        """處理鍵盤輸入（左右移動、跳躍）"""

        keys = pygame.key.get_pressed()
        if not self.inv_type:
            if self.mode == "spectator" or self.is_flying:
                self.vel_x = 0
                self.vel_y = 0

                # X 軸：左右控制
                if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                    self.vel_x -= self.flying_run_speed if self.is_running else self.flying_speed  # self.cheat_speed  # 往左是負
                if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                    self.vel_x += self.flying_run_speed if self.is_running else self.flying_speed  # self.cheat_speed  # 往右是正

                # Y 軸：上下自由飛行
                if keys[pygame.K_UP] or keys[pygame.K_w]:
                    self.vel_y -= self.flying_run_speed if self.is_running else self.flying_speed  # 往上飛是負（對抗重力）
                if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                    self.vel_y += self.flying_run_speed if self.is_running else self.flying_speed  # 往下飛是正
            elif self.mode != "spectator":
                self.move_direction = 0

                if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                    if self.is_flying:
                        self.vel_x = -self.flying_speed
                    elif self.is_submerged:
                        self.move_direction = -1  # 只記錄意圖，不碰vel_x
                    else:
                        self.move_direction = -1
                elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                    if self.is_flying:
                        self.vel_x = self.flying_speed
                    elif self.is_submerged:
                        self.move_direction = 1  # 只記錄意圖，不碰vel_x
                    else:
                        self.move_direction = 1
                elif self.is_submerged:
                    self.move_direction = 0  # 泡水時沒按鍵，意圖歸零(讓update()去逐漸減速，不是瞬間停)
                if keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]:
                    if self.is_grounded and not self.is_submerged:
                        if not self.is_flying:
                            self.vel_y = self.jump_strength
                            self.is_grounded = False
                    if self.is_submerged:
                        self.wants_to_rise = True
                else:
                    self.wants_to_rise = False

                if self.is_submerged and (keys[pygame.K_DOWN] or keys[pygame.K_s] or keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]):
                    self.wants_to_sink = True
                else:
                    self.wants_to_sink = False

        else:
            self.vel_x = 0

    def _on_horizontal_collision(self, block_rect: pygame.Rect, context: UpdateContext):
        """原型是 try alto jump"""

        if self.is_submerged or self.is_flying:
            return

        if self.auto_jump and self.is_grounded and not self.is_flying:
            height_difference = self.rect.bottom - block_rect.top

            """之後這段可以做成 _get_head_grid()"""

            head_grid_x = int(self.rect.centerx // config.BLOCK_SIZE)
            head_grid_y = int((self.rect.top - config.BLOCK_SIZE) // config.BLOCK_SIZE)

            head_grid_y = tool.clamp(0, config.MAP_HEIGHT - 1, head_grid_y)
            head_grid_x = head_grid_x

            """"""

            is_ceiling_clear = context.chunk_manager.get_block(head_grid_x, head_grid_y) == "air"

            # 💡 關鍵：高度差要在 1.5 格內，【並且】頭頂必須是空的才能跳！
            if (0 < height_difference <= config.BLOCK_SIZE * 1.5) and is_ceiling_clear:
                self.vel_y = self.jump_strength
                self.is_grounded = False
            else:
                self.is_running = False

    def _is_submerged(self, x_pos: int, context: UpdateContext) -> bool:
        """
        x_pos: 玩家的 x 座標 (像素)
        """
        center_grid_x = x_pos // config.BLOCK_SIZE
        sample_y = (self.rect.top + 1, self.rect.centery, self.rect.bottom - 1)
        for pixel_y in sample_y:
            grid_y = tool.clamp(0, config.MAP_HEIGHT - 1, pixel_y // config.BLOCK_SIZE)
            block = context.chunk_manager.get_block(center_grid_x * config.BLOCK_SIZE, grid_y * config.BLOCK_SIZE)
            if context.fluid_manager.is_fluid(block):
                return True
        return False

    def _get_water_surface_y(self, context: UpdateContext):
        # 玩家目前的格子座標
        grid_x = self.rect.centerx // config.BLOCK_SIZE
        grid_y = self.rect.centery // config.BLOCK_SIZE

        # 從玩家位置往上找，直到不是水為止
        while grid_y > 0:
            block_name = context.chunk_manager.get_block(grid_x * config.BLOCK_SIZE, grid_y * config.BLOCK_SIZE)
            if not context.fluid_manager.is_fluid(block_name):
                # 上一格就是水面
                return (grid_y + 1) * config.BLOCK_SIZE
            grid_y -= 1

        return None  # 沒找到水面

    # 更新邏輯  mouse_pos: tuple[int, int], dt: int, game_camera: Camera, fluid_manager: FluidManager
    def update(self, context: UpdateContext, dt: float):
        self.update_hurt_flash(dt)

        self._update_hunger(dt)

        self.is_submerged = any(self._is_submerged(x, context) for x in [self.rect.left, self.rect.centerx, self.rect.right - 1])
        if self.is_submerged:
            self.water_current_x, self.water_current_y = self._get_water_current(context)
        else:
            self.water_current_x = 0.0
            self.water_current_y = 0.0

        # keys = pygame.key.get_pressed()
        # still_moving = keys[pygame.K_a] or keys[pygame.K_d] or keys[pygame.K_LEFT] or keys[pygame.K_RIGHT]

        self.desired_swimming = self._get_desired_swimming_state(context)

        old_bottom = self.rect.bottom
        test_rect = self.rect.copy()
        test_rect.size = (new_size := self._get_pose_size())
        test_rect.bottom = old_bottom
        if self._can_change_pose(test_rect, context):
            self.rect = self._change_pose(new_size, old_bottom)
        # else:
        #     self.desired_swimming = True

        """處理重力、移動位置、以及與地圖方塊的碰撞偵測"""
        self.current_speed = self.run_speed if self.is_running else self.walk_speed  # self.cheat_speed

        left_x = int(self.rect.left // config.BLOCK_SIZE)
        right_x = int((self.rect.right - 1) // config.BLOCK_SIZE)
        top_y = tool.clamp(0, config.MAP_HEIGHT - 1, int(self.rect.top // config.BLOCK_SIZE))
        bottom_y = tool.clamp(0, config.MAP_HEIGHT - 1, int((self.rect.bottom - 1) // config.BLOCK_SIZE))

        self.is_stuck = (
            not tool.is_passable(context.chunk_manager.get_block(left_x * config.BLOCK_SIZE, top_y * config.BLOCK_SIZE))
            or not tool.is_passable(context.chunk_manager.get_block(left_x * config.BLOCK_SIZE, bottom_y * config.BLOCK_SIZE))
            or not tool.is_passable(context.chunk_manager.get_block(right_x * config.BLOCK_SIZE, top_y * config.BLOCK_SIZE))
            or not tool.is_passable(context.chunk_manager.get_block(right_x * config.BLOCK_SIZE, bottom_y * config.BLOCK_SIZE))
        ) and self.mode != "spectator"

        head_stuck = not tool.is_passable(context.chunk_manager.get_block(self.rect.centerx, top_y))
        feet_stuck = not tool.is_passable(context.chunk_manager.get_block(self.rect.centerx, bottom_y))

        self.is_fully_stuck = head_stuck and feet_stuck

        if self.is_submerged and not self.is_flying:
            self._apply_swim_horizontal_physics(dt)
        elif self.mode != "spectator" and not self.is_flying:
            self._apply_ground_horizontal_physics(dt)

        self.rect.x += self.vel_x * config.BLOCK_SIZE * dt

        if not self.is_fully_stuck:
            self._collide_x(context)
        # 應用重力
        if self.mode != "spectator" and not self.is_flying:
            if self.is_submerged:
                self._apply_swim_vertical_physics(dt)
            else:
                self.vel_y += self.gravity * dt

        # 預設玩家在空中
        self.is_grounded = False

        self._collide_y(context, dt)
        self._update_cactus_damage(context, dt)
        self._update_fluid_hazards(context, dt)

        screen_player_x = (self.rect.centerx - context.game_camera.scroll_x) * context.game_camera.zoom
        if context.mouse_pos[0] < screen_player_x:
            self.facing = -1
        elif context.mouse_pos[0] > screen_player_x:
            self.facing = 1

        self._update_display_rect()

    def _update_cactus_damage(self, context: UpdateContext, dt: float):
        if self.mode != "survival" or self.dead:
            return

        self.cactus_damage_cooldown = max(0.0, self.cactus_damage_cooldown - dt)
        block_size = config.BLOCK_SIZE
        left = self.rect.left // block_size
        right = (self.rect.right - 1) // block_size
        top = self.rect.top // block_size
        bottom = (self.rect.bottom - 1) // block_size

        touching_cactus = False
        for block_y in range(top, bottom + 1):
            for block_x in range(left, right + 1):
                if context.chunk_manager.get_block(block_x * block_size, block_y * block_size) != "cactus":
                    continue

                cactus_rect = pygame.Rect(block_x * block_size, block_y * block_size, block_size, block_size)
                if self.rect.colliderect(cactus_rect):
                    touching_cactus = True
                    break
            if touching_cactus:
                break

        if touching_cactus and self.cactus_damage_cooldown == 0:
            self.take_damage(1)
            self.cactus_damage_cooldown = 1.0
        elif not touching_cactus:
            self.cactus_damage_cooldown = 0.0

    def _update_fluid_hazards(self, context: UpdateContext, dt: float):
        if self.mode != "survival" or self.dead:
            self.is_underwater = False
            return

        head_block = context.chunk_manager.get_block(self.rect.centerx, self.rect.top + 2)
        self.is_underwater = head_block is not None and head_block.startswith("water")

        if self.is_underwater:
            self.air = max(0.0, self.air - dt)
            self.drowning_cooldown = max(0.0, self.drowning_cooldown - dt)
            if self.air == 0 and self.drowning_cooldown == 0:
                self.take_damage(2, ignore_armor=True)
                self.drowning_cooldown = 1.0
        else:
            self.air = min(self.max_air, self.air + dt * 2)
            self.drowning_cooldown = 0.0

        block_size = config.BLOCK_SIZE
        left = self.rect.left // block_size
        right = (self.rect.right - 1) // block_size
        top = self.rect.top // block_size
        bottom = (self.rect.bottom - 1) // block_size
        touching_lava = False
        for block_y in range(top, bottom + 1):
            for block_x in range(left, right + 1):
                block = context.chunk_manager.get_block(block_x * block_size, block_y * block_size)
                if block is None or not block.startswith("lava"):
                    continue
                lava_rect = pygame.Rect(block_x * block_size, block_y * block_size, block_size, block_size)
                if self.rect.colliderect(lava_rect):
                    touching_lava = True
                    break
            if touching_lava:
                break

        self.lava_damage_cooldown = max(0.0, self.lava_damage_cooldown - dt)
        if touching_lava and self.lava_damage_cooldown == 0:
            self.take_damage(4)
            self.lava_damage_cooldown = 1.0
        elif not touching_lava:
            self.lava_damage_cooldown = 0.0

    def eat_held_food(self) -> bool:
        if self.mode != "survival" or self.hunger >= 20 or self.held_item is None:
            return False

        food = FOODS.get(self.held_item["type"])
        if food is None:
            return False

        self.hunger = min(20, self.hunger + food["hunger"])
        self.saturation = min(float(self.hunger), self.saturation + food["saturation"])
        self.held_item["count"] -= 1
        if self.held_item["count"] <= 0:
            self.held_item = None
        return True

    def use_held_item(self) -> bool:
        if self.eat_held_food():
            return True
        return self.equip_held_armor()

    def equip_held_armor(self) -> bool:
        if self.mode != "survival" or self.held_item is None or self.held_item.get("count") != 1:
            return False

        item_type = self.held_item["type"]
        slot = next((slot for slot in self.ARMOR_SLOTS if item_type.endswith(f"_{slot}")), None)
        if slot is None:
            return False

        material = item_type[: -(len(slot) + 1)]
        if material not in self.ARMOR_POINTS:
            return False

        new_armor = self.held_item.copy()
        new_armor["durability"] = self.ARMOR_DURABILITY[material][slot]
        old_armor = self.armor[slot]
        self.armor[slot] = new_armor
        self.held_item = old_armor
        return True

    def get_armor_points(self) -> int:
        total = 0
        for slot, item in self.armor.items():
            if item is None:
                continue
            item_type = item.get("type", "")
            material = item_type[: -(len(slot) + 1)] if item_type.endswith(f"_{slot}") else ""
            total += self.ARMOR_POINTS.get(material, {}).get(slot, 0)
        return min(20, total)

    def take_damage(self, damage: int, ignore_armor: bool = False):
        if not ignore_armor and self.mode == "survival":
            armor_points = self.get_armor_points()
            damage = max(1, round(damage * (1 - min(0.8, armor_points * 0.04))))
            self._wear_armor(damage)
        super().take_damage(damage)

    def _wear_armor(self, damage: int):
        for slot, item in self.armor.items():
            if item is None:
                continue

            item["durability"] = item.get("durability", 1) - max(1, damage)
            if item["durability"] <= 0:
                self.armor[slot] = None

    def _update_hunger(self, dt: float):
        if self.mode != "survival" or self.dead:
            return

        if abs(self.vel_x) > 0.1:
            self.exhaustion += dt * (0.55 if self.is_running else 0.04)

        if self.exhaustion >= 4.0:
            self.exhaustion -= 4.0
            if self.saturation > 0:
                self.saturation = max(0.0, self.saturation - 1.0)
            elif self.hunger > 0:
                self.hunger -= 1

        if self.hunger >= 18 and self.hp < self.max_hp:
            self.hunger_tick += dt
            if self.hunger_tick >= 4.0:
                self.hunger_tick -= 4.0
                self.heal(1)
                self.exhaustion += 1.0
        else:
            self.hunger_tick = 0.0

        if self.hunger == 0 and self.hp > 10:
            self.starvation_tick += dt
            if self.starvation_tick >= 4.0:
                self.starvation_tick -= 4.0
                self.take_damage(1, ignore_armor=True)
        else:
            self.starvation_tick = 0.0

    def _get_pose_size(self):
        if self.desired_swimming:
            return (self.width, self.width)
        else:
            return (self.width, self.height)

    def _get_display_size(self):
        if self.is_swimming:
            return (self.display_height, self.display_width)
        else:
            return (self.display_width, self.display_height)

    def _can_change_pose(self, target_pose_rect: pygame.Rect, context: UpdateContext) -> bool:
        # 找出 target_pose_rect 覆蓋到的方塊範圍
        start_x, end_x, start_y, end_y = self._get_collision_range(target_pose_rect)

        # 逐一檢查這些方塊
        for y_pos in range(start_y, end_y):
            for x_pos in range(start_x, end_x):
                block_name = context.chunk_manager.get_block(x_pos * config.BLOCK_SIZE, y_pos * config.BLOCK_SIZE)
                if tool.is_passable(block_name) or self.mode == "spectator":
                    continue

                block_rect = pygame.Rect(
                    x_pos * config.BLOCK_SIZE,
                    y_pos * config.BLOCK_SIZE,
                    config.BLOCK_SIZE,
                    config.BLOCK_SIZE,
                )

                # 如果 target_pose_rect 與方塊有碰撞，就不能改變姿勢
                if target_pose_rect.colliderect(block_rect):
                    return False

        # 全部都沒有碰撞
        return True

    def _change_pose(self, size: tuple[int, int], bottom: int):
        new_rect = pygame.Rect(self.rect.x, self.rect.y, *size)
        new_rect.bottom = bottom
        self.is_swimming = self.desired_swimming

        return new_rect

    def _apply_swim_horizontal_physics(self, dt):
        if self.move_direction != 0:
            self.vel_x += (self.move_direction * self.swim_accel_x + self.water_current_x) * dt
        else:
            self.vel_x += self.water_current_x * dt
        self.vel_x *= 1 - self.water_drag * dt
        max_speed = self.swim_speed * (1.5 if self.is_swimming else 1.0)
        self.vel_x = tool.clamp(-max_speed, max_speed, self.vel_x)

    def _apply_ground_horizontal_physics(self, dt: float) -> None:
        if self.move_direction != 0:
            self.vel_x += self.move_direction * self.ground_acceleration * dt
        elif self.vel_x > 0:
            self.vel_x = max(0.0, self.vel_x - self.ground_deceleration * dt)
        elif self.vel_x < 0:
            self.vel_x = min(0.0, self.vel_x + self.ground_deceleration * dt)

        self.vel_x = tool.clamp(-self.current_speed, self.current_speed, self.vel_x)

    def _apply_swim_vertical_physics(self, dt):
        self.vel_y += (self.gravity - self.buoyancy + self.water_current_y) * dt
        if self.wants_to_rise:
            self.vel_y += self.swim_rise_accel * dt
        if self.wants_to_sink:
            self.vel_y += self.swim_sink_accel * dt
        self.vel_y *= 1 - self.water_drag * dt
        self.vel_y = tool.clamp(-self.max_swim_speed, self.max_swim_speed, self.vel_y)

    def _get_water_current(self, context: UpdateContext) -> tuple[float, float]:
        current_x = 0.0
        current_y = 0.0
        current_count = 0
        sample_x = (self.rect.left, self.rect.centerx, self.rect.right - 1)
        sample_y = (self.rect.top + 1, self.rect.centery, self.rect.bottom - 1)

        for pixel_y in sample_y:
            for pixel_x in sample_x:
                block = context.chunk_manager.get_block(pixel_x, pixel_y)
                if block is None or not block.startswith("water"):
                    continue

                flow_x, flow_y = context.fluid_manager.get_player_current_at(
                    pixel_x // config.BLOCK_SIZE,
                    pixel_y // config.BLOCK_SIZE,
                )
                if flow_x != 0 or flow_y != 0:
                    current_x += flow_x
                    current_y += flow_y
                    current_count += 1

        if current_count == 0:
            return 0.0, 0.0
        return current_x / current_count, current_y / current_count

    def _can_swim(self, context: UpdateContext):
        water_surface_y = self._get_water_surface_y(context)
        return self.wants_to_swim and self.is_submerged and water_surface_y is not None and self.rect.top > water_surface_y

    def _get_desired_swimming_state(self, context: UpdateContext):

        if self.is_flying:
            return False

        if self._can_swim(context):
            return True

        if self.is_swimming and self.is_submerged:
            # 保持游泳模式，不要強制站起來
            return True

        return False

    """_collide_x、y"""

    def _can_take_fall_damage(self):
        return self.mode == "survival"

    def _handle_fall_damage(self):
        fallen_blocks = self.fall_distance / config.BLOCK_SIZE
        if fallen_blocks >= self.safe_fall_distance and self._can_take_fall_damage():
            self.take_damage(damage := int(fallen_blocks) - (self.safe_fall_distance - 1))  # noqa: F841
            # print(f"掉落了 {fallen_blocks:.2f} 格，受到{damage}傷害！")
        self.fall_distance = 0  # 落地後重置掉落距離

    def _should_ignore_collision(self, block_name):
        return tool.is_passable(block_name) or self.mode == "spectator"

    """"""

    def _update_display_rect(self):
        """更新顯示用的矩形位置與大小"""
        self.display_rect.width, self.display_rect.height = self._get_display_size()
        self.display_rect.centerx = self.rect.centerx
        self.display_rect.bottom = self.rect.bottom

    def draw(self, context: DrawContext):
        """將玩家畫在畫面上 (記得扣除鏡頭捲動位移)"""
        # 計算在螢幕上的實際繪製位置
        render_x = self.display_rect.x - context.camera.scroll_x
        render_y = self.display_rect.y - context.camera.scroll_y

        hit_box_rect = pygame.Rect(
            self.rect.x - context.camera.scroll_x, self.rect.y - context.camera.scroll_y, self.rect.width, self.rect.height
        )

        if self.mode == "spectator":
            # 1. 建立一個全新的臨時 Surface，大小跟你的 rect 一樣
            temp_surface = pygame.Surface((self.display_rect.width, self.display_rect.height), pygame.SRCALPHA)

            # 2. 填入顏色與透明度，第四個參數就是 Alpha 值 (0 ~ 255)
            # (0, 128, 255) 是原本的藍色，128 代表 50% 半透明
            temp_surface.fill((*tool.Colors.YELLOW, 128))

            # 3. 把這個半透明的 Surface 畫到螢幕上（記得扣掉鏡頭的捲動偏移 scroll）
            context.screen.blit(temp_surface, (render_x, render_y))
        else:
            # 生存模式：照舊畫你原本完全不透明的普通方塊
            # 這裡的坐標一樣要記得扣掉你的 scroll 喔！
            pygame.draw.rect(
                context.screen,
                tool.Colors.YELLOW,
                (render_x, render_y, self.display_rect.width, self.display_rect.height),
            )
            if self.hit_box_open:
                pygame.draw.rect(
                    context.screen,
                    tool.Colors.RED,
                    hit_box_rect,
                    1,
                )
        hurt_rect = pygame.Rect(render_x, render_y, self.display_rect.width, self.display_rect.height)
        self.draw_hurt_flash(context.screen, hurt_rect)

    """受傷、死亡"""

    def die(self):
        for item in self.hotbar + self.inventory + list(self.armor.values()):
            if item is not None:
                self.pending_drops.append((item, "death"))

        self.hotbar = [None] * 9
        self.inventory = [None] * 27
        self.armor = dict.fromkeys(self.ARMOR_SLOTS)

        super().die()
        self.fall_distance = 0

    def _respawn(self):

        self.dead = False

        self.hp = self.max_hp
        self.hunger = 20
        self.saturation = 5.0
        self.exhaustion = 0.0
        self.air = self.max_air
        self.drowning_cooldown = 0.0
        self.lava_damage_cooldown = 0.0
        self.cactus_damage_cooldown = 0.0
        self.is_underwater = False
        self.rect.x = self.spawn_x
        self.rect.y = self.spawn_y

        self.vel_x = 0
        self.vel_y = 0
        self.fall_distance = 0
        self.is_grounded = False
        self._update_display_rect()

    """外部用函式"""

    def remove_selected_item(self, count: int):
        if self.should_consume_block():
            self.held_item["count"] -= count
            if self.held_item["count"] <= 0:
                self.held_item = None

    def pick_item(self, item_type: str | None):
        if self.mode == "survival":
            self._survival_pick_item(item_type)
        elif self.mode == "creative":
            self._creative_pick_item(item_type)

    def _survival_pick_item(self, item_type: str | None):
        """
        背包 / hotbar 找 item_type
            ↓
        找到？
        ├─ 是 → 把游標 / 選取欄位切到它
        └─ 否 → 什麼都不做
        """

        for i, item in enumerate(self.hotbar):
            if item is not None and item["type"] == item_type:
                self.selected_hotbar_index = i
                return

        for i, item in enumerate(self.inventory):
            if item is not None and item["type"] == item_type:
                self.held_item, self.inventory[i] = self.inventory[i], self.held_item
                return

    def _creative_pick_item(self, item_type: str | None):
        if item_type == "air":
            return

        # 1. Hotbar 已經有相同物品？
        for i, item in enumerate(self.hotbar):
            if item is not None and item["type"] == item_type:
                self.selected_hotbar_index = i
                return

        # 2.玩家目前是空手？
        if self.held_item is None:
            self.held_item = {"type": item_type, "count": 1}
            return

        # 3.Hotbar 有空格？
        for i, item in enumerate(self.hotbar):
            if item is None:
                self.selected_hotbar_index = i
                self.held_item = {"type": item_type, "count": 1}

        # 4.Hotbar 沒空格
        self.held_item = {"type": item_type, "count": 1}

    def _move_hand_item_to_inventory(self):
        hand = self.held_item

        if hand is None:
            return True

        # print("搬運", hand)

        for i, item in enumerate(self.inventory):
            if item is None:
                self.inventory[i] = hand
                self.held_item = None
                # print("放到 inventory", i)
                return True

        return False

    """掉落物相關"""

    def give_item(self, item_type: str, count: int, should_modify=True, target: str | None = None):
        if not should_modify:
            return count

        if target is None or target == "hotbar":
            count = self._try_merge_slots(self.hotbar, item_type, count)
        if target is None or target == "inventory":
            count = self._try_merge_slots(self.inventory, item_type, count)

        if target is None or target == "hotbar":
            count = self._try_find_empty_slot(self.hotbar, item_type, count)
        if target is None or target == "inventory":
            count = self._try_find_empty_slot(self.inventory, item_type, count)

        return count

    def drop_selected_item(self, drop_all=False):
        current_item = self.held_item
        if current_item is not None:
            dropped_item = {
                "type": current_item["type"],
                "count": current_item["count"] if drop_all else 1,
            }

            if drop_all:
                self.held_item = None
            else:
                current_item["count"] -= 1
                if current_item["count"] == 0:
                    self.held_item = None

            return dropped_item
        else:
            return None

    def _try_merge_slots(self, slots, item_type: str, count: int):
        for _, item in enumerate(slots):
            if item is not None and item["type"] == item_type and item["count"] < config.MAX_STACK:
                can_place_num = config.MAX_STACK - item["count"]
                put_num = min(count, can_place_num)
                item["count"] += put_num
                count -= put_num

                if count == 0:
                    return count

        return count

    def _try_find_empty_slot(self, slots, item_type, count):
        if count <= 0:
            return 0

        for index, item in enumerate(slots):
            if item is None:
                put_num = min(count, config.MAX_STACK)

                slots[index] = {"type": item_type, "count": put_num}

                count -= put_num

                if count == 0:
                    return 0

        return count

    """各種判定"""

    def will_drop_item_entity(self):
        return self.mode == "survival"

    def can_break_block(self):
        return self.mode != "spectator"

    def can_place_block(self):
        return self.mode != "spectator"

    def can_pickup_item(self, item_type: str) -> bool:
        """判斷玩家是否能撿起指定類型的物品"""
        if self.mode == "spectator":
            return False

        # 1. 檢查快捷列 (hotbar)
        for item in self.hotbar:
            if item is None:
                return True  # 有空位，直接可以撿
            if item["type"] == item_type and item["count"] < 64:
                return True  # 有同類型且未滿 64，可以疊加

        # 2. 檢查背包 (inventory)
        for item in self.inventory:
            if item is None:
                return True  # 有空位，直接可以撿
            if item["type"] == item_type and item["count"] < 64:
                return True  # 有同類型且未滿 64，可以疊加

        return False

    def can_drop_item(self):
        return self.mode != "spectator"

    def should_consume_block(self):
        return self.mode == "survival"

    def can_pick_block(self):
        return self.mode in ["creative", "survival"]
