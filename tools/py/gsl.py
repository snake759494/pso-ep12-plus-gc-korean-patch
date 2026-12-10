"""GSL archive (PSO GC): 48-byte entries [name 32][u32 BE sector(0x800)][u32 BE size][8 pad]."""
import struct


def parse(d):
    ents = []
    i = 0
    while True:
        n = d[i:i + 32].split(b'\0')[0]
        if not n:
            break
        off, size = struct.unpack_from('>II', d, i + 32)
        ents.append([n.decode('latin1'), off * 0x800, size])
        i += 48
    return ents


def rebuild(d, repl):
    """repl: name -> bytes. Returns new archive bytes (or None if nothing replaced)."""
    ents = parse(d)
    if not any(e[0] in repl for e in ents):
        return None
    hdr = min(e[1] for e in ents)
    out = bytearray(d[:hdr])
    order = sorted(range(len(ents)), key=lambda k: ents[k][1])
    for k in order:
        name, off, size = ents[k]
        data = repl.get(name, d[off:off + size])
        out += b'\0' * (-len(out) % 0x800)
        struct.pack_into('>II', out, k * 48 + 32, len(out) // 0x800, len(data))
        out += data
    out += b'\0' * (-len(out) % 0x800)
    return bytes(out)
