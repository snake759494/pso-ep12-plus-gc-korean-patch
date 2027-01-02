"""issue #3: weapons with five attributes (up to 100% each, 500% in total)

An item keeps three (type, value) byte pairs at +6..+11.  A weapon with five attributes is stored as
    +6 = 0x46 (a type the game never uses), +7..+11 = Native, A.Beast, Machine, Dark, Hit (0..100)
patch_read():  every place that reads the pairs understands both layouts (both builds, so saves can be moved)
patch_tekker(): the tekker can add the missing attributes (Plus Tweak build only)
The code goes into a new DOL text section between the stack and the heap (the start of the heap is moved up).
Do not put it over "unused" functions: movie.rel calls functions of the DOL that the DOL itself never calls."""
import struct
from keystone import Ks, KS_ARCH_PPC, KS_MODE_PPC32, KS_MODE_BIG_ENDIAN

CAVE, CAVE_END = 0x805F1940, 0x805F1F40          # old start of the heap, new start
READ = CAVE, CAVE + 0x380
TEK = CAVE + 0x380, CAVE_END

READ_ASM = {
    # damage: r29 attacker (pairs at +0x110), r28 target (+0x2e4 = 1/2/4/8), f5 factor
    0x800142B4: (0x7C0903A6, '''
        lbz 4, 0x110(29); cmplwi 4, 0x46; bne o0
        lwz 4, 0x2e4(28); cntlzw 5, 4; subfic 5, 5, 32
        cmplwi 5, 0; beq e0; cmplwi 5, 4; bgt e0
        addi 0, 5, -1; li 6, 1; slw 6, 6, 0; cmpw 6, 4; bne e0
        add 5, 5, 29; lbz 0, 0x110(5)
        xoris 0, 0, 0x8000; stw 0, 0x2c(1); lis 0, 0x4330; stw 0, 0x28(1)
        lfd 1, 0x28(1); fsubs 1, 1, 2; lfs 3, -0x7fac(2); lfs 0, -0x7fbc(2)
        fmadds 0, 3, 1, 0; fmuls 5, 5, 0
        e0: b 0x80014420
        o0: mtctr 0; b 0x800142b8'''),
    # does the weapon have the attribute of this enemy
    0x802BD374: (0x3BA00000, '''
        lbz 0, 0x110(28); cmplwi 0, 0x46; bne o1
        lbz 0, 0x111(28); cmpwi 0, 0; beq a1; ori 30, 30, 1
        a1: lbz 0, 0x112(28); cmpwi 0, 0; beq a2; ori 30, 30, 2
        a2: lbz 0, 0x113(28); cmpwi 0, 0; beq a3; ori 30, 30, 4
        a3: lbz 0, 0x114(28); cmpwi 0, 0; beq a4; ori 30, 30, 8
        a4: b 0x802bd3d8
        o1: li 29, 0; b 0x802bd378'''),
    # attribute window: r24 pairs, r25 callback, r30 r29 r28 r27 r26 rows
    0x802542E8: (0x3BE00000, '''
        lbz 0, 0(24); cmplwi 0, 0x46; bne o2
        ''' + ''.join('mr 3, %d; lbz 4, %d(24); mr 12, 25; bl 0x80396680; nop\n' % (30 - i, i + 1) for i in range(5)) + '''
        b 0x802543b4
        o2: li 31, 0; b 0x802542ec'''),
    # Hit -> ATA
    0x8010C40C: (0x3B400000, '''
        lbz 0, 6(28); cmplwi 0, 0x46; bne o3
        lbz 4, 0xb(28); mulli 4, 4, 10; mr 3, 29; bl 0x8010b808; b 0x8010c44c
        o3: li 26, 0; b 0x8010c410'''),
    # price: 100 per slot + sum of the values
    0x8010E07C: (0x7C0903A6, '''
        lbz 4, 6(31); cmplwi 4, 0x46; bne o4
        li 29, 300
        ''' + ''.join('lbz 0, %d(31); add 29, 29, 0\n' % i for i in range(7, 12)) + '''
        b 0x8010e0b8
        o4: mtctr 0; b 0x8010e080'''),
}
TEK_ASM = '''
    stwu 1, -0x30(1); mflr 0; stw 0, 0x34(1); stmw 28, 0x20(1)
    mr 31, 3; bl 0x802153ec
    lbz 0, 0(31); cmpwi 0, 0; bne out
    lbz 0, 6(31); cmplwi 0, 0x46; beq out
    mr 3, 31; bl 0x8010c690; cmpwi 3, 0; bne out
    mr 3, 31; bl 0x8010cc58; cmpwi 3, 0; bne out
    mr 3, 31; bl 0x8010ea28; cmplwi 3, 0; beq out
    lbz 0, 0x27(3); andi. 0, 0, 8; bne out
    li 0, 0; stw 0, 8(1); stw 0, 0xc(1)
    li 30, 0; li 5, 3; mr 4, 31
  l1: lbz 3, 6(4); lbz 0, 7(4); cmplwi 3, 0; beq n1; cmplwi 3, 5; bgt out
    extsb. 0, 0; blt out; beq n1
    addi 6, 1, 8; stbx 0, 6, 3; li 30, 1
  n1: addi 4, 4, 2; addi 5, 5, -1; cmpwi 5, 0; bne l1
    cmpwi 30, 0; beq out
    li 29, 1; li 30, 0
  l2: addi 28, 1, 8; add 28, 28, 29; lbz 0, 0(28); cmpwi 0, 0; bne n2
    bl 0x8039c4b0; andi. 0, 3, 0x10; beq n2
    bl 0x8039c4b0; srwi 3, 3, 3; li 4, 5; divwu 0, 3, 4; mullw 0, 0, 4; subf 3, 0, 3
  l3: addi 3, 3, 1; cmpwi 3, 5; ble k3; li 3, 1
  k3: addi 4, 1, 8; lbzx 0, 4, 3; cmpwi 0, 0; beq l3
    stb 0, 0(28); li 30, 1
  n2: addi 29, 29, 1; cmpwi 29, 5; ble l2
    cmpwi 30, 0; beq out
    li 0, 0x46; stb 0, 6(31)
    lbz 0, 9(1); stb 0, 7(31); lbz 0, 10(1); stb 0, 8(31); lbz 0, 11(1); stb 0, 9(31)
    lbz 0, 12(1); stb 0, 10(31); lbz 0, 13(1); stb 0, 11(31)
  out: lmw 28, 0x20(1); lwz 0, 0x34(1); mtlr 0; addi 1, 1, 0x30; blr'''


def _asm(src, va):
    ks = Ks(KS_ARCH_PPC, KS_MODE_PPC32 | KS_MODE_BIG_ENDIAN)
    b, _ = ks.asm(src, va)
    return bytes(b)


def _off(d, va):
    h = struct.unpack('>18I18I18I', d[:216])
    for i in range(18):
        if h[36 + i] and h[18 + i] <= va < h[18 + i] + h[36 + i]:
            return h[i] + va - h[18 + i]


def _word(d, va, old, new):
    o = _off(d, va)
    assert struct.unpack_from('>I', d, o)[0] == old, hex(va)
    struct.pack_into('>I', d, o, new)


def _section(d):
    if struct.unpack_from('>I', d, 0x90 + 4 * 2)[0]:
        return
    d += bytes(-len(d) % 32)
    for o, v in ((0, len(d)), (0x48, CAVE), (0x90, CAVE_END - CAVE)):
        struct.pack_into('>I', d, o + 4 * 2, v)          # text section 2
    d += bytes(CAVE_END - CAVE)
    # OSInit: OSSetArenaLo((0x805F1928 + 0x1F) & ~0x1F)
    _word(d, 0x8036F924, 0x3803001F, 0x3803001F + CAVE_END - CAVE)


def patch_read(d):
    _section(d)
    at, end = READ
    for va, (old, src) in READ_ASM.items():
        b = _asm(src, at)
        assert at + len(b) <= end, hex(at + len(b))
        o = _off(d, at)
        d[o:o + len(b)] = b
        _word(d, va, old, 0x48000000 | (at - va) & 0x3FFFFFC)
        at += len(b)


def patch_tekker(d):
    _section(d)
    at, end = TEK
    b = _asm(TEK_ASM, at)
    assert at + len(b) <= end, hex(at + len(b))
    o = _off(d, at)
    d[o:o + len(b)] = b
    va = 0x802157F4
    _word(d, va, 0x48000001 | (0x802153EC - va) & 0x3FFFFFC, 0x48000001 | (at - va) & 0x3FFFFFC)

