from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from entity.player import Player


class Furnace:
    def __init__(self, player: Player, machine_type: str = "furnace") -> None:
        self.player = player
        self.machine_type = machine_type
        self.is_burning = False  # 有在燒東西，之後改名

    def interact(self) -> None:
        self.player.inv_type = self.machine_type
        # print("player is interacting furnace")


class BlastFurnace(Furnace):
    def __init__(self, player: Player) -> None:
        super().__init__(player, "blast_furnace")


class Smoker(Furnace):
    def __init__(self, player: Player) -> None:
        super().__init__(player, "smoker")
