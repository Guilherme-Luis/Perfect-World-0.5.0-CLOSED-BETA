"""Host-player message map of the 0.5.0 Closed Beta client: CECHostPlayer::ProcessMessage (0x42b950) switches on
msg - 0xc8 (0..0xb9) through the byte index 0x42c008 and the jump table 0x42be70; each case calls its handler."""
from pe_util import Image, fmt
img = Image()
BASE, N, IDX, JT, DEFAULT = 0xc8, 0xba, 0x42c008, 0x42be70, 0x42be67


def handlers():
    out = {}
    for k in range(N):
        t = img.u32(JT + 4 * img.mem[IDX + k - img.base])
        if t == DEFAULT:
            continue
        call = next((i.op_str for i in img.md.disasm(img.bytes(t, 0x20), t) if i.mnemonic == 'call'), None)
        out[BASE + k] = (t, call)
    return out


if __name__ == '__main__':
    for m, (t, call) in sorted(handlers().items()):
        print(f'msg 0x{m:x} case@{t:x} handler {call}')
