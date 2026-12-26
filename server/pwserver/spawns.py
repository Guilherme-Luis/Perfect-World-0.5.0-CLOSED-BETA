"""Named teleport targets (`!ir <id>`, `!locais`) from the client's maps/world/world_targets.txt.

[0.7.2] reader of the 0.7.2 project. [0.5.0] the Closed Beta client has no world_targets.txt, so World only
calls it when the file exists; NPC and monster placements come from data/spawns.json
(tools/import_spawns_072.py), nothing is generated here.
"""
import os, re


def load_towns(map_dir):
    txt = open(os.path.join(map_dir, 'world_targets.txt'), 'rb').read().decode('utf-16')
    towns = []
    for m in re.finditer(r'(\d+)\t(\S+)\t"([-\d.]+)[,，]([-\d.]+)[,，]([-\d.]+)"', txt):
        towns.append({'id': int(m[1]), 'name': m[2], 'x': float(m[3]), 'y': float(m[4]), 'z': float(m[5])})
    return towns
