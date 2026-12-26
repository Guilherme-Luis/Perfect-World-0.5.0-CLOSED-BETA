"""Ground height lookup from the client's Angelica terrain2 files (maps/<world>/<world>.trn2 + *_N.t2bk).

trn2: world 8192 x 11264 m centred on the origin, 88 sub-terrains (8 x 11) of 1024 m,
each split into 16 x 16 blocks of 64 m with a 2 m grid (33 x 33 vertices per block).
t2bk block: header (f32 ?, f32 ?, f32 scale, u32 flags, u32 csize[N]) + N zlib streams; stream 0 = 33*33
float heights. N = 3 in t2bk version 3 (0.5.0 Closed Beta), 4 in version 4 (0.7.2 public beta).
"""
import os, struct, zlib


class Terrain:
    def __init__(self, map_dir, name='world', order=('row_top', 'row_top', 'row_top')):
        self.dir = map_dir
        self.name = name
        h = open(os.path.join(map_dir, name + '.trn2'), 'rb').read()
        assert h[:4] == b'2NRT'
        self.width, self.length, self.block_size = struct.unpack_from('<3f', h, 8)
        self.grid = 2.0
        self.sub_size = 1024.0
        self.sub_cols = int(self.width // self.sub_size)
        self.sub_rows = int(self.length // self.sub_size)
        self.blocks_per_sub = int(self.sub_size // self.block_size)
        self.verts = int(self.block_size // self.grid) + 1
        self.order = order
        self._files = {}
        self._blocks = {}

    def _offsets(self, sub):
        if sub not in self._files:
            fn = os.path.join(self.dir, f'{self.name}_{sub + 1}.t2bk')
            data = open(fn, 'rb').read() if os.path.exists(fn) else None
            offs = struct.unpack_from(f'<{struct.unpack_from("<I", data, 8)[0]}I', data, 16) if data else None
            self._files[sub] = (data, offs)
        return self._files[sub]

    def _block(self, sub, blk):
        key = (sub, blk)
        if key not in self._blocks:
            data, offs = self._offsets(sub)
            if not data or blk >= len(offs):
                self._blocks[key] = None
            else:
                p = offs[blk]
                # t2bk version 3 (0.5.0 Closed Beta): 3 streams, 28-byte block header;
                # version 4 (0.7.2 public beta): 4 streams, 32-byte header. Stream 0 = heights in both.
                nstreams = 3 if struct.unpack_from('<I', data, 4)[0] <= 3 else 4
                hdr = struct.unpack_from('<3fI%dI' % nstreams, data, p)
                raw = zlib.decompress(data[p + 16 + 4 * nstreams:p + 16 + 4 * nstreams + hdr[4]])
                hs = struct.unpack(f'<{self.verts * self.verts}f', raw)
                self._blocks[key] = hs
        return self._blocks[key]

    def height(self, x, z):
        """Ground height at (x, z) or None outside the terrain."""
        fx = x + self.width / 2          # 0..width  (west -> east)
        fz = self.length / 2 - z         # 0..length (north -> south)
        if not (0 <= fx < self.width and 0 <= fz < self.length):
            return None
        sc, sr = int(fx // self.sub_size), int(fz // self.sub_size)
        sub = sr * self.sub_cols + sc
        lx, lz = fx - sc * self.sub_size, fz - sr * self.sub_size
        bc, br = int(lx // self.block_size), int(lz // self.block_size)
        blk = br * self.blocks_per_sub + bc
        hs = self._block(sub, blk)
        if hs is None:
            return None
        gx = (lx - bc * self.block_size) / self.grid
        gz = (lz - br * self.block_size) / self.grid
        ix, iz = min(int(gx), self.verts - 2), min(int(gz), self.verts - 2)
        tx, tz = gx - ix, gz - iz
        n = self.verts
        h00 = hs[iz * n + ix]; h01 = hs[iz * n + ix + 1]
        h10 = hs[(iz + 1) * n + ix]; h11 = hs[(iz + 1) * n + ix + 1]
        return (h00 * (1 - tx) + h01 * tx) * (1 - tz) + (h10 * (1 - tx) + h11 * tx) * tz
