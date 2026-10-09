from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from block_definition import BlockDefinition

class BlockState:
    """
    負責：
    朝向
    開關
    上半部
    下半部
    """

    def __init__(
        self,
        definition: BlockDefinition,
        properties: dict[str, object] | None = None,
    ):
        self.definition = definition
        self.properties = properties or {}
