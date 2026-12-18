import random

# import config


class DropBehavior:
    """
    方塊掉落規則。

    職責：
    - 決定掉落的物品種類。
    - 決定掉落的物品數量。
    - 處理固定掉落、隨機數量、權重抽取等規則。

    輸出：
    - (item_id, count)
    - 若不掉落物品，則回傳 (None, 0)。

    注意：
    - 不負責生成 ItemEntity。
    - 不負責將物品加入玩家背包。
    """

    @staticmethod
    def parse_drop_data(data):
        """解析掉落項目與數量"""
        if data is None:
            return None, 0

        # 特殊掉落配置 (例如包含 drop 與 count 的字典)
        if isinstance(data, dict) and "drop" in data:
            item_id = data["drop"]
            count_data = data.get("count", 1)

            # 處理 (2, 5) 這種隨機數量範圍
            if isinstance(count_data, (tuple, list)):
                count = random.randint(count_data[0], count_data[1])
            else:
                count = count_data

            return item_id, count

        # 帶有權重的機率抽取 (例如 {"apple": 1, "oak_sapling": 5, None: 100})
        if isinstance(data, dict):
            items = list(data.keys())
            weights = list(data.values())
            chosen = random.choices(items, weights=weights, k=1)[0]
            return DropBehavior.parse_drop_data(chosen)

        # 等機率隨機抽取清單
        if isinstance(data, list):
            chosen = random.choice(data)
            return DropBehavior.parse_drop_data(chosen)

        # 普通單一字串
        return data, 1
