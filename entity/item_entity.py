from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from asset_manager import AssetManager
    from chunk_manager import ChunkManager
    from contextes import DrawContext, UpdateContext
    from entity.player import Player
import random
from typing import Any

import pygame

import config
import tool

from .entity import Entity


class ItemEntity(Entity):
    MAX_AGE_SECONDS = 300.0

    def __init__(
        self,
        item: config.Item,
        x: int | float,
        y: int | float,
        spawn_reason: str,
        player: Player,
        img: pygame.Surface,
    ) -> None:
        """
        直接傳入方塊的左上角座標，至中由本身自行處理\n
        spawn_reason 可以是：\n
        "drop"     --玩家按 Q 丟出\n
        "inv_drop" --從背包丟出\n
        "break"    --挖方塊掉落\n
        "craft"    --合成出來的東西因背包沒有空間而跑出來\n
        "death"    --玩家死亡掉落\n
        "mob"      --生物掉落\n
        "container"    --箱子、熔爐等噴出\n
        "command"  --指令生成\n
        """
        self.spawn_reason = spawn_reason

        self.item_type: str = str(item["type"])
        self.count: int = int(item["count"])

        self.age: float = 0.0

        self.size = config.BLOCK_SIZE * 0.6
        offset = (config.BLOCK_SIZE - self.size) / 2

        self.rect = pygame.Rect(x + offset, y + offset, self.size, self.size)
        super().__init__(self.rect)

        self.gravity = 1
        self.is_grounded = True

        self.image = pygame.transform.scale(img, (self.size, self.size))

        self.pickup_delay = 30  # 幾 tick 後才能撿
        self.is_attracting = False
        self.MAX_SPEED = 6

        self.ACCELERATION = 0.35

        self.air_friction = 0.98
        self.ground_friction = 0.6
        self.is_in_water = False
        self.was_in_water = False
        self.water_velocity_x = 0.0
        self.water_velocity_y = 0.0
        self.water_gravity = 40.0
        self.water_buoyancy = 40.5
        self.water_drag = 0.5
        self.move_remainder_x = 0.0
        self.move_remainder_y = 0.0

        self._init_spawn_reason(player)

    def _init_spawn_reason(self, player: Player) -> None:
        match self.spawn_reason:
            case "drop":
                self._init_drop(player)

            case "inv_drop":
                self._init_inv_drop(player)

            case "break":
                self._init_break()

            case "craft":
                self._init_craft(player)

            case "death":
                self._init_death()

            case "mob":
                self._init_mob()

            case "container":
                self._init_container()

            case "command":
                self._init_command()

    """各種初始化函式"""

    def _init_drop(self, player: Player) -> None:
        self.pickup_delay = 60

        self.vel_x = player.facing * 15
        self.vel_y = -4

    def _init_inv_drop(self, player: Player) -> None:
        self.pickup_delay = 120

        self.vel_x = player.facing * 25
        self.vel_y = -5

    def _init_break(self) -> None:
        speed = random.randint(5, 10)
        self.vel_x = random.choice([speed, -speed])
        self.vel_y = -8
        self.pickup_delay = 10

    def _init_craft(self, player: Player) -> None:
        self.pickup_delay = 60

        self.vel_x = player.facing * 15
        self.vel_y = -4

    def _init_death(self) -> None:
        self.pickup_delay = 60

        speed = random.randint(5, 18)
        self.vel_x = random.choice([speed, -speed])
        self.vel_y = -4

    def _init_mob(self) -> None:
        pass

    def _init_container(self) -> None:
        speed = random.randint(2, 5)
        self.vel_x = random.choice([speed, -speed])
        self.vel_y = -3
        self.pickup_delay = 0

    def _init_command(self) -> None:
        pass

    def update(self, context: UpdateContext, dt: float) -> None:
        self.age += max(0.0, dt)
        if self.age >= self.MAX_AGE_SECONDS:
            self.remove = True
            return

        if self.pickup_delay > 0:
            self.pickup_delay -= 1

        fluid = self._get_contact_fluid(context)
        if fluid == "lava" and not self.item_type.startswith("netherite_"):
            self.remove = True
            return
        self.is_in_water = fluid == "water"

        if self.is_in_water and not self.was_in_water:
            self.water_velocity_x = self.vel_x * 60 / config.BLOCK_SIZE
            self.water_velocity_y = self.vel_y * 60 / config.BLOCK_SIZE
        elif not self.is_in_water and self.was_in_water:
            self.vel_x = self.water_velocity_x * config.BLOCK_SIZE / 60
            self.vel_y = self.water_velocity_y * config.BLOCK_SIZE / 60
            self.was_in_water = False

        self.is_attracting = self._should_attract(context.player)

        if self.is_attracting:
            self._apply_attraction(context.player)
        elif self.is_in_water:
            block_x = self.rect.centerx // config.BLOCK_SIZE
            block_y = self.rect.centery // config.BLOCK_SIZE
            get_current = getattr(context.fluid_manager, "get_current_at", None)
            if get_current is None:
                flow_x, flow_y = self._get_water_current(context, block_x, block_y)
            else:
                flow_x, flow_y = get_current(block_x, block_y)
            self._handle_water_movement(flow_x, flow_y, dt)
        else:
            self._handle_movement()

        self.was_in_water = self.is_in_water

        self.is_grounded = False

        self.move_remainder_x += self.vel_x
        move_x = int(self.move_remainder_x)
        self.move_remainder_x -= move_x
        self.rect.x += move_x
        self._collide_x(context.chunk_manager)

        self.move_remainder_y += self.vel_y
        move_y = int(self.move_remainder_y)
        self.move_remainder_y -= move_y
        self.rect.y += move_y
        self._collide_y(context.chunk_manager)

    def _get_contact_fluid(self, context: UpdateContext) -> str | None:
        points = (
            self.rect.center,
            (self.rect.left + 1, self.rect.top + 1),
            (self.rect.right - 1, self.rect.top + 1),
            (self.rect.left + 1, self.rect.bottom - 1),
            (self.rect.right - 1, self.rect.bottom - 1),
        )
        found_water = False
        for x, y in points:
            block = context.chunk_manager.get_block(x, y)
            fluid = context.fluid_manager.get_fluid_type(block)
            if fluid == "lava":
                return "lava"
            if fluid == "water":
                found_water = True
        return "water" if found_water else None

    def _handle_water_movement(self, flow_x: float, flow_y: float, dt: float):
        drag = max(0.0, 1.0 - self.water_drag * dt)
        self.water_velocity_x = (self.water_velocity_x + flow_x * dt) * drag
        self.water_velocity_y = (self.water_velocity_y + (self.water_gravity - self.water_buoyancy + flow_y) * dt) * drag

        self.water_velocity_x = tool.clamp(-4.0, 4.0, self.water_velocity_x)
        self.water_velocity_y = tool.clamp(-4.0, 4.0, self.water_velocity_y)
        self.vel_x = self.water_velocity_x * config.BLOCK_SIZE * dt
        self.vel_y = self.water_velocity_y * config.BLOCK_SIZE * dt

    @staticmethod
    def _get_water_current(context: UpdateContext, block_x: int, block_y: int) -> tuple[float, float]:
        block = context.chunk_manager.get_block(block_x * config.BLOCK_SIZE, block_y * config.BLOCK_SIZE)
        if block == "water_flow":
            return 0.0, 1.5
        if block is None or not block.startswith("water"):
            return 0.0, 0.0

        direction = context.fluid_manager._get_fluid_direction("water", block_x, block_y)
        if direction in (-1, 1):
            return direction * 0.5, 0.0
        return 0.0, 0.0

    def _should_attract(self, player: Player) -> bool:
        if self.pickup_delay > 0:
            return False

        distance_x = player.rect.centerx - self.rect.centerx
        distance_y = player.rect.bottom - self.rect.centery
        pickup_distance = config.BLOCK_SIZE * 2
        return (
            player.can_pickup_item(self.item_type)
            and distance_x * distance_x + distance_y * distance_y < pickup_distance * pickup_distance
        )

    def _get_collision_range(self):
        block_size = config.BLOCK_SIZE
        start_x = self.rect.left // block_size
        end_x = (self.rect.right - 1) // block_size + 1
        start_y = max(0, self.rect.top // block_size)
        end_y = min(config.MAP_HEIGHT, (self.rect.bottom - 1) // block_size + 1)
        return (start_x, end_x, start_y, end_y)

    def _handle_movement(self):
        self.vel_y += self.gravity
        self.vel_y = tool.clamp(-18, 18, self.vel_y)

        if self.vel_x != 0:
            if self.is_grounded:
                self.vel_x *= self.ground_friction
            else:
                self.vel_x *= self.air_friction

    def resolve_stuck(self, new_block_rect: pygame.Rect, player: Player, chunk_manager: ChunkManager):
        if not new_block_rect.colliderect(self.rect):
            return

        center_grid_x = self.rect.centerx // config.BLOCK_SIZE
        center_grid_y = self.rect.centery // config.BLOCK_SIZE

        start_x = center_grid_x - 3
        end_x = center_grid_x + 4

        start_y = max(0, center_grid_y - 3)
        end_y = min(config.MAP_HEIGHT, center_grid_y + 4)

        original_x = self.rect.x
        original_y = self.rect.y

        step = 1

        for _ in range(config.BLOCK_SIZE):
            center_grid_x = self.rect.centerx // config.BLOCK_SIZE
            center_grid_y = self.rect.centery // config.BLOCK_SIZE

            if self.rect.centerx > player.rect.centerx:
                step = -1

            self.rect.x += step

            if not self._is_colliding(start_x, end_x, start_y, end_y, chunk_manager):
                return

        self.rect.x = original_x

        step *= -1

        for _ in range(config.BLOCK_SIZE):
            if not self._is_colliding(start_x, end_x, start_y, end_y, chunk_manager):
                return

        self.rect.x = original_x

        for _ in range(config.BLOCK_SIZE):
            self.rect.y -= 1
            if not self._is_colliding(start_x, end_x, start_y, end_y, chunk_manager):
                return

        self.rect.y = original_y

    def _apply_attraction(self, player: Player):
        player_pos = pygame.math.Vector2(player.rect.center)
        self_pos = pygame.math.Vector2(self.rect.center)
        direction = player_pos - self_pos

        # 版本1：離玩家越遠，速度越快
        distance = direction.length()

        speed = min(distance * 0.15, self.MAX_SPEED)

        if direction.length() > 0:
            direction.normalize_ip()

        self.vel_x = direction.x * speed
        self.vel_y = direction.y * speed

    def _collide_x(self, chunk_manager: ChunkManager):
        start_x, end_x, start_y, end_y = self._get_collision_range()
        for y_pos in range(start_y, end_y):
            for x_pos in range(start_x, end_x):
                block_name = chunk_manager.get_block(x_pos * config.BLOCK_SIZE, y_pos * config.BLOCK_SIZE)
                if tool.is_passable(block_name):
                    continue

                block_rect = pygame.Rect(
                    x_pos * config.BLOCK_SIZE,
                    y_pos * config.BLOCK_SIZE,
                    config.BLOCK_SIZE,
                    config.BLOCK_SIZE,
                )

                # 如果 X 移動後撞到了方塊
                if self.rect.colliderect(block_rect):
                    # 往右移動時撞到（速度大於 0）
                    if self.vel_x > 0:
                        self.rect.right = block_rect.left
                    # 往左移動時撞到（速度小於 0）
                    elif self.vel_x < 0:
                        self.rect.left = block_rect.right
                    self.vel_x = 0
                    self.move_remainder_x = 0.0
                    self.water_velocity_x = 0.0

    def _collide_y(self, chunk_manager: ChunkManager):
        start_x, end_x, start_y, end_y = self._get_collision_range()
        for y_pos in range(start_y, end_y):
            for x_pos in range(start_x, end_x):
                block_name = chunk_manager.get_block(x_pos * config.BLOCK_SIZE, y_pos * config.BLOCK_SIZE)
                if tool.is_passable(block_name):
                    continue

                block_rect = pygame.Rect(
                    x_pos * config.BLOCK_SIZE,
                    y_pos * config.BLOCK_SIZE,
                    config.BLOCK_SIZE,
                    config.BLOCK_SIZE,
                )

                if self.rect.colliderect(block_rect):
                    if self.vel_y > 0:
                        self.rect.bottom = block_rect.top
                    if self.vel_y < 0:
                        self.rect.top = block_rect.bottom
                    self.vel_y = 0
                    self.is_grounded = True
                    self.move_remainder_y = 0.0
                    self.water_velocity_y = 0.0

    def draw(self, context: DrawContext) -> None:
        draw_rect = self.rect.copy()
        draw_rect.x -= context.camera.scroll_x
        draw_rect.y -= context.camera.scroll_y
        if self.is_grounded and not self.is_in_water and not self.is_attracting:
            float_y = tool.float_offset(self.age * 60, speed=10, offset=-15)
            draw_rect.y += float_y

        context.screen.blit(self.image, draw_rect.topleft)

    """外部用函式"""

    def pick_up(self) -> None:
        self.remove = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.item_type,
            "count": self.count,
            "x": self.rect.x,
            "y": self.rect.y,
            "vel_x": self.vel_x,
            "vel_y": self.vel_y,
            "age": self.age,
            "pickup_delay": self.pickup_delay,
            "spawn_reason": self.spawn_reason,
            "is_in_water": self.is_in_water,
            "was_in_water": self.was_in_water,
            "water_velocity_x": self.water_velocity_x,
            "water_velocity_y": self.water_velocity_y,
            "move_remainder_x": self.move_remainder_x,
            "move_remainder_y": self.move_remainder_y,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any], player: Player, assets: AssetManager) -> ItemEntity:
        item_type = data["type"]
        x = float(data["x"])
        y = float(data["y"])
        entity = cls(
            {"type": item_type, "count": int(data["count"])},
            x,
            y,
            str(data.get("spawn_reason", "command")),
            player,
            assets.block(item_type),
        )
        entity.rect.topleft = (round(x), round(y))
        entity.age = max(0.0, float(data.get("age", 0.0)))
        entity.pickup_delay = max(0, int(data.get("pickup_delay", 0)))
        entity.vel_x = float(data.get("vel_x", 0.0))
        entity.vel_y = float(data.get("vel_y", 0.0))
        entity.is_in_water = bool(data.get("is_in_water", False))
        entity.was_in_water = bool(data.get("was_in_water", entity.is_in_water))
        entity.water_velocity_x = float(data.get("water_velocity_x", 0.0))
        entity.water_velocity_y = float(data.get("water_velocity_y", 0.0))
        entity.move_remainder_x = float(data.get("move_remainder_x", 0.0))
        entity.move_remainder_y = float(data.get("move_remainder_y", 0.0))
        return entity

    """判斷函式"""

    def _is_colliding(self, start_x, end_x, start_y, end_y, chunk_manager: ChunkManager):
        for y_pos in range(start_y, end_y):
            for x_pos in range(start_x, end_x):
                block_name = block_name = chunk_manager.get_block(x_pos * config.BLOCK_SIZE, y_pos * config.BLOCK_SIZE)
                if tool.is_passable(block_name):
                    continue

                block_rect = pygame.Rect(
                    x_pos * config.BLOCK_SIZE,
                    y_pos * config.BLOCK_SIZE,
                    config.BLOCK_SIZE,
                    config.BLOCK_SIZE,
                )

                if self.rect.colliderect(block_rect):
                    return True

        return False
