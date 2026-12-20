#!/usr/bin/env python3
import json
import urllib.request
from pathlib import Path

ROOT = Path("src/main/resources/data/soulcore")
BASE = "https://raw.githubusercontent.com/misode/mcmeta/1.21.11-data/data/minecraft/worldgen/noise_settings/{}.json"

# Three deliberately different silhouettes: cavernous mountains, suspended fragments,
# and a continuous distorted world. These are not recolored copies of End islands.
NOISE_PRESETS = {
    "underend": ("amplified", "minecraft:the_end", "minecraft:deepslate", -64, 384),
    "wormhole": ("floating_islands", "minecraft:overworld", "minecraft:tuff", -64, 384),
    "iznanka": ("overworld", "minecraft:overworld", "minecraft:stone", -64, 384),
}

DIMENSION_TYPES = {
    "underend": {"base": "the_end", "fog": "#171323", "sky": "#171323", "light": "#8f6ab5", "ambient": 0.12},
    "wormhole": {"base": "overworld", "fog": "#53606b", "sky": "#7d8b91", "light": "#a9c5c2", "ambient": 0.18},
    "iznanka": {"base": "overworld", "fog": "#777084", "sky": "#b6a9c4", "light": "#d2c2e0", "ambient": 0.22},
}

SURFACES = {
 "underend": [
  ("minecraft:gray_concrete_powder","minecraft:tuff"),("minecraft:amethyst_block","minecraft:budding_amethyst"),
  ("minecraft:calcite","minecraft:deepslate"),("minecraft:sculk","minecraft:deepslate"),
  ("minecraft:blackstone","minecraft:basalt"),("minecraft:crying_obsidian","minecraft:obsidian"),
  ("minecraft:packed_ice","minecraft:blue_ice"),("minecraft:purpur_block","minecraft:end_stone"),
  ("minecraft:moss_block","minecraft:rooted_dirt"),("minecraft:quartz_block","minecraft:smooth_quartz")
 ],
 "wormhole": [
  ("minecraft:coarse_dirt","minecraft:gravel"),("minecraft:warped_nylium","minecraft:netherrack"),
  ("minecraft:clay","minecraft:stone"),("minecraft:tuff","minecraft:calcite"),
  ("minecraft:red_sand","minecraft:red_sandstone"),("minecraft:red_nether_bricks","minecraft:blackstone"),
  ("minecraft:moss_block","minecraft:mud"),("minecraft:rooted_dirt","minecraft:clay"),
  ("minecraft:sand","minecraft:sandstone"),("minecraft:prismarine","minecraft:dark_prismarine")
 ],
 "iznanka": [
  ("minecraft:podzol","minecraft:rooted_dirt"),("minecraft:pink_terracotta","minecraft:terracotta"),
  ("minecraft:mud","minecraft:clay"),("minecraft:deepslate","minecraft:tuff"),
  ("minecraft:bone_block","minecraft:calcite"),("minecraft:blue_ice","minecraft:packed_ice"),
  ("minecraft:moss_block","minecraft:rooted_dirt"),("minecraft:dark_prismarine","minecraft:prismarine"),
  ("minecraft:purpur_block","minecraft:end_stone"),("minecraft:calcite","minecraft:diorite")
 ]
}

# Placed features are intentionally different in every biome. They use vanilla
# worldgen registries so the datapack does not depend on extra client mods.
BIOME_FEATURES = {
 "underend": {
  "ashen_wastes":["minecraft:patch_dead_bush","minecraft:patch_fire","minecraft:glow_lichen","minecraft:basalt_pillar"],
  "violet_glass":["minecraft:amethyst_geode","minecraft:chorus_plant","minecraft:glow_lichen"],
  "dead_stars":["minecraft:ice_spike","minecraft:ice_patch","minecraft:blue_ice"],
  "echo_fields":["minecraft:sculk_vein","minecraft:sculk_patch_deep_dark","minecraft:glow_lichen"],
  "obsidian_ridges":["minecraft:small_basalt_columns","minecraft:large_basalt_columns","minecraft:patch_fire"],
  "soul_mist":["minecraft:brown_mushroom_normal","minecraft:red_mushroom_normal","minecraft:spore_blossom"],
  "black_ice":["minecraft:iceberg_blue","minecraft:ice_patch","minecraft:blue_ice"],
  "shattered_crown":["minecraft:chorus_plant","minecraft:amethyst_geode","minecraft:end_island_decorated"],
  "void_gardens":["minecraft:spore_blossom","minecraft:lush_caves_vegetation","minecraft:cave_vines","minecraft:pale_moss_patch"],
  "celestial_sky":["minecraft:end_island_decorated","minecraft:chorus_plant","minecraft:glow_lichen"]
 },
 "wormhole": {
  "rusted_meadows":["minecraft:trees_badlands","minecraft:patch_dry_grass_badlands","minecraft:patch_dead_bush"],
  "upside_down_forest":["minecraft:trees_dark_forest","minecraft:vines","minecraft:cave_vines","minecraft:spore_blossom"],
  "glass_marsh":["minecraft:trees_swamp","minecraft:seagrass_swamp","minecraft:patch_waterlily","minecraft:patch_sugar_cane_swamp"],
  "hollow_highlands":["minecraft:trees_meadow","minecraft:patch_grass_meadow","minecraft:flower_meadow"],
  "ashen_coast":["minecraft:trees_savanna","minecraft:patch_dry_grass_desert","minecraft:patch_dead_bush"],
  "red_static":["minecraft:trees_cherry","minecraft:flower_cherry","minecraft:patch_crimson_roots"],
  "sunken_fields":["minecraft:trees_mangrove","minecraft:seagrass_deep","minecraft:kelp_cold","minecraft:patch_waterlily"],
  "fractured_grove":["minecraft:trees_birch_and_oak_leaf_litter","minecraft:patch_grass_forest","minecraft:flower_forest_flowers"],
  "silent_dunes":["minecraft:patch_cactus","minecraft:patch_dead_bush","minecraft:patch_dry_grass_desert"],
  "inverted_sky":["minecraft:trees_cherry","minecraft:flower_cherry","minecraft:glow_lichen"]
 },
 "iznanka": {
  "mirror_pines":["minecraft:trees_taiga","minecraft:patch_grass_taiga","minecraft:patch_berry_bush"],
  "pale_bloom":["minecraft:trees_cherry","minecraft:flower_cherry","minecraft:wildflowers_meadow"],
  "night_bog":["minecraft:trees_swamp","minecraft:brown_mushroom_swamp","minecraft:spore_blossom","minecraft:glow_lichen"],
  "hanging_vales":["minecraft:trees_grove","minecraft:patch_grass_meadow","minecraft:flower_meadow"],
  "bonewood":["minecraft:pale_oak_checked","minecraft:pale_garden_vegetation","minecraft:pale_garden_flowers"],
  "blue_embers":["minecraft:ice_spike","minecraft:blue_ice","minecraft:ice_patch"],
  "muted_orchard":["minecraft:trees_plains","minecraft:flower_plain","minecraft:patch_berry_bush"],
  "withered_sea":["minecraft:seagrass_deep","minecraft:kelp_cold","minecraft:iceberg_blue"],
  "far_echoes":["minecraft:spore_blossom","minecraft:glow_lichen","minecraft:sculk_vein"],
  "floating_crown":["minecraft:trees_snowy","minecraft:patch_grass_taiga","minecraft:flower_pale_garden"]
 }
}

CAVE_FEATURES = {
 "underend":["minecraft:glow_lichen","minecraft:pointed_dripstone","minecraft:dripstone_cluster","minecraft:sculk_vein"],
 "wormhole":["minecraft:glow_lichen","minecraft:cave_vines","minecraft:large_dripstone"],
 "iznanka":["minecraft:glow_lichen","minecraft:pointed_dripstone","minecraft:cave_vines"]
}

SETS = {
 "underend": [
  ("ashen_wastes",0x554C62,0x21182E,0x30263E,0x20172A,"minecraft:ash"),
  ("violet_glass",0x8B55B8,0x30184A,0x512A70,0x332044,"minecraft:reverse_portal"),
  ("dead_stars",0xC2B8D8,0x17152C,0x24213E,0x111020,"minecraft:white_ash"),
  ("echo_fields",0x6B7E9A,0x202B45,0x354A67,0x182338,"minecraft:reverse_portal"),
  ("obsidian_ridges",0x37334B,0x101018,0x24202D,0x0B0A12,"minecraft:ash"),
  ("soul_mist",0x9A78A8,0x32233F,0x5D3C70,0x2A1D38,"minecraft:dragon_breath"),
  ("black_ice",0x7188A6,0x18283D,0x304A64,0x111F32,"minecraft:white_ash"),
  ("shattered_crown",0xA48BC2,0x292039,0x49345F,0x21172E,"minecraft:reverse_portal"),
  ("void_gardens",0x5F9B8B,0x172D2B,0x28514A,0x10201F,"minecraft:spore_blossom_air"),
  ("celestial_sky",0xD6D9FF,0x8296C9,0xAFC9FF,0x7188C7,"minecraft:end_rod"),
 ],
 "wormhole": [
  ("rusted_meadows",0x9B7651,0x5A3828,0x8A5C3D,0x493326,"minecraft:ash"),
  ("upside_down_forest",0x587C78,0x203D45,0x35646A,0x172D32,"minecraft:warped_spore"),
  ("glass_marsh",0x7EA6A0,0x294D55,0x4D7B80,0x1D3D43,"minecraft:bubble"),
  ("hollow_highlands",0x82758D,0x40344B,0x67546F,0x30273A,"minecraft:ash"),
  ("ashen_coast",0xA18E7B,0x4C4644,0x74675E,0x393532,"minecraft:white_ash"),
  ("red_static",0xA35E57,0x572B32,0x8A4148,0x402026,"minecraft:crimson_spore"),
  ("sunken_fields",0x668A83,0x233E42,0x3B6663,0x1A3032,"minecraft:bubble"),
  ("fractured_grove",0x78966B,0x2C4A34,0x4E7548,0x233A27,"minecraft:spore_blossom_air"),
  ("silent_dunes",0xB29B70,0x615039,0x947A50,0x493A29,"minecraft:white_ash"),
  ("inverted_sky",0x91A6C8,0x455A7A,0x718FB8,0x2C3B55,"minecraft:reverse_portal"),
 ],
 "iznanka": [
  ("mirror_pines",0x658D8A,0x1D3D45,0x315B60,0x142C32,"minecraft:warped_spore"),
  ("pale_bloom",0xB5A2B8,0x59465E,0x8B708F,0x413247,"minecraft:cherry_leaves"),
  ("night_bog",0x526C68,0x172B2A,0x2C4843,0x101E1D,"minecraft:spore_blossom_air"),
  ("hanging_vales",0x8A8BB0,0x30324F,0x555A7D,0x20233D,"minecraft:reverse_portal"),
  ("bonewood",0xA59A7F,0x4A4437,0x756B56,0x373126,"minecraft:white_ash"),
  ("blue_embers",0x6388B4,0x1C3555,0x365D83,0x142843,"minecraft:soul_fire_flame"),
  ("muted_orchard",0x8B9B72,0x39452F,0x62744B,0x2A3624,"minecraft:cherry_leaves"),
  ("withered_sea",0x657D8C,0x243746,0x3C5A6D,0x182936,"minecraft:bubble"),
  ("far_echoes",0x9C83A8,0x392C4A,0x684D78,0x2A2038,"minecraft:reverse_portal"),
  ("floating_crown",0xD3C7A7,0x697D98,0xA8B9D2,0x48576F,"minecraft:end_rod"),
 ]
}

POINTS = [
 (-0.8,-0.8,-0.8,-0.8,-0.8),(-0.4,-0.3,-0.4,-0.2,-0.4),
 (0.0,0.2,0.0,0.3,0.0),(0.4,0.7,0.4,0.8,0.4),
 (0.8,-0.3,0.8,-0.7,0.8),(-0.8,0.7,0.2,-0.4,0.4),
 (-0.4,-0.8,0.8,0.4,-0.8),(0.0,0.7,-0.8,0.8,0.8),
 (0.4,-0.3,0.0,-0.8,-0.4),(0.8,0.7,-0.4,0.0,0.0)
]

def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

def make_dimension_type(dim):
    spec = DIMENSION_TYPES[dim]
    source = urllib.request.urlopen(
        f"https://raw.githubusercontent.com/misode/mcmeta/1.21.11-data/data/minecraft/dimension_type/{spec['base']}.json",
        timeout=30
    ).read()
    data = json.loads(source)
    data["min_y"] = -64
    data["height"] = 384
    data["logical_height"] = 384
    data["ambient_light"] = spec["ambient"]
    attrs = data.setdefault("attributes", {})
    attrs["minecraft:visual/fog_color"] = spec["fog"]
    attrs["minecraft:visual/sky_color"] = spec["sky"]
    attrs["minecraft:visual/sky_light_color"] = spec["light"]
    write_json(ROOT / "dimension_type" / f"{dim}.json", data)

def make_noise_settings(dim, preset, block, min_y, height, rows):
    source = urllib.request.urlopen(BASE.format(preset), timeout=30).read()
    data = json.loads(source)
    data["default_block"] = {"Name": block}
    data["sea_level"] = {"underend": -64, "wormhole": -64, "iznanka": 32}[dim]
    data["noise"]["min_y"] = min_y
    data["noise"]["height"] = height
    if dim in ("underend", "wormhole"):
        data["default_fluid"] = {"Name":"minecraft:air"}
    rules = []
    for row, (surface, subsurface) in zip(rows, SURFACES[dim]):
        biome_id = f"soulcore:{dim}_{row[0]}"
        for offset, material in ((0, surface), (1, subsurface)):
            rules.append({
              "type":"minecraft:condition",
              "if_true":{"type":"minecraft:biome","biome_is":[biome_id]},
              "then_run":{
                "type":"minecraft:condition",
                "if_true":{"type":"minecraft:stone_depth","add_surface_depth":False,"offset":offset,"secondary_depth_range":0,"surface_type":"floor"},
                "then_run":{"type":"minecraft:block","result_state":{"Name":material}}
              }
            })
    rules.append({"type":"minecraft:block","result_state":{"Name":block}})
    data["surface_rule"] = {"type":"minecraft:sequence","sequence":rules}
    write_json(ROOT / "worldgen/noise_settings" / f"{dim}.json", data)

def make_biome(dim, row):
    name, grass, water, sky, fog, particle = row
    effects = {
      "fog_color": fog, "water_color": water, "water_fog_color": water,
      "sky_color": sky, "grass_color": grass, "foliage_color": grass,
      "mood_sound": {"sound":"minecraft:ambient.cave","tick_delay":5000,"block_search_extent":8,"offset":2.0},
      "particle": {"options":{"type":particle},"probability":0.012}
    }
    # In 1.21.11 biome carvers are a flat list of configured-carver IDs.
    # Omit the field to use the codec's empty default; the legacy air/liquid map is invalid.
    return {
      "has_precipitation": False, "temperature": 0.5, "downfall": 0.0,
      "effects": effects,
      "carvers": ["minecraft:cave","minecraft:canyon"],
      "features":[[],[],[],[],[],[],CAVE_FEATURES[dim],[],BIOME_FEATURES[dim][name],[],[]],
      "spawners":{}, "spawn_costs":{}
    }

for dim, rows in SETS.items():
    preset, dimension_type_base, block, min_y, height = NOISE_PRESETS[dim]
    make_dimension_type(dim)
    make_noise_settings(dim, preset, block, min_y, height, rows)
    entries = []
    for i, row in enumerate(rows):
        name = row[0]
        t,h,c,e,w = POINTS[i]
        params = {
          "temperature":[t-0.16,t+0.16], "humidity":[h-0.16,h+0.16],
          "continentalness":[c-0.16,c+0.16], "erosion":[e-0.16,e+0.16],
          "depth":[0.0,0.0], "weirdness":[w-0.16,w+0.16], "offset":0.0
        }
        entries.append({"parameters":params,"biome":f"soulcore:{dim}_{name}"})
        write_json(ROOT / "worldgen/biome" / f"{dim}_{name}.json", make_biome(dim,row))
    dimension = {
      "type": f"soulcore:{dim}",
      "generator": {
        "type":"minecraft:noise", "settings":f"soulcore:{dim}",
        "biome_source":{"type":"minecraft:multi_noise","biomes":entries}
      }
    }
    write_json(ROOT / "dimension" / f"{dim}.json", dimension)

print("Generated 30 biome-specific ecosystems, 3 custom dimension types, and 3 distinct terrain profiles.")
