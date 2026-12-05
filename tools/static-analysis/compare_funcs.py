#!/usr/bin/env python3
"""Compare named functions between two ARM32 ELF builds, read-only.

Neither file is loaded or executed: both are parsed as bytes. A function is
reported IDENTICAL when it has the same size and the same instruction words.
Same-library relative branches stay byte-identical when caller and callee
shift by the same amount. Differing words are printed with disassembly.

A differing word is reported RELOCATED, not DIFFERENT, only when all of the
following hold (anything else stays DIFFERENT):

- the function is ARM code (not Thumb) and the sizes match;
- the word is a literal read by exactly one PC-relative reference in the
  function, an unconditional word LDR into Rt, and no other PC-relative load
  or ADR touches it;
- within the next four instructions, with no branch, load/store-multiple or
  other use of Rt in between, an unconditional `ADD Rd, PC, Rt` (or
  `ADD Rd, Rt, PC`) turns the literal into an address;
- the LDR and ADD words are identical in both builds, and the resulting
  address resolves, in both builds, either to the same GOT slot or to the
  same defined symbol;
- for a GOT address, every GOT slot that a word-aligned literal of this
  function (identical in both builds) could index from it resolves to the
  same symbol or location in both builds.

It also compares the PluginApp vtable slot by slot (the symbol each slot's
relocation names), so slot claims such as +0x20 = post(Message const&) and
+0x78 = invokeCDSUpdate carry over only if the layout matches.

With `--set core` it compares CoreFramework instead: every
`AbstractHandler`, `Dispatcher`, `IDispatcher` and `Looper` function defined
in the donor, and those four classes' vtables.

Usage: python3 -I compare_funcs.py [--set app|core] DONOR.so CAR.so
"""
import struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from armdis import Elf, Dis

FUNCS = [
    'invokeCDSUpdate',
    'cdsRemovePropertyChangedEventHandler',
    'cdsAddPropertyChangedEventHandler',
    '_ZN3bmw9PluginApp13handleMessageERKNS_7MessageE',
    '_ZN3bmw16PluginAppHandler7enqueueERKNS_7MessageE',
    '_ZN3bmw16PluginAppHandler8dispatchEv',
    '_ZN3bmw16PluginAppHandler13handleMessageERKNS_7MessageE',
    '_ZN3bmw16PluginAppHandler4stopEPNS_8RunnableE',
    '_ZN3bmw16PluginAppHandler5startEv',
    '_ZN3bmw9PluginApp4postERKNS_7MessageE',
    '_ZN3bmw16PluginAppHandler4postERKNS_7MessageE',
    '_ZThn4_N3bmw9PluginApp13handleMessageERKNS_7MessageE',
    '_ZN3bmw16PluginAppHandlerD0Ev',
    '_ZN3bmw16PluginAppHandlerD1Ev',
    '_ZN3bmw16PluginAppHandlerD2Ev',
    'getAssocAt',
    'removeKey',
    'removeAll',
]

VTABLES = ['_ZTVN3bmw9PluginAppE']

CORE_PREFIXES = ('_ZN3bmw15AbstractHandler', '_ZN3bmw10Dispatcher',
                 '_ZN3bmw11IDispatcher', '_ZN3bmw6Looper')
CORE_VTABLES = ['_ZTVN3bmw15AbstractHandlerE', '_ZTVN3bmw10DispatcherE',
                '_ZTVN3bmw11IDispatcherE', '_ZTVN3bmw6LooperE']

AL = 0xE
R_ARM_RELATIVE = 23

# ---------------------------------------------------------------- decoding

def ldr_literal(w, pc):
    """Unconditional word LDR (literal), A1: (Rt, literal address) or None."""
    if w >> 28 != AL or (w & 0x0f7f0000) != 0x051f0000:
        return None
    imm = w & 0xfff
    return (w >> 12) & 15, pc + 8 + (imm if w & (1 << 23) else -imm)

def pc_refs(w, pc):
    """Byte ranges [lo, hi) that any PC-relative load/store or ADR at pc touches."""
    out = []
    up = bool(w & (1 << 23))
    if (w & 0x0e0f0000) == 0x040f0000:                      # LDR/STR(B) imm, Rn=PC
        imm = w & 0xfff
        a = pc + 8 + (imm if up else -imm)
        out.append((a, a + 4))
    if (w & 0x0e4f0090) == 0x004f0090 and (w & 0x60):       # LDRH/SH/SB/D imm, Rn=PC
        imm = ((w >> 4) & 0xf0) | (w & 0xf)
        a = pc + 8 + (imm if up else -imm)
        out.append((a, a + 8))
    if (w & 0x0e0f0e00) == 0x0c0f0a00:                      # VLDR/VSTR, Rn=PC
        imm = (w & 0xff) * 4
        a = pc + 8 + (imm if up else -imm)
        out.append((a, a + 8))
    if (w & 0x0fef0000) in (0x028f0000, 0x024f0000):        # ADR (ADD/SUB imm, Rn=PC)
        rot, imm8 = ((w >> 8) & 0xf) * 2, w & 0xff
        imm = ((imm8 >> rot) | (imm8 << (32 - rot))) & 0xffffffff if rot else imm8
        a = pc + 8 + (imm if (w & 0x0fef0000) == 0x028f0000 else -imm)
        out.append((a, a + 1))
    return out

def add_pc(w, rt):
    """Rd if w is an unconditional, non-flag-setting ADD Rd, PC, Rt (either order)."""
    if w >> 28 != AL or (w & 0x0ff00ff0) != 0x00800000:
        return None
    rn, rd, rm = (w >> 16) & 15, (w >> 12) & 15, w & 15
    if rd == 15 or {rn, rm} != {15, rt} or rt == 15:
        return None
    return rd

def touches_reg(w, r):
    """Conservative: True if any common register field, branch or LDM/STM could involve r."""
    if (w >> 25) & 7 in (4, 5):                             # LDM/STM, B/BL
        return True
    return r in ((w >> 16) & 15, (w >> 12) & 15, (w >> 8) & 15, w & 15)

# ---------------------------------------------------------------- views

class ElfView:
    """The read-only facts the classifier needs from one ELF."""

    def __init__(self, elf):
        self.e = elf
        self.rel = {}
        rd = elf.sec('.rel.dyn')
        for i in range(rd['size'] // 8 if rd else 0):
            off, info = struct.unpack_from('<II', elf.b, rd['off'] + i * 8)
            self.rel[off] = (info & 0xff, elf.syms[info >> 8]['name'] if info >> 8 else None)
        for off, name in getattr(elf, 'gotplt', {}).items():
            self.rel[off] = (22, name)
        self.names = {}
        for s in elf.syms:
            if s['value'] and s['shn']:
                self.names.setdefault(s['value'] & ~1, set()).add(s['name'])
        g = elf.sec('.got')
        self.got = (g['addr'], g['size']) if g else None

    def word(self, addr):
        return struct.unpack_from('<I', self.e.b, self.e.v2o(addr))[0]

    def symbol_at(self, addr):
        n = self.names.get(addr)
        return frozenset(n) if n else None

    def section_offset(self, addr):
        for s in self.e.secs:
            if s.get('n') and s['addr'] and s['addr'] <= addr < s['addr'] + s['size']:
                return (s['n'], addr - s['addr'])
        return None

    def slot_identity(self, off):
        """What GOT slot +off names: a symbol, a local location, or a header slot."""
        a = self.got[0] + off
        r = self.rel.get(a)
        if r and r[1]:
            return ('symbol', r[1])
        if r and r[0] == R_ARM_RELATIVE:
            c = self.word(a)
            return ('local', self.symbol_at(c) or self.section_offset(c))
        if r is None and off < 12:
            return ('header', off)
        return None

def got_offset(view, addr):
    if view.got and view.got[0] <= addr < view.got[0] + view.got[1]:
        return addr - view.got[0]
    return None

# ---------------------------------------------------------------- classification

def classify_word(va, start_a, vb, start_b, size, off):
    """('RELOCATED', reason) or ('DIFFERENT', reason) for one differing word."""
    if start_a & 1 or start_b & 1:
        return 'DIFFERENT', 'Thumb function'
    lit_a, lit_b = start_a + off, start_b + off
    users = []
    for i in range(0, size, 4):
        wa = va.word(start_a + i)
        for lo, hi in pc_refs(wa, start_a + i):
            if lo < lit_a + 4 and lit_a < hi:
                users.append(i)
    if len(users) != 1:
        return 'DIFFERENT', 'literal has %d PC-relative references' % len(users)
    i = users[0]
    if va.word(start_a + i) != vb.word(start_b + i):
        return 'DIFFERENT', 'literal load differs'
    ld = ldr_literal(va.word(start_a + i), start_a + i)
    if not ld or ld[1] != lit_a:
        return 'DIFFERENT', 'literal is not read by an unconditional word LDR'
    rt = ld[0]
    target = None
    for j in range(i + 4, min(i + 20, size), 4):
        wa = va.word(start_a + j)
        if wa != vb.word(start_b + j):
            return 'DIFFERENT', 'instruction after the literal load differs'
        if add_pc(wa, rt) is not None:
            ta = (start_a + j + 8 + va.word(lit_a)) & 0xffffffff
            tb = (start_b + j + 8 + vb.word(lit_b)) & 0xffffffff
            target = (ta, tb)
            break
        if touches_reg(wa, rt):
            break
    if not target:
        return 'DIFFERENT', 'literal is not turned into an address by ADD PC'
    ta, tb = target
    ga, gb = got_offset(va, ta), got_offset(vb, tb)
    if ga is not None or gb is not None:
        if ga != gb:
            return 'DIFFERENT', 'GOT offsets differ (%r vs %r)' % (ga, gb)
        ida, idb = va.slot_identity(ga), vb.slot_identity(gb)
        if ida is None or ida != idb:
            return 'DIFFERENT', 'GOT slot +0x%x does not match' % ga
        used = []
        for k in range(0, size, 4):
            wa = va.word(start_a + k)
            ld2 = ldr_literal(wa, start_a + k)
            if not ld2 or not (start_a <= ld2[1] < start_a + size) or ld2[1] == lit_a:
                continue
            v = va.word(ld2[1])
            if v != vb.word(start_b + (ld2[1] - start_a)):
                continue
            idx = ga + v
            if v % 4 or not (0 <= idx < va.got[1]) or idx >= vb.got[1]:
                continue
            sa, sb = va.slot_identity(idx), vb.slot_identity(idx)
            if sa is None or sa != sb:
                return 'DIFFERENT', 'GOT slot +0x%x indexed via literal 0x%x does not match' % (idx, v)
            used.append('+0x%x %s' % (idx, sa[1] if sa[0] == 'symbol' else sa))
        return 'RELOCATED', 'GOT+0x%x in both (%s); indexed slots: %s' % (
            ga, ida[1] if ida[0] == 'symbol' else ida[0], ', '.join(sorted(set(used))) or 'none')
    na, nb = va.symbol_at(ta), vb.symbol_at(tb)
    if na and na == nb:
        return 'RELOCATED', 'symbol %s in both' % '/'.join(sorted(na))
    return 'DIFFERENT', 'address does not resolve to the same GOT slot or symbol'

def compare_function(va, start_a, size_a, vb, start_b, size_b):
    """Return (status, [(off, verdict, reason)]) with status IDENTICAL/RELOCATED/DIFFERENT."""
    if size_a != size_b:
        return 'DIFFERENT', [(None, 'DIFFERENT', 'sizes differ')]
    ca, cb = start_a & ~1, start_b & ~1        # symbol values carry the Thumb bit
    diffs = [o for o in range(0, size_a, 4) if va.word(ca + o) != vb.word(cb + o)]
    if not diffs:
        return 'IDENTICAL', []
    notes = [(o,) + classify_word(va, start_a, vb, start_b, size_a, o) for o in diffs]
    return ('RELOCATED' if all(n[1] == 'RELOCATED' for n in notes) else 'DIFFERENT'), notes

# ---------------------------------------------------------------- ELF driver

def table(e):
    t = {}
    for s in e.syms:
        if s['type'] == 2 and s['value']:
            t.setdefault(s['name'], s)
    return t

def pick(t, key):
    if key in t:
        return [t[key]]
    # Restrict to the CDS delegate map for the map helpers.
    return [s for n, s in t.items() if key in n and ('PluginApp' in n or 'MapINS_11BasicStringIcEENS_8DelegateIbRKNS1_ItEEvvvEEE' in n)]

def selection(which, t):
    """(list of donor symbols to compare, vtable names) for a comparison set."""
    if which == 'core':
        funcs = sorted((s for n, s in t.items() if n.startswith(CORE_PREFIXES)), key=lambda s: s['value'])
        return funcs, CORE_VTABLES
    if which == 'app':
        return [s for key in FUNCS for s in pick(t, key)], VTABLES
    raise SystemExit('unknown set %r (use app or core)' % which)

def vtable_slots(e, name):
    """Symbol named by each word's relocation (or the raw word) in a vtable."""
    v = next((s for s in e.syms if s['name'] == name and s['value']), None)
    if not v:
        return None
    rd = e.sec('.rel.dyn')
    rel = {}
    for i in range(rd['size'] // 8 if rd else 0):
        off, info = struct.unpack_from('<II', e.b, rd['off'] + i * 8)
        rel[off] = e.syms[info >> 8]['name'] if info >> 8 else None
    out = []
    for k in range(v['size'] // 4):
        a = v['value'] + 4 * k
        out.append(rel.get(a) or '0x%08x' % struct.unpack_from('<I', e.b, e.v2o(a))[0])
    return out

def main(argv):
    which = 'app'
    if argv[:1] == ['--set']:
        which, argv = argv[1], argv[2:]
    if len(argv) != 2:
        raise SystemExit('usage: compare_funcs.py [--set app|core] DONOR.so CAR.so')
    a, b = Elf(argv[0]), Elf(argv[1])
    va, vb = ElfView(a), ElfView(b)
    ta, tb = table(a), table(b)
    funcs, vtables = selection(which, ta)
    d = None
    bad = relocated = 0
    for sa in funcs:
        sb = tb.get(sa['name'])
        if not sb:
            print('MISSING  %s' % sa['name']); bad += 1; continue
        pa, pb = sa['value'], sb['value']
        status, notes = compare_function(va, pa, sa['size'], vb, pb, sb['size'])
        delta = (pb & ~1) - (pa & ~1)
        if status == 'IDENTICAL':
            print('IDENTICAL %-6d donor 0x%05x car 0x%05x (delta %+#x) %s' % (sa['size'], pa, pb, delta, sa['name']))
            continue
        if status == 'RELOCATED':
            relocated += 1
            print('RELOCATED %-6d donor 0x%05x car 0x%05x (delta %+#x) %s' % (sa['size'], pa, pb, delta, sa['name']))
        else:
            bad += 1
            print('DIFFERENT donor %d @0x%x, car %d @0x%x %s' % (sa['size'], pa, sb['size'], pb, sa['name']))
        d = d or Dis()
        for off, verdict, reason in notes:
            if off is None:
                print('   %s: %s' % (verdict, reason)); continue
            wa, wb = va.word((pa & ~1) + off), vb.word((pb & ~1) + off)
            print('   +0x%03x donor %08x car %08x %-9s %s' % (off, wa, wb, verdict, reason))
            if verdict == 'DIFFERENT':
                print('          donor %-40s car %s' % (d.one(struct.pack('<I', wa), (pa & ~1) + off)[1],
                                                     d.one(struct.pack('<I', wb), (pb & ~1) + off)[1]))
    for name in vtables:
        sa, sb = vtable_slots(a, name), vtable_slots(b, name)
        if sa is None or sb is None:
            print('MISSING  %s' % name); bad += 1; continue
        if sa == sb:
            print('IDENTICAL vtable %s (%d words)' % (name, len(sa)))
            continue
        bad += 1
        print('DIFFERENT vtable %s (%d vs %d words)' % (name, len(sa), len(sb)))
        for k in range(max(len(sa), len(sb))):
            x = sa[k] if k < len(sa) else '-'
            y = sb[k] if k < len(sb) else '-'
            if x != y:
                print('   word %2d (+0x%02x from symbol) donor %s car %s' % (k, 4 * k, x, y))
    if bad:
        print('RESULT: %d function(s) differ or are missing' % bad)
    elif relocated:
        print('RESULT: all identical apart from %d function(s) with relocated literals only' % relocated)
    else:
        print('RESULT: all identical')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
