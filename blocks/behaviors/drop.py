import config


class DropBehavior:
    """問題：這個是用來計算'要掉多少物品'還是'掉多少物品+掉甚麼物品'?"""
    def __init__(self, behavior_type: str, rull_data: object) -> config.Item:
        """
        behavior_type: 行為類型，可以是 "count_drop" 、 "range_drop" 、 "weighted_drop" 、 "fixed_drop"
        rull_data: 規則數據
        """
        self.data_type_rule = {
            "count_drop": config.Item,
            "range_drop": dict[str, tuple],
            "weighted_drop": dict,
            "fixed_drop": str,
        }

        if behavior_type not in self.data_type_rule.keys():
            raise ValueError("uncurrect behavior_type.")

        self.behavior_type = behavior_type
        self.rule_data = rull_data

    def _cheak_rull_data(self):
        rule_type = self.data_type_rule[self.behavior_type]
        if not isinstance(self.rule_data, rule_type):
            raise TypeError(f"rule_data Must Be {rule_type}.")

    def resove_drop(self):
        self._cheak_rull_data()
        if self.behavior_type == "count_drop":
            return self.rule_data
        if self.behavior_type == "range_drop":
            return

    """
    def get_drop_item(self, tool_item: config.Item | None) -> tuple[str | None, int]:
        # 1. 若方塊不在 BLOCK_DROPS 中，預設掉落方塊自己本身 (數量 1)
        if self.name not in block_drops.BLOCK_DROPS:
            return self.name, 1

        if tool_item is not None:

            if tool_item["type"] == "shears" and "leav" in self.name:
                return self.name, 1

        raw_drops = block_drops.BLOCK_DROPS[self.name]

        def parse_drop_data(data):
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
                return parse_drop_data(chosen)

            # 等機率隨機抽取清單
            if isinstance(data, list):
                chosen = random.choice(data)
                return parse_drop_data(chosen)

            # 普通單一字串
            return data, 1

        return parse_drop_data(raw_drops)
    """
