from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .definition import BlockDefinition


class BlockRegistry:
    def __init__(self):
        self._registry = {}

    def __getitem__(self, block_name: str) -> BlockDefinition:
        try:
            return self._registry[block_name]
        except KeyError:
            raise KeyError(f"Block '{block_name}' is not registered in the BlockRegistry.\n")  # noqa: B904

    def register_block(self, definition: BlockDefinition):
        if definition.name in self._registry:
            raise ValueError(f"Block '{definition.name}' is already registered.")
        self._registry[definition.name] = definition

    def get_block(self, block_name):
        return self._registry.get(block_name)

    def list_blocks(self):
        return list(self._registry.keys())
