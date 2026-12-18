import random
import sys
from pathlib import Path

import pygame

import config
import tool
from animation_manager import Animation

IMAGE_PATH = config.BASE_DIR / "images"

BLOCKS_PATH = IMAGE_PATH / "blocks"
ITEMS_PATH = IMAGE_PATH / "items"
PLAYER_UI_PATH = IMAGE_PATH / "player"

pygame.init()


class CategoryNotCurrectError(Exception):
    __module__ = "builtins"


class AssetManager:
    def __init__(self):
        self.img_blocks: dict[str, pygame.Surface] = {}
        self.img_items: dict[str, pygame.Surface] = {}

        self.hotbar_bg = None
        self.select_frame = None

        self.LEAVES_COLORS = {
            "oak_leaves": (96, 163, 62),  # 經典溫帶草綠色
            "spruce_leaves": (46, 115, 77),  # 針葉林深藍綠色
            "birch_leaves": (128, 180, 151),  # 樺木偏粉綠、嫩綠色
            "jungle_leaves": (48, 179, 61),  # 雨林鮮綠色
            "desert_leaves": (174, 164, 114),  # 沙漠枯黃色（如果有的話）
            "dark_oak_leaves": (35, 85, 25),  # 黑橡木深綠色
        }

        self.GRASS_COLORS = {
            "plains": (145, 189, 89),  # 平原：經典草綠色
            "forest": (121, 192, 90),  # 森林：鮮綠色
            "jungle": (89, 201, 60),  # 熱帶雨林：翠綠/亮綠色
            "desert": (191, 183, 85),  # 沙漠/稀樹草原：枯黃色
            "taiga": (134, 184, 127),  # 針葉林：帶灰色調的冷綠色
            "dark_forest": (80, 136, 30),  # 暗黑森林：深橄欖綠
            "spruce_forest": (128, 180, 151),  # 雪地：冷青綠色
        }

        self.animations = {}

        self.ui_images: dict[str, pygame.Surface] = {}
        self.ui_rects: dict[str, pygame.Rect] = {}

        self.UI_IMAGES = [
            "inventory",
            "crafting_table",
            "furnace",
            # "loom",
            # "stonecutter",
            "chest",
        ]

        self.hp_images = {}
        self.hunger_images = {}
        self.armor_images = {}
        self.air_images = {}

    def load(self):
        self._load_blocks()

        self._load_hotbar()
        self._load_ui_assets()
        self._load_setting()

    def _load_blocks(self):

        # 自動掃描 images 資料夾內所有 png
        for path in BLOCKS_PATH.rglob("*.png"):
            # 取得不含副檔名的名稱，例如 "grass", "coal ore"
            name = path.stem

            if not (name.startswith("water_") or name.startswith("lava_")):
                continue

            if name.startswith("water_"):
                self.animations[name] = self._load_animation(str(path), tint_color=(30, 120, 240))
                if name.split("_")[1].isdigit():
                    self.animations[name + "_rev"] = self._load_animation(str(path), tint_color=(30, 120, 240), rev=True)
                    self.img_blocks[name + "_rev"] = self.animations[name + "_rev"].image

                org_img = self.animations[name].image

            if name.startswith("lava_"):
                self.animations[name] = self._load_animation(str(path))
                if name.split("_")[1].isdigit():
                    self.animations[name + "_rev"] = self._load_animation(str(path), rev=True)
                    self.img_blocks[name + "_rev"] = self.animations[name + "_rev"].image

                org_img = self.animations[name].image

            # 2. 存縮放後的圖
            scaled_img = tool.scale_img(org_img, config.BLOCK_SIZE)
            self.img_blocks[name] = scaled_img

        # 處理泥土背景
        self.bg_dirt = self.block("dirt").copy()
        self.bg_dirt = tool.scale_img(self.bg_dirt, 40)

    def _load_animation(self, path: str, tint_color: tuple[int, ...] = None, rev: bool = False):
        frames = []
        sheet = pygame.image.load(path).convert_alpha()

        if tint_color is not None:
            color_surf = pygame.Surface(sheet.get_size(), pygame.SRCALPHA)
            color_surf.fill(tint_color)
            sheet.blit(color_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        frame_size = sheet.get_width()  # 256
        frame_count = sheet.get_height() // frame_size
        for i in range(frame_count):
            frame = sheet.subsurface((0, i * frame_size, frame_size, frame_size))
            if rev:
                frame = pygame.transform.flip(frame, True, False)
            frame = tool.scale_img(frame, config.BLOCK_SIZE)

            frames.append(frame)
        name = Path(path).stem
        # print(path, len(frames))
        return Animation(name, frames, speed=4, start_frame=random.randint(0, len(frames) - 1))

    def _load_hotbar(self):
        try:
            SCALE_FACTOR = 0.8

            self.original_bg = pygame.image.load(f"{str(IMAGE_PATH)}/ui/hotbar_background.png")
            self.original_frame = pygame.image.load(f"{str(IMAGE_PATH)}/ui/selection_frame.png")
            self.hotbar_bg = pygame.transform.scale_by(self.original_bg, SCALE_FACTOR)
            self.select_frame = pygame.transform.scale_by(self.original_frame, SCALE_FACTOR)

            self.hotbar_bg_rect = self.hotbar_bg.get_rect()
            self.hotbar_bg_rect.centerx = config.current_width // 2
            self.hotbar_bg_rect.bottom = config.current_height - 10

            self.select_frame_rect = self.select_frame.get_rect()
            self.select_frame_rect.top = self.hotbar_bg_rect.top - 3
            self.select_frame_rect.left = self.hotbar_bg_rect.left - 1

        except FileNotFoundError as e:
            sys.exit(f"找不到 hotbar_bg 或 select_frame 的圖\n{e}")

    def _load_ui_assets(self):
        try:
            for img in self.UI_IMAGES:
                path = IMAGE_PATH / "ui" / f"{img}.png"
                if not path.exists():
                    print(f"error: no such path: {path}")
                    continue
                self.ui_images[img] = pygame.image.load(str(path)).convert_alpha()
                self.ui_images[img] = pygame.transform.scale_by(self.ui_images[img], 3.5)
                self.ui_rects[img] = self.ui_images[img].get_rect()
                self.ui_rects[img].center = (config.WIDTH // 2, config.HEIGHT // 2)

            self.ui_images.update(
                self._load_images_from_folder(IMAGE_PATH / "ui" / "furnace"),
            )
            self.hp_images = self._load_images_from_folder(PLAYER_UI_PATH / "hp", 2.9)
            self.hunger_images = self._load_images_from_folder(PLAYER_UI_PATH / "hunger", 2.9)
            self.armor_images = self._load_images_from_folder(PLAYER_UI_PATH / "armor", 2.9)
            self.air_images = self._load_images_from_folder(PLAYER_UI_PATH / "air", 2.9)
        except FileNotFoundError as e:
            sys.exit(f"找不到 ui 的圖片\n{e}")

    def _load_setting(self):
        try:
            self.setting_button_img = pygame.image.load(f"{str(IMAGE_PATH)}/ui/setting_button.jpg")
            self.setting_btn_rect = self.setting_button_img.get_rect()
            self.setting_btn_rect.center = (config.WIDTH // 2, config.HEIGHT // 2)

            self.fov_bg_img = pygame.image.load(f"{str(IMAGE_PATH)}/ui/FOV.png")
            self.fov_bg_img = pygame.transform.scale_by(self.fov_bg_img, 0.45)
            self.FOV_bg_rect = self.fov_bg_img.get_rect()

            self.lever_img = pygame.image.load(f"{str(IMAGE_PATH)}/ui/lever.png")
            self.lever_img = pygame.transform.scale_by(self.lever_img, 0.5)
            self.lever_rect = self.lever_img.get_rect()

            self.switch_base_img = pygame.image.load(f"{str(IMAGE_PATH)}/ui/switch_base.png")
            self.switch_base_img = pygame.transform.scale_by(self.switch_base_img, 0.5)
            self.switch_base_rect = self.switch_base_img.get_rect()

        except FileNotFoundError as e:
            sys.exit(f"找不到 setting_button 或 FOV 或 FOV_lever 的圖片\n{e}")

    def update(self):
        for animation in self.animations.values():
            animation.update()

    def _load_and_tint_imgs(self, image_path: str, tint_color: tuple[int, int, int]):
        # 1. 載入原始灰階圖片，並確保格式支援透明度
        raw_img = pygame.image.load(image_path).convert_alpha()

        # 2. 複製一張新圖片用來染色
        tinted_img = raw_img.copy()

        # 3. 使用 MULTIPLY 混色模式（這會保留黑色的陰影，並把灰色部分染成綠色）
        # 建立一個全綠色的表面
        color_surf = pygame.Surface(tinted_img.get_size(), pygame.SRCALPHA)
        color_surf.fill(tint_color)

        # 將綠色乘上去
        tinted_img.blit(color_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        return tinted_img

    def _load_images_from_folder(self, folder_path: Path, scale: float = 3.5) -> dict[str, pygame.Surface]:
        """掃描指定資料夾內所有png，各自載入、依比例放大，回傳 {檔名: 圖片} 的字典"""
        images = {}
        if not folder_path.exists():
            return images
        for path in folder_path.glob("*.png"):
            name = path.stem
            img_surf = pygame.image.load(str(path)).convert_alpha()
            images[name] = pygame.transform.scale_by(img_surf, scale)
        return images

    """小工具"""

    def block(self, name: str):

        if animation := self.animations.get(name):
            return animation.image

        img = self.img_blocks.get(name, self.img_items.get(name))

        if img is not None:
            return img

        if (BLOCKS_PATH / f"{name}.png").exists():
            return self._get_img(name, "block")

        if (ITEMS_PATH / f"{name}.png").exists():
            return self._get_img(name, "item")

        raise KeyError(f"Image resource '{name}' not found in animations, blocks, or items.\npath:{BLOCKS_PATH / (name + '.png')}")

    @staticmethod
    def update_img_pos(img_rect: pygame.Rect, new_pos: tuple = None, y_center=False, screen_center=True, is_bottom=False):
        """
        更新 UI 圖片位置的工具函式
        img_rect: 要修改的 pygame.Rect 物件
        new_pos: 自訂座標 (x, y)，如果 screen_center=True 且 is_bottom=True，此參數可不傳
        screen_center: 是否水平置中
        is_bottom: 是否貼在螢幕底部
        """
        # 1. 處理水平置中
        if screen_center:
            img_rect.centerx = config.current_width // 2
            if new_pos is not None:
                img_rect.y = new_pos[1]
        elif new_pos is not None:
            img_rect.x = new_pos[0]

        # 2. 處理垂直位置（貼底或是指定 Y 軸）
        if is_bottom:
            img_rect.bottom = config.current_height - 10  # 留 10 像素邊距
        elif new_pos is not None:
            img_rect.y = new_pos[1]

        if y_center:
            img_rect.centery = config.current_height // 2

    def _get_img(self, type: str, category: str):
        """
        category: 可以是"block"、"item"
        """

        # --- 1. 快取檢查 (Cache Check) ---
        if category == "block":
            if type in self.img_blocks.keys():
                return self.img_blocks[type]
            path = BLOCKS_PATH
        elif category == "item":
            if type in self.img_items.keys():
                return self.img_items[type]
            path = ITEMS_PATH
        else:
            raise CategoryNotCurrectError(f"no such category called '{category}'")

        if not (img_path := path / f"{type}.png").exists():
            print(f"unfind image: {img_path}")
            return None

        # --- 2. 若快取沒有，才執行載入與處理 (Cache Miss) ---
        name = img_path.stem

        # 載入、優化並縮放圖片
        if category == "block":
            if name in self.LEAVES_COLORS:
                org_img = self._load_and_tint_imgs(str(img_path), self.LEAVES_COLORS[name])

            elif name[:-5] in self.LEAVES_COLORS:
                org_img = self._load_and_tint_imgs(str(img_path), self.LEAVES_COLORS[name[:-5]])

            else:
                org_img = pygame.image.load(str(img_path)).convert_alpha()

            if name.startswith("water_"):
                self.animations[name] = self._load_animation(str(img_path), tint_color=(30, 120, 240))
                if name.split("_")[1].isdigit():
                    self.animations[name + "_rev"] = self._load_animation(str(img_path), tint_color=(30, 120, 240), rev=True)
                    self.img_blocks[name + "_rev"] = self.animations[name + "_rev"].image

                org_img = self.animations[name].image

            if name.startswith("lava_"):
                self.animations[name] = self._load_animation(str(img_path))
                if name.split("_")[1].isdigit():
                    self.animations[name + "_rev"] = self._load_animation(str(img_path), rev=True)
                    self.img_blocks[name + "_rev"] = self.animations[name + "_rev"].image

                org_img = self.animations[name].image

            # 2. 存縮放後的圖
            scaled_img = tool.scale_img(org_img, config.BLOCK_SIZE)
            self.img_blocks[name] = scaled_img
            return scaled_img

        elif category == "item":
            # 取得不含副檔名的名稱，例如 "grass", "coal ore"
            name = img_path.stem

            org_img = pygame.image.load(str(img_path)).convert_alpha()

            # 存縮放後的圖
            scaled_img = tool.scale_img(org_img, config.BLOCK_SIZE)
            self.img_items[name] = scaled_img
            return scaled_img

    def get_biome_grass(self, biome_name: str) -> pygame.Surface:
        cache_key = f"grass_{biome_name}"

        if cache_key in self.img_blocks:
            return self.img_blocks[cache_key]

        # 1. 拿取基本的泥土底圖作為基底
        combined_img = self.block("dirt").copy()

        # 2. 載入「只有頂層草皮」的灰階圖片，並進行染色
        tint_color = self.GRASS_COLORS.get(biome_name, self.GRASS_COLORS["plains"])
        raw_top_path = str(BLOCKS_PATH / "grass_top.png")  # 👈 只包含草皮的灰階透明圖

        tinted_top = self._load_and_tint_imgs(raw_top_path, tint_color)
        scale_ratio = config.BLOCK_SIZE / tinted_top.get_width()

        scaled_top = pygame.transform.scale(tinted_top, (int(config.BLOCK_SIZE), int(tinted_top.get_height() * scale_ratio)))

        # 3. 把染好色的草皮直接貼在泥土上方 (blit)
        combined_img.blit(scaled_top, (0, 0))

        # 4. 存入快取
        self.img_blocks[cache_key] = combined_img
        return combined_img
