"""Quest engine: the server side of the task system, on the 0.5.0 quest data (data/tasks.data, version 27).

The client runs the same task library and mirrors every change from the server's notifications, so the
server keeps its own copy of each player's lists.  Rules ported from the 1.2.6 libtask.so (with symbols):
  [1.2.6: ATaskTempl::CheckDeliverTask]   prerequisites (level, premise/mutex quests, class, gender, items, gold)
  [1.2.6: ATaskTempl::DeliverTask]        the quest entry and its sub-quests (all / first in order / random one)
  [1.2.6: ATaskTempl::CheckKillMonster]   kill counters and monster drops for quests
  [1.2.6: ATaskTempl::RecursiveAward]     completion, next sub-quest in order, parent completion
  [1.2.6: ATaskTempl::DeliverByAwardData] gold, experience, skill points, items, follow-up quest
Wire formats (0.5.0 client): S2C 0x69 TASK_DATA {u32 len, ActiveTaskList, u32 len, FinishedTaskList}
(copied into 0xc88 / 0x1000-byte buffers, 0x51eb60), S2C 0x6a TASK_VAR_DATA {u32 len, notify} (0x51f2b0),
C2S 0x31 {u32 len, notify} (5 bytes); notify = {u8 reason, u32 task} + reason data:
  1 new       u32 cur_time, u32 captain task, u32 chosen sub-quest id (rand_one; 0x51f970 delivers it alone)
  2 complete  u8 entry state, u32 cur_time          4 monster killed  u16 count (one wanted monster)
  3 give up / 5 finished: nothing                   6 error           u32 code
ActiveTaskList: u8 count, u8 used, u16, u8 top-level count, 3 pad; 100 entries of 32 bytes:
  u32 id, u32 (client: template), u8 parent, prev, next, first child, u8 state, u32 time,
  u32 captain task, u32 (client), u16 kills, 5 pad
FinishedTaskList: u32 count; count x {u32 id | 0x80000000 if failed, u32 time}, sorted by id (0x520b50).
"""
import logging, random, struct, time

log = logging.getLogger('world')

# server -> client reasons [1.2.6: ATaskTempl::NotifyClient]
SVR_NEW, SVR_COMPLETE, SVR_GIVE_UP, SVR_MONSTER_KILLED, SVR_FINISHED, SVR_ERROR = 1, 2, 3, 4, 5, 6
# client -> server reasons [1.2.6: OnClientNotify]
CLT_CHECK_FINISH, CLT_GIVE_UP, CLT_REACH_SITE, CLT_AUTO_DELIVER = 1, 2, 3, 5     # 0.5.0 client (0x51ef..-0x5237..)
# active entry state bits [1.2.6: ActiveTaskEntry::SetFinished/SetSuccess/SetGiveUp]
ST_FINISHED, ST_SUCCESS, ST_GIVE_UP = 1, 2, 4
MAX_ENTRIES = 100                     # ActiveTaskList: 100 entries of 32 bytes after an 8-byte header
ACTIVE_SIZE, FINISHED_SIZE = 3208, 4096
METHOD_KILL, METHOD_COLLECT, METHOD_TALK, METHOD_REACH, METHOD_WAIT = 1, 2, 3, 4, 5
FINISH_DIRECT, FINISH_NPC = 0, 1


def depth(t):
    """Entries a quest tree can use at once (client ATaskTempl::LoadFromBinFile 0x5c5300 / 1.2.6 +0x340)."""
    sub = [depth(c) for c in t.children]
    if not sub:
        return 1
    if t.choose_one or t.rand_one or t.exe_child_in_order:
        return 1 + max(sub)
    return 1 + sum(sub)


def fin_ok(v):
    """finished-list value: [success, time] (older saves: bool)"""
    return bool(v[0]) if isinstance(v, list) else bool(v)


class Quests:
    def __init__(self, world, alltasks):
        self.w = world
        self.t = alltasks                     # id -> tasks.Task

    # ---------- player state ----------
    @staticmethod
    def state(p):
        st = p.blob.setdefault('quests', {'active': [], 'finished': {}})
        return st

    def active(self, p):
        return self.state(p)['active']

    def node(self, p, tid):
        return next((n for n in self.active(p) if n['id'] == tid), None)

    def children(self, p, tid):
        return [n for n in self.active(p) if n['parent'] == tid]

    # ---------- binary lists for S2C 0x69 ----------
    def active_bytes(self, p):
        act = self.active(p)[:MAX_ENTRIES]
        index = {n['id']: i for i, n in enumerate(act)}
        top = [n for n in act if n['parent'] is None]
        used = sum(depth(self.t[n['id']]) for n in top if n['id'] in self.t)
        head = struct.pack('<BBHB3x', len(act), min(255, used), 1, len(top))   # u16 1 = valid list
        body = b''
        for i, n in enumerate(act):
            sibs = [m for m in act if m['parent'] == n['parent']]
            k = sibs.index(n)
            kids = [m for m in act if m['parent'] == n['id']]
            body += struct.pack('<IIBBBBBIIIH5x', n['id'], 0, index.get(n['parent'], 0xff),
                                index[sibs[k - 1]['id']] if k > 0 else 0xff,
                                index[sibs[k + 1]['id']] if k + 1 < len(sibs) else 0xff,
                                index[kids[0]['id']] if kids else 0xff, n['state'], n['time'], 0, 0,
                                n['kills'][0])
        return head + body

    def finished_bytes(self, p):
        fin = sorted((int(k), v) for k, v in self.state(p)['finished'].items())[:510]
        return struct.pack('<I', len(fin)) + b''.join(
            struct.pack('<II', tid | (0 if fin_ok(v) else 0x80000000), v[1] if isinstance(v, list) else 0)
            for tid, v in fin)

    def send_data(self, p):
        a, f = self.active_bytes(p), self.finished_bytes(p)
        p.s.send_game(self.w.cmd(0x69, struct.pack('<I', len(a)) + a + struct.pack('<I', len(f)) + f))

    def notify(self, p, reason, tid, data=b''):
        b = struct.pack('<BI', reason, tid) + data
        p.s.send_game(self.w.cmd(0x6a, struct.pack('<I', len(b)) + b))

    # ---------- prerequisites [1.2.6: ATaskTempl::CheckDeliverTask] ----------
    def check_deliver(self, p, t):
        st = self.state(p)
        fin = st['finished']
        if self.node(p, t.id):
            return 'quest ja ativa'
        if str(t.id) in fin and not (t.can_redo or (t.can_redo_after_failure and not fin_ok(fin[str(t.id)]))):
            return 'quest ja concluida'
        if t.lev_min and p.level < t.lev_min or t.lev_max and p.level > t.lev_max:
            return 'nivel inadequado (%d-%d)' % (t.lev_min, t.lev_max)
        for pre in t.prem_tasks[:t.prem_task_n]:
            if pre and not (str(pre) in fin and fin_ok(fin[str(pre)])):
                return 'conclua antes a quest %s' % (self.t[pre].name if pre in self.t else pre)
        for mx in t.mutex_tasks[:t.mutex_n]:
            if mx and self.node(p, mx):
                return 'incompativel com outra quest ativa'
        if t.occupations_n and p.cls not in t.occupations[:t.occupations_n]:
            return 'classe nao permitida'
        if t.deposit and p.money < t.deposit:
            return 'dinheiro insuficiente'
        for it in t.prem_items:
            if self.item_count(p, it) < it['count']:
                return 'faltam itens'
        tops = [n for n in self.active(p) if n['parent'] is None]
        used = sum(depth(self.t[n['id']]) for n in tops if n['id'] in self.t)
        if used + depth(t) > MAX_ENTRIES or len(tops) >= 20:
            return 'lista de quests cheia'
        return None

    # ---------- delivery [1.2.6: ATaskTempl::DeliverTask] ----------
    def deliver(self, p, t, parent=None, now=None, only=None):
        """-> id of the one sub-quest delivered under the top quest (rand_one: drawn here; choose_one: `only`,
        the player's choice), else 0.  The 0.5.0 client (0x51f970) delivers only that one under the top
        quest; deeper levels it delivers like the server here: every child, or the first one in order."""
        now = int(now or time.time())
        self.active(p).append({'id': t.id, 'parent': parent, 'state': ST_SUCCESS, 'time': now, 'kills': [0, 0, 0]})
        if parent is None:
            for it in t.given_items:                     # DeliverGivenItems
                self.give(p, it['item'], it['count'], it['common'])
        chosen = 0
        if t.children:
            if only is not None and parent is None:      # choose_one: the sub-quest picked in the NPC talk
                chosen = only.id
                self.deliver(p, only, t.id, now)
            elif t.rand_one and parent is None:          # RandOneChild: its id goes to the client
                c = random.choice(t.children)
                chosen = c.id
                self.deliver(p, c, t.id, now)
            else:
                for c in t.children:
                    self.deliver(p, c, t.id, now)
                    if t.exe_child_in_order:
                        break
        return chosen

    def accept(self, p, tid):
        """NPC service 7 (task out): u32 = the talk option's param, the quest itself or, for a choose-one
        quest, the sub-quest the player picked (e.g. 1173 小试身手 -> 1175 消灭青蚨 / 1176 消灭小食人花)."""
        t = self.t.get(tid)
        only = None
        if t and t.parent is not None and t.parent.parent is None:     # (100 choose-one options, 1 other: 927)
            only, t = t, t.parent
        if not t or t.parent is not None:
            log.info('%s asks for quest %d: unknown / not a top-level quest', p.name, tid)
            return self.w.system_msg(p, 'quest desconhecida')
        err = self.check_deliver(p, t)
        if err:
            log.info('%s asks for quest %d %s: refused (%s)', p.name, t.id, t.name, err)
            self.notify(p, SVR_ERROR, t.id, struct.pack('<I', 1))
            return self.w.system_msg(p, err)
        if t.deposit:
            p.money -= t.deposit
        now = int(time.time())
        chosen = self.deliver(p, t, now=now, only=only)
        # new task: u32 cur_time, u32 captain task, u32 chosen sub-quest
        self.notify(p, SVR_NEW, t.id, struct.pack('<III', now, 0, chosen))
        self.w.save(p)
        log.info('%s accepts quest %d %s%s', p.name, t.id, t.name, ' -> %d %s' % (only.id, only.name) if only else '')

    # ---------- items ----------
    def item_count(self, p, it):
        inv = p.pack if it['common'] else p.task_pack
        return sum(s[1] for s in inv.slots if s and s[0] == it['item'])

    def give(self, p, tid, count, common):
        if common:
            self.w.give_item(p, tid, count)
        else:
            self.w.give_task_item(p, tid, count)

    def take(self, p, tid, count, common):
        self.w.take_item(p, p.pack if common else p.task_pack, tid, count)

    # ---------- progress ----------
    def leaves(self, p):
        return [n for n in self.active(p) if not self.children(p, n['id'])]

    def on_kill(self, p, monster_tid):
        """[1.2.6: ATaskTempl::CheckKillMonster] for every active quest step that wants this monster"""
        for n in list(self.leaves(p)):
            t = self.t.get(n['id'])
            if not t or t.method != METHOD_KILL:
                continue
            for i, m in enumerate(t.monsters[:1]):       # 0.5.0: one wanted monster
                if m['monster'] != monster_tid:
                    continue
                if m['item']:                            # kill to collect a drop
                    have = self.item_count(p, {'item': m['item'], 'common': m['common']})
                    if have < m['item_count'] and random.random() < (m['prob'] or 1.0):
                        self.give(p, m['item'], 1, m['common'])
                elif n['kills'][i] < m['count']:
                    n['kills'][i] += 1
                    # monster killed: u16 count
                    self.notify(p, SVR_MONSTER_KILLED, t.id, struct.pack('<H', n['kills'][i]))
            if t.finish_type == FINISH_DIRECT and self.done(p, n, t):
                self.complete(p, n, True)

    def done(self, p, n, t):
        if t.method == METHOD_KILL:
            for i, m in enumerate(t.monsters[:1]):
                if m['item']:
                    if self.item_count(p, {'item': m['item'], 'common': m['common']}) < m['item_count']:
                        return False
                elif n['kills'][i] < m['count']:
                    return False
            return True
        if t.method == METHOD_COLLECT:
            return all(self.item_count(p, it) >= it['count'] for it in t.items) and \
                (not t.gold_wanted or p.money >= t.gold_wanted)
        if t.method == METHOD_WAIT:
            return time.time() - n['time'] >= t.wait_time
        return True                                      # talk to NPC / reach site: the trigger is the check

    # ---------- completion [1.2.6: ATaskTempl::RecursiveAward + DeliverByAwardData] ----------
    def award(self, p, t, a, success, choice=0):
        if not a:
            return
        if a['exp'] or a['sp']:
            self.w.gain_exp(p, a['exp'], a['sp'])
        if a['gold']:
            self.w.give_money(p, a['gold'])
        groups = a['cands']
        if len(groups) > 1:                              # several groups: the player picks one (0.5.0 0x5208b0)
            groups = [groups[min(choice, len(groups) - 1)]]
        for c in groups:
            items = c['items']
            if c['rand'] and items:
                k = random.choices(range(len(items)), [max(0.0, it['prob']) or 1.0 for it in items])[0]
                items = [items[k]]
            for it in items:
                self.give(p, it['item'], it['count'], it['common'])
        if a['new_task'] and a['new_task'] in self.t:
            nt = self.t[a['new_task']]
            if not self.check_deliver(p, nt):
                now = int(time.time())
                chosen = self.deliver(p, nt, now=now)
                self.notify(p, SVR_NEW, nt.id, struct.pack('<III', now, 0, chosen))

    def remove(self, p, tid):
        for c in self.children(p, tid):
            self.remove(p, c['id'])
        st = self.state(p)
        st['active'] = [n for n in st['active'] if n['id'] != tid]

    def complete(self, p, n, success, notify=True, choice=0):
        t = self.t[n['id']]
        if notify:
            n['state'] = ST_FINISHED | (ST_SUCCESS if success else 0)
            # complete: u8 entry state, u32 cur_time
            self.notify(p, SVR_COMPLETE, t.id, struct.pack('<BI', n['state'], int(time.time())))
        if t.method == METHOD_COLLECT and success:     # the wanted items are handed in
            for it in t.items:
                self.take(p, it['item'], it['count'], it['common'])
        parent = n['parent']
        self.remove(p, t.id)
        if parent is None or t.need_record:
            self.state(p)['finished'][str(t.id)] = [bool(success), int(time.time())]
        # after recording it: a follow-up quest usually has this one as premise (1173 -> 1174)
        self.award(p, t, t.award_s if success else t.award_f, success, choice)
        log.info('%s %s quest %d %s', p.name, 'completes' if success else 'fails', t.id, t.name)
        if parent is not None:
            pn = self.node(p, parent)
            pt = self.t.get(parent)
            if pn and pt:
                if not success:
                    if t.parent_also_fail:
                        self.complete(p, pn, False, notify=False)
                elif t.parent_also_succ or pt.choose_one or pt.rand_one:
                    self.complete(p, pn, True, notify=False)
                elif pt.exe_child_in_order:
                    k = pt.children.index(t) if t in pt.children else -1
                    if 0 <= k + 1 < len(pt.children):
                        self.deliver(p, pt.children[k + 1], parent)   # the client does the same (in order)
                    else:
                        self.complete(p, pn, True, notify=False)
                elif not self.children(p, parent):
                    self.complete(p, pn, True, notify=False)
        self.w.save(p)

    # ---------- triggers ----------
    def hand_in(self, p, tid, choice=0):
        """NPC service 6 in 0.5.0 (talk option 0x80000007, builder 0x4c9560): finish a step at its award NPC;
        `choice` = the award group the player picked when the award offers several."""
        n = self.node(p, tid)
        t = self.t.get(tid)
        if not n or not t:
            log.info('%s hands in quest %d: not active', p.name, tid)
            return self.w.system_msg(p, 'quest nao esta ativa')
        if not self.done(p, n, t):
            log.info('%s hands in quest %d %s: not done yet', p.name, tid, t.name)
            return self.w.system_msg(p, 'objetivo da quest ainda nao cumprido')
        self.complete(p, n, True, choice=choice)

    def give_up(self, p, tid):
        n = self.node(p, tid)
        t = self.t.get(tid)
        if not n or not t or (not t.can_give_up):
            return
        while n['parent'] is not None:                   # giving up a step gives up the whole quest
            n = self.node(p, n['parent'])
        self.remove(p, n['id'])
        self.notify(p, SVR_GIVE_UP, n['id'])
        self.w.save(p)
        log.info('%s gives up quest %d', p.name, n['id'])

    def on_client(self, p, data):
        """C2S 0x31 [1.2.6: OnClientNotify]"""
        if len(data) < 5:
            return
        reason, tid = struct.unpack_from('<BI', data)
        log.info('%s task notify reason %d task %d', p.name, reason, tid)
        n = self.node(p, tid)
        t = self.t.get(tid)
        if reason == CLT_GIVE_UP:
            return self.give_up(p, tid)
        if reason in (CLT_CHECK_FINISH, CLT_REACH_SITE) and n and t and self.done(p, n, t):
            return self.complete(p, n, True)
        if reason == CLT_AUTO_DELIVER and t and t.auto_deliver and t.parent is None and not self.check_deliver(p, t):
            return self.accept(p, tid)
