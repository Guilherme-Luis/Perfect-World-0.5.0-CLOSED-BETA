"""Reader for the 0.5.0 client's data/tasks.data (quest templates, file version 27).

The file is a dump of the client's ATaskTempl objects.  Layout recovered from the 0.5.0 loader
(ATaskTempl::Load 0x523010 -> fixed data + variable parts 0x5218a0, award 0x522320, candidates 0x522280,
texts 0x5234b0 / 0x5235b0, talk windows 0x522d00) and checked against every quest in the file (each of the
329 top-level quests ends exactly where the next one starts).  Field names follow the 0.7.2 reader / the 1.2.6
libtask (ATaskTemplFixedData); their offsets were placed by matching the 598 quests both versions share.

  header : u32 magic 0x93858361, u32 version (27), u32 count, u32 offsets[count] (top-level quests)
  quest  : fixed data (449 bytes: no signature, one wanted monster inline) + variable parts: timetable
           (2 x 8 bytes each), premise items, given items, team members (if teamwork), wanted items,
           success/failure awards (field by field), ratio-scaled and item-scaled awards; description strings,
           5 talk procs, u32 sub-quest count, sub-quests (same layout, recursive)
"""
import struct
from dataclasses import dataclass, field

MAGIC, VERSION = 0x93858361, 27
FIXED_SIZE = 449

# (offset, name, format) of the fixed block, 0.5.0 layout
FIXED = [
    (0, 'id', 'I'), (64, 'time_limit', 'I'), (68, 'timetable', 'I'),
    (80, 'choose_one', 'B'), (81, 'rand_one', 'B'), (82, 'exe_child_in_order', 'B'), (83, 'parent_also_fail', 'B'),
    (84, 'parent_also_succ', 'B'), (85, 'can_give_up', 'B'), (86, 'can_redo', 'B'),
    (87, 'can_redo_after_failure', 'B'), (88, 'clear_as_give_up', 'B'), (89, 'need_record', 'B'),
    (90, 'fail_as_player_die', 'B'), (91, 'max_receiver', 'I'), (95, 'delv_in_zone', 'B'), (96, 'delv_min', '3f'),
    (108, 'delv_max', '3f'), (120, 'auto_deliver', 'B'), (121, 'death_trig', 'B'), (122, 'clear_acquired', 'B'),
    (123, 'suitable_level', 'I'), (127, 'show_prompt', 'B'), (128, 'key_task', 'B'), (129, 'lev_min', 'I'),
    (133, 'lev_max', 'I'), (137, 'show_by_lev', 'B'), (138, 'prem_items_n', 'I'), (146, 'show_by_items', 'B'),
    (147, 'given_items_n', 'I'), (151, 'given_cmn_n', 'I'), (155, 'given_tsk_n', 'I'), (163, 'deposit', 'I'),
    (167, 'show_by_deposit', 'B'), (168, 'reputation', 'i'), (172, 'show_by_repu', 'B'), (173, 'prem_task_n', 'I'),
    (177, 'prem_tasks', '5I'), (197, 'prem_task_counts', '5I'), (217, 'show_by_pre_task', 'B'), (218, 'period', 'I'),
    (222, 'show_by_period', 'B'), (223, 'faction', 'I'), (227, 'show_by_faction', 'B'), (228, 'gender', 'I'),
    (232, 'show_by_gender', 'B'), (233, 'occupations_n', 'I'), (237, 'occupations', '8I'), (269, 'show_by_occup', 'B'),
    (270, 'spouse', 'B'), (271, 'show_by_spouse', 'B'), (284, 'teamwork', 'B'), (311, 'team_mems_n', 'I'),
    (319, 'show_by_team', 'B'), (320, 'method', 'I'), (324, 'finish_type', 'I'),
    (328, 'monster', 'I'), (332, 'monster_count', 'I'), (336, 'drop_item', 'I'), (340, 'drop_count', 'I'),
    (344, 'drop_common', 'B'), (345, 'drop_prob', 'f'), (349, 'items_wanted_n', 'I'), (357, 'gold_wanted', 'I'),
    (373, 'reach_min', '3f'), (385, 'reach_max', '3f'), (397, 'wait_time', 'I'), (401, 'award_type_s', 'I'),
    (405, 'award_type_f', 'I'), (433, 'parent', 'I'), (437, 'prev_sibling', 'I'), (441, 'next_sibling', 'I'),
    (445, 'first_child', 'I'),
]
# ATaskTempl method (enumMethod) and finish type values, from the 1.2.6 libtask
METHOD_NONE, METHOD_KILL_MONSTER, METHOD_COLLECT_ITEMS, METHOD_TALK_TO_NPC, METHOD_REACH_SITE, METHOD_WAIT_TIME = range(6)
AWARD_NORMAL, AWARD_RATIO_SCALE, AWARD_ITEMS_SCALE = 0, 1, 2


class _R:
    def __init__(self, d, p):
        self.d, self.p = d, p

    def take(self, n):
        b = self.d[self.p:self.p + n]
        self.p += n
        return b

    def u32(self):
        return struct.unpack('<I', self.take(4))[0]

    def wstr(self):
        n = self.u32()
        return self.take(2 * n).decode('utf-16-le', 'replace').rstrip('\0')


def _item_wanted(b):
    # ITEM_WANTED (13 bytes): u32 item, u8 common item, u32 count, f32 probability
    tid, common, num, prob = struct.unpack('<IBIf', b)
    return {'item': tid, 'common': common, 'count': num, 'prob': prob}


def _award_data(r):
    """AWARD_DATA, 0.5.0 file order (0x522320): gold, exp, sp, reputation, period, new task, candidate count;
    then the candidate item groups (0x522280): u8 random, u32 n, n x ITEM_WANTED."""
    gold, exp, sp, repu, period, new_task, ncand = struct.unpack('<IIIiIII', r.take(28))
    a = {'gold': gold, 'exp': exp, 'sp': sp, 'reputation': repu, 'period': period, 'new_task': new_task,
         'cands': []}
    for _ in range(ncand):
        rand_choose = r.take(1)[0]
        n = r.u32()
        a['cands'].append({'rand': rand_choose, 'items': [_item_wanted(r.take(13)) for _ in range(n)]})
    return a


@dataclass
class Task:
    id: int
    name: str
    f: dict
    prem_items: list = field(default_factory=list)
    given_items: list = field(default_factory=list)
    monsters: list = field(default_factory=list)
    items: list = field(default_factory=list)
    award_s: dict = None
    award_f: dict = None
    ratio_s: dict = None
    ratio_f: dict = None
    items_s: dict = None
    items_f: dict = None
    desc: str = ''
    ok_text: str = ''
    no_text: str = ''
    tribute: str = ''
    talks: list = field(default_factory=list)
    children: list = field(default_factory=list)
    parent: object = None
    mutex_n: int = 0                    # 0.5.0 has no mutually exclusive quests
    mutex_tasks: tuple = ()

    def __getattr__(self, k):            # fixed fields as attributes
        f = self.__dict__.get('f')
        if f is not None and k in f:
            return f[k]
        raise AttributeError(k)


def _load(r):
    b = r.take(FIXED_SIZE)
    f = {}
    for off, name, fmt in FIXED:
        v = struct.unpack_from('<' + fmt, b, off)
        f[name] = v[0] if len(v) == 1 else v
    t = Task(f['id'], b[4:64].decode('utf-16-le', 'ignore').split('\0')[0], f)
    r.take(16 * f['timetable'])                          # start/end time (8 bytes each)
    t.prem_items = [_item_wanted(r.take(13)) for _ in range(f['prem_items_n'])]
    t.given_items = [_item_wanted(r.take(13)) for _ in range(f['given_items_n'])]
    if f['teamwork']:
        r.take(32 * f['team_mems_n'])
    if f['monster']:                                     # the one wanted monster, in the fixed block
        t.monsters = [{'monster': f['monster'], 'count': f['monster_count'], 'item': f['drop_item'],
                       'item_count': f['drop_count'], 'common': f['drop_common'], 'prob': f['drop_prob']}]
    t.items = [_item_wanted(r.take(13)) for _ in range(f['items_wanted_n'])]
    t.award_s = _award_data(r)
    t.award_f = _award_data(r)
    for key in ('ratio_s', 'ratio_f'):                   # AWARD_RATIO_SCALE: count, f32 ratios[5], awards
        n = r.u32()
        ratios = struct.unpack('<5f', r.take(20))
        setattr(t, key, {'ratios': ratios[:n], 'awards': [_award_data(r) for _ in range(n)]})
    for key in ('items_s', 'items_f'):                   # AWARD_ITEMS_SCALE: count, item, u32 counts[5], awards
        n = r.u32()
        item = r.u32()
        counts = struct.unpack('<5I', r.take(20))
        setattr(t, key, {'item': item, 'counts': counts[:n], 'awards': [_award_data(r) for _ in range(n)]})
    t.desc, t.ok_text, t.no_text = r.wstr(), r.wstr(), r.wstr()
    t.tribute = r.wstr()
    for _ in range(5):                                   # talk procs: delivery, unqualified, delivered, exec, award
        tid = r.u32()
        text = r.take(0x80).decode('utf-16-le', 'ignore').split('\0')[0]
        wins = []
        for _w in range(r.u32()):
            wid, parent, n = r.u32(), r.u32(), r.u32()
            wtext = r.take(2 * n).decode('utf-16-le', 'ignore').rstrip('\0')
            opts = []
            for _o in range(r.u32()):
                ob = r.take(0x88)
                # talk option (0x88 bytes): u32 id, wchar text[64], u32 param (the quest the client asks
                # for with 0x80000006 "give task": for a choose-one quest, the chosen sub-quest)
                opts.append({'id': struct.unpack_from('<I', ob, 0)[0],
                             'text': ob[4:0x84].decode('utf-16-le', 'ignore').split('\0')[0],
                             'param': struct.unpack_from('<I', ob, 0x84)[0]})
            wins.append({'id': wid, 'parent': parent, 'text': wtext, 'options': opts})
        t.talks.append({'id': tid, 'text': text, 'windows': wins})
    for _ in range(r.u32()):
        c = _load(r)
        c.parent = t
        t.children.append(c)
    return t


def load(path):
    """-> (dict id -> Task for every quest and sub-quest, list of top-level quests)"""
    d = open(path, 'rb').read()
    magic, version, count = struct.unpack_from('<3I', d, 0)
    if magic != MAGIC or version != VERSION:
        raise ValueError('unexpected tasks.data %x v%d' % (magic, version))
    offs = struct.unpack_from('<%dI' % count, d, 12)
    tops, allt = [], {}

    def index(t):
        allt[t.id] = t
        for c in t.children:
            index(c)
    for k, o in enumerate(offs):
        r = _R(d, o)
        t = _load(r)
        end = offs[k + 1] if k + 1 < len(offs) else len(d)
        if r.p != end:
            raise ValueError('tasks.data: quest %d ends at %d, next starts at %d' % (t.id, r.p, end))
        tops.append(t)
        index(t)
    return allt, tops
