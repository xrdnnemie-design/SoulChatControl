#!/usr/bin/env python3
import json
from pathlib import Path
root=Path("src/main/resources/data/soulcore")
sets={
 "underend":("minecraft:the_end","minecraft:end",[
 ("ashen_wastes",0x554C62,0x21182E,0x30263E),("violet_glass",0x8B55B8,0x30184A,0x512A70),
 ("dead_stars",0xC2B8D8,0x17152C,0x24213E),("echo_fields",0x6B7E9A,0x202B45,0x354A67),
 ("obsidian_ridges",0x37334B,0x101018,0x24202D),("soul_mist",0x9A78A8,0x32233F,0x5D3C70),
 ("black_ice",0x7188A6,0x18283D,0x304A64),("shattered_crown",0xA48BC2,0x292039,0x49345F),
 ("void_gardens",0x5F9B8B,0x172D2B,0x28514A)]),
 "wormhole":("minecraft:overworld","minecraft:overworld",[
 ("rusted_meadows",0x9B7651,0x5A3828,0x8A5C3D),("upside_down_forest",0x587C78,0x203D45,0x35646A),
 ("glass_marsh",0x7EA6A0,0x294D55,0x4D7B80),("hollow_highlands",0x82758D,0x40344B,0x67546F),
 ("ashen_coast",0xA18E7B,0x4C4644,0x74675E),("red_static",0xA35E57,0x572B32,0x8A4148),
 ("sunken_fields",0x668A83,0x233E42,0x3B6663),("fractured_grove",0x78966B,0x2C4A34,0x4E7548),
 ("silent_dunes",0xB29B70,0x615039,0x947A50)]),
 "iznanka":("minecraft:overworld","minecraft:overworld",[
 ("mirror_pines",0x658D8A,0x1D3D45,0x315B60),("pale_bloom",0xB5A2B8,0x59465E,0x8B708F),
 ("night_bog",0x526C68,0x172B2A,0x2C4843),("hanging_vales",0x8A8BB0,0x30324F,0x555A7D),
 ("bonewood",0xA59A7F,0x4A4437,0x756B56),("blue_embers",0x6388B4,0x1C3555,0x365D83),
 ("muted_orchard",0x8B9B72,0x39452F,0x62744B),("withered_sea",0x657D8C,0x243746,0x3C5A6D),
 ("far_echoes",0x9C83A8,0x392C4A,0x684D78)])
}
def ranges(i):
 t=[-0.8,-0.4,0.0,0.4,0.8][i%5]
 h=[-0.8,-0.3,0.2,0.7][i%4]
 c=[-1.0,-0.5,0.0,0.5,1.0][(i*2)%5]
 e=[-0.7,-0.2,0.3,0.8][(i*3)%4]
 w=[-0.9,-0.45,0.0,0.45,0.9][(i*3)%5]
 return {"temperature":[t-0.18,t+0.18],"humidity":[h-0.22,h+0.22],"continentalness":[c-0.25,c+0.25],"erosion":[e-0.22,e+0.22],"depth":[0.0,0.0],"weirdness":[w-0.2,w+0.2]}
for dim,(dtype,noise,biomes) in sets.items():
 entries=[]
 for i,(name,grass,water,sky) in enumerate(biomes):
  ident=f"soulcore:{dim}_{name}"
  entries.append({"parameters":ranges(i),"biome":ident})
  b={"has_precipitation":False,"temperature":0.5,"downfall":0.0,
     "effects":{"fog_color":sky,"water_color":water,"water_fog_color":water,
       "sky_color":sky,"grass_color":grass,"foliage_color":grass,
       "mood_sound":{"sound":"minecraft:ambient.cave","tick_delay":6000,"block_search_extent":8,"offset":2.0}},
     "carvers":{"air":[],"liquid":[]},"features":[[] for _ in range(11)],
     "spawners":{},"spawn_costs":{}}
  p=root/"worldgen/biome"/f"{dim}_{name}.json"; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(b,indent=2)+"\n")
 d={"type":dtype,"generator":{"type":"minecraft:noise","settings":noise,
    "biome_source":{"type":"minecraft:multi_noise","biomes":entries}}}
 p=root/"dimension"/f"{dim}.json"; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(d,indent=2)+"\n")
print("Generated 27 custom biomes and 3 multi-noise dimensions.")
