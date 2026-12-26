"""Build server/data/spawns.json of the 0.5.0 Closed Beta from the 0.7.2 project's npcgen (spawns.json).

The 0.7.2 project placed NPCs and monsters with the positions of the 1.2.6 server's npcgen.data. Here those
positions are reused with the 0.5.0 data only, under these rules:
  * a spawn is kept only when its template id exists in the 0.5.0 elements.data as the same kind (NPC or
    monster) and its 3D model is in the 0.5.0 models.pck/litmodels.pck; name, level and model are the 0.5.0
    ones (nothing of the 0.7.2 or 1.2.6 templates is copied, not even the Portuguese reference names);
  * the minimap tile under the spawn (surfaces\\maps\\RRC.dds, 11 x 8 tiles of 1024 m) must be part of the 0.5.0
    world: drawn in the 0.5.0 client (at least half of the tile, and the pixel under the spawn) and drawn in
    the 0.7.2 client too, so that the place exists in both versions; spawns on tiles drawn only in 0.7.2
    (places missing in 0.5.0) are dropped;
  * tile 045 (祖龙城 / Archosaur and its outskirts) is excluded: the place is completely different in 0.5.0;
  * the height keeps the spawn's distance to the ground (flying monsters stay in the air), measured on the
    0.7.2 terrain and applied to the 0.5.0 terrain.

usage: python tools/import_spawns_072.py [path of the 0.7.2 project]   (default: ../Perfect-World-0.7.2-BETA)
"""
import collections, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'server'))
sys.path.insert(0, HERE)
from pwserver.gamedata import GameData
from pwserver.terrain import Terrain
from pck import Pck

EXCLUDED_TILES = {'045'}
TILE = 1024.0
W, L = 8192.0, 11264.0          # world size (8 x 11 tiles), centred on the origin


class Tiles:
    """Minimap tiles of one client, read straight from surfaces.pck (DXT1, 1024 x 1024)."""
    def __init__(self, element_dir):
        self.pck = Pck(os.path.join(element_dir, 'surfaces.pck'))
        self.entries = {e.path.lower(): e for e in self.pck.entries}
        self.cache = {}

    def data(self, name):
        if name not in self.cache:
            e = self.entries.get('surfaces\\maps\\%s.dds' % name)
            self.cache[name] = self.pck.read(e) if e else None
        return self.cache[name]

    def pixel(self, name, x, y):
        d = self.data(name)
        if d is None:
            return None
        w = struct.unpack_from('<I', d, 16)[0]
        o = 128 + ((y // 4) * (w // 4) + x // 4) * 8
        c0, c1, bits = struct.unpack_from('<HHI', d, o)
        rgb = lambda c: ((c >> 11 & 31) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31)
        a, b = rgb(c0), rgb(c1)
        i = bits >> (2 * ((y % 4) * 4 + x % 4)) & 3
        if i == 0: return a
        if i == 1: return b
        if c0 > c1:
            return tuple((2 * p + q) // 3 for p, q in zip(a, b)) if i == 2 else tuple((p + 2 * q) // 3 for p, q in zip(a, b))
        return tuple((p + q) // 2 for p, q in zip(a, b)) if i == 2 else (0, 0, 0)

    def drawn(self, name, x, y):
        p = self.pixel(name, x, y)
        return p is not None and not (max(p) < 60 and abs(p[0] - p[1]) < 14)

    def drawn_fraction(self, name, step=32):
        pts = [(x, y) for y in range(step // 2, 1024, step) for x in range(step // 2, 1024, step)]
        return sum(self.drawn(name, x, y) for x, y in pts) / len(pts)


def tile_of(x, z):
    fx, fz = x + W / 2, L / 2 - z
    if not (0 <= fx < W and 0 <= fz < L):
        return None, 0, 0
    c, r = int(fx // TILE), int(fz // TILE)
    return '%02d%d' % (r, c), int(fx - c * TILE), int(fz - r * TILE)


def model_files(element_dir):
    files = set()
    for name in ('models', 'litmodels'):
        fn = os.path.join(element_dir, name + '.pck')
        if os.path.exists(fn):
            files |= {e.path.lower() for e in Pck(fn).entries}
    return files


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    p072 = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '..', 'Perfect-World-0.7.2-BETA'))
    el5 = os.path.join(ROOT, 'pw-2005', 'element')
    el7 = os.path.join(p072, 'pw-2005', 'element')
    src = json.load(open(os.path.join(p072, 'server', 'data', 'spawns.json'), encoding='utf-8'))
    gd = GameData(os.path.join(el5, 'data', 'elements.data'))
    ter5, ter7 = Terrain(os.path.join(el5, 'maps', 'world')), Terrain(os.path.join(el7, 'maps', 'world'))
    t5, t7 = Tiles(el5), Tiles(el7)
    files = model_files(el5)
    names = ['%02d%d' % (r, c) for r in range(11) for c in range(8)]
    present = {n for n in names if t5.drawn_fraction(n) >= 0.5 and t7.drawn_fraction(n) >= 0.5} - EXCLUDED_TILES
    print('blocos aceitos (%d): %s' % (len(present), ' '.join(sorted(present))))
    out, why = [], collections.Counter()
    for s in src:
        kind, tid = s['kind'], s['tid']
        templ = gd.monsters.get(tid) if kind == 'monster' else gd.npcs.get(tid)
        if templ is None:
            why[kind, 'id nao existe na 0.5.0'] += 1; continue
        if not gd.has_model(kind, tid, files):
            why[kind, 'modelo nao existe na 0.5.0'] += 1; continue
        name, px, py = tile_of(s['x'], s['z'])
        if name in EXCLUDED_TILES:
            why[kind, 'bloco 045 (祖龙城)'] += 1; continue
        if name not in present:
            why[kind, 'local ausente na 0.5.0'] += 1; continue
        if not t5.drawn(name, px, py):
            why[kind, 'ponto fora da area desenhada'] += 1; continue
        h5, h7 = ter5.height(s['x'], s['z']), ter7.height(s['x'], s['z'])
        if h5 is None:
            why[kind, 'sem terreno na 0.5.0'] += 1; continue
        y = h5 + max(0.0, s['y'] - h7) if h7 is not None else max(s['y'], h5)
        e = {'kind': kind, 'tid': tid, 'name': templ.name, 'x': s['x'], 'y': round(y, 2), 'z': s['z'], 'dir': s['dir']}
        if kind == 'monster':
            e['level'] = templ.level
            if s.get('aggr'):
                e['aggr'] = s['aggr']
        out.append(e)
        why[kind, 'aceito'] += 1
    for (kind, r), n in sorted(why.items()):
        print('  %-8s %-30s %6d' % (kind, r, n))
    dst = os.path.join(ROOT, 'server', 'data', 'spawns.json')
    json.dump(out, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('%d spawns (%d NPCs, %d monstros) -> %s' % (len(out), sum(e['kind'] == 'npc' for e in out),
                                                  sum(e['kind'] == 'monster' for e in out), dst))


if __name__ == '__main__':
    main()
