"""Read MS Compound File / Word 97 piece-table text without Office or macros.

Only the main document story is indexed. Headers, comments and deleted stories
are intentionally not substituted for the document body.
"""
import struct

FREE = 0xFFFFFFFF
END = 0xFFFFFFFE


class CompoundFile:
    def __init__(self, data):
        if data[:8] != bytes.fromhex('d0cf11e0a1b11ae1'):
            raise ValueError('不是 OLE Word 文档')
        self.data = data
        self.sector_size = 1 << struct.unpack_from('<H', data, 30)[0]
        self.mini_size = 1 << struct.unpack_from('<H', data, 32)[0]
        self.cutoff = struct.unpack_from('<I', data, 56)[0]
        difat = list(struct.unpack_from('<109I', data, 76))
        sid, count = struct.unpack_from('<II', data, 68)
        seen = set()
        for _ in range(count):
            if sid >= END or sid in seen:
                break
            seen.add(sid)
            block = self.sector(sid)
            values = struct.unpack('<%dI' % (self.sector_size // 4), block)
            difat.extend(values[:-1])
            sid = values[-1]
        self.fat = []
        for sid in difat:
            if sid < END:
                self.fat.extend(struct.unpack('<%dI' % (self.sector_size // 4), self.sector(sid)))
        directory = self.read_chain(struct.unpack_from('<I', data, 48)[0])
        self.entries = {}
        for offset in range(0, len(directory) - 127, 128):
            entry = directory[offset:offset+128]
            name_size = struct.unpack_from('<H', entry, 64)[0]
            if not 2 <= name_size <= 64 or entry[66] == 0:
                continue
            name = entry[:name_size-2].decode('utf-16le', errors='replace')
            self.entries[name] = (entry[66], struct.unpack_from('<I', entry, 116)[0], struct.unpack_from('<Q', entry, 120)[0])
        root = next(e for e in self.entries.values() if e[0] == 5)
        self.mini_stream = self.read_chain(root[1])[:root[2]]
        mini = self.read_chain(struct.unpack_from('<I', data, 60)[0])
        self.mini_fat = struct.unpack('<%dI' % (len(mini)//4), mini) if mini else ()

    def sector(self, sid):
        start = (sid + 1) * self.sector_size
        block = self.data[start:start+self.sector_size]
        if not block:
            raise ValueError('OLE 扇区越界')
        return block.ljust(self.sector_size, b'\0')

    def read_chain(self, sid, mini=False):
        result, seen = [], set()
        table = self.mini_fat if mini else self.fat
        while sid < END:
            if sid in seen or sid >= len(table):
                raise ValueError('OLE 扇区链损坏')
            seen.add(sid)
            result.append(self.mini_stream[sid*self.mini_size:(sid+1)*self.mini_size] if mini else self.sector(sid))
            sid = table[sid]
        return b''.join(result)

    def stream(self, name):
        _, sid, size = self.entries[name]
        return self.read_chain(sid, mini=size < self.cutoff)[:size]


def extract_doc(data):
    cf = CompoundFile(data)
    word = cf.stream('WordDocument')
    flags = struct.unpack_from('<H', word, 10)[0]
    if flags & 0x100:
        raise ValueError('文件已加密，需先提供未加密副本')
    table = cf.stream('1Table' if flags & 0x200 else '0Table')
    # Locate FibRgFcLcb structurally, including Word versions with a longer FIB.
    pos = 32
    csw = struct.unpack_from('<H', word, pos)[0]
    pos += 2 + csw * 2
    cslw = struct.unpack_from('<H', word, pos)[0]
    lw_start = pos + 2
    main_length = struct.unpack_from('<I', word, lw_start + 3*4)[0]
    pos += 2 + cslw * 4
    pair_count = struct.unpack_from('<H', word, pos)[0]
    if pair_count < 34:
        raise ValueError('不支持的早期 Word 格式')
    fc_clx, lcb_clx = struct.unpack_from('<II', word, pos + 2 + 33*8)
    clx = table[fc_clx:fc_clx+lcb_clx]
    p = 0
    while p < len(clx) and clx[p] == 1:
        p += 3 + struct.unpack_from('<H', clx, p+1)[0]
    if p >= len(clx) or clx[p] != 2:
        raise ValueError('未找到 Word 正文 piece table')
    size = struct.unpack_from('<I', clx, p+1)[0]
    plc = clx[p+5:p+5+size]
    count = (len(plc)-4)//12
    positions = struct.unpack_from('<%dI' % (count+1), plc)
    chunks = []
    for i in range(count):
        cp_start, cp_end = positions[i:i+2]
        if cp_start >= main_length:
            break
        chars = min(cp_end, main_length)-cp_start
        fc = struct.unpack_from('<I', plc, 4*(count+1) + 8*i + 2)[0]
        compressed = bool(fc & 0x40000000)
        offset = fc & 0x3FFFFFFF
        if compressed:
            offset //= 2
            text = word[offset:offset+chars].decode('cp1252', errors='replace')
        else:
            text = word[offset:offset+chars*2].decode('utf-16le', errors='replace')
        chunks.append(text)
    text = ''.join(chunks)
    # Word fields: keep displayed results, omit field codes.
    import re
    for _ in range(5):
        text = re.sub('\x13[^\x13\x14\x15]*\x14([^\x13\x15]*)\x15', r'\1', text)
    text = re.sub('\x13[^\x15]*\x15', '', text)
    return text.replace('\r', '\n').replace('\x07', '\t').replace('\x0b', '\n').replace('\x0c', '\n')
