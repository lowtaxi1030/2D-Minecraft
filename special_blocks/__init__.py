from .chest import Chest
from .crafting_table import CraftingTable
from .furnace import BlastFurnace, Furnace, Smoker

SPECIAL_BLOCKS = {
    "crafting_table": CraftingTable,
    "furnace": Furnace,
    "blast_furnace": BlastFurnace,
    "smoker": Smoker,
    "chest": Chest,
    # 做好後陸續加入
    # "bed": Bed,
    # "door": Door,
    # "trapdoor": Trapdoor,
    # "ladder": Ladder,
    # "torch": Torch,
    # "sign": Sign,
    # "anvil": Anvil,
    # "enchanting_table": EnchantingTable,
    # "brewing_stand": BrewingStand,
    # "cauldron": Cauldron,
    # "jukebox": Jukebox,
    # "note_block": NoteBlock,
    # "piston": Piston,
    # "sticky_piston": StickyPiston,
    # "dispenser": Dispenser,
    # "dropper": Dropper,
    # "hopper": Hopper,
    # "observer": Observer,
    # "redstone_block": RedstoneBlock,
    # "redstone_torch": RedstoneTorch,
    # "lever": Lever,
    # "button": Button,
    # "pressure_plate": PressurePlate,
}
