from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from chunk_manager import ChunkManager
    from entity.player import Player
    from world_manager import WorldManager

import json
import math
import os
from pathlib import Path

import config
from states.chest_state import ChestState
from states.furnace_state import FurnaceState
from entity.item_entity import ItemEntity


class SaveManager:
    def __init__(self, chunk_manager: ChunkManager):
        self.chunk_manager = chunk_manager
        self.world_dir = Path()
        self.info_dir = Path()
        self._refresh_world_paths()

    def _refresh_world_paths(self) -> None:
        self.info_dir = config.BASE_DIR / "saves" / config.CURRENT_WORLD
        self.world_dir = self.info_dir / "chunks"

    # 儲存
    def save_world(self, player: Player, world: WorldManager):

        self.save_loaded_chunks()
        self.save_level(player, world)

    def save_level(self, player: Player, world: WorldManager):
        self._refresh_world_paths()
        self.info_dir.mkdir(parents=True, exist_ok=True)
        level_data = {
            "seed": config.WORLD_SEED,
            "spawn": {"x": player.spawn_x, "y": player.spawn_y},
            "player": {
                "x": player.rect.x,
                "y": player.rect.y,
                "hp": player.hp,
                "hotbar": player.hotbar,
                "inventory": player.inventory,
                "hunger": player.hunger,
                "saturation": player.saturation,
                "armor": player.armor,
                "air": player.air,
            },
            "furnaces": {self._pos_to_key(pos): state.to_dict() for pos, state in world.furnaces.items()},
            "chests": {self._pos_to_key(pos): state.to_dict() for pos, state in world.chests.items()},
            "item_entities": [entity.to_dict() for entity in world.entity_manager.get_entities_by_type(ItemEntity)],
        }
        self._write_json(self.level_path(), level_data, indent=4)

    def save_loaded_chunks(self):
        self._refresh_world_paths()
        self.world_dir.mkdir(parents=True, exist_ok=True)
        for index, chunk in self.chunk_manager.chunks.items():
            if not chunk.is_dirty:
                continue

            file_path = self.chunk_path(index)
            chunk = self.chunk_manager.chunks[index]
            self._write_json(file_path, chunk.blocks)
            chunk.is_dirty = False

    @staticmethod
    def _write_json(file_path, data, indent=None):
        temp_path = file_path.with_suffix(file_path.suffix + ".tmp")
        with temp_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
        os.replace(temp_path, file_path)

    # 載入
    def load_world(self, player: Player, world: WorldManager):
        self.load_level(player, world)

    def load_level(self, player: Player, world: WorldManager):
        file_path = self.level_path()

        if not file_path.exists():
            self.chunk_manager.reseed_world()
            player.hotbar = [None] * 9
            player.inventory = [None] * 27
            player.armor = {slot: None for slot in player.ARMOR_SLOTS}
            player.air = player.max_air
            player.drowning_cooldown = 0.0
            player.lava_damage_cooldown = 0.0
            player.cactus_damage_cooldown = 0.0
            player.is_underwater = False
            player.hp = player.max_hp
            player.hunger = 20
            player.saturation = 5.0
            player.exhaustion = 0.0
            player.dead = False
            player.pending_drops.clear()
            player.hunger_tick = 0.0
            player.starvation_tick = 0.0
            player.fall_distance = 0
            player.is_running = False
            player.is_flying = False
            player.spawn_x, player.spawn_y = self._find_spawn_pixels(player)
            player.rect.topleft = (player.spawn_x, player.spawn_y)
            player.vel_x = 0
            player.vel_y = 0
            player._update_display_rect()
            world.furnaces.clear()
            world.chests.clear()
            world.entity_manager.entities = [
                entity for entity in world.entity_manager.entities if not isinstance(entity, ItemEntity)
            ]
            return False

        try:
            with file_path.open("r", encoding="utf-8") as f:
                level_data = json.load(f)
        except (OSError, json.JSONDecodeError) as error:
            print(f"無法讀取存檔 {file_path.name}: {error}")
            level_data = {}

        if not isinstance(level_data, dict):
            print(f"存檔 {file_path.name} 的格式不正確，使用安全的初始資料。")
            level_data = {}

        saved_seed = level_data.get("seed")
        if isinstance(saved_seed, int):
            config.WORLD_SEED = saved_seed
        self.chunk_manager.reseed_world()

        player_data = level_data.get("player")
        if not isinstance(player_data, dict):
            player_data = {}

        spawn_data = level_data.get("spawn")
        if (
            isinstance(spawn_data, dict)
            and self._valid_position(spawn_data.get("x"), spawn_data.get("y"))
            and 0 <= spawn_data["y"] <= config.MAP_HEIGHT * config.BLOCK_SIZE - player.rect.height
        ):
            player.spawn_x = int(spawn_data["x"])
            player.spawn_y = int(spawn_data["y"])
        else:
            player.spawn_x, player.spawn_y = self._find_spawn_pixels(player)

        saved_x = player_data.get("x")
        saved_y = player_data.get("y")
        if (
            self._valid_position(saved_x, saved_y)
            and 0 <= saved_y <= config.MAP_HEIGHT * config.BLOCK_SIZE - player.rect.height
        ):
            player.rect.topleft = (int(saved_x), int(saved_y))
        else:
            player.rect.topleft = (player.spawn_x, player.spawn_y)

        player.hp = self._saved_number(player_data.get("hp"), player.max_hp, 1, player.max_hp)
        player.hotbar = self._load_slots(player_data.get("hotbar"), 9)
        player.inventory = self._load_slots(player_data.get("inventory"), 27)
        player.armor = self._load_armor(player_data.get("armor"), player)
        player.air = self._saved_number(player_data.get("air"), player.max_air, 0.0, player.max_air)
        player.drowning_cooldown = 0.0
        player.lava_damage_cooldown = 0.0
        player.cactus_damage_cooldown = 0.0
        player.is_underwater = False
        player.hunger = self._saved_number(player_data.get("hunger"), 20, 0, 20)
        player.saturation = self._saved_number(player_data.get("saturation"), 5.0, 0.0, 20.0)
        player.exhaustion = 0.0
        player.hunger_tick = 0.0
        player.starvation_tick = 0.0
        player.dead = False
        player.pending_drops.clear()
        player.vel_x = 0
        player.vel_y = 0
        player.fall_distance = 0
        player.is_running = False
        player.is_flying = False
        player._update_display_rect()

        world.furnaces.clear()
        world.furnaces.update(
            {self._key_to_pos(key): FurnaceState.from_dict(state_dict) for key, state_dict in level_data.get("furnaces", {}).items()}
        )

        world.entity_manager.entities = [
            entity for entity in world.entity_manager.entities if not isinstance(entity, ItemEntity)
        ]
        saved_items = level_data.get("item_entities", [])
        if isinstance(saved_items, list):
            for item_data in saved_items:
                if not isinstance(item_data, dict):
                    continue
                try:
                    item_count = int(item_data.get("count", 0))
                    item_age = float(item_data.get("age", 0.0))
                    if item_count <= 0 or not math.isfinite(item_age) or item_age >= ItemEntity.MAX_AGE_SECONDS:
                        continue
                    world.entity_manager.add(ItemEntity.from_dict(item_data, player, world.assets))
                except (KeyError, TypeError, ValueError, OverflowError):
                    continue

        world.chests.clear()
        world.chests.update(
            {self._key_to_pos(key): ChestState.from_dict(state_dict) for key, state_dict in level_data.get("chests", {}).items()}
        )
        return True

    def load_chunk(self, chunk_x):
        file_path = self.chunk_path(chunk_x)
        if not os.path.exists(file_path):
            return None

        try:
            with open(file_path, encoding="utf-8") as f:
                loaded_chunk = json.load(f)
        except (OSError, json.JSONDecodeError) as error:
            print(f"無法讀取區塊 {file_path.name}: {error}")
            return None

        if not isinstance(loaded_chunk, list) or not loaded_chunk:
            return None

        fixed_chunk = []
        for row in loaded_chunk[: config.MAP_HEIGHT]:
            if not isinstance(row, list):
                row = []
            fixed_row = [block if isinstance(block, str) else "air" for block in row[: config.CHUNK_WIDTH]]
            fixed_row.extend(["air"] * (config.CHUNK_WIDTH - len(fixed_row)))
            fixed_chunk.append(fixed_row)

        fixed_chunk.extend([["air"] * config.CHUNK_WIDTH for _ in range(config.MAP_HEIGHT - len(fixed_chunk))])
        return fixed_chunk

    def _find_spawn_pixels(self, player: Player) -> tuple[int, int]:
        block_x, ground_y = self.chunk_manager.find_spawn_position(config.CHUNK_WIDTH // 2)
        x = block_x * config.BLOCK_SIZE + (config.BLOCK_SIZE - player.rect.width) // 2
        y = ground_y * config.BLOCK_SIZE - player.rect.height
        return x, max(0, y)

    @staticmethod
    def _valid_position(x, y) -> bool:
        return (
            isinstance(x, (int, float))
            and isinstance(y, (int, float))
            and math.isfinite(x)
            and math.isfinite(y)
        )

    @staticmethod
    def _saved_number(value, default, minimum, maximum):
        if not isinstance(value, (int, float)):
            return default
        return max(minimum, min(maximum, value))

    @staticmethod
    def _load_slots(value, slot_count: int):
        if not isinstance(value, list):
            return [None] * slot_count

        slots = []
        for item in value[:slot_count]:
            if (
                isinstance(item, dict)
                and isinstance(item.get("type"), str)
                and isinstance(item.get("count"), int)
                and item["count"] > 0
            ):
                slots.append(item)
            else:
                slots.append(None)
        slots.extend([None] * (slot_count - len(slots)))
        return slots

    @classmethod
    def _load_armor(cls, value, player: Player):
        armor = {slot: None for slot in player.ARMOR_SLOTS}
        if not isinstance(value, dict):
            return armor

        for slot in player.ARMOR_SLOTS:
            item = value.get(slot)
            if not isinstance(item, dict) or not isinstance(item.get("type"), str):
                continue

            item_type = item["type"]
            if not item_type.endswith(f"_{slot}"):
                continue
            material = item_type[: -(len(slot) + 1)]
            if material not in player.ARMOR_DURABILITY:
                continue

            max_durability = player.ARMOR_DURABILITY[material][slot]
            durability = cls._saved_number(item.get("durability"), max_durability, 0, max_durability)
            if durability > 0:
                armor[slot] = {"type": item_type, "count": 1, "durability": int(durability)}
        return armor

    def chunk_path(self, chunk_x):
        self._refresh_world_paths()
        return self.world_dir / f"chunk_{chunk_x}.json"

    def level_path(self):
        self._refresh_world_paths()
        return self.info_dir / "level.json"

    @staticmethod
    def _pos_to_key(pos):
        x, y = pos
        return f"{x}_{y}"

    @staticmethod
    def _key_to_pos(key):
        x_str, y_str = key.split("_")
        return (int(x_str), int(y_str))
