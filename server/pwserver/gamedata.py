"""Read the 0.5.0 Closed Beta client's data/elements.data (June 2005).

The list layout (record size of every list, in file order) was recovered from the client's loader
(0x514b70: per list fread(count, 4) + fread(record, size) inline for lists 0-30, then one reader function per
list) with tools/re (see tools/re/elements_layout.json). It has 81 lists and parses the file to its last byte:
lists 0-57 fixed size, list 58 the NPC talk scripts (variable size, same format as 0.7.2), lists 59-80 fixed size.
The lists are in the same order as in the 0.7.2 public beta (3 weapons, 6 armor, 9 decorations, 12 medicine,
38 monsters, 57 NPCs...), but most records are smaller, so the field offsets of the 0.7.2 reader do not apply.

What is read here, checked against the file:
  - every item list: id, name, pile limit (the 0.7.2 rules: name at +4 or +12, pile at record end - 12)
  - monsters (MONSTER_ESSENCE, list 38) and NPCs (NPC_ESSENCE, list 57), see the offsets below
  - weapons, armor, decorations (lists 3, 6, 9), their sub types and addon lists; medicine; prices
Not read yet (fields not mapped for 0.5.0): flying swords and wings, teleports, mines.
"""
import struct
from dataclasses import dataclass

LIST_SIZES = [84, 68, 356, 1220, 68, 72, 1004, 68, 72, 1104, 68, 68, 364, 68, 68, 364, 68, 360, 68, 364,
              68, 344, 492, 484, 344, 344, 344, 340, 208, 884, 68, 888, 68, 340, 68, 424, 84, 196, 1596, 72,
              1224, 72, 72, 200, 200, 196, 196, 644, 200, 72, 588, 328, 72, 68, 1224, 72, 68, 804]
TALK_LIST = 58
TAIL_SIZES = [472, 344, 196, 336, 464, 336, 208, 204, 68, 68, 356, 196, 144, 548, 456, 404, 340, 336, 668,
              68, 360, 72]
MONSTER_LIST, NPC_LIST = 38, 57
SKILL_SERVICE_LIST = 48
LEVEL_EXP_LIST = 77         # PLAYER_LEVELEXP_CONFIG: id, name, int exp[150]
EQUIP_LISTS = (3, 6, 9)
# items whose instance bytes are not mapped for 0.5.0 yet (flying swords and wings): the server does not
# create them (the client crashes reading an equipment without valid bytes, CECIvtrEquip 0x451260)
CONTENT_LISTS = (22, 23)
ITEM_LISTS = (3, 6, 9, 12, 15, 17, 19, 21, 22, 23, 24, 26, 27, 28, 29, 31, 33, 35)


@dataclass
class MonsterTempl:
    id: int
    name: str
    level: int
    hp: int
    defense: int
    exp: int
    sp: int
    attack: int
    dmg_low: int
    dmg_high: int
    attack_range: float
    walk_speed: float
    run_speed: float
    model: str = ''
    aggressive: int = 0
    attack_interval: float = 2.0
    money_avg: int = 0
    money_var: int = 0
    drop_counts: tuple = (1.0, 0.0, 0.0, 0.0)      # probability of dropping 0..3 items
    drops: tuple = ()                               # ((item id, weight), ...)
    # AI (names/semantics from the 1.2.6 server's MONSTER_ESSENCE / aggro_param; values are the 0.5.0 ones)
    strategy: int = 0               # id_strategy (0 melee, 3 caster, 5 passive...)
    sight_range: float = 8.0        # aggressive monsters notice players this close
    aggro_range: float = 50.0       # target ignored beyond this distance ("ignore range")
    aggro_time: float = 15.0        # seconds without being hit before the monster forgets its target
    faction: int = 0
    monster_faction: int = 0
    ask_help: int = 0               # monster factions called for help when attacked
    can_help: int = 0
    patrol_mode: int = 0
    stand_mode: int = 0
    skill: int = 0                  # id_skill / skill_level: the monster's spell
    skill_level: int = 0
    mdmg_low: int = 0
    mdmg_high: int = 0
    armor: int = 0                  # evasion (1.2.6 name: armor)
    magic_defences: tuple = (0, 0, 0, 0, 0)     # metal, wood, water, fire, earth
    habitat: int = 0                # where it lives: 0 ground, 1 water, 2 air (MONSTER_ESSENCE +0x338 in 0.5.0)


@dataclass
class ItemTempl:
    id: int
    list: int
    name: str
    pile: int
    level: int = 0
    medicine: tuple = ()
    price: int = 0
    shop_price: int = 0


@dataclass
class NpcTempl:
    id: int
    name: str
    model: str = ''
    src_monster: int = 0
    transmit: int = 0


def _path(b):
    return b.split(b'\0', 1)[0].decode('gbk', 'replace').strip().lower()


def _name(b):
    return b.decode('utf-16-le', 'ignore').split('\0')[0].replace('\u3000', ' ')


class GameData:
    def __init__(self, path):
        d = open(path, 'rb').read()
        p = 0
        offsets = []
        for size in LIST_SIZES:
            cnt = struct.unpack_from('<I', d, p)[0]
            offsets.append((p + 4, cnt))
            p += 4 + cnt * size
        self.monsters = {}
        off, cnt = offsets[MONSTER_LIST]
        # MONSTER_ESSENCE, 1596 bytes: the 0.7.2 record (1608 bytes) without three fields. Offsets found by
        # matching the 861 monsters both versions share (equal values where they did not change, rank
        # correlation where they were rebalanced): name/factions/model same place; strategy, level -4; life,
        # defence, magic defences -8; from exp on -12 (the 32 drop pairs end exactly at byte 1596). +0x338 is where the
        # monster lives (0 ground, 1 water, 2 air): it splits the 862 templates into 671 / 76 / 115 and matches every
        # known flyer (飞天化蛇, 翼龙, 铁隼...) and swimmer (旋龟 turtles, 鲨 sharks, 水精...).
        sz = LIST_SIZES[MONSTER_LIST]
        for k in range(cnt):
            r = d[off + k * sz: off + (k + 1) * sz]
            mid = struct.unpack_from('<I', r, 0)[0]
            g = lambda o: struct.unpack_from('<i', r, o)[0]
            f = lambda o: struct.unpack_from('<f', r, o)[0]
            self.monsters[mid] = MonsterTempl(
                mid, _name(r[8:72]), g(0x298), g(0x29c), g(0x2a0), g(0x2b8), g(0x2bc), g(0x2d0),
                g(0x2d8), g(0x2dc), f(0x308), f(0x344), f(0x348), _path(r[0x90:0x210]), g(0x324),
                min(5.0, max(1.0, f(0x30c))), g(0x2c0), g(0x2c4), struct.unpack_from('<4f', r, 0x52c),
                tuple(x for x in (struct.unpack_from('<If', r, 0x53c + 8 * i) for i in range(32)) if x[0] and x[1] > 0),
                strategy=g(0x294), sight_range=float(g(0x2cc)) or 8.0, aggro_range=f(0x330) or 50.0,
                aggro_time=f(0x334) or 15.0, faction=g(0x88) & 0xffffffff, monster_faction=g(0x8c) & 0xffffffff,
                ask_help=g(0x328) & 0xffffffff, can_help=g(0x32c) & 0xffffffff, patrol_mode=g(0x33c),
                stand_mode=g(0x340), skill=g(0x318), skill_level=g(0x31c), mdmg_low=g(0x310), mdmg_high=g(0x314),
                armor=g(0x2d4), magic_defences=struct.unpack_from('<5i', r, 0x2a4), habitat=g(0x338))
        self.npcs = {}
        off, cnt = offsets[NPC_LIST]
        # NPC_ESSENCE, 804 bytes: name, source monster (+0x4c) and model (+0x50) as in 0.7.2; the service ids
        # sit 4 bytes earlier than in 0.7.2 (teleport service +0x304)
        for k in range(cnt):
            r = d[off + k * LIST_SIZES[NPC_LIST]:]
            nid = struct.unpack_from('<I', r, 0)[0]
            self.npcs[nid] = NpcTempl(nid, _name(r[4:68]), _path(r[0x50:0xd0]), struct.unpack_from('<i', r, 0x4c)[0],
                                      struct.unpack_from('<i', r, 0x304)[0])
        # [0.5.0] NPC skill-teaching services (list 48, 200 bytes: id, name, u32 skills[32]); the class masters
        # point to them from NPC_ESSENCE +0x2fc: 武侠技能 2252 / 武侠宗师 2809, 法师 2253 / 2810, 妖兽 2254 / 2811,
        # 羽灵 2255 / 2812 (no 羽芒 list in 0.5.0)
        self.skill_services = {}
        off, cnt = offsets[SKILL_SERVICE_LIST]
        for k in range(cnt):
            r = d[off + k * LIST_SIZES[SKILL_SERVICE_LIST]:]
            self.skill_services[struct.unpack_from('<I', r, 0)[0]] = [x for x in struct.unpack_from('<32I', r, 68) if x]
        self.items = {}
        cjk = lambda s: sum('\u4e00' <= c <= '\u9fff' for c in s)
        for li in ITEM_LISTS:
            off, cnt = offsets[li]
            sz = LIST_SIZES[li]
            for k in range(cnt):
                r = d[off + k * sz: off + (k + 1) * sz]
                iid = struct.unpack_from('<I', r, 0)[0]
                n4, n12 = _name(r[4:68]), _name(r[12:76])
                it = ItemTempl(iid, li, n12 if cjk(n12) > cjk(n4) else n4,
                               max(1, struct.unpack_from('<i', r, sz - 12)[0]))
                # one price per item in 0.5.0, right before the pile limit (0.7.2 has price + shop price);
                # equipment keeps it elsewhere (read below). It is the shop price; the client shows a quarter
                # of it as the selling price (钢刀: 300 in the record, 价格 75 in the item tooltip).
                price = struct.unpack_from('<i', r, sz - 16)[0]
                if 0 <= price < 100000000 and li not in EQUIP_LISTS:
                    it.shop_price, it.price = price, price // 4
                if li == 12:            # MEDICINE_ESSENCE: hp total, hp seconds, mp total, mp seconds
                    v = struct.unpack_from('<4i', r, 0x14c)
                    it.medicine = (0,) + v      # (cooldown ms: not in the 0.5.0 record, so none)
                self.items[iid] = it
        # EQUIPMENT_ADDON (list 0), weapon / armor / decoration sub types (lists 2, 5, 8): same layout as 0.7.2
        self.addon_table = {}
        off, cnt = offsets[0]
        for k in range(cnt):
            r = d[off + k * 84: off + (k + 1) * 84]
            self.addon_table[struct.unpack_from('<I', r, 0)[0]] = struct.unpack_from('<4i', r, 68)
        def addon_lists(r, num_at, list_at):
            return {'addon_num': struct.unpack_from('<4f', r, num_at),
                    'addons': [struct.unpack_from('<If', r, list_at + 8 * i) for i in range(32)]}
        self.weapon_subs = {}
        off, cnt = offsets[2]
        for k in range(cnt):
            r = d[off + k * 356: off + (k + 1) * 356]
            self.weapon_subs[struct.unpack_from('<I', r, 0)[0]] = {
                'speed_probs': struct.unpack_from('<5f', r, 324), 'attack_speed': struct.unpack_from('<f', r, 344)[0],
                'short_range': struct.unpack_from('<f', r, 348)[0]}
        sub_mask = lambda li: {struct.unpack_from('<I', d, offsets[li][0] + k * 72)[0]:
                               struct.unpack_from('<I', d, offsets[li][0] + k * 72 + 68)[0] for k in range(offsets[li][1])}
        self.armor_subs, self.decoration_subs = sub_mask(5), sub_mask(8)
        # WEAPON_ESSENCE (list 3, 1220 bytes). Found with the client (CECIvtrWeapon default info 0x453ae0 reads
        # req level +0x258, strength +0x250, agility +0x254, durability +0x280) and by comparing records with
        # 0.7.2 (same damage values, other offsets). 0.5.0 has no class mask, energy/vitality requirement or
        # separate drop durability.
        self.weapons = {}
        off, cnt = offsets[3]
        for k in range(cnt):
            r = d[off + k * 1220: off + (k + 1) * 1220]
            g = lambda o: struct.unpack_from('<i', r, o)[0]
            f = lambda o: struct.unpack_from('<f', r, o)[0]
            wid = g(0)
            self.weapons[wid] = {
                'major': g(4), 'sub': g(8), 'require_projectile': g(76),
                'req_str': g(0x250), 'req_agi': g(0x254), 'req_eng': 0, 'req_vit': 0, 'class_mask': 0xff,
                'req_level': g(0x258), 'level': g(0x25c),
                'damage_low': g(0x260), 'damage_high_min': g(0x264), 'damage_high_max': g(0x268),
                'magic_low': g(0x26c), 'magic_high_min': g(0x270), 'magic_high_max': g(0x274),
                'attack_range': f(0x278), 'short_range_mode': g(0x27c),
                'dur_min': g(0x280), 'dur_max': g(0x284), 'dur_drop_min': g(0x280), 'dur_drop_max': g(0x284),
                'sockets': struct.unpack_from('<3f', r, 0x28c), 'fixed_props': 0, **addon_lists(r, 0x298, 0x2a8)}
            if wid in self.items:
                self.items[wid].shop_price, self.items[wid].price = g(0x288), g(0x288) // 4
        # ARMOR_ESSENCE (list 6, 1004 bytes): client default info 0x44db20 reads req level +0x154, strength
        # +0x150, durability +0x1a0; defence, 5 resistances, mp / hp / armor enhance follow as in 0.7.2.
        self.armors = {}
        off, cnt = offsets[6]
        for k in range(cnt):
            r = d[off + k * 1004: off + (k + 1) * 1004]
            g = lambda o: struct.unpack_from('<i', r, o)[0]
            aid = g(0)
            self.armors[aid] = {
                'major': g(4), 'sub': g(8), 'level': g(0x14c), 'req_str': g(0x150), 'req_agi': 0, 'req_eng': 0,
                'req_vit': 0, 'class_mask': 0xff, 'req_level': g(0x154),
                'defence': (g(0x158), g(0x15c)), 'magic_defences': [(g(0x160 + 8 * i), g(0x164 + 8 * i)) for i in range(5)],
                'mp_enhance': (g(0x188), g(0x18c)), 'hp_enhance': (g(0x190), g(0x194)), 'armor_enhance': (g(0x198), g(0x19c)),
                'dur_min': g(0x1a0), 'dur_max': g(0x1a4), 'dur_drop_min': g(0x1a0), 'dur_drop_max': g(0x1a4),
                'equip_mask': self.armor_subs.get(g(8), 0), 'sockets': struct.unpack_from('<5f', r, 0x1ac),
                'fixed_props': 0, **addon_lists(r, 0x1c0, 0x1d0)}
            if aid in self.items:
                self.items[aid].shop_price, self.items[aid].price = g(0x1a8), g(0x1a8) // 4
        # DECORATION_ESSENCE (list 9, 1104 bytes): client default info 0x450050 reads req level +0x1cc and
        # durability +0x218 (no strength / agility requirement); damage, magic, defence, 5 resistances, armor.
        self.decorations = {}
        off, cnt = offsets[9]
        for k in range(cnt):
            r = d[off + k * 1104: off + (k + 1) * 1104]
            g = lambda o: struct.unpack_from('<i', r, o)[0]
            did = g(0)
            self.decorations[did] = {
                'major': g(4), 'sub': g(8), 'level': 0, 'req_str': 0, 'req_agi': 0, 'req_eng': 0, 'req_vit': 0,
                'class_mask': 0xff, 'req_level': g(0x1cc),
                'damage': (g(0x1d0), g(0x1d4)), 'magic': (g(0x1d8), g(0x1dc)), 'defence': (g(0x1e0), g(0x1e4)),
                'magic_defences': [(g(0x1e8 + 8 * i), g(0x1ec + 8 * i)) for i in range(5)],
                'armor_enhance': (g(0x210), g(0x214)), 'dur_min': g(0x218), 'dur_max': g(0x21c),
                'dur_drop_min': g(0x218), 'dur_drop_max': g(0x21c),
                'equip_mask': self.decoration_subs.get(g(8), 0), 'fixed_props': 0, **addon_lists(r, 0x224, 0x234)}
            if did in self.items:
                self.items[did].shop_price, self.items[did].price = g(0x220), g(0x220) // 4
        # the talk scripts and the 22 lists after them: walked to check the layout (and to find list 77)
        q = p + 4
        for _ in range(struct.unpack_from('<I', d, p)[0]):
            q += 4 + 0x80
            nw = struct.unpack_from('<i', d, q)[0]; q += 4
            for _w in range(nw):
                q += 8
                tl = struct.unpack_from('<i', d, q)[0]; q += 4 + tl * 2
                no = struct.unpack_from('<i', d, q)[0]; q += 4 + no * 0x88
        self.level_exp = []
        for k, sz in enumerate(TAIL_SIZES):
            cnt = struct.unpack_from('<I', d, q)[0]
            if TALK_LIST + 1 + k == LEVEL_EXP_LIST and cnt:
                # [0.5.0] experience from level n to n+1 (PLAYER_LEVELEXP_CONFIG: id, name, int exp[150] at +0x44):
                # 500 * n^2 (500, 2000, 4500 ... 11250000), 150 levels.  (1.2.6 has another table: 55, 220, 495 ...)
                self.level_exp = list(struct.unpack_from('<150i', d, q + 4 + 0x44))
            q += 4 + cnt * sz
        if q != len(d):
            raise ValueError('elements.data: layout da 0.5.0 nao bate (%d de %d bytes)' % (q, len(d)))
        # not mapped for 0.5.0 yet: flying swords / wings (their item bytes differ), teleports (0.5.0 has no
        # world_targets.txt), gathering points
        self.flyswords, self.wings = {}, {}
        self.transmit, self.mines = {}, {}

    def has_model(self, kind, tid, files):
        if kind == 'monster':
            m = self.monsters.get(tid)
            return bool(m and m.model in files)
        n = self.npcs.get(tid)
        if not n:
            return False
        if n.model:
            return n.model in files
        return self.has_model('monster', n.src_monster, files)
