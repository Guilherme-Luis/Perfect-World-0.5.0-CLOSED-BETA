"""Build the S2C command table of the 0.5.0 Closed Beta client from CECGameSession::ProcessGameData (0x4ba650).

ProcessGameData reads the u16 command id, asks the size function (0x4ba200: jump table 0x4ba388, each case
"mov eax, N; ret 8"; -1 = unknown command, -2 = variable size checked by the handler) and dispatches through a
byte index table (0x4bb990) into a jump table (0x4bb804). Most handlers end by posting a game message with
0x419b40(msg, p1, p2, data...), the same idea as 0x42c250 in the 0.7.2 client.
(0.7.2 version of this script: N = 0xd3, SIZE_JT 0x538454, PG_IDX 0x539da4, PG_JT 0x539bcc, post 0x42c250.)
"""
import re
from pe_util import Image

img = Image()
N = 0xb2                    # commands 0x00..0xb1
SIZE_FN = 0x4ba200
SIZE_JT = 0x4ba388
SIZE_DEFAULT = 0x4ba384     # "or eax, -1": unknown command
PG_IDX = 0x4bb990
PG_JT = 0x4bb804
PG_DEFAULT = 0x4bb7f9
POST = 0x419b40


def size_of(cmd):
    t = img.u32(SIZE_JT + 4 * cmd)
    if t == SIZE_DEFAULT:
        return 'UNK', t
    ins = list(img.md.disasm(img.bytes(t, 0x40), t))[:3]
    if ins and ins[0].mnemonic == 'mov' and ins[0].op_str.startswith('eax, ') and len(ins) > 1 and ins[1].mnemonic == 'ret':
        v = int(ins[0].op_str.split(', ')[1], 0)
        v = v if v < 0x80000000 else v - 0x100000000
        return ('var' if v == -2 else v), t
    if ins and ins[0].mnemonic == 'xor' and ins[0].op_str == 'eax, eax':
        return 0, t
    return 'var', t


def post_of(cmd):
    idx = img.mem[PG_IDX + cmd - img.base]
    t = img.u32(PG_JT + 4 * idx)
    if t == PG_DEFAULT:
        return t, [], []
    pushes, calls = [], []
    for i in img.md.disasm(img.bytes(t, 0x80), t):
        if i.mnemonic == 'push':
            pushes.append(i.op_str)
        if i.mnemonic == 'call':
            calls.append(i.op_str)
            if i.op_str == hex(POST):
                break
        if i.mnemonic in ('ret', 'jmp'):
            break
    return t, pushes, calls


if __name__ == '__main__':
    for c in range(N):
        sz, st = size_of(c)
        t, pushes, calls = post_of(c)
        args = list(reversed(pushes)) if calls and calls[-1] == hex(POST) else []
        print(f'cmd 0x{c:02x} size={sz!s:>5} chk@{st:x}  handler@{t:x}  post({", ".join(args[:3])})  calls={calls}')
