"""C2S command builders of the 0.5.0 Closed Beta client: functions that write the u16 command id at the start of
a new buffer ("mov word ptr [reg], N") and pass (buffer, size) to CECGameSession's send function.
The send function is found as the most common call target after such a write (0.7.2: 0x53bf40)."""
import re, collections, struct
from pe_util import Image, fmt
img = Image()
text = img.secs['.text']
code = bytes(img.bytes(text[0], text[1] - text[0]))


def scan():
    sites = []
    for m in re.finditer(rb'\x66\xc7(\x06|\x00|\x01|\x02|\x03|\x07)(..)', code, re.S):
        va = text[0] + m.start()
        cmd = struct.unpack('<H', m.group(2))[0]
        ins = list(img.md.disasm(img.bytes(va, 0x80), va))
        pushes, call = [], None
        for i in ins[1:]:
            if i.mnemonic == 'push':
                pushes.append(i.op_str)
            if i.mnemonic == 'call':
                call = i.op_str
                break
            if i.mnemonic in ('ret', 'jmp'):
                break
        sites.append((va, cmd, call, pushes))
    return sites


if __name__ == '__main__':
    sites = scan()
    send = collections.Counter(c for _, _, c, _ in sites if c).most_common(1)[0][0]
    print('# send function', send)
    rows = sorted((cmd, va, p) for va, cmd, c, p in sites if c == send and cmd < 0x400)
    for cmd, va, p in rows:
        size = p[-2] if len(p) >= 2 else '?'
        print(f'cmd 0x{cmd:04x} at {va:x} size {size}')
