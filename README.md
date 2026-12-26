# Perfect World (完美世界) 0.5.0 Closed Beta — a local server study

> **Notice.** This is a non-commercial reverse-engineering **study** of an **old** version of the game: the
> Chinese closed technical test (技术封闭测试) client of June 2005, version 0.5.0. It is not affiliated with,
> authorized or endorsed by the owners of the game, and there is no commercial intent of any kind.
>
> *Perfect World* (完美世界) was developed and published by **Beijing Perfect World**
> (北京完美时空网络技术有限公司, now Perfect World Co., Ltd.). All rights to the game, its names, images,
> models, texts and client and server files belong to them. **No game files are included in this project**: it
> only contains the server code written for this study, tools, derived data tables and documentation.
>
> This project is a sibling of the **0.7.2 public beta** project (`Perfect-World-0.7.2-BETA`), from which the
> server was adapted. Values that neither client contains (attribute formulas, EXP table...) come, as there,
> from a 1.2.6 server used only as a reference (`server/data/rules126.json`).

**NPCs and monsters** come from the 0.7.2 project's npcgen (the 1.2.6 positions), filtered for this map by
`tools/import_spawns_072.py` (see [Where NPCs and monsters come from](#where-npcs-and-monsters-come-from)): 175 NPCs
and 15,932 monsters, all with 0.5.0 templates, models and names.

## Requirements

- **Windows** (the 2005 client is a 32-bit Windows executable; tested on Windows 11).
- **Python 3.10 or newer** on the PATH (`py` or `python`). The server only uses the standard library.
- **The 0.5.0 Closed Beta client archive** `Perfect-world2_closebeta047.rar` (it also circulates as
  `world2_closebeta047-470bfb6f41947f8c0d5ebcab390e838621326a72.rar`; that hex is its SHA-1). You can get the
  archive from [Google Drive](https://drive.google.com/file/d/1SoUUhoDnfnSNXEcO8pBwMf943MIM6rrk/view).
  Place the downloaded `.rar` file in the project folder; it can have any filename as long as it ends in `.rar`.
  It is read in place with Windows' own `tar.exe` (Windows 10 1803 or newer): nothing needs to be extracted.
  `data1.cab` + `data2.cab` already extracted (in the project folder or in `PW_DISK1` / `PW_DISK2`) also work.
  Every installed file can be checked against [`tools/client_0.5.0_closedbeta.sha256`](tools/client_0.5.0_closedbeta.sha256)
  (690 files; `ElementClient.exe` = `d7478016e3253dd7087d6346735b819bcdc76c2b909a38f73fb8be795e76b3c6`).

## How to run

1. Download **`Perfect-world2_closebeta047.rar`** from [Google Drive](https://drive.google.com/file/d/1SoUUhoDnfnSNXEcO8pBwMf943MIM6rrk/view)
   and place it in the project folder. The downloaded file may keep its original name, provided it ends in `.rar`.
   You do not need to extract it. Alternatively, place the extracted `data1.cab` and `data2.cab` files in the
   project folder or in `PW_DISK1` / `PW_DISK2`.
2. Double-click **`IniciarInstalador.bat`** (step 1 of 2, "installer"). It:
   - installs the client into `pw-2005` straight from the archive's two CD files, without extracting the
     archive and without running the 2005 installer (`tools/install_client.py`, about a minute, only the first
     time); it checks the archive's SHA-1 and then the 690 installed files against the SHA-256 list (on later
     runs it only verifies the installed files);
   - prepares the client for the local server (`tools/setup_client.py`, see
     [Changes made to the client](#changes-made-to-the-client)).
3. Double-click **`IniciarServidor.bat`** (step 2 of 2, "server"). It starts the server in its window (port
   **29050**, so that the 0.7.2 server on port 29000 can run at the same time) and opens the game as soon as the
   server is ready. Keep that window open while playing. If the server is already running, it only opens the
   game; if the game is already open, it does nothing.
4. On the closed test notice (测试说明) click **确定** (OK).
5. Type any user name and password and click **进入游戏**: the account is created on the spot. Create a
   character with **创建角色**, type a name, **确定**, then **进入游戏**.

Do not install with the original `install.exe` on a non-Chinese Windows: it is an ANSI program and writes the 34
files with Chinese names (music, portraits...) with broken names. `tools/install_client.py` writes them correctly.

`IniciarServidor.bat -v` logs every packet. Accounts and characters are
stored in `server/data/pw.db` (SQLite, created on the first run). New characters start at their race's birth
point (the terrain height there is the same as in 0.7.2).

## What works

| Feature | Status |
|---|---|
| Login, encryption, account balance (帐号余额) | ok |
| List, create and select characters | ok |
| Enter the world, HUD (HP/MP/level), minimap, world map | ok |
| Walking, with the position saved | ok |
| Public chat and GM commands (see [Comandos.md](Comandos.md)) | ok |
| NPCs and monsters at their 0.7.2 / 1.2.6 positions, only where the place exists in 0.5.0 | ok (combat to be tested in game) |
| Monsters move according to where they live (`MONSTER_ESSENCE` +0x338: 0 ground, 1 water, 2 air): ground ones walk on the ground, water ones stay in the 0.5.0 client's own water areas (`maps/world/bsdata`, 101 areas; shore spawns moved to the nearest water, 31 on dry land not spawned), flyers keep flying | ok |
| Quests from the 0.5.0 `tasks.data` (1,085 quests and steps): accept at the NPC, kill counters, monster drops, item collection, hand-in, awards (gold, EXP, SP, items, follow-up quest), give up | works offline against the 0.5.0 formats; to be tested in game. 76 of the placed NPCs give quests (308 of the 384 NPC quests); the first ones are next to the human birth point (指引者) |
| Items: names, stack sizes, prices (shop price; selling gives a quarter, as the client shows) | ok |
| Weapons, armor, decorations: attributes, requirements, durability, sockets and random addons from the 0.5.0 records; equipping changes the character | ok |
| Potions (HP / MP amount and time from the 0.5.0 records) | read, not tested in game yet |
| Flying swords and wings | refused for now: their item bytes differ in 0.5.0 and are not mapped |
| Skills from the 0.5.0 `ElementSkill.dll` (152, `server/data/skills.json` made by `tools/re/skill_emu.py`): each class starts with its free skill (武侠 虎击, 法师 烈火符, 妖兽 兽王锤, 羽芒 羽箭, 羽灵 清心咒); the others are learned from the class masters (大师 / 宗师) | works offline; to be tested in game. 0.5.0 has no 羽芒 (archer) master |
| Breath under water | not in 0.5.0: the client has no breath messages (0xBD/0xBE are past its last command 0xB1) |
| Teleport by place name (`!ir <id>`) | the 0.5.0 client has no `world_targets.txt`; use `!ir <x> <z>` |

## Where NPCs and monsters come from

`tools/import_spawns_072.py` reads the 0.7.2 project's `server/data/spawns.json` and keeps a spawn only when:

1. its template id exists in the 0.5.0 `elements.data` as the same kind, and its 3D model is in the 0.5.0
   `models.pck` / `litmodels.pck` (name, level and model are the 0.5.0 ones; nothing of the 0.7.2 templates,
   nor the Portuguese reference names, is copied);
2. its minimap tile (`surfaces\maps\RRC.dds`, 8 × 11 tiles of 1024 m) is drawn in both clients and the pixel
   under it is drawn in 0.5.0: places that only exist in 0.7.2 are left empty;
3. it is not on tile **045** (祖龙城 / Archosaur): the place is completely different in 0.5.0.

The height keeps the spawn's distance to the ground (flying monsters stay in the air), from the 0.7.2 terrain to
the 0.5.0 one. Tiles compared (drawn in 0.7.2 / drawn in 0.5.0 / similarity) and the reasons each spawn was
dropped are printed by the script.

| Tiles | Result |
|---|---|
| 014–016, 023–026, 033–036, 041–044, 051–055, 062–064, 072–074 | present in both, similar: spawns kept |
| 045 (祖龙城) | different: excluded |
| 011–013, 021, 022, 031, 032, 046, 056, 061, 065, 066, 071, 075, 076 | drawn only in 0.7.2: excluded |

## Changes made to the client

Applied by `tools/setup_client.py` and undone by `RestaurarClienteOriginal.bat` (the originals are kept next to
the files):

- `element/dbserver.conf`: address `221.192.136.1` → `127.0.0.1` and port `29000` → `29050`
  (original in `dbserver.conf.orig`). This version has no server list: it connects straight to this address.
- `element/ElementClient.exe`, **only when Windows has no SimHei font** (not installed on non-Chinese Windows):
  the interface's default font name "黑体" (SimHei) becomes "宋体" (SimSun), a 4-byte text change
  (original in `ElementClient.exe.orig`). Without SimHei the client's font manager fails
  (`AUIManager.cpp` line 100) and the client crashes on its login screen. The 0.7.2 client does not use SimHei.
- `element/userdata/SystemSettings.ini`: window mode 1024×768 and **no water reflection** (`WaterEffect = 0`; the
  2005 reflection is drawn as broken horizontal bands on current graphics drivers), from the client's own
  `patcher/video/defaultsettings.ini` (only if the file does not exist yet).

The client is started as `ElementClient.exe game:pw`, the argument its launcher passes.

## Differences found between 0.5.0 and 0.7.2

| Area | 0.5.0 Closed Beta | 0.7.2 public beta |
|---|---|---|
| Client version (`ElementClient.exe`) | `0x500`, built 2005-06-17, no build number | `0x702`, build 1137, 2005-11-10 |
| CD data stream | 2 cabs, names `char[256]` GBK | 3 cabs, names `wchar[256]` |
| Protocol ids | same as 0.7.2, except **GamedataSend = `0x4c`** | GamedataSend = `0x22` |
| Server → client traffic | **RC4 only** (no `DecompressARCFourSecurity` class) | RC4 + MPPC compression |
| `OnlineAnnounce` | `remain_time` is the account balance; with 0 the client disconnects | — |
| `RoleInfo` | equipment = vector of item ids; ends at `posx, posy, posz` | equipment = `GRoleInventory`; + worldtag, custom_status, charactermode |
| `GRoleInventory` | id, pos, count, max_count, flag, data | + proctype, expire_date, guid1, guid2 |
| Game commands (S2C) | `0x00`–`0xb1`; 161 identical to 0.7.2 | `0x00`–`0xd2` |
| `SELF_INFO_00` / `SELF_GET_PROPERTY` / `NOTIFY_POS` | 28 / 148 / 12 bytes (no AP, no world tag) | 36 / 152 / 16 bytes |
| Client → server commands | 55 of 59 identical | — |
| `elements.data` | 81 lists, smaller records (layout in `tools/re/elements_layout.json`) | 80 lists |
| Terrain blocks (`.t2bk`) | version 3: 3 streams, 28-byte block header | version 4: 4 streams, 32 bytes |
| `tasks.data` | version 27: 449-byte fixed block, no signature, one wanted monster inside the fixed block, timetable entries of 8 bytes, awards read field by field (`server/pwserver/tasks.py`) | version 41: 499 bytes, up to 3 wanted monsters |
| Quest messages (S2C 0x69/0x6a, C2S 0x31) | quest ids are `u32`; new quest sends the chosen sub-quest id; kill notice carries only the count; finished list = `{u32 id, u32 time}` pairs (`server/pwserver/quests.py`) | quest ids are `u16`, sub-quest tags |
| Default UI font | 黑体 (SimHei) | bundled fonts |
| `MONSTER_ESSENCE` | 1596 bytes: strategy, level −4; life, defences −8; from exp on −12 | 1608 bytes |
| `NPC_ESSENCE` | 804 bytes: services 4 bytes earlier | 812 bytes |
| NPC record in `NPC_INFO_LIST` (S2C 0x09) | 25 bytes: u16 state | 27 bytes: u32 state |
| Item instance bytes (equipment) | 5 ints (req level, strength, agility, durability, max), int-sized lengths and counts | 6 shorts + 2 ints, short lengths |
| Item prices | one price (shop); selling = price / 4 | price + shop price |
| Experience per level | `elements.data` list 77: `500 × level²` (500, 2,000, 4,500…), 150 levels; the server levels up with this table | the 0.7.2 server uses the 1.2.6 table (55, 220, 495…) |

The S2C differences are applied in one place, `adapt_s2c_050()` in `server/pwserver/session.py`: commands above
`0xb1` are dropped and the commands that lost trailing fields are cut to their 0.5.0 size.

The tables were extracted from the 0.5.0 executable with the scripts in `tools/re` (adapted to its addresses):
`proto_ids.py` → `proto_ids_050.txt`, `s2c_table.py` → `s2c_table.txt`, `c2s_table.py` → `c2s_table.txt`,
`host_msgs.py` → `host_msgs.txt`, `elem_layout.py` → `elements_layout.json`, `skill_emu.py` →
`server/data/skills.json`, and `emu.py` (Unicorn) for protocol layouts. They need the libraries in
`requirements-tools.txt` (`python -m venv tools/venv`, then `tools\venv\Scripts\pip install -r
requirements-tools.txt`) and are not needed to play.

## Where each piece comes from

The code marks the origin of what it does:

| Tag | Meaning |
|---|---|
| `[0.5.0: <address>]` | checked in the 0.5.0 client (`ElementClient.exe` address) or in its data files |
| `[0.7.2]` | format or code carried over from the 0.7.2 project, same size in the 0.5.0 client tables but not traced field by field |
| `[1.2.6: <function>]` | rule or value taken from the 1.2.6 game server, used only as a reference (`rules126.py`, `data/rules126.json`, `data/addons126.json`) |

Content (items, monsters, NPCs, quests, skills, maps, water) is always the 0.5.0 one. Two data files are built
from other versions: `data/spawns.json` (positions from the 0.7.2 / 1.2.6 npcgen, filtered for the 0.5.0 map
by `tools/import_spawns_072.py`) and the two `*126.json` rule tables (made by the 1.2.6 extraction tools that
live in the 0.7.2 repository).

## Layout

```
./
├─ IniciarInstalador.bat         step 1: installs, verifies and prepares the client
├─ IniciarServidor.bat           step 2: starts the server (port 29050) and opens the game (-v = log every packet)
├─ RestaurarClienteOriginal.bat  undoes the changes made to the client
├─ Comandos.md                   chat commands, teleports, quest and skill masters
├─ server/                       server (Python 3, standard library only), adapted from the 0.7.2 project
│  ├─ pwserver/session.py          login, characters, 0.5.0 S2C adapter
│  ├─ pwserver/protocols.py        protocol ids and the 0.5.0 RoleInfo / GRoleInventory
│  ├─ pwserver/world.py            world: players, NPCs/monsters (habitat), combat, items, NPC services, skills
│  ├─ pwserver/gamedata.py         reader for the 0.5.0 elements.data
│  ├─ pwserver/equipment.py        0.5.0 equipment item bytes, 1.2.6 random addons
│  ├─ pwserver/tasks.py            reader for the 0.5.0 tasks.data (version 27)
│  ├─ pwserver/quests.py           quest engine, 0.5.0 quest messages
│  ├─ pwserver/water.py            water areas from the client's maps/world/bsdata
│  ├─ pwserver/terrain.py          terrain heights (t2bk versions 3 and 4)
│  ├─ pwserver/rules126.py         1.2.6 game rules (reference)
│  ├─ tests/fake_client.py         scripted login + enter world against a running server
│  ├─ config.json                  port and default birth point
│  └─ data/                        spawns.json, skills.json, rules126.json, addons126.json (pw.db: not included)
├─ tools/
│  ├─ abrir_jogo.bat               opens the game once the server listens (used by IniciarServidor.bat)
│  ├─ install_client.py            installs the client from data1.cab + data2.cab (--verify, --manifest)
│  ├─ client_0.5.0_closedbeta.sha256
│  ├─ setup_client.py              prepares the client for the local server
│  ├─ import_spawns_072.py         builds server/data/spawns.json (needs the 0.7.2 project next to this one)
│  ├─ pck.py                       .pck archives
│  └─ re/                          reverse-engineering scripts and the 0.5.0 tables
└─ pw-2005/                      game client (NOT included; installed here from the CDs)
```

## Uninstall

Run `RestaurarClienteOriginal.bat` and delete the project folder. Nothing is installed outside it.
