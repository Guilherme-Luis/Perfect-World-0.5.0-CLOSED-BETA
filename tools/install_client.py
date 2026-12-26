"""Install the Perfect World 0.5.0 Closed Beta client (June 2005) from its own CDs, without running the installer.

The original installer (install.exe) unpacks data1.cab + data2.cab, which form one continuous stream. The format
is the one of the 0.7.2 public beta, except that names are ANSI (GBK) instead of UTF-16:
  header   u32 entry count, u32 ?, u64 total size, u64 ?, u32 number of cabs, u32 ?          (32 bytes)
  entry    char name[256] (GBK, path relative to the install folder), u32 type (0 folder, 1 file), u32 blocks
  file     blocks x { u32 compressed size, u32 original size, zlib data }

Sources looked for in the project root (the first one found is used):
  - data1.cab + data2.cab in the root (as the Closed Beta archive extracts them)
  - folders PW_DISK1, PW_DISK2 with data1.cab / data2.cab
  - any .zip holding data1.cab and data2.cab, read directly without extracting it

usage: python tools/install_client.py [source] [destination]     (default destination: ./pw-2005)
       python tools/install_client.py --verify [client folder]       (checks the files against the list
                                                                       tools/client_0.5.0_closedbeta.sha256)
       python tools/install_client.py --manifest [source]            (rewrites that list from the CDs)
"""
import glob, hashlib, os, struct, sys, zipfile, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, 'tools', 'client_0.5.0_closedbeta.sha256')
EXE = 'ElementClient.exe'
# files that tools/setup_client.py changes on purpose (their originals are kept as .orig / .bak)
CHANGED = {'element/dbserver.conf': 'element/dbserver.conf.orig', 'element/ElementClient.exe': 'element/ElementClient.exe.orig'}
NCABS = 2


def verify(dest):
    """Compare an installed client with the SHA-256 list of the 0.5.0 Closed Beta CDs."""
    bad = 0
    for line in open(MANIFEST, encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        h, rel = line.rstrip('\n').split('  ', 1)
        path = os.path.join(dest, *CHANGED.get(rel, rel).split('/'))
        if not os.path.exists(path) and rel in CHANGED:
            path = os.path.join(dest, *rel.split('/'))
        if not os.path.exists(path):
            print('  falta: %s' % rel); bad += 1
            continue
        with open(path, 'rb') as f:
            if hashlib.sha256(f.read()).hexdigest() != h:
                print('  diferente: %s' % rel); bad += 1
    print('verificacao: %s' % ('ok, cliente 0.5.0 Closed Beta identico aos CDs' if not bad else '%d arquivo(s) com problema' % bad))
    return 0 if not bad else 1


class Stream:
    """Reads several file objects one after the other as a single stream."""
    def __init__(self, opener_list):
        self.openers = list(opener_list)
        self.cur = None

    def read(self, n):
        out = bytearray()
        while len(out) < n:
            if self.cur is None:
                if not self.openers:
                    break
                self.cur = self.openers.pop(0)()
            chunk = self.cur.read(n - len(out))
            if not chunk:
                self.cur.close()
                self.cur = None
                continue
            out += chunk
        return bytes(out)


def find_source(arg=None):
    """-> list of callables opening data1/2.cab, and a description"""
    cands = [arg] if arg else []
    cands += [ROOT] + sorted(glob.glob(os.path.join(ROOT, '*.zip')))
    cabs = range(1, NCABS + 1)
    for c in cands:
        if not c or not os.path.exists(c):
            continue
        if os.path.isfile(c) and zipfile.is_zipfile(c):
            z = zipfile.ZipFile(c)
            names = {os.path.basename(n.replace('\\', '/')).lower(): n for n in z.namelist()}
            if all('data%d.cab' % i in names for i in cabs):
                return [lambda n=names['data%d.cab' % i]: z.open(n) for i in cabs], c
        if os.path.isdir(c):
            for paths in ([os.path.join(c, 'data%d.cab' % i) for i in cabs],
                          [os.path.join(c, 'PW_DISK%d' % i, 'data%d.cab' % i) for i in cabs]):
                if all(os.path.exists(p) for p in paths):
                    return [lambda p=p: open(p, 'rb') for p in paths], c
    return None, None


def entries(openers):
    """Yields (name, kind, data or None) for every entry of the CD stream."""
    s = Stream(openers)
    count, _x, total, _y, ncabs, _z = struct.unpack('<IIQQII', s.read(32))
    print('%d entradas, %.0f MB, %d CDs' % (count, total / 1e6, ncabs))
    for _ in range(count):
        name = s.read(256).split(b'\0', 1)[0].decode('gbk')   # the rest of the buffer is leftover memory
        kind, blocks = struct.unpack('<II', s.read(8))
        if kind == 0:
            yield name, kind, None
            continue
        parts = []
        for _b in range(blocks):
            csize, usize = struct.unpack('<II', s.read(8))
            data = zlib.decompress(s.read(csize))
            if len(data) != usize:
                raise ValueError('bloco corrompido em %s' % name)
            parts.append(data)
        yield name, kind, b''.join(parts)


def install(openers, dest):
    done = 0
    for name, kind, data in entries(openers):
        path = os.path.join(dest, *name.split('\\'))
        if kind == 0:
            os.makedirs(path, exist_ok=True)
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as out:
            out.write(data)
        done += 1
        if done % 100 == 0:
            print('  %d arquivos' % done)
    print('%d arquivos instalados em %s' % (done, dest))


def manifest(openers):
    lines = []
    for name, kind, data in entries(openers):
        if kind:
            lines.append('%s  %s' % (hashlib.sha256(data).hexdigest(), name.replace('\\', '/')))
    with open(MANIFEST, 'w', encoding='utf-8', newline='\n') as f:
        f.write('# SHA-256 of every file installed from the Perfect World 0.5.0 Closed Beta CDs (data1.cab + data2.cab)\n')
        f.write('\n'.join(sorted(lines, key=lambda l: l.split('  ', 1)[1].lower())) + '\n')
    print('%d arquivos na lista %s' % (len(lines), MANIFEST))


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')     # Windows consoles may not show Chinese paths
    if len(sys.argv) > 1 and sys.argv[1] == '--verify':
        return verify(os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'pw-2005')))
    if len(sys.argv) > 1 and sys.argv[1] == '--manifest':
        openers, where = find_source(sys.argv[2] if len(sys.argv) > 2 else None)
        if not openers:
            print('ERRO: data1.cab e data2.cab nao encontrados'); return 1
        manifest(openers)
        return 0
    src_arg = sys.argv[1] if len(sys.argv) > 1 else None
    dest = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'pw-2005'))
    if os.path.exists(os.path.join(dest, 'element', EXE)):
        print('Cliente ja instalado em %s' % dest)
        return 0
    openers, where = find_source(src_arg)
    if not openers:
        print('ERRO: nao encontrei o cliente. Coloque na pasta do projeto os arquivos data1.cab e data2.cab')
        print('      do instalador da Closed Beta (ou as pastas PW_DISK1 e PW_DISK2).')
        return 1
    print('Instalando o cliente a partir de %s ...' % where)
    install(openers, dest)
    return verify(dest)


if __name__ == '__main__':
    sys.exit(main())
