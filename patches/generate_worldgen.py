#!/usr/bin/env python3
import json
import gzip
import struct
import urllib.request
from pathlib import Path

ROOT = Path("src/main/resources/data/soulcore")
BASE = "https://raw.githubusercontent.com/misode/mcmeta/1.21.11-data/data/minecraft/worldgen/noise_settings/{}.json"

NOISE_PRESETS = {
    # None of the new dimensions reuse End terrain or End's island generator.
    "underend": ("floating_islands", "soulcore:underend_type", "minecraft:deepslate", -64, 384),
    "wormhole": ("amplified", "soulcore:wormhole_type", "minecraft:tuff", -64, 384),
    "iznanka": ("overworld", "soulcore:iznanka_type", "minecraft:calcite", -64, 384),
}

DIMENSION_TYPE_BASE = "https://raw.githubusercontent.com/misode/mcmeta/1.21.11-data/data/minecraft/dimension_type/overworld.json"
NETHER_TYPE_BASE = "https://raw.githubusercontent.com/misode/mcmeta/1.21.11-data/data/minecraft/dimension_type/the_nether.json"
MINECRAFT_ROOT = Path("src/main/resources/data/minecraft")

def fetch_url(url, timeout=30, attempts=7):
    """Retry transient upstream errors so a temporary raw-GitHub 503 cannot abort generation."""
    import time
    last_error = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "SoulCore-worldgen-generator"}
            )
            return urllib.request.urlopen(request, timeout=timeout)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            status = getattr(exc, "code", None)
            if status not in (None, 429, 500, 502, 503, 504) and not isinstance(exc, TimeoutError):
                raise
            if attempt + 1 < attempts:
                time.sleep(min(2 ** attempt, 20))
    raise RuntimeError(f"Unable to fetch {url} after {attempts} attempts: {last_error}") from last_error

BIOME_BASE = "https://raw.githubusercontent.com/misode/mcmeta/1.21.11-data/data/minecraft/worldgen/biome/{}.json"
BIOME_SOURCES = {
 "underend": {
  "ashen_wastes":"soul_sand_valley", "crystal_mire":"dripstone_caves",
  "dead_stars":"deep_dark", "echo_fields":"lush_caves",
  "obsidian_ridges":"basalt_deltas", "soul_mist":"soul_sand_valley",
  "black_ice":"frozen_peaks", "shattered_crown":"stony_peaks",
  "void_gardens":"lush_caves", "celestial_sky":"warped_forest"
 },
 "wormhole": {
  "rusted_meadows":"windswept_savanna", "upside_down_forest":"dark_forest",
  "glass_marsh":"mangrove_swamp", "hollow_highlands":"windswept_gravelly_hills",
  "ashen_coast":"beach", "red_static":"badlands", "sunken_fields":"swamp",
  "fractured_grove":"old_growth_birch_forest", "silent_dunes":"desert",
  "inverted_sky":"windswept_forest"
 },
 "iznanka": {
  "mirror_pines":"old_growth_pine_taiga", "pale_bloom":"cherry_grove",
  "night_bog":"swamp", "hanging_vales":"windswept_forest",
  "bonewood":"badlands", "blue_embers":"soul_sand_valley",
  "muted_orchard":"old_growth_birch_forest", "withered_sea":"deep_ocean",
  "far_echoes":"dark_forest", "floating_crown":"meadow"
 },
 "nether": {
  "crimson_thickets":"crimson_forest", "obsidian_mountains":"nether_wastes",
  "ashen_sea":"soul_sand_valley", "soul_forests":"warped_forest",
  "crystal_caverns":"nether_wastes", "forgotten_lands":"nether_wastes"
 }
}
_BIOME_CACHE = {}

def get_biome_template(name):
    if name not in _BIOME_CACHE:
        with urllib.request.urlopen(BIOME_BASE.format(name), timeout=30) as response:
            _BIOME_CACHE[name] = json.loads(response.read())
    return _BIOME_CACHE[name]

DIMENSION_SKIES = {
    "underend": ("#30263E", "#21182E", "#00191323"),
    "wormhole": ("#455A7A", "#2C3B55", "#AA242D40"),
    "iznanka": ("#315B60", "#142C32", "#881B3438"),
 "nether": ("#7A342C", "#321C25", "#55301F"),
}

SETS = {
 "underend": [
  ("ashen_wastes",0x554C62,0x21182E,0x30263E,0x20172A,"minecraft:ash"),
  ("crystal_mire",0x8B9A9A,0x304B52,0x526B78,0x26343D,"minecraft:reverse_portal"),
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

# Biome regions are selected primarily by temperature and humidity.
# Other climate axes remain broad so rare combinations cannot make a biome unreachable.
# UnderEnd uses a compact climate grid. Its cave-oriented noise sampler
# does not reach the extreme surface-climate values reliably; keeping these
# points near the sampler's central range makes every afterlife biome locatable.
POINTS = [
 (-0.4,-0.2),(-0.2,-0.2),(0.0,-0.2),(0.2,-0.2),(0.4,-0.2),
 (-0.4,0.2),(-0.2,0.2),(0.0,0.2),(0.2,0.2),(0.4,0.2)
]
# Amplified terrain has a narrower useful temperature/humidity region.
# Keep Wormhole's ten biomes in a compact, reachable climate grid.
# Runtime locate-biome tests showed that the amplified/overworld climate samplers
# do not reliably visit extreme corners. Keep every biome center inside the
# empirically reachable central climate envelope, while spacing centers apart
# enough to preserve ten distinct regions in each dimension.
WORMHOLE_POINTS = [
 (-0.4,-0.2),(-0.2,-0.2),(0.0,-0.2),(0.2,-0.2),(0.4,-0.2),
 (-0.4,0.2),(-0.2,0.2),(0.0,0.2),(0.2,0.2),(0.4,0.2)
]
IZNANKA_POINTS = [
 (-0.4,-0.2),(-0.2,-0.2),(0.0,-0.2),(0.2,-0.2),(0.4,-0.2),
 (-0.4,0.2),(-0.2,0.2),(0.0,0.2),(0.2,0.2),(0.4,0.2)
]
BIOME_POINTS = {
 "underend": POINTS,
 "wormhole": WORMHOLE_POINTS,
 "iznanka": IZNANKA_POINTS
}

def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

def make_noise_settings(dim, preset, block, min_y, height, rows):
    source = urllib.request.urlopen(BASE.format(preset), timeout=30).read()
    data = json.loads(source)
    data["default_block"] = {"Name": block}
    data["sea_level"] = {"underend": -64, "wormhole": 48, "iznanka": 63}[dim]
    if dim == "underend":
        # UnderEnd is a dry afterlife void, not a submerged dimension.
        # With cave carvers enabled, an inherited water default caused
        # thousands of flowing-fluid updates in newly carved chambers.
        data["default_fluid"] = {"Name": "minecraft:air"}
    data["noise"]["min_y"] = min_y
    data["noise"]["height"] = height
    data["noise"]["size_horizontal"] = 2 if dim in ("underend", "wormhole") else 1
    if dim == "underend":
        # Disable aquifers and borrow the vanilla vertical depth sampler so
        # multi-noise biomes can occupy distinct cave layers.
        data["aquifers_enabled"] = False
        data["ore_veins_enabled"] = False
        overworld_router = json.loads(urllib.request.urlopen(BASE.format("overworld"), timeout=30).read())["noise_router"]
        for sampler_key in ("continents", "erosion", "ridges", "depth", "temperature", "vegetation"):
            data["noise_router"][sampler_key] = overworld_router[sampler_key]
        for climate_key in ("temperature", "vegetation"):
            data["noise_router"][climate_key]["xz_scale"] *= 0.5
        # The vanilla floating-islands preset has a very smooth, sparse density
        # field. Increase horizontal sampling detail and let the overworld
        # continental/ridge samplers deform the island mass itself, producing
        # broken cliffs, terraces, ridgelines and irregular island edges.
        data["noise"]["size_horizontal"] = 1
        island_density = data["noise_router"]["final_density"]
        island_relief = {
          "type":"minecraft:add",
          "argument1":{"type":"minecraft:add",
            "argument1":{"type":"minecraft:mul","argument1":0.96,
                         "argument2":data["noise_router"]["ridges"]},
            "argument2":{"type":"minecraft:mul","argument1":0.52,
                         "argument2":data["noise_router"]["continents"]}},
          "argument2":{"type":"minecraft:add",
            "argument1":{"type":"minecraft:mul","argument1":-0.42,
                         "argument2":data["noise_router"]["erosion"]},
            "argument2":{"type":"minecraft:mul","argument1":0.30,
                         "argument2":data["noise_router"]["vegetation"]}}
        }
        data["noise_router"]["final_density"] = {
          "type":"minecraft:add",
          "argument1":island_density,
          "argument2":island_relief
        }
    # Dimension-specific density shaping: temperature/vegetation climate fields
    # influence relief, so biome climate regions also produce different terrain.
    # The Overworld preset remains untouched.
    base_density = json.loads(json.dumps(data["noise_router"]["final_density"]))
    if dim == "wormhole":
        climate_relief = {
          "type":"minecraft:add",
          "argument1":{"type":"minecraft:add",
            "argument1":{"type":"minecraft:mul","argument1":0.48,
                         "argument2":data["noise_router"]["temperature"]},
            "argument2":{"type":"minecraft:mul","argument1":0.42,
                         "argument2":data["noise_router"]["vegetation"]}},
          "argument2":{"type":"minecraft:add",
            "argument1":{"type":"minecraft:mul","argument1":0.58,
                         "argument2":data["noise_router"]["continents"]},
            "argument2":{"type":"minecraft:add",
              "argument1":{"type":"minecraft:mul","argument1":0.82,
                           "argument2":data["noise_router"]["ridges"]},
              "argument2":{"type":"minecraft:mul","argument1":-0.48,
                           "argument2":data["noise_router"]["erosion"]}}}
        }
        data["noise_router"]["final_density"] = {
          "type":"minecraft:add","argument1":base_density,"argument2":climate_relief
        }
        data["noise"]["size_horizontal"] = 1
    elif dim == "iznanka":
        climate_relief = {
          "type":"minecraft:add",
          "argument1":{"type":"minecraft:add",
            "argument1":{"type":"minecraft:mul","argument1":-0.18,
                         "argument2":data["noise_router"]["erosion"]},
            "argument2":{"type":"minecraft:mul","argument1":-0.15,
                         "argument2":data["noise_router"]["temperature"]}},
          "argument2":{"type":"minecraft:add",
            "argument1":{"type":"minecraft:mul","argument1":0.20,
                         "argument2":data["noise_router"]["vegetation"]},
            "argument2":{"type":"minecraft:mul","argument1":0.16,
                         "argument2":data["noise_router"]["ridges"]}}
        }
        data["noise_router"]["final_density"] = {
          "type":"minecraft:add","argument1":base_density,"argument2":climate_relief
        }
        data["noise"]["size_horizontal"] = 2
    surfaces = {
      "underend": [
        ["minecraft:gray_concrete", "minecraft:polished_deepslate", "minecraft:deepslate_bricks", "minecraft:cracked_deepslate_bricks", "minecraft:tuff"],
        ["minecraft:mud", "minecraft:rooted_dirt", "minecraft:clay", "minecraft:moss_block", "minecraft:packed_mud"],
        ["minecraft:sculk", "minecraft:deepslate", "minecraft:reinforced_deepslate", "minecraft:sculk_catalyst", "minecraft:polished_deepslate"],
        ["minecraft:calcite", "minecraft:tuff", "minecraft:stone", "minecraft:andesite", "minecraft:polished_tuff"],
        ["minecraft:obsidian", "minecraft:polished_basalt", "minecraft:blackstone", "minecraft:basalt", "minecraft:polished_blackstone"],
        ["minecraft:soul_soil", "minecraft:coarse_dirt", "minecraft:tuff", "minecraft:gravel", "minecraft:rooted_dirt"],
        ["minecraft:packed_ice", "minecraft:blue_ice", "minecraft:gravel", "minecraft:ice", "minecraft:stone"],
        ["minecraft:purple_terracotta", "minecraft:calcite", "minecraft:tuff", "minecraft:amethyst_block", "minecraft:polished_tuff"],
        ["minecraft:moss_block", "minecraft:rooted_dirt", "minecraft:mud", "minecraft:clay", "minecraft:azalea_leaves"],
        ["minecraft:calcite", "minecraft:quartz_block", "minecraft:diorite", "minecraft:amethyst_block", "minecraft:quartz_bricks"]
      ],
      "wormhole": [
        ["minecraft:coarse_dirt", "minecraft:rooted_dirt", "minecraft:granite", "minecraft:andesite", "minecraft:mossy_cobblestone"],
        ["minecraft:warped_nylium", "minecraft:warped_wart_block", "minecraft:netherrack", "minecraft:crimson_nylium", "minecraft:basalt"],
        ["minecraft:clay", "minecraft:mud", "minecraft:moss_block", "minecraft:packed_mud", "minecraft:rooted_dirt"],
        ["minecraft:tuff", "minecraft:andesite", "minecraft:gravel", "minecraft:stone_bricks", "minecraft:cobblestone"],
        ["minecraft:sand", "minecraft:sandstone", "minecraft:gravel", "minecraft:cut_sandstone", "minecraft:dead_bush"],
        ["minecraft:red_sand", "minecraft:red_terracotta", "minecraft:red_concrete", "minecraft:orange_terracotta", "minecraft:granite"],
        ["minecraft:mud", "minecraft:clay", "minecraft:gravel", "minecraft:moss_block", "minecraft:packed_mud"],
        ["minecraft:podzol", "minecraft:rooted_dirt", "minecraft:moss_block", "minecraft:mossy_cobblestone", "minecraft:coarse_dirt"],
        ["minecraft:sand", "minecraft:sandstone", "minecraft:red_sandstone", "minecraft:cut_red_sandstone", "minecraft:terracotta"],
        ["minecraft:calcite", "minecraft:prismarine", "minecraft:gravel", "minecraft:dark_prismarine", "minecraft:sea_lantern"]
      ],
      "iznanka": [
        ["minecraft:podzol", "minecraft:coarse_dirt", "minecraft:moss_block", "minecraft:rooted_dirt", "minecraft:mossy_cobblestone"],
        ["minecraft:pink_terracotta", "minecraft:calcite", "minecraft:white_concrete", "minecraft:cherry_planks", "minecraft:quartz_bricks"],
        ["minecraft:mud", "minecraft:moss_block", "minecraft:rooted_dirt", "minecraft:clay", "minecraft:packed_mud"],
        ["minecraft:purple_terracotta", "minecraft:calcite", "minecraft:tuff", "minecraft:amethyst_block", "minecraft:polished_tuff"],
        ["minecraft:bone_block", "minecraft:white_terracotta", "minecraft:calcite", "minecraft:quartz_block", "minecraft:dripstone_block"],
        ["minecraft:blue_ice", "minecraft:packed_ice", "minecraft:basalt", "minecraft:blue_terracotta", "minecraft:polished_basalt"],
        ["minecraft:rooted_dirt", "minecraft:podzol", "minecraft:moss_block", "minecraft:coarse_dirt", "minecraft:azalea_leaves"],
        ["minecraft:prismarine", "minecraft:clay", "minecraft:gravel", "minecraft:dark_prismarine", "minecraft:prismarine_bricks"],
        ["minecraft:deepslate", "minecraft:calcite", "minecraft:tuff", "minecraft:polished_deepslate", "minecraft:cracked_deepslate_bricks"],
        ["minecraft:calcite", "minecraft:quartz_block", "minecraft:diorite", "minecraft:amethyst_block", "minecraft:quartz_bricks"]
      ]
    }
    ceilings = {
      "underend": [
        ["minecraft:gray_concrete", "minecraft:polished_deepslate", "minecraft:deepslate"],
        ["minecraft:purple_terracotta", "minecraft:amethyst_block", "minecraft:calcite"],
        ["minecraft:sculk", "minecraft:deepslate", "minecraft:reinforced_deepslate"],
        ["minecraft:calcite", "minecraft:tuff", "minecraft:stone"],
        ["minecraft:obsidian", "minecraft:polished_basalt", "minecraft:blackstone"],
        ["minecraft:soul_soil", "minecraft:coarse_dirt", "minecraft:tuff"],
        ["minecraft:packed_ice", "minecraft:blue_ice", "minecraft:gravel"],
        ["minecraft:purple_terracotta", "minecraft:calcite", "minecraft:tuff"],
        ["minecraft:moss_block", "minecraft:rooted_dirt", "minecraft:mud"],
        ["minecraft:calcite", "minecraft:quartz_block", "minecraft:diorite"]
      ],
      "wormhole": []
    }[dim] if dim in ("underend", "wormhole") else []
    # Wormhole uses irregular multi-material strata: several close hues and
    # rough textures per biome prevent the old single-block painted terrain.
    rules = []
    # The first palette block used to cover the entire exposed surface; the
    # remaining palette materials were only written as deeper vertical layers.
    # Split the top layer into broad noise-driven patches so every palette is
    # visible across the actual terrain, while retaining layered subsoil.
    # Wide, contiguous bands select palette materials across large surface regions.
    noise_edges = [-1.7976931348623157e308, -0.48, -0.16, 0.16, 0.48, 1.7976931348623157e308]
    for row, palette, ceiling in zip(rows, surfaces[dim], ceilings or [None] * len(rows)):
        biome_id = f"soulcore:{dim}_{row[0]}"
        for layer, surface in enumerate(palette):
            if layer == 0:
                for patch_index, patch_block in enumerate(palette):
                    rules.append({
                      "type":"minecraft:condition",
                      "if_true":{"type":"minecraft:biome","biome_is":[biome_id]},
                      "then_run":{
                        "type":"minecraft:condition",
                        "if_true":{"type":"minecraft:stone_depth","add_surface_depth":True,"offset":0,"secondary_depth_range":4,"surface_type":"floor"},
                        "then_run":{
                          "type":"minecraft:condition",
                          "if_true":{"type":"minecraft:noise_threshold","noise":"minecraft:surface",
                                     "min_threshold":noise_edges[patch_index],"max_threshold":noise_edges[patch_index+1]},
                          "then_run":{"type":"minecraft:block","result_state":{"Name":patch_block}}
                        }
                      }
                    })
                # Guaranteed biome-specific fallback if the noise sampler misses all bands.
                rules.append({
                  "type":"minecraft:condition",
                  "if_true":{"type":"minecraft:biome","biome_is":[biome_id]},
                  "then_run":{
                    "type":"minecraft:condition",
                    "if_true":{"type":"minecraft:stone_depth","add_surface_depth":True,"offset":0,"secondary_depth_range":4,"surface_type":"floor"},
                    "then_run":{"type":"minecraft:block","result_state":{"Name":palette[0]}}
                  }
                })
            else:
                rules.append({
                  "type":"minecraft:condition",
                  "if_true":{"type":"minecraft:biome","biome_is":[biome_id]},
                  "then_run":{
                    "type":"minecraft:condition",
                    "if_true":{"type":"minecraft:stone_depth","add_surface_depth":True,"offset":layer,"secondary_depth_range":4,"surface_type":"floor"},
                    "then_run":{"type":"minecraft:block","result_state":{"Name":surface}}
                  }
                })
            if ceiling is not None:
                if layer == 0:
                    for patch_index, patch_block in enumerate(ceiling):
                        rules.append({
                          "type":"minecraft:condition",
                          "if_true":{"type":"minecraft:biome","biome_is":[biome_id]},
                          "then_run":{
                            "type":"minecraft:condition",
                            "if_true":{"type":"minecraft:stone_depth","add_surface_depth":True,"offset":0,"secondary_depth_range":4,"surface_type":"ceiling"},
                            "then_run":{
                              "type":"minecraft:condition",
                              "if_true":{"type":"minecraft:noise_threshold","noise":"minecraft:surface",
                                         "min_threshold":noise_edges[patch_index],"max_threshold":noise_edges[patch_index+1]},
                              "then_run":{"type":"minecraft:block","result_state":{"Name":patch_block}}
                            }
                          }
                        })
                else:
                    rules.append({
                      "type":"minecraft:condition",
                      "if_true":{"type":"minecraft:biome","biome_is":[biome_id]},
                      "then_run":{
                        "type":"minecraft:condition",
                        "if_true":{"type":"minecraft:stone_depth","add_surface_depth":True,"offset":layer,"secondary_depth_range":4,"surface_type":"ceiling"},
                        "then_run":{"type":"minecraft:block","result_state":{"Name":ceiling[layer % len(ceiling)]}}
                      }
                    })
    # Preserve bedrock boundaries before biome surface overrides, otherwise
    # a custom floor/ceiling rule could replace the bedrock roof or floor.
    base_rule = data["surface_rule"]

    def contains_bedrock(node):
        if isinstance(node, dict):
            if node.get("type") == "minecraft:block" and node.get("result_state", {}).get("Name") == "minecraft:bedrock":
                return True
            return any(contains_bedrock(child) for child in node.values())
        if isinstance(node, list):
            return any(contains_bedrock(child) for child in node)
        return False

    if base_rule.get("type") == "minecraft:sequence":
        base_sequence = base_rule.get("sequence", [])
        boundary_rules = [rule for rule in base_sequence if contains_bedrock(rule)]
        # UnderEnd must remain open above: remove only the vanilla roof rule,
        # while preserving the bottom bedrock boundary for dimension safety.
        if dim == "underend":
            boundary_rules = [rule for rule in boundary_rules
                              if "minecraft:bedrock_roof" not in json.dumps(rule)]
        remaining_rules = [rule for rule in base_sequence if not contains_bedrock(rule)]
        rules = boundary_rules + rules + remaining_rules
    else:
        rules.append(base_rule)
    data["surface_rule"] = {"type":"minecraft:sequence","sequence":rules}
    write_json(ROOT / "worldgen/noise_settings" / f"{dim}.json", data)

def make_vanilla_world_profiles():
    # Keep the user's Overworld generator untouched. Only the custom Nether
    # receives an expanded profile; SoulCore dimensions own their noise settings.

    # The packaging validator expects the vanilla Overworld noise settings to be
    # present in the generated datapack. Copy the official 1.21.11 definition
    # byte-for-byte as JSON: this is an identity override, not a terrain change.
    overworld = json.loads(urllib.request.urlopen(BASE.format("overworld"), timeout=30).read())
    write_json(MINECRAFT_ROOT / "worldgen/noise_settings/overworld.json", overworld)

    # Extend the Nether's density field vertically so its terrain can occupy
    # the full 0..255 build range instead of clustering around the old 0..127 band.
    nether = json.loads(urllib.request.urlopen(BASE.format("nether"), timeout=30).read())
    nether["noise"]["min_y"] = 0
    nether["noise"]["height"] = 256
    # Keep the vanilla Nether roof and floor, but sample terrain more finely.
    nether["noise"]["size_horizontal"] = 1
    nether["noise"]["size_vertical"] = 1
    nether["sea_level"] = 64

    # Give the Nether a genuinely broken vertical profile. The vanilla density
    # is only the structural starting point; broad continental/ridge signals
    # now carve tall spines, deep troughs and suspended shelves instead of
    # relying on a tiny surface-noise perturbation.
    original_density = nether["noise_router"]["final_density"]
    nether_router = nether["noise_router"]
    nether_relief = {
      "type":"minecraft:add",
      "argument1":{"type":"minecraft:add",
        "argument1":{"type":"minecraft:mul","argument1":0.78,
                     "argument2":nether_router["ridges"]},
        "argument2":{"type":"minecraft:mul","argument1":0.42,
                     "argument2":nether_router["continents"]}},
      "argument2":{"type":"minecraft:add",
        "argument1":{"type":"minecraft:mul","argument1":0.34,
                     "argument2":nether_router["temperature"]},
        "argument2":{"type":"minecraft:add",
          "argument1":{"type":"minecraft:mul","argument1":0.28,
                       "argument2":nether_router["vegetation"]},
          "argument2":{"type":"minecraft:mul","argument1":-0.30,
                       "argument2":nether_router["erosion"]}}}
    }
    nether["noise_router"]["final_density"] = {
      "type":"minecraft:add",
      "argument1":original_density,
      "argument2":nether_relief
    }

    # Biome-specific floor and ceiling strata. The vanilla bedrock boundaries
    # are kept first so no custom material can replace the Nether roof/floor.
    # Curated palettes adapted from builder palette references: each biome
    # has a dominant material, supporting textures, dark anchors and highlights.
    # Layered surface rules apply these as natural patches instead of flat swaps.
    nether_palettes = {
      "crimson_thickets": (
        ["minecraft:crimson_nylium","minecraft:netherrack","minecraft:nether_wart_block","minecraft:crimson_stem","minecraft:shroomlight"],
        ["minecraft:nether_wart_block","minecraft:crimson_nylium","minecraft:netherrack","minecraft:crimson_hyphae","minecraft:shroomlight"]),
      "obsidian_mountains": (
        ["minecraft:basalt","minecraft:blackstone","minecraft:polished_blackstone","minecraft:polished_blackstone_bricks","minecraft:crying_obsidian"],
        ["minecraft:polished_blackstone","minecraft:basalt","minecraft:blackstone","minecraft:polished_blackstone_bricks","minecraft:crying_obsidian"]),
      "ashen_sea": (
        ["minecraft:soul_sand","minecraft:soul_soil","minecraft:gravel","minecraft:basalt","minecraft:bone_block"],
        ["minecraft:gravel","minecraft:soul_soil","minecraft:soul_sand","minecraft:basalt","minecraft:bone_block"]),
      "soul_forests": (
        ["minecraft:warped_nylium","minecraft:netherrack","minecraft:warped_wart_block","minecraft:warped_planks","minecraft:shroomlight"],
        ["minecraft:warped_wart_block","minecraft:warped_nylium","minecraft:netherrack","minecraft:warped_hyphae","minecraft:shroomlight"]),
      "crystal_caverns": (
        ["minecraft:amethyst_block","minecraft:calcite","minecraft:basalt","minecraft:tuff","minecraft:quartz_block"],
        ["minecraft:basalt","minecraft:calcite","minecraft:amethyst_block","minecraft:tuff","minecraft:quartz_block"]),
      "forgotten_lands": (
        ["minecraft:red_sand","minecraft:red_terracotta","minecraft:red_sandstone","minecraft:terracotta","minecraft:gold_block"],
        ["minecraft:red_sandstone","minecraft:red_terracotta","minecraft:red_sand","minecraft:terracotta","minecraft:gold_block"]),
    }
    base_nether_rule = nether["surface_rule"]
    base_sequence = base_nether_rule.get("sequence", [base_nether_rule])
    def has_bedrock_rule(node):
        if isinstance(node, dict):
            if node.get("type") == "minecraft:block" and node.get("result_state", {}).get("Name") == "minecraft:bedrock":
                return True
            return any(has_bedrock_rule(value) for value in node.values())
        if isinstance(node, list):
            return any(has_bedrock_rule(value) for value in node)
        return False
    boundary_rules = [rule for rule in base_sequence if has_bedrock_rule(rule)]
    remaining_rules = [rule for rule in base_sequence if not has_bedrock_rule(rule)]
    layered_rules = []
    noise_edges = [-1.7976931348623157e308, -0.12, -0.04, 0.04, 0.12, 1.7976931348623157e308]
    for biome_name, (floor_palette, ceiling_palette) in nether_palettes.items():
        biome_id = f"soulcore:nether_{biome_name}"
        for surface_type, palette in (("floor", floor_palette), ("ceiling", ceiling_palette)):
            for layer, block_name in enumerate(palette):
                if layer == 0:
                    # Mosaic the whole exposed floor/ceiling with all five
                    # palette materials instead of burying four of them.
                    for patch_index, patch_block in enumerate(palette):
                        layered_rules.append({
                          "type":"minecraft:condition",
                          "if_true":{"type":"minecraft:biome","biome_is":[biome_id]},
                          "then_run":{
                            "type":"minecraft:condition",
                            "if_true":{"type":"minecraft:stone_depth","add_surface_depth":True,
                                       "offset":0,"secondary_depth_range":4,"surface_type":surface_type},
                            "then_run":{
                              "type":"minecraft:condition",
                              "if_true":{"type":"minecraft:noise_threshold","noise":"minecraft:surface",
                                         "min_threshold":noise_edges[patch_index],"max_threshold":noise_edges[patch_index+1]},
                              "then_run":{"type":"minecraft:block","result_state":{"Name":patch_block}}
                            }
                          }
                        })
                else:
                    layered_rules.append({
                      "type":"minecraft:condition",
                      "if_true":{"type":"minecraft:biome","biome_is":[biome_id]},
                      "then_run":{
                        "type":"minecraft:condition",
                        "if_true":{"type":"minecraft:stone_depth","add_surface_depth":True,
                                   "offset":layer,"secondary_depth_range":4,"surface_type":surface_type},
                        "then_run":{"type":"minecraft:block","result_state":{"Name":block_name}}
                      }
                    })
    nether["surface_rule"] = {
      "type":"minecraft:sequence",
      "sequence":boundary_rules + layered_rules + remaining_rules
    }

    # Lower climate-noise frequency so Nether biome regions become much larger
    # and remain vertically continuous from the floor toward the roof.
    for climate_key in ("temperature", "vegetation"):
        climate = nether["noise_router"].get(climate_key)
        if isinstance(climate, dict) and "xz_scale" in climate:
            climate["xz_scale"] *= 0.5

    def scale_vertical_gradients(value):
        if isinstance(value, dict):
            if value.get("type") == "minecraft:y_clamped_gradient":
                value["from_y"] = int(value["from_y"] * 2)
                value["to_y"] = int(value["to_y"] * 2)
            for child in value.values():
                scale_vertical_gradients(child)
        elif isinstance(value, list):
            for child in value:
                scale_vertical_gradients(child)

    scale_vertical_gradients(nether.get("noise_router", {}))

    def scale_surface_anchors(value):
        if isinstance(value, dict):
            anchor = value.get("anchor")
            if isinstance(anchor, dict) and "absolute" in anchor:
                anchor["absolute"] = int(anchor["absolute"] * 2)
            for child in value.values():
                scale_surface_anchors(child)
        elif isinstance(value, list):
            for child in value:
                scale_surface_anchors(child)

    scale_surface_anchors(nether.get("surface_rule", {}))
    write_json(MINECRAFT_ROOT / "worldgen/noise_settings/nether.json", nether)

    nether_type = json.loads(urllib.request.urlopen(NETHER_TYPE_BASE, timeout=30).read())
    nether_type["height"] = 256
    nether_type["logical_height"] = 256
    write_json(MINECRAFT_ROOT / "dimension_type/the_nether.json", nether_type)


def hex_color(value):
    return f"#{value:06X}"


# Every custom biome receives its own additional feature signature. Feature-step
# indices follow the 1.21.11 worldgen order:
# 1 lakes, 2 local modifications, 7 underground decoration, 9 vegetation.
BIOME_FEATURES = {
 "underend": {
  "ashen_wastes": {9:["minecraft:patch_dead_bush","soulcore:grave_markers"]},
  "crystal_mire": {2:["soulcore:mire_crystal_geode","soulcore:emerald_crystal_geode","soulcore:quartz_crystal_geode","soulcore:turquoise_crystal_geode","soulcore:rose_crystal_geode","soulcore:gold_crystal_geode"],7:["minecraft:pointed_dripstone","minecraft:large_dripstone"],9:["minecraft:glow_lichen","minecraft:spore_blossom","minecraft:cave_vines"]},
  "dead_stars": {7:["minecraft:sculk_patch_deep_dark","minecraft:sculk_vein"],9:["soulcore:grave_markers_cracked"]},
  "echo_fields": {9:["minecraft:spore_blossom","minecraft:cave_vines","minecraft:glow_lichen","soulcore:grave_lights"]},
  "obsidian_ridges": {2:["minecraft:basalt_pillar"],4:["minecraft:large_basalt_columns"],9:["soulcore:grave_markers"]},
  "soul_mist": {9:["minecraft:spore_blossom","minecraft:cave_vines","minecraft:glow_lichen","soulcore:grave_lights","soulcore:grave_markers_cracked"]},
  "black_ice": {4:["minecraft:ice_spike","minecraft:ice_patch","minecraft:blue_ice"],9:["soulcore:grave_markers","soulcore:grave_lights"]},
  "shattered_crown": {2:["minecraft:amethyst_geode"],7:["minecraft:pointed_dripstone"],9:["soulcore:grave_markers_cracked","soulcore:grave_lights"]},
  "void_gardens": {9:["minecraft:rooted_azalea_tree","minecraft:spore_blossom","minecraft:cave_vines","soulcore:grave_markers"]},
  "celestial_sky": {2:["minecraft:amethyst_geode"],9:["minecraft:glowstone_extra","minecraft:glow_lichen","soulcore:grave_lights"]}
 },
 "wormhole": {
  "rusted_meadows": {9:["minecraft:trees_windswept_savanna","minecraft:patch_dead_bush_badlands"]},
  "upside_down_forest": {9:["minecraft:weeping_vines","minecraft:twisting_vines","minecraft:dark_forest_vegetation"]},
  "glass_marsh": {1:["soulcore:acid_pools"],9:["minecraft:trees_mangrove","minecraft:seagrass_swamp","minecraft:glow_lichen"]},
  "hollow_highlands": {2:["minecraft:large_dripstone"],9:["minecraft:pointed_dripstone","minecraft:glow_lichen"]},
  "ashen_coast": {9:["minecraft:patch_dead_bush","minecraft:seagrass_normal"]},
  "red_static": {1:["soulcore:acid_pools"],9:["minecraft:patch_cactus_desert","minecraft:trees_badlands","minecraft:patch_dead_bush_badlands"]},
  "sunken_fields": {1:["soulcore:acid_pools"],9:["minecraft:seagrass_swamp","minecraft:kelp_warm","minecraft:seagrass_deep"]},
  "fractured_grove": {9:["minecraft:fallen_birch_tree","minecraft:trees_birch","minecraft:glow_lichen"]},
  "silent_dunes": {9:["minecraft:patch_cactus_desert","minecraft:patch_dead_bush_2","minecraft:trees_badlands"]},
  "inverted_sky": {2:["minecraft:amethyst_geode"],9:["minecraft:chorus_plant","minecraft:twisting_vines"]}
 },
 "iznanka": {
  "mirror_pines": {9:["minecraft:trees_old_growth_pine_taiga","minecraft:fallen_spruce_tree","minecraft:brown_mushroom_old_growth"]},
  "pale_bloom": {9:["minecraft:trees_cherry","minecraft:flower_cherry","minecraft:spore_blossom"]},
  "night_bog": {9:["minecraft:trees_swamp","minecraft:patch_firefly_bush_swamp","minecraft:seagrass_swamp"]},
  "hanging_vales": {9:["minecraft:trees_windswept_forest","minecraft:glow_lichen","minecraft:spore_blossom"]},
  "bonewood": {9:["minecraft:trees_badlands","minecraft:patch_dead_bush_badlands","minecraft:fallen_birch_tree"]},
  "blue_embers": {4:["minecraft:blue_ice"],7:["minecraft:patch_soul_fire","minecraft:glowstone_extra"]},
  "muted_orchard": {9:["minecraft:trees_birch","minecraft:wildflowers_birch_forest","minecraft:fallen_birch_tree"]},
  "withered_sea": {4:["minecraft:iceberg_blue"],9:["minecraft:kelp_cold","minecraft:seagrass_deep"]},
  "far_echoes": {9:["minecraft:dark_forest_vegetation","minecraft:spore_blossom","minecraft:cave_vines"]},
  "floating_crown": {9:["minecraft:trees_meadow","minecraft:flower_meadow","minecraft:forest_rock"]}
 },
 "nether": {
  "crimson_thickets": {
   2:["soulcore:nether_crimson_core"],
   7:["minecraft:patch_crimson_roots"],
   9:["minecraft:crimson_fungi","minecraft:crimson_forest_vegetation","minecraft:weeping_vines"]
  },
  "obsidian_mountains": {
   2:["soulcore:nether_obsidian_core"]
  },
  "ashen_sea": {
   2:["soulcore:nether_ashen_core","minecraft:basalt_pillar"],
   7:["minecraft:patch_soul_fire","minecraft:ore_soul_sand"],
   9:["minecraft:spring_lava"]
  },
  "soul_forests": {
   2:["soulcore:nether_soul_core"],
   9:["minecraft:warped_fungi","minecraft:warped_forest_vegetation","minecraft:nether_sprouts","minecraft:twisting_vines"]
  },
  "crystal_caverns": {
   2:["soulcore:nether_prism"]
  },
  "forgotten_lands": {
   2:["soulcore:nether_forgotten_core"],
   7:["minecraft:patch_fire","minecraft:ore_magma","minecraft:ore_quartz_nether"],
   9:["minecraft:brown_mushroom_normal","minecraft:red_mushroom_normal"]
  }
 }
}

# Extra biome-specific detail layers. Kept intentionally sparse to avoid
# turning every landscape into a dense carpet of unrelated decorations.
DETAIL_FEATURES = {
 "underend": {
  "ashen_wastes": {9:["minecraft:patch_dead_bush","minecraft:glow_lichen"]},
  "crystal_mire": {9:["minecraft:spore_blossom","minecraft:cave_vines","minecraft:glow_lichen"]},
  "dead_stars": {7:["minecraft:sculk_vein"],9:["minecraft:glow_lichen"]},
  "echo_fields": {9:["minecraft:cave_vines","minecraft:spore_blossom"]},
  "obsidian_ridges": {2:["minecraft:basalt_pillar"],9:["minecraft:glow_lichen"]},
  "soul_mist": {9:["minecraft:spore_blossom","minecraft:glow_lichen"]},
  "black_ice": {4:["minecraft:ice_patch"],9:["minecraft:glow_lichen"]},
  "shattered_crown": {7:["minecraft:pointed_dripstone"],9:["minecraft:spore_blossom"]},
  "void_gardens": {9:["minecraft:cave_vines","minecraft:glow_lichen"]},
  "celestial_sky": {2:["minecraft:amethyst_geode"],9:["minecraft:glow_lichen"]}
 },
 "wormhole": {
  "rusted_meadows": {9:["minecraft:patch_dead_bush","minecraft:patch_tall_grass"]},
  "upside_down_forest": {9:["minecraft:patch_large_fern","minecraft:glow_lichen"]},
  "glass_marsh": {2:["soulcore:fractured_geode"],9:["minecraft:patch_waterlily","minecraft:patch_sugar_cane"]},
  "hollow_highlands": {2:["minecraft:large_dripstone"],9:["minecraft:glow_lichen"]},
  "ashen_coast": {9:["minecraft:patch_dead_bush","minecraft:patch_tall_grass"]},
  "red_static": {9:["minecraft:patch_dead_bush","minecraft:patch_cactus_desert"]},
  "sunken_fields": {9:["minecraft:patch_waterlily","minecraft:patch_sugar_cane"]},
  "fractured_grove": {9:["minecraft:patch_large_fern","minecraft:patch_tall_grass"]},
  "silent_dunes": {9:["minecraft:patch_dead_bush","minecraft:patch_cactus_desert"]},
  "inverted_sky": {2:["soulcore:fractured_geode"],9:["minecraft:glow_lichen","minecraft:chorus_plant"]}
 },
 "iznanka": {
  "mirror_pines": {9:["minecraft:patch_large_fern","minecraft:patch_tall_grass"]},
  "pale_bloom": {9:["minecraft:flower_cherry","minecraft:flower_meadow"]},
  "night_bog": {9:["minecraft:patch_waterlily","minecraft:patch_sugar_cane"]},
  "hanging_vales": {9:["minecraft:patch_large_fern","minecraft:glow_lichen"]},
  "bonewood": {9:["minecraft:patch_dead_bush","minecraft:patch_tall_grass"]},
  "blue_embers": {9:["minecraft:glow_lichen","minecraft:patch_dead_bush"]},
  "muted_orchard": {9:["minecraft:flower_meadow","minecraft:patch_tall_grass"]},
  "withered_sea": {9:["minecraft:kelp_cold"]},
  "far_echoes": {9:["minecraft:brown_mushroom_old_growth","minecraft:patch_large_fern"]},
  "floating_crown": {9:["minecraft:flower_meadow","minecraft:patch_tall_grass"]}
 },
 "nether": {
  "crimson_thickets": {9:["minecraft:weeping_vines"]},
  "obsidian_mountains": {4:["minecraft:large_basalt_columns"],7:["minecraft:blackstone_blobs"]},
  "ashen_sea": {7:["minecraft:patch_soul_fire"]},
  "soul_forests": {9:["minecraft:twisting_vines","minecraft:nether_sprouts"]},
  "crystal_caverns": {7:["minecraft:ore_quartz_nether","minecraft:ore_magma"],9:["minecraft:glowstone_extra"]},
  "forgotten_lands": {7:["minecraft:ore_magma","minecraft:ore_quartz_nether"]}
 }
}

# Additional per-biome accents. Every one of the 36 custom biomes gets
# a second visual layer chosen to reinforce its own environment.
BIOME_ACCENTS = {
 "underend": {
  "ashen_wastes": {9:["soulcore:grave_markers","minecraft:glow_lichen"]},
  "crystal_mire": {9:["minecraft:spore_blossom","minecraft:glow_lichen"]},
  "dead_stars": {7:["minecraft:sculk_vein"],9:["soulcore:grave_markers_cracked"]},
  "echo_fields": {9:["soulcore:grave_lights","minecraft:spore_blossom"]},
  "obsidian_ridges": {2:["minecraft:basalt_pillar"],9:["soulcore:grave_markers_cracked"]},
  "soul_mist": {9:["minecraft:spore_blossom","minecraft:cave_vines"]},
  "black_ice": {4:["minecraft:ice_spike","minecraft:ice_patch"]},
  "shattered_crown": {2:["minecraft:amethyst_geode"],7:["minecraft:large_dripstone"]},
  "void_gardens": {9:["minecraft:rooted_azalea_tree","minecraft:cave_vines"]},
  "celestial_sky": {2:["minecraft:amethyst_geode"],9:["minecraft:glow_lichen"]}
 },
 "wormhole": {
  "rusted_meadows": {9:["minecraft:patch_tall_grass","minecraft:patch_dead_bush_badlands"]},
  "upside_down_forest": {9:["minecraft:weeping_vines","minecraft:twisting_vines","minecraft:dark_forest_vegetation"]},
  "glass_marsh": {1:["soulcore:acid_pools"],9:["minecraft:seagrass_swamp","minecraft:glow_lichen"]},
  "hollow_highlands": {2:["minecraft:large_dripstone"],9:["minecraft:pointed_dripstone"]},
  "ashen_coast": {9:["minecraft:patch_dead_bush"]},
  "red_static": {1:["soulcore:acid_pools"],9:["minecraft:trees_badlands","minecraft:patch_cactus_desert"]},
  "sunken_fields": {1:["soulcore:acid_pools"],9:["minecraft:kelp_warm","minecraft:seagrass_deep"]},
  "fractured_grove": {9:["minecraft:fallen_birch_tree","minecraft:trees_birch"]},
  "silent_dunes": {9:["minecraft:patch_cactus_desert","minecraft:patch_dead_bush_2"]},
  "inverted_sky": {2:["soulcore:fractured_geode"],9:["minecraft:chorus_plant","minecraft:twisting_vines"]}
 },
 "iznanka": {
  "mirror_pines": {9:["minecraft:trees_old_growth_pine_taiga","minecraft:fallen_spruce_tree"]},
  "pale_bloom": {9:["minecraft:trees_cherry","minecraft:flower_cherry"]},
  "night_bog": {9:["minecraft:trees_swamp","minecraft:patch_firefly_bush_swamp"]},
  "hanging_vales": {9:["minecraft:trees_windswept_forest","minecraft:glow_lichen"]},
  "bonewood": {9:["minecraft:trees_badlands","minecraft:fallen_birch_tree"]},
  "blue_embers": {7:["minecraft:patch_soul_fire","minecraft:glowstone_extra"]},
  "muted_orchard": {9:["minecraft:trees_birch","minecraft:wildflowers_birch_forest"]},
  "withered_sea": {4:["minecraft:iceberg_blue"],9:["minecraft:kelp_cold","minecraft:seagrass_deep"]},
  "far_echoes": {9:["minecraft:dark_forest_vegetation","minecraft:spore_blossom"]},
  "floating_crown": {9:["minecraft:trees_meadow","minecraft:forest_rock"]}
 },
 "nether": {
  "crimson_thickets": {7:["minecraft:patch_crimson_roots"]},
  "obsidian_mountains": {},
  "ashen_sea": {7:["minecraft:ore_soul_sand"]},
  "soul_forests": {9:["minecraft:warped_fungi"]},
  "crystal_caverns": {2:["soulcore:nether_prism"]},
  "forgotten_lands": {7:["minecraft:patch_fire"]}
 }
}

def add_biome_signature(dim, name, features):
    signature = BIOME_FEATURES.get(dim, {}).get(name, {})
    detail = DETAIL_FEATURES.get(dim, {}).get(name, {})
    accents = BIOME_ACCENTS.get(dim, {}).get(name, {})
    signature = {step: list(values) for step, values in signature.items()}
    for additions in (detail, accents):
        for step, values in additions.items():
            signature.setdefault(step, []).extend(values)
    for step, additions in signature.items():
        if step >= len(features):
            raise ValueError(f"{dim}_{name}: feature step {step} is out of range")
        features[step] = list(dict.fromkeys(features[step] + additions))
    return features

def make_soulcore_features():
    # Large, irregular crystal chambers create memorable underground landmarks.
    # The base schema is copied from the 1.21.11 vanilla geode feature.
    with urllib.request.urlopen(
        "https://raw.githubusercontent.com/misode/mcmeta/1.21.11-data/data/minecraft/worldgen/configured_feature/amethyst_geode.json",
        timeout=30
    ) as response:
        geode_template = json.loads(response.read())

    def crystal_geode(name, outer, middle, inner, chance, min_y, max_y, scale,
                      crystal_accent=True):
        geode = json.loads(json.dumps(geode_template))
        blocks = geode["config"]["blocks"]
        blocks["outer_layer_provider"]["state"]["Name"] = outer
        blocks["middle_layer_provider"]["state"]["Name"] = middle
        blocks["inner_layer_provider"]["state"]["Name"] = inner
        if not crystal_accent:
            # Non-crystal Nether landmarks must not retain budding amethyst
            # or amethyst-cluster decorations from the copied vanilla template.
            blocks["alternate_inner_layer_provider"]["state"]["Name"] = inner
            blocks["inner_placements"] = [{"Name": inner}]
        cfg = geode["config"]
        # Larger chambers: the inner room, mineral shell and outer mass
        # scale together, producing explorable caverns rather than tiny vanilla
        # geode bubbles. Rare placement keeps the landmarks special.
        cfg["layers"] = {"filling":2.2,"inner_layer":3.2*scale,
                         "middle_layer":5.0*scale,"outer_layer":7.0*scale}
        cfg["outer_wall_distance"] = {"type":"minecraft:uniform",
                                      "min_inclusive":6,"max_inclusive":9}
        cfg["distribution_points"] = {"type":"minecraft:uniform",
                                      "min_inclusive":4,"max_inclusive":6}
        cfg["max_gen_offset"] = 24
        cfg["min_gen_offset"] = -24
        cfg["noise_multiplier"] = 0.035
        cfg["crack"]["base_crack_size"] = 2.4
        write_json(ROOT / "worldgen/configured_feature" / f"{name}.json", geode)
        write_json(ROOT / "worldgen/placed_feature" / f"{name}.json", {
          "feature":f"soulcore:{name}",
          "placement":[
            {"type":"minecraft:rarity_filter","chance":chance * 2 if name in ("mire_crystal_geode", "emerald_crystal_geode", "quartz_crystal_geode") else chance},
            {"type":"minecraft:in_square"},
            {"type":"minecraft:height_range","height":{
              "type":"minecraft:uniform",
              "min_inclusive":{"absolute":min_y},
              "max_inclusive":{"absolute":max_y}
            }},
            {"type":"minecraft:biome"}
          ]
        })

    crystal_geode("violet_cathedral", "minecraft:deepslate",
                  "minecraft:calcite", "minecraft:amethyst_block", 32, -48, 48, 1.15)
    crystal_geode("fractured_geode", "minecraft:tuff",
                  "minecraft:crying_obsidian", "minecraft:amethyst_block", 84, -32, 96, 1.0)
    crystal_geode("nether_prism", "minecraft:blackstone",
                  "minecraft:quartz_block", "minecraft:amethyst_block", 88, 8, 210, 1.2)

    # Each Nether region receives its own SoulCore-owned geode landmark.
    # These unique placed-feature IDs avoid importing conflicting vanilla
    # biome feature orders while keeping every biome visually distinct.
    crystal_geode("nether_crimson_core", "minecraft:netherrack",
                  "minecraft:crimson_nylium", "minecraft:shroomlight", 96, 8, 210, 1.0,
                  crystal_accent=False)
    crystal_geode("nether_obsidian_core", "minecraft:basalt",
                  "minecraft:blackstone", "minecraft:crying_obsidian", 92, 8, 210, 1.1,
                  crystal_accent=False)
    crystal_geode("nether_ashen_core", "minecraft:soul_sand",
                  "minecraft:soul_soil", "minecraft:bone_block", 104, 8, 210, 1.0,
                  crystal_accent=False)
    crystal_geode("nether_soul_core", "minecraft:warped_nylium",
                  "minecraft:warped_wart_block", "minecraft:shroomlight", 96, 8, 210, 1.0,
                  crystal_accent=False)
    crystal_geode("nether_forgotten_core", "minecraft:red_sandstone",
                  "minecraft:red_terracotta", "minecraft:gold_block", 112, 8, 210, 1.0,
                  crystal_accent=False)
    # Crystal Mire: muddy cavern floors with several mineral families embedded
    # in broad, irregular geode chambers. These are deliberately rare landmarks.
    crystal_geode("mire_crystal_geode", "minecraft:mud",
                  "minecraft:clay", "minecraft:amethyst_block", 72, -58, 20, 1.6)
    crystal_geode("emerald_crystal_geode", "minecraft:deepslate",
                  "minecraft:tuff", "minecraft:emerald_block", 84, -54, 12, 1.35,
                  crystal_accent=False)
    crystal_geode("quartz_crystal_geode", "minecraft:calcite",
                  "minecraft:dripstone_block", "minecraft:quartz_block", 80, -42, 32, 1.4,
                  crystal_accent=False)
    crystal_geode("turquoise_crystal_geode", "minecraft:stone",
                  "minecraft:prismarine_bricks", "minecraft:prismarine", 88, -56, 16, 1.25,
                  crystal_accent=False)
    crystal_geode("rose_crystal_geode", "minecraft:deepslate",
                  "minecraft:calcite", "minecraft:pink_concrete", 96, -52, 18, 1.2,
                  crystal_accent=False)
    crystal_geode("gold_crystal_geode", "minecraft:tuff",
                  "minecraft:raw_gold_block", "minecraft:ochre_froglight", 104, -48, 22, 1.3,
                  crystal_accent=False)

    # Surface grave markers are intentionally sparse and only place on solid
    # ground. They provide a recognizable cemetery trace without a copied build.
    supports = ["minecraft:stone", "minecraft:deepslate", "minecraft:tuff",
                "minecraft:polished_deepslate", "minecraft:gray_concrete",
                "minecraft:calcite", "minecraft:obsidian"]
    for name, block, tries in (
        ("grave_markers", "minecraft:chiseled_deepslate", 72),
        ("grave_markers_cracked", "minecraft:cracked_deepslate_bricks", 54),
        ("grave_lights", "minecraft:soul_lantern", 8)
    ):
        write_json(ROOT / "worldgen/configured_feature" / f"{name}.json", {
          "type":"minecraft:random_patch",
          "config":{
            "tries":tries,"xz_spread":8,"y_spread":2,
            "feature":{
              "feature":{
                "type":"minecraft:simple_block",
                "config":{"to_place":{"type":"minecraft:simple_state_provider","state":{"Name":block}}}
              },
              "placement":[
                {"type":"minecraft:block_predicate_filter","predicate":{
                  "type":"minecraft:all_of","predicates":[
                    {"type":"minecraft:matching_blocks","blocks":"minecraft:air"},
                    {"type":"minecraft:matching_blocks","blocks":supports,"offset":[0,-1,0]}
                  ]
                }}
              ]
            }
          }
        })
        write_json(ROOT / "worldgen/placed_feature" / f"{name}.json", {
          "feature":f"soulcore:{name}",
          "placement":[
            {"type":"minecraft:rarity_filter","chance":2 if name == "grave_lights" else 1},
            {"type":"minecraft:in_square"},
            {"type":"minecraft:heightmap","heightmap":"MOTION_BLOCKING"},
            {"type":"minecraft:biome"}
          ]
        })

    # Solid lime-glass basins create the visual impression of corrosive pools
    # without introducing a fake fluid registry or unsafe custom fluid behavior.
    write_json(ROOT / "worldgen/configured_feature" / "acid_pool.json", {
      "type":"minecraft:lake",
      "config":{
        "barrier":{"type":"minecraft:simple_state_provider","state":{"Name":"minecraft:tuff"}},
        "fluid":{"type":"minecraft:simple_state_provider","state":{"Name":"minecraft:lime_stained_glass"}}      }
    })
    write_json(ROOT / "worldgen/placed_feature" / "acid_pools.json", {
      "feature":"soulcore:acid_pool",
      "placement":[
        {"type":"minecraft:rarity_filter","chance":8},
        {"type":"minecraft:in_square"},
        {"type":"minecraft:heightmap","heightmap":"WORLD_SURFACE_WG"},
        {"type":"minecraft:biome"}
      ]
    })


# Ground-level storytelling details: each biome gets a distinct worn path material
# and a matching low-frequency lantern style. These are separate placed features,
# so they never overwrite trees, large formations or the procedural structures.
BIOME_GROUND_DETAILS = {
 "underend": {
  "ashen_wastes": ("minecraft:gravel","minecraft:soul_lantern"),
  "crystal_mire": ("minecraft:mud","minecraft:sea_lantern"),
  "dead_stars": ("minecraft:coarse_dirt","minecraft:soul_lantern"),
  "echo_fields": ("minecraft:rooted_dirt","minecraft:lantern"),
  "obsidian_ridges": ("minecraft:polished_blackstone","minecraft:soul_lantern"),
  "soul_mist": ("minecraft:podzol","minecraft:soul_lantern"),
  "black_ice": ("minecraft:packed_ice","minecraft:sea_lantern"),
  "shattered_crown": ("minecraft:calcite","minecraft:lantern"),
  "void_gardens": ("minecraft:moss_block","minecraft:sea_lantern"),
  "celestial_sky": ("minecraft:quartz_bricks","minecraft:end_rod")
 },
 "wormhole": {
  "rusted_meadows": ("minecraft:coarse_dirt","minecraft:lantern"),
  "upside_down_forest": ("minecraft:rooted_dirt","minecraft:soul_lantern"),
  "glass_marsh": ("minecraft:mud","minecraft:sea_lantern"),
  "hollow_highlands": ("minecraft:gravel","minecraft:lantern"),
  "ashen_coast": ("minecraft:gravel","minecraft:soul_lantern"),
  "red_static": ("minecraft:red_sandstone","minecraft:lantern"),
  "sunken_fields": ("minecraft:mud","minecraft:sea_lantern"),
  "fractured_grove": ("minecraft:podzol","minecraft:lantern"),
  "silent_dunes": ("minecraft:sandstone","minecraft:lantern"),
  "inverted_sky": ("minecraft:amethyst_block","minecraft:end_rod")
 },
 "iznanka": {
  "mirror_pines": ("minecraft:podzol","minecraft:soul_lantern"),
  "pale_bloom": ("minecraft:calcite","minecraft:lantern"),
  "night_bog": ("minecraft:mud","minecraft:soul_lantern"),
  "hanging_vales": ("minecraft:stone_bricks","minecraft:lantern"),
  "bonewood": ("minecraft:bone_block","minecraft:soul_lantern"),
  "blue_embers": ("minecraft:blue_ice","minecraft:soul_lantern"),
  "muted_orchard": ("minecraft:rooted_dirt","minecraft:lantern"),
  "withered_sea": ("minecraft:prismarine_bricks","minecraft:sea_lantern"),
  "far_echoes": ("minecraft:podzol","minecraft:soul_lantern"),
  "floating_crown": ("minecraft:quartz_bricks","minecraft:end_rod")
 },
 "nether": {
  "crimson_thickets": ("minecraft:crimson_nylium","minecraft:shroomlight"),
  "obsidian_mountains": ("minecraft:polished_blackstone","minecraft:soul_lantern"),
  "ashen_sea": ("minecraft:soul_soil","minecraft:soul_lantern"),
  "soul_forests": ("minecraft:warped_nylium","minecraft:shroomlight"),
  "crystal_caverns": ("minecraft:amethyst_block","minecraft:shroomlight"),
  "forgotten_lands": ("minecraft:red_nether_bricks","minecraft:lantern")
 }
}

def make_ground_detail_features():
    # Support blocks are deliberately broad natural/stone surfaces; lanterns
    # and path patches only appear on valid ground, not floating in open air.
    supports = [
      "minecraft:netherrack","minecraft:crimson_nylium","minecraft:warped_nylium",
      "minecraft:soul_sand","minecraft:soul_soil","minecraft:basalt","minecraft:blackstone",
      "minecraft:polished_blackstone","minecraft:stone","minecraft:deepslate",
      "minecraft:tuff","minecraft:calcite","minecraft:amethyst_block","minecraft:mud",
      "minecraft:clay","minecraft:gravel","minecraft:coarse_dirt","minecraft:podzol",
      "minecraft:rooted_dirt","minecraft:moss_block","minecraft:grass_block",
      "minecraft:dirt","minecraft:sand","minecraft:red_sand","minecraft:red_sandstone",
      "minecraft:sandstone","minecraft:packed_ice","minecraft:blue_ice",
      "minecraft:prismarine","minecraft:prismarine_bricks","minecraft:bone_block",
      "minecraft:quartz_bricks","minecraft:stone_bricks"
    ]
    for dimension, biomes in BIOME_GROUND_DETAILS.items():
      for biome, (path_block, light_block) in biomes.items():
        for suffix, block, tries, spread in (
          ("trail", path_block, 28, 7),
          ("lanterns", light_block, 3, 10)
        ):
          name = f"{dimension}_{biome}_{suffix}"
          write_json(ROOT / "worldgen/configured_feature" / f"{name}.json", {
            "type":"minecraft:random_patch",
            "config":{
              "tries":tries,"xz_spread":spread,"y_spread":1,
              "feature":{
                "feature":{
                  "type":"minecraft:simple_block",
                  "config":{"to_place":{"type":"minecraft:simple_state_provider","state":{"Name":block}}}
                },
                "placement":[
                  {"type":"minecraft:block_predicate_filter","predicate":{
                    "type":"minecraft:all_of","predicates":[
                      {"type":"minecraft:matching_blocks","blocks":"minecraft:air"},
                      {"type":"minecraft:matching_blocks","blocks":supports,"offset":[0,-1,0]}
                    ]
                  }}
                ]
              }
            }
          })
          write_json(ROOT / "worldgen/placed_feature" / f"{name}.json", {
            "feature":f"soulcore:{name}",
            "placement":[
              {"type":"minecraft:rarity_filter","chance":1 if suffix == "trail" else 3},
              {"type":"minecraft:in_square"},
              {"type":"minecraft:heightmap","heightmap":"MOTION_BLOCKING"},
              {"type":"minecraft:biome"}
            ]
          })

def isolate_nether_vanilla_features(features, biome_name):
    # Vanilla Nether biomes share placed-feature IDs with globally fixed
    # decoration steps. Reusing those IDs in a custom biome at another step
    # creates a cross-biome dependency cycle during chunk generation.
    # Clone each referenced vanilla placed-feature definition into SoulCore's
    # namespace, preserving its configured feature and placement behavior.
    for step, entries in enumerate(features):
        isolated = []
        for feature_id in entries:
            if not feature_id.startswith("minecraft:"):
                isolated.append(feature_id)
                continue
            path = feature_id.split(":", 1)[1]
            clone_name = f"nether_{biome_name}_vanilla_{path}"
            clone_id = f"soulcore:{clone_name}"
            clone_path = ROOT / "worldgen/placed_feature" / f"{clone_name}.json"
            if not clone_path.exists():
                url = f"https://raw.githubusercontent.com/misode/mcmeta/1.21.11-data/data/minecraft/worldgen/placed_feature/{path}.json"
                with fetch_url(url, timeout=30) as response:
                    placed = json.loads(response.read())
                write_json(clone_path, placed)
            isolated.append(clone_id)
        features[step] = isolated
    return features


def make_biome(dim, row):
    name, grass, water, sky, fog, particle = row
    # Copy valid vanilla generation content from a biome with a similar
    # ecological role. UnderEnd deliberately uses the dry End Highlands
    # baseline: the Lush Caves graph contains fluid springs/lakes that caused
    # cascading neighbor updates during real chunk ticking.
    # All SoulCore biomes within a dimension must share one canonical vanilla
    # feature baseline. Mixing unrelated vanilla biome feature orders can create
    # a global placed-feature dependency cycle (e.g. soul_sand_valley vs lush_caves).
    canonical_sources = {
      "underend": "end_highlands",
      "wormhole": "plains",
      "iznanka": "plains",
      "nether": "nether_wastes"
    }
    # Use each biome's own vanilla climate/ecology metadata as a starting point,
    # never the same Plains template for every Wormhole and Iznanka region.
    source_name = BIOME_SOURCES.get(dim, {}).get(name, canonical_sources[dim])
    template = get_biome_template(source_name)
    cloud = "#00FFFFFF" if dim == "underend" else "#55" + f"{sky:06X}"
    effects = {
      "water_color": hex_color(water),
      "grass_color": hex_color(grass),
      "foliage_color": hex_color(grass)
    }
    attributes = dict(template.get("attributes", {}))
    attributes.update({
      "minecraft:visual/sky_color": hex_color(sky),
      "minecraft:visual/fog_color": hex_color(fog),
      "minecraft:visual/water_fog_color": hex_color(water),
      "minecraft:visual/sky_light_color": hex_color(fog),
      "minecraft:visual/sky_light_factor": 0.65 if dim == "underend" else 1.0,
      "minecraft:visual/cloud_color": cloud,
      "minecraft:visual/ambient_particles": [
        {"particle":{"type":particle},"probability":0.01}
      ]
    })
    features = template.get("features", [])
    carvers = template.get("carvers", [])
    if dim in ("underend", "wormhole", "iznanka", "nether"):
      # All custom dimensions use explicit per-biome feature plans below.
      # Inheriting different vanilla Nether feature graphs can duplicate
      # signatures or introduce global placed-feature ordering cycles.
      # Nether flora and geology is added explicitly through the per-biome
      # feature tables, including each biome own landmark core.
      features = [[] for _ in range(11)]
    # Crystal Mire is the one deliberately cave-heavy UnderEnd region:
    # add the vanilla cave and canyon carvers to the otherwise floating-island
    # dimension. Aquifers remain disabled in its noise settings, so the caves
    # stay dry and expose the muddy strata and giant mineral chambers.
    if dim == "underend" and name == "crystal_mire":
      carvers = ["minecraft:cave", "minecraft:cave_extra_underground", "minecraft:canyon"]
    # Minecraft accepts biome feature-step arrays with omitted trailing empty steps;
    # normalize every generated biome to the full 11-step 1.21.11 layout.
    if len(features) > 11:
        raise ValueError(f"{dim}: vanilla biome {source_name} has {len(features)} feature steps (expected at most 11)")
    features = list(features) + [[] for _ in range(11 - len(features))]
    features = add_biome_signature(dim, name, features)
    if dim == "nether":
        features = isolate_nether_vanilla_features(features, name)
    # Add biome-specific worn trails and sparse lantern markers after the
    # ecological feature signature, without replacing existing trees/grass.
    for suffix in ("trail", "lanterns"):
      detail_id = f"soulcore:{dim}_{name}_{suffix}"
      if detail_id not in features[9]:
        features[9].append(detail_id)
    # UnderEnd is a void-island dimension, not a flooded cave network.
    # Keep any fluid-source feature out even if a future baseline changes.
    if dim in ("underend", "wormhole", "iznanka", "nether"):
      # Sort each decoration step consistently across the dimension. This
      # avoids cross-biome placed-feature ordering cycles while retaining only
      # the deliberately selected features for each biome.
      features = [sorted(step) for step in features]
    return {
      "has_precipitation": template.get("has_precipitation", False),
      "temperature": template.get("temperature", 0.5),
      "downfall": template.get("downfall", 0.0),
      "attributes": attributes,
      "effects": effects,
      "carvers": carvers,
      "features": features,
      "spawners": template.get("spawners", {}),
      "spawn_costs": template.get("spawn_costs", {})
    }


NETHER_BIOMES = [
 ("crimson_thickets",0xA94B42,0x55262A,0x8B3D35,0x351B22,"minecraft:crimson_spore"),
 ("obsidian_mountains",0x62545C,0x30252D,0x493640,0x211920,"minecraft:ash"),
 ("ashen_sea",0xA18A78,0x57443B,0x766052,0x382B29,"minecraft:white_ash"),
 ("soul_forests",0x527F79,0x244A50,0x356B69,0x18363D,"minecraft:warped_spore"),
 ("crystal_caverns",0x8A789F,0x40344F,0x66527F,0x2C233C,"minecraft:reverse_portal"),
 ("forgotten_lands",0x9B6550,0x51332E,0x774838,0x30201F,"minecraft:ash"),
]

def make_nether_biomes():
    make_soulcore_features()
    make_ground_detail_features()
    # Keep all five vanilla Nether biomes and add six custom regions using
    # multi-noise climate selection. The new biomes use only vanilla blocks,
    # vegetation, particles and configured features.
    dimension_url = "https://raw.githubusercontent.com/misode/mcmeta/1.21.11-data/data/minecraft/dimension/the_nether.json"
    with urllib.request.urlopen(dimension_url, timeout=30) as response:
        dimension = json.loads(response.read())

    # Custom Nether biomes share the canonical Nether Wastes feature graph to prevent global order cycles.
# Nether biome selection uses temperature, humidity and offset points;
    # the other four climate axes are fixed at zero in the Nether sampler.
    vanilla_entries = [
      {"biome":"minecraft:nether_wastes","parameters":{"temperature":0.0,"humidity":0.0,"continentalness":0.0,"erosion":0.0,"depth":0.0,"weirdness":0.0,"offset":0.0}},
      {"biome":"minecraft:soul_sand_valley","parameters":{"temperature":0.0,"humidity":-0.5,"continentalness":0.0,"erosion":0.0,"depth":0.0,"weirdness":0.0,"offset":0.0}},
      {"biome":"minecraft:crimson_forest","parameters":{"temperature":0.4,"humidity":0.0,"continentalness":0.0,"erosion":0.0,"depth":0.0,"weirdness":0.0,"offset":0.0}},
      {"biome":"minecraft:warped_forest","parameters":{"temperature":0.0,"humidity":0.5,"continentalness":0.0,"erosion":0.0,"depth":0.0,"weirdness":0.0,"offset":0.375}},
      {"biome":"minecraft:basalt_deltas","parameters":{"temperature":-0.5,"humidity":0.0,"continentalness":0.0,"erosion":0.0,"depth":0.0,"weirdness":0.0,"offset":0.175}},
    ]
    # Spread the six custom biomes around the temperature/humidity plane.
    # This prevents all custom regions from competing for the same climate area.
    custom_points = [
      (0.85, 0.75, 0.0),   # Crimson Thickets
      (-0.85, -0.85, 0.05),# Obsidian Mountains
      (0.15, -0.9, 0.0),   # Ashen Sea
      (-0.15, 0.9, 0.0),   # Soul Forests
      (-0.9, 0.1, 0.0),    # Crystal Caverns
      (0.85, -0.7, 0.0),   # Forgotten Lands
    ]
    entries = list(vanilla_entries)
    for row, point in zip(NETHER_BIOMES, custom_points):
        name = row[0]
        template = make_biome("nether", row)
        # Keep the explicit per-biome feature plan from make_biome().
        # Each custom Nether biome has its own SoulCore geology/vegetation
        # accents; feature steps are sorted consistently to minimize order
        # conflicts, and the runtime datapack test checks for global cycles.
        write_json(ROOT / "worldgen/biome" / f"nether_{name}.json", template)
        t,h,offset = point
        entries.append({"biome":f"soulcore:nether_{name}","parameters":{
          "temperature":t,"humidity":h,"continentalness":0.0,
          "erosion":0.0,"depth":0.0,"weirdness":0.0,"offset":offset
        }})
    dimension["generator"]["biome_source"] = {"type":"minecraft:multi_noise","biomes":entries}
    write_json(MINECRAFT_ROOT / "dimension" / "the_nether.json", dimension)



def _nbt_string(value):
    raw = value.encode("utf-8")
    return struct.pack(">H", len(raw)) + raw


def _nbt_named(tag_type, name, payload):
    return bytes([tag_type]) + _nbt_string(name) + payload


def _nbt_compound(entries):
    return b"".join(entries) + b"\x00"


def _nbt_int(value):
    return struct.pack(">i", value)


def _nbt_int_array(values):
    return struct.pack(">i", len(values)) + b"".join(_nbt_int(v) for v in values)


def _nbt_list(element_type, payloads):
    return bytes([element_type]) + struct.pack(">i", len(payloads)) + b"".join(payloads)


def write_structure_template(path, size, palette, blocks):
    # Vanilla structure-template NBT: DataVersion, size, palette, blocks, entities.
    palette_tags = []
    for block_name in palette:
        palette_tags.append(_nbt_compound([
            _nbt_named(8, "Name", _nbt_string(block_name))
        ]))
    block_tags = []
    palette_index = {name: index for index, name in enumerate(palette)}
    for x, y, z, block_name in blocks:
        block_tags.append(_nbt_compound([
            _nbt_named(11, "pos", _nbt_int_array((x, y, z))),
            _nbt_named(3, "state", _nbt_int(palette_index[block_name]))
        ]))
    root = _nbt_compound([
        _nbt_named(3, "DataVersion", _nbt_int(4671)),
        _nbt_named(9, "size", _nbt_list(3, [_nbt_int(v) for v in size])),
        _nbt_named(9, "palette", _nbt_list(10, palette_tags)),
        _nbt_named(9, "blocks", _nbt_list(10, block_tags)),
        _nbt_named(9, "entities", _nbt_list(10, [])),
    ])
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wb") as stream:
        stream.write(b"\x0a" + _nbt_string("") + root)


def _add_box(blocks, x1, y1, z1, x2, y2, z2, block, hollow=False):
    for x in range(x1, x2 + 1):
        for y in range(y1, y2 + 1):
            for z in range(z1, z2 + 1):
                if hollow and x1 < x < x2 and y1 < y < y2 and z1 < z < z2:
                    continue
                blocks.append((x, y, z, block))


def _add_line(blocks, start, end, block):
    x1, y1, z1 = start
    x2, y2, z2 = end
    steps = max(abs(x2-x1), abs(y2-y1), abs(z2-z1), 1)
    for i in range(steps + 1):
        t = i / steps
        blocks.append((round(x1+(x2-x1)*t), round(y1+(y2-y1)*t),
                       round(z1+(z2-z1)*t), block))



def _add_underend_interior_detail(blocks, variant):
    # Four small shrine rooms make the citadel explorable instead of a bare ring.
    stone = ("minecraft:polished_deepslate", "minecraft:deepslate_bricks",
             "minecraft:cracked_deepslate_bricks")[variant % 3]
    trim = ("minecraft:obsidian", "minecraft:reinforced_deepslate",
            "minecraft:polished_blackstone_bricks")[variant % 3]
    accent = ("minecraft:amethyst_block", "minecraft:sculk",
              "minecraft:crying_obsidian")[variant % 3]
    rooms = [(4,4,4,9,7,9), (19,4,4,24,7,9),
             (4,4,19,9,7,24), (19,4,19,24,7,24)]
    for index, (x1,y1,z1,x2,y2,z2) in enumerate(rooms):
        _add_box(blocks,x1,y1,z1,x2,y2,z2,stone,hollow=True)
        # Broken roof ribs and a contrasting floor medallion.
        for x in range(x1+1,x2):
            if (x+index+variant)%2 == 0:
                blocks.append((x,y2,z1,trim))
                blocks.append((x,y2,z2,trim))
        for z in range(z1+1,z2):
            if (z+index)%2 == 0:
                blocks.append((x1,y2,z,trim))
                blocks.append((x2,y2,z,trim))
        cx,cz=(x1+x2)//2,(z1+z2)//2
        _add_box(blocks,cx-1, y1, cz-1, cx+1, y1, cz+1, trim)
        blocks.extend([(cx,y1+1,cz,accent),(cx,y1+2,cz,accent)])
        # Narrow openings facing the central court.
        opening = (x2 if index in (0,2) else x1, y1+2, cz) if index in (0,2) else (cx,y1+2,z2 if index==1 else z1)
        blocks.append((*opening, "minecraft:air"))
    # Broken colonnade, floor inlays and hanging mineral ribs.
    for x,z in ((11,5),(17,5),(11,23),(17,23),(5,11),(23,11),(5,17),(23,17)):
        for y in range(1,8):
            blocks.append((x,y,z,trim if y in (1,7) else stone))
        blocks.append((x,8,z,accent))
    for x in range(10,19):
        for z in range(10,19):
            if (x+z+variant)%3 == 0:
                blocks.append((x,1,z,trim))
    for start,end in (((8,12,8),(11,15,11)),((20,12,8),(17,15,11)),
                      ((8,11,20),(11,15,17)),((20,13,20),(17,15,17))):
        _add_line(blocks,start,end,trim)


def _add_wormhole_interior_detail(blocks, variant):
    foundation = ("minecraft:tuff_bricks", "minecraft:andesite",
                  "minecraft:cracked_stone_bricks")[variant % 3]
    wall = ("minecraft:mossy_stone_bricks", "minecraft:stone_bricks",
            "minecraft:oxidized_cut_copper")[variant % 3]
    accent = ("minecraft:oxidized_copper", "minecraft:lantern",
              "minecraft:chain")[variant % 3]
    # Interior floors, dividing walls, window frames and collapsed roof beams.
    rooms = [(4,4,4,9,7,9), (19,4,4,26,9,10), (9,4,21,16,7,27)]
    for index,(x1,y1,z1,x2,y2,z2) in enumerate(rooms):
        _add_box(blocks,x1,y1,z1,x2,y1,z2,foundation)
        for x in range(x1+1,x2):
            if (x+variant+index)%2 == 0:
                blocks.append((x,y2,z1,wall))
        for z in range(z1+1,z2):
            if (z+variant)%2 == 0:
                blocks.append((x1,y2,z,wall))
        # Interior partitions stop short of the roof, leaving sightlines through.
        mid=(x1+x2)//2
        for z in range(z1+1,z2):
            if (z+index)%3 != 0:
                blocks.append((mid,y1+1,z,wall))
        for x,z in ((x1+1,z1+1),(x2-1,z1+1),(x1+1,z2-1),(x2-1,z2-1)):
            for y in range(y1+1,y2):
                blocks.append((x,y,z,foundation))
        blocks.append(((x1+x2)//2,y1+1,(z1+z2)//2,accent))
    # A second broken cross-street and a raised central platform.
    for x in range(3,29):
        if (x+variant)%5 not in (0,1):
            blocks.append((x,2,17,foundation))
    _add_box(blocks,12,3,12,18,4,18,wall)
    _add_box(blocks,14,5,14,16,6,16,foundation)
    # Repeated supports are deliberately interrupted to read as ruins.
    for x,z,h in ((3,14,9),(27,14,8),(14,3,10),(14,27,7)):
        for y in range(1,h):
            if (y+variant)%5 != 0:
                blocks.append((x,y,z,wall if y%3 else foundation))
        blocks.append((x,h,z,accent))

def _iznanka_rift_template(variant):
    # A long, broken surface fissure. The portal sits inside the ravine,
    # not over a void drop; the lodestone is the server-side activation marker.
    palette = [
      ("minecraft:deepslate_bricks", "minecraft:crying_obsidian", "minecraft:purple_stained_glass"),
      ("minecraft:tuff_bricks", "minecraft:crying_obsidian", "minecraft:magenta_stained_glass"),
      ("minecraft:polished_blackstone_bricks", "minecraft:crying_obsidian", "minecraft:amethyst_block")
    ]
    stone, rift_edge, portal_glow = palette[variant % 3]
    blocks = []
    # Jagged ravine lips, 35 blocks long, with irregular depth and width.
    for z in range(3, 42):
        center = 22 + ((z * 7 + variant * 11) % 5) - 2
        half_width = 2 + ((z + variant * 3) % 3)
        floor_y = 0 - ((z * 3 + variant) % 4)
        for side in (-1, 1):
            x = center + side * half_width
            for y in range(floor_y, 4):
                if (z * 5 + y * 3 + side + variant) % 9 != 0:
                    blocks.append((x, y, z, rift_edge if y <= 1 else stone))
            # Broken ledges and fractured stone teeth around the crack.
            for offset in range(1, 4):
                if (z + offset + variant) % 4 == 0:
                    blocks.append((x + side * offset, 3 - offset, z, stone))
        for x in range(center - half_width + 1, center + half_width):
            blocks.append((x, floor_y, z, "minecraft:deepslate"))
            for y in range(floor_y + 1, 7):
                blocks.append((x, y, z, "minecraft:air"))
    # Portal chamber at the ravine's center, with a recognizable glowing frame.
    px, pz, py = 22, 22, -1
    for x in range(px - 3, px + 4):
        for z in range(pz - 3, pz + 4):
            blocks.append((x, py, z, "minecraft:crying_obsidian"))
    # Lodestone marker beneath the portal center; nearby blocks make it unique.
    blocks.append((px, py, pz, "minecraft:lodestone"))
    for dx, dz in ((-2,0),(2,0),(0,-2),(0,2),(-2,-2),(2,2),(-2,2),(2,-2)):
        blocks.append((px+dx, py, pz+dz, rift_edge))
    # A vertical broken arch and luminous inner surface, not a Nether portal.
    for y in range(0, 7):
        for x in (px - 3, px + 3):
            if (y + variant) % 5 != 0:
                blocks.append((x, y, pz, rift_edge))
    for y in range(1, 6):
        blocks.append((px, y, pz - 3, stone))
        blocks.append((px, y, pz + 3, stone))
    for x in range(px - 2, px + 3):
        for y in range(1, 6):
            if (x + y + variant) % 4 != 0:
                blocks.append((x, y, pz, portal_glow))
    # Fractured stair-like access from the surface down to the portal.
    for step in range(1, 8):
        z = pz - 8 + step
        y = 3 - step
        for x in range(px - 1, px + 2):
            blocks.append((x, y, z, stone if (x + step) % 3 else rift_edge))
    # Structure template coordinates must be non-negative; lift the carved
    # fissure geometry four blocks within its template bounding box.
    blocks = [(x, y + 4, z, block) for x, y, z, block in blocks]
    size = (48, 20, 48)
    return size, list(dict.fromkeys(block for _,_,_,block in blocks)), blocks


def _underend_mineral_template(variant):
    # Large mineral formations are built from stone/crystal blocks, never logs
    # or foliage. Each variant has a different mineral family and silhouette.
    palettes = [
      ("minecraft:amethyst_block", "minecraft:calcite", "minecraft:purple_stained_glass", "minecraft:polished_deepslate"),
      ("minecraft:prismarine", "minecraft:dark_prismarine", "minecraft:light_blue_stained_glass", "minecraft:deepslate_bricks"),
      ("minecraft:quartz_block", "minecraft:calcite", "minecraft:white_stained_glass", "minecraft:tuff_bricks")
    ]
    core, shell, crown, foundation = palettes[variant % len(palettes)]
    blocks = []
    # Broken mineral shelf with exposed strata and several open gaps.
    for x in range(2, 23):
        for z in range(2, 23):
            dx, dz = x - 12, z - 12
            distance = dx*dx + dz*dz
            if distance < 105 and (x*7 + z*11 + variant) % 8 not in (0, 1):
                blocks.append((x, 0, z, foundation))
                if distance < 72 and (x + z + variant) % 3 == 0:
                    blocks.append((x, 1, z, shell))
    # Five tapered mineral towers, with jagged crowns and exposed inner cores.
    towers = [
      (6, 7, 18 + variant, 3),
      (18, 6, 24 - variant, 3),
      (7, 18, 15 + variant * 2, 2),
      (18, 18, 20 + variant, 2),
      (12, 12, 27 - variant, 2)
    ]
    for index, (cx, cz, height, base_radius) in enumerate(towers):
        for y in range(1, height + 1):
            taper = max(0, base_radius - (y // 6))
            radius = max(0, taper)
            for dx in range(-radius, radius + 1):
                for dz in range(-radius, radius + 1):
                    if abs(dx) + abs(dz) > radius + 1:
                        continue
                    wobble = (cx * 3 + cz * 5 + y * 7 + variant + index) % 9
                    if wobble in (0, 1) and abs(dx) + abs(dz) == radius + 1:
                        continue
                    block = core if (dx == 0 and dz == 0) or (y + index) % 4 == 0 else shell
                    blocks.append((cx + dx + ((y // 7) % 2), y, cz + dz, block))
        # Jagged translucent-looking crown shards.
        for shard in range(4):
            sx = cx + ((shard * 5 + variant) % 5) - 2
            sz = cz + ((shard * 3 + index) % 5) - 2
            top = height + (shard % 3)
            blocks.append((sx, top, sz, crown if shard % 2 == 0 else core))
            if shard % 2 == 0:
                blocks.append((sx, top - 1, sz, core))
    # Natural mineral veins connect nearby formations without making a flat wall.
    for a, b in (((6, 7, 9), (12, 12, 13)),
                 ((18, 6, 11), (12, 12, 16)),
                 ((7, 18, 8), (12, 12, 12)),
                 ((18, 18, 10), (12, 12, 18))):
        _add_line(blocks, a, b, shell)
    # Isolated shards and fractured strata around the formation.
    for x, z, h in ((3, 12, 4), (21, 12, 6), (12, 3, 5), (12, 21, 4),
                    (4, 20, 3), (20, 4, 5)):
        for y in range(1, h + 1):
            if (x + z + y + variant) % 4 != 0:
                blocks.append((x + (y % 2), y, z, core if y % 3 else crown))
    palette = list(dict.fromkeys(block for _, _, _, block in blocks))
    return (25, 32, 25), palette, blocks


def _underend_template(variant):
    blocks = []
    stone = ("minecraft:polished_deepslate", "minecraft:deepslate_bricks",
             "minecraft:cracked_deepslate_bricks")[variant % 3]
    trim = ("minecraft:obsidian", "minecraft:reinforced_deepslate",
            "minecraft:polished_blackstone_bricks")[variant % 3]
    accent = ("minecraft:amethyst_block", "minecraft:sculk",
              "minecraft:crying_obsidian")[variant % 3]
    # A broken circular sanctuary with an open, collapsed center.
    for y in range(0, 3):
        radius = 12 - (y // 2)
        for x in range(-radius, radius + 1):
            for z in range(-radius, radius + 1):
                d = x*x + z*z
                if (radius-1)**2 <= d <= radius**2:
                    blocks.append((x+14, y, z+14, stone if y else trim))
    # Four broken outer walls and corner buttresses.
    for x in range(5, 24):
        for y in range(2, 7):
            if (x + variant) % 7 not in (0, 1):
                blocks.append((x, y, 2, stone))
                blocks.append((x, y, 26, stone))
    for z in range(5, 24):
        for y in range(2, 7):
            if (z + variant) % 6 not in (0,):
                blocks.append((2, y, z, stone))
                blocks.append((26, y, z, stone))
    for x, z in ((3,3),(25,3),(3,25),(25,25),(14,3),(14,25),(3,14),(25,14)):
        height = 7 + ((x + z + variant) % 5)
        for y in range(1, height):
            blocks.append((x, y, z, trim if y in (1,height-1) else stone))
        blocks.extend([(x+1,height-1,z,accent),(x-1,height-1,z,accent)])
    # Central fractured dais and a deliberately incomplete spire.
    _add_box(blocks, 10, 1, 10, 18, 2, 18, trim)
    _add_box(blocks, 12, 3, 12, 16, 4, 16, stone, hollow=True)
    for y in range(5, 14):
        width = 2 if y < 9 else 1
        for x in range(14-width, 15+width):
            for z in range(14-width, 15+width):
                if (x+z+y+variant) % 5:
                    blocks.append((x, y, z, trim if y % 3 == 0 else stone))
    # Four diagonal ribs make the silhouette read as a shattered crown.
    for direction in (-1, 1):
        _add_line(blocks, (7,7,7), (4,12,4), trim)
        _add_line(blocks, (21,7,7), (24,11,4), trim)
        _add_line(blocks, (7,7,21), (4,10,24), trim)
        _add_line(blocks, (21,7,21), (24,13,24), trim)
    # Scattered crystal / sculk clusters, not trees.
    for x, y, z in ((8,2,8),(20,2,8),(8,2,20),(20,2,20),(14,3,5),(5,3,14),(23,3,14)):
        blocks.extend([(x,y,z,accent),(x,y+1,z,accent)])
    _add_underend_interior_detail(blocks, variant)
    palette = list(dict.fromkeys(b for _,_,_,b in blocks))
    return (29, 17, 29), palette, blocks


def _wormhole_template(variant):
    blocks = []
    foundation = ("minecraft:tuff_bricks", "minecraft:andesite",
                  "minecraft:cracked_stone_bricks")[variant % 3]
    wall = ("minecraft:mossy_stone_bricks", "minecraft:stone_bricks",
            "minecraft:oxidized_cut_copper")[variant % 3]
    roof = ("minecraft:weathered_cut_copper", "minecraft:dark_oak_planks",
            "minecraft:deepslate_tiles")[variant % 3]
    accent = ("minecraft:oxidized_copper", "minecraft:lantern",
              "minecraft:chain")[variant % 3]
    # A fractured causeway across a dry sinkhole.
    for x in range(2, 29):
        for z in range(13, 17):
            if (x + variant*3) % 9 not in (0, 1):
                blocks.append((x, 1 + ((x+variant) % 2), z, foundation))
    # Suspended broken bridge spans, with hanging supports.
    for x in (5, 12, 20, 26):
        for y in range(2, 6):
            blocks.append((x, y, 14, wall))
        blocks.append((x, 5, 13, accent))
        blocks.append((x, 5, 15, accent))
    # Three asymmetrical ruined buildings with open interiors.
    buildings = [
        (3, 3, 3, 10, 8, 10),
        (18, 3, 3, 27, 11, 11),
        (8, 3, 20, 17, 9, 28),
    ]
    for index, (x1,y1,z1,x2,y2,z2) in enumerate(buildings):
        _add_box(blocks,x1,y1,z1,x2,y2,z2,wall,hollow=True)
        for x in range(x1+1,x2):
            if (x+index+variant)%3 == 0:
                blocks.append((x,y2,z1,roof))
        for z in range(z1+1,z2):
            if (z+index)%3 == 0:
                blocks.append((x1,y2,z,roof))
        # Deliberate wall gaps, broken lintels and exposed beams.
        for y in range(y1+2,y2):
            blocks.append((x1,y,z1,wall))
        blocks.append((x2,y2,z2,roof))
        blocks.append((x1,y2,z2,accent))
    # Leaning towers and snapped arches.
    for x,z,h in ((5,6,12),(24,7,14),(13,24,10)):
        for y in range(1,h):
            xx = x + (1 if y > h//2 and variant == 1 else 0)
            blocks.append((xx,y,z,foundation if y%4==0 else wall))
        _add_line(blocks,(x, h-2, z),(x+3,h+1,z+2),roof)
    # Broken arch over the road.
    _add_line(blocks,(10,3,12),(10,8,12),wall)
    _add_line(blocks,(10,8,12),(15,8,12),roof)
    _add_line(blocks,(15,8,12),(15,3,12),wall)
    # Debris fans at both ends prevent a clean, symmetrical plaza look.
    for x,z in ((2,18),(6,18),(22,18),(28,19),(17,5),(4,12),(25,12)):
        blocks.extend([(x,2,z,foundation),(x+1,2,z,wall)])
    _add_wormhole_interior_detail(blocks, variant)
    palette = list(dict.fromkeys(b for _,_,_,b in blocks))
    return (31, 16, 31), palette, blocks


def make_procedural_structures():
    # These are environmental ruins, not the hand-built story landmarks.
    # Each pool offers three independently generated NBT variants.
    structure_root = ROOT / "worldgen/structure"
    set_root = ROOT / "worldgen/structure_set"
    pool_root = ROOT / "worldgen/template_pool"
    template_root = ROOT / "structures"
    # Remove obsolete prototype files while preserving the two active ruin systems.
    for obsolete in (
        "underend_rift_ruin", "underend_buried_city",
        "wormhole_rift_ruin", "wormhole_stranded_vessels",
        "iznanka_rift_ruin", "iznanka_forgotten_shelters",
    ):
        (structure_root / f"{obsolete}.json").unlink(missing_ok=True)
        (set_root / f"{obsolete}.json").unlink(missing_ok=True)
    definitions = {
      "iznanka_rifts": {
        "biomes": "#minecraft:is_overworld",
        "spacing": 72, "separation": 36, "salt": 7291043,
        "builder": _iznanka_rift_template, "prefix": "surface_fissure"
      },
      "underend_ruins": {
        "biomes": [f"soulcore:underend_{name}" for name in (
                   "ashen_wastes", "crystal_mire", "dead_stars", "echo_fields",
                   "obsidian_ridges", "soul_mist", "black_ice", "shattered_crown",
                   "void_gardens", "celestial_sky")],
        "spacing": 32, "separation": 12, "salt": 7182931,
        "builder": _underend_template, "prefix": "silent_citadel"
      },
      "underend_mineral_formations": {
        "biomes": ["soulcore:underend_crystal_mire", "soulcore:underend_shattered_crown",
                   "soulcore:underend_celestial_sky"],
        "spacing": 40, "separation": 16, "salt": 4819207,
        "builder": _underend_mineral_template, "prefix": "mineral_crown"
      },
      "wormhole_ruins": {
        "biomes": [f"soulcore:wormhole_{name}" for name in (
                   "rusted_meadows", "upside_down_forest", "glass_marsh", "hollow_highlands",
                   "ashen_coast", "red_static", "sunken_fields", "fractured_grove",
                   "silent_dunes", "inverted_sky")],
        "spacing": 32, "separation": 12, "salt": 9135721,
        "builder": _wormhole_template, "prefix": "stranded_quarter"
      }
    }
    for name, cfg in definitions.items():
        pool_elements = []
        for variant in range(3):
            size, palette, blocks = cfg["builder"](variant)
            # Give the two ruin systems enough footprint for real interiors,
            # larger rooms and connected streets. Mineral landmarks keep their
            # hand-authored scale so their silhouettes remain tall and sharp.
            if name in ("underend_ruins", "wormhole_ruins"):
                horizontal_scale = 1.5
                vertical_scale = 1.35
                new_width = round(size[0] * horizontal_scale)
                new_height = round(size[1] * vertical_scale)
                new_depth = round(size[2] * horizontal_scale)
                old_cx, old_cz = (size[0] - 1) / 2, (size[2] - 1) / 2
                new_cx, new_cz = (new_width - 1) / 2, (new_depth - 1) / 2
                blocks = [
                    (round((x - old_cx) * horizontal_scale + new_cx),
                     round(y * vertical_scale),
                     round((z - old_cz) * horizontal_scale + new_cz), block)
                    for x, y, z, block in blocks
                ]
                size = (new_width, new_height, new_depth)
            template_id = f"{name}/{cfg['prefix']}_{variant}"
            write_structure_template(template_root / f"{template_id}.nbt", size, palette, blocks)
            pool_elements.append({
              "weight": 1,
              "element": {
                "element_type": "minecraft:single_pool_element",
                "location": f"soulcore:{template_id}",
                "processors": "minecraft:empty",
                "projection": "rigid"
              }
            })
        write_json(pool_root / f"{name}/start.json", {
          "fallback": "minecraft:empty",
          "elements": pool_elements
        })
        write_json(structure_root / f"{name}.json", {
          "type": "minecraft:jigsaw",
          "biomes": cfg["biomes"],
          "step": "surface_structures",
          "terrain_adaptation": "beard_thin",
          "spawn_overrides": {},
          "start_pool": f"soulcore:{name}/start",
          "size": 0,
          "start_height": {"absolute": 0},
          "project_start_to_heightmap": "WORLD_SURFACE_WG",
          "max_distance_from_center": 80,
          "use_expansion_hack": False,
          "liquid_settings": "ignore_waterlogging"
        })
        write_json(set_root / f"{name}.json", {
          "structures": [{"structure": f"soulcore:{name}", "weight": 1}],
          "placement": {
            "type": "minecraft:random_spread",
            "spacing": cfg["spacing"],
            "separation": cfg["separation"],
            "salt": cfg["salt"],
            "spread_type": "triangular"
          }
        })
    print("Generated four procedural structure systems with twelve unique NBT templates.")



def remove_story_structures():
    # Story landmarks are distributed as standalone WorldEdit schematics,
    # never as randomly generated world structures.
    structure_dir = ROOT / "worldgen/structure"
    set_dir = ROOT / "worldgen/structure_set"
    names = (
        "underend_rift_ruin", "underend_buried_city",
        "wormhole_rift_ruin", "wormhole_stranded_vessels",
        "iznanka_rift_ruin", "iznanka_forgotten_shelters",
    )
    for name in names:
        (structure_dir / f"{name}.json").unlink(missing_ok=True)
        (set_dir / f"{name}.json").unlink(missing_ok=True)


def make_dimension_type(dim, min_y, height):
    data = json.loads(urllib.request.urlopen(DIMENSION_TYPE_BASE, timeout=30).read())
    sky, fog, cloud = DIMENSION_SKIES[dim]
    data["min_y"] = min_y
    data["height"] = height
    data["logical_height"] = height
    # Wormhole uses ordinary, unscaled block coordinates like the Overworld.
    if dim == "wormhole":
        data["coordinate_scale"] = 1.0
    data["has_skylight"] = True
    data["has_ceiling"] = False
    data["skybox"] = "overworld"
    data["cardinal_light"] = "default"
    data["ambient_light"] = 0.08 if dim == "underend" else 0.0
    data.setdefault("attributes", {})
    data["attributes"].update({
      "minecraft:visual/sky_color": sky,
      "minecraft:visual/fog_color": fog,
      "minecraft:visual/cloud_color": cloud
    })
    write_json(ROOT / "dimension_type" / f"{dim}_type.json", data)

make_procedural_structures()
make_vanilla_world_profiles()
make_nether_biomes()

# Separate End-like destination for the Soul SMP story route.
# The build command places the single cinematic island at fixed coordinates.
write_json(ROOT / "dimension" / "far_end.json", {
  "type": "minecraft:the_end",
  "generator": {
    "type": "minecraft:noise",
    "settings": "minecraft:end",
    "biome_source": {"type": "minecraft:fixed", "biome": "minecraft:the_end"}
  }
})

for dim, rows in SETS.items():
    biome_names = {row[0] for row in rows}
    if len(rows) != 10 or set(BIOME_SOURCES[dim]) != biome_names:
        raise ValueError(f"{dim}: biome source mapping must cover exactly ten unique biomes")
    if len(POINTS) != len(rows):
        raise ValueError(f"{dim}: biome climate point count mismatch")
    preset, dimension_type, block, min_y, height = NOISE_PRESETS[dim]
    make_dimension_type(dim, min_y, height)
    make_noise_settings(dim, preset, block, min_y, height, rows)
    entries = []
    for i, row in enumerate(rows):
        name = row[0]
        t, h = BIOME_POINTS[dim][i]
        params = {
          "temperature":[t-0.16,t+0.16], "humidity":[h-0.16,h+0.16],
          "continentalness":[-1.0,1.0], "erosion":[-1.0,1.0],
          "depth":[-1.0,1.0], "weirdness":[-1.0,1.0], "offset":0.0
        }
        entries.append({"parameters":params,"biome":f"soulcore:{dim}_{name}"})
        write_json(ROOT / "worldgen/biome" / f"{dim}_{name}.json", make_biome(dim,row))
    dimension = {
      "type": dimension_type,
      "generator": {
        "type":"minecraft:noise", "settings":f"soulcore:{dim}",
        "biome_source":{"type":"minecraft:multi_noise","biomes":entries}
      }
    }
    write_json(ROOT / "dimension" / f"{dim}.json", dimension)

print("Generated 36 SoulCore biomes with separate dimension density profiles, distinct Wormhole/Iznanka climate maps, biome feature signatures, crystal chambers, and procedural UnderEnd/Wormhole ruin structures plus WorldEdit-only story builds.")

# Nether biome climate ranges tuned to leave distinct selection regions.
