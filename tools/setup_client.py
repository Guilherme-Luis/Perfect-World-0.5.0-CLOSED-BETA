"""Prepare a Perfect World 0.5.0 Closed Beta client (June 2005) to use the local server.  Safe to run many times.

The client is NOT part of this project: install it into ./pw-2005 with tools/install_client.py (see README).
Changes made (the originals are kept next to the files and RestaurarClienteOriginal.bat puts them back):
  element/dbserver.conf                 address 221.192.136.1 -> 127.0.0.1, port 29000 -> 29050
                                        (copy: dbserver.conf.orig; 29050 so that the 0.7.2 server can run too)
  element/userdata/SystemSettings.ini   window mode 1024x768 and no water reflection (WaterEffect = 0: the
                                        reflection is drawn broken on current drivers), from the client's own
                                        patcher/video/defaultsettings.ini (only when the file does not exist yet)
  element/ElementClient.exe             only when Windows has no SimHei font: the interface's default font name
                                        "黑体" (SimHei, wide string at file offset 0x29b5d4) becomes "宋体" (SimSun,
                                        installed on every Windows). Without SimHei the font manager fails
                                        (AUIManager.cpp line 100) and the client crashes on its login screen.
                                        (copy: ElementClient.exe.orig)
Unlike the 0.7.2 public beta, this version has no server list (configs.pck has no serverlist.txt) and no
currentserver.ini: it connects straight to the address in dbserver.conf.
The game must be started with the argument  game:pw  (as its launcher does), see tools/abrir_jogo.bat.

usage: python tools/setup_client.py [client folder]      (default: ./pw-2005)
"""
import hashlib, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 29050                    # server/config.json
EXE_SHA256 = {'d7478016e3253dd7087d6346735b819bcdc76c2b909a38f73fb8be795e76b3c6',   # 0.5.0 Closed Beta, as on the CDs
              'f83d47aecd0382ae49955eddd1c343b69264045b692c168b9c1e60e384be31b8'}   # same, default font SimHei -> SimSun
FONT_OLD = '黑体'.encode('utf-16-le') + b'\0\0'
FONT_NEW = '宋体'.encode('utf-16-le') + b'\0\0'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def settings(client):
    """The client's default video settings, in a 1024x768 window."""
    src = os.path.join(client, 'patcher', 'video', 'defaultsettings.ini')
    text = open(src, 'rb').read().decode('ascii', 'replace') if os.path.exists(src) else '[Video]\r\n\r\n[Audio]\r\n'
    # WaterEffect = 1 (the 2005 water reflection) draws the water as broken horizontal bands on current
    # graphics drivers (seen on Intel UHD); 0 gives the normal water texture
    for key, value in (('RenderWid', '1024'), ('RenderHei', '768'), ('FullScreen', '0'), ('WaterEffect', '0')):
        if re.search(r'(?m)^%s\s*=' % key, text):
            text = re.sub(r'(?m)^(%s\s*=\s*)\S+' % key, r'\g<1>' + value, text)
        else:
            text = text.replace('[Video]', '[Video]\r\n%s = %s' % (key, value), 1)
    return text


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')     # Windows consoles may not show Chinese paths
    client = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'pw-2005'))
    el = os.path.join(client, 'element')
    exe = os.path.join(el, 'ElementClient.exe')
    if not os.path.exists(exe):
        print('ERRO: cliente nao encontrado em %s' % el)
        print('Rode tools/install_client.py (instala a partir dos CDs da Closed Beta 0.5.0).')
        return 1
    if sha256(exe) not in EXE_SHA256:
        print('AVISO: ElementClient.exe nao e o 0.5.0 Closed Beta testado; o protocolo pode nao bater.')

    # 1. server address
    conf = os.path.join(el, 'dbserver.conf')
    text = open(conf, 'rb').read()
    new = re.sub(rb'(?m)^(address\s*=\s*)[0-9.]+', rb'\g<1>127.0.0.1', text, count=1)
    new = re.sub(rb'(?m)^(port\s*=\s*)[0-9]+', rb'\g<1>' + str(PORT).encode(), new, count=1)
    if new != text:
        if not os.path.exists(conf + '.orig'):
            open(conf + '.orig', 'wb').write(text)
        open(conf, 'wb').write(new)
        print('dbserver.conf -> 127.0.0.1:%d' % PORT)

    # 2. default interface font: SimHei is not installed on non-Chinese Windows
    fonts = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
    has_simhei = os.path.exists(os.path.join(fonts, 'simhei.ttf'))
    data = open(exe, 'rb').read()
    if not has_simhei and data.count(FONT_OLD) == 1:
        if not os.path.exists(exe + '.orig'):
            open(exe + '.orig', 'wb').write(data)
        open(exe, 'wb').write(data.replace(FONT_OLD, FONT_NEW))
        print('ElementClient.exe -> fonte padrao SimHei trocada por SimSun (o Windows nao tem a SimHei)')

    # 3. window mode on the first run
    ini = os.path.join(el, 'userdata', 'SystemSettings.ini')
    if not os.path.exists(ini):
        os.makedirs(os.path.dirname(ini), exist_ok=True)
        open(ini, 'w', newline='').write(settings(client))
        print('SystemSettings.ini -> janela 1024x768')
    print('Cliente pronto: %s' % el)
    return 0


if __name__ == '__main__':
    sys.exit(main())
