from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from contextes import DrawContext, UpdateContext

import random

import pygame

import config

from ..living_entity import LivingEntity

ANIMAL_DATA: dict[str, dict[str, object]] = {
    "cow": {"color": (115, 78, 52), "size": (0.9, 1.4), "drops": {"beef": (1, 2), "leather": (0, 2)}, "max_hp": 8},
    "pig": {"color": (235, 151, 160), "size": (0.9, 1.0), "drops": {"porkchop": (1, 2)}, "max_hp": 10},
    "sheep": {"color": (225, 225, 215), "size": (0.9, 1.2), "drops": {"mutton": (1, 2), "white_wool": (1, 1)}, "max_hp": 8},
    "chicken": {"color": (240, 230, 195), "size": (0.65, 0.8), "drops": {"chicken": (1, 1), "feather": (0, 2)}, "max_hp": 4},
}


class PassiveAnimal(LivingEntity):
    def __init__(self, species: str, x: int, y: int) -> None:
        data = ANIMAL_DATA[species]
        width, height = data["size"]
        super().__init__(pygame.Rect(x, y, int(config.BLOCK_SIZE * width), int(config.BLOCK_SIZE * height)))
        self.species = species
        self.max_hp = data["max_hp"]
        self.hp = self.max_hp
        self.color = data["color"]
        self.drop_table: config.Item = data["drops"]
        self.drops_spawned = False
        self.move_speed = 1.2
        self.ai_timer = random.uniform(1.5, 4.0)

    def update(self, context: UpdateContext, dt: float) -> None:
        self.update_hurt_flash(dt)
        if self.dead:
            return
        self.ai_timer -= dt
        if self.ai_timer <= 0:
            self.ai_timer = random.uniform(1.5, 4.0)
            self.move_direction = random.choice((-1, 0, 0, 1))
            if self.move_direction:
                self.facing = self.move_direction
        self.vel_x = self.move_direction * self.move_speed
        self.vel_y += self.gravity * dt
        self._update_physics(context, dt)

    def draw(self, context: DrawContext) -> None:
        rect = self.rect.move(-context.camera.scroll_x, -context.camera.scroll_y)
        pygame.draw.rect(context.screen, self.color, rect)
        pygame.draw.rect(context.screen, (45, 40, 35), rect, max(1, config.BLOCK_SIZE // 20))
        eye_x = rect.right - rect.width // 4 if self.facing >= 0 else rect.left + rect.width // 4
        pygame.draw.rect(context.screen, (25, 25, 25), (eye_x, rect.top + rect.height // 4, 3, 3))
        self.draw_hurt_flash(context.screen, rect)


class Cow(PassiveAnimal):
    HEIGHT = 1.4

    def __init__(self, x: int, y: int) -> None:
        super().__init__("cow", x, y)


class Pig(PassiveAnimal):
    HEIGHT = 1.0

    def __init__(self, x: int, y: int) -> None:
        super().__init__("pig", x, y)


class Sheep(PassiveAnimal):
    HEIGHT = 1.2

    def __init__(self, x: int, y: int) -> None:
        super().__init__("sheep", x, y)


class Chicken(PassiveAnimal):
    HEIGHT = 0.8

    def __init__(self, x: int, y: int) -> None:
        super().__init__("chicken", x, y)
