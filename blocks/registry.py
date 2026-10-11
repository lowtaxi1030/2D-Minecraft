from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .definition import BlockDefinition


class BlockRegistry:
    def __init__(self):
        self._registry = {}

    def register_block(self, definition: BlockDefinition):
        if definition.name in self._registry:
            raise ValueError(f"Block '{definition.name}' is already registered.")
        self._registry[definition.name] = definition

    def get_block(self, block_name):
        return self._registry.get(block_name)

    def list_blocks(self):
        return list(self._registry.keys())
