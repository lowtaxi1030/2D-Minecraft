class BlockDefinition:
    """
    負責：
    是否可通過
    貼圖
    是否可掉落
    是否可挖掘
    """
    def __init__(self, block_id: int, is_passable: bool):  # , texture: str, is_droppable: bool, is_mineable: bool
        self.block_id = block_id
        self.is_passable = is_passable
        # self.texture = texture
        # self.is_droppable = is_droppable
        # self.is_mineable = is_mineable
