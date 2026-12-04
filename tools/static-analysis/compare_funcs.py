#!/usr/bin/env python3
"""Compare named functions between two ARM32 ELF builds, read-only.

Neither file is loaded or executed: both are parsed as bytes. A function is
reported IDENTICAL when it has the same size and the same instruction words.
Same-library relative branches stay byte-identical when caller and callee
shift by the same amount. Differing words are printed with disassembly.

It also compares the PluginApp vtable slot by slot (the symbol each slot's
relocation names), so slot claims such as +0x20 = post(Message const&) and
+0x78 = invokeCDSUpdate carry over only if the layout matches.

Usage: python3 -I compare_funcs.py DONOR.so CAR.so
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
    'getAssocAt',
    'removeKey',
    'removeAll',
]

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

VTABLES = ['_ZTVN3bmw9PluginAppE']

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

def main():
    a, b = Elf(sys.argv[1]), Elf(sys.argv[2])
    ta, tb, d = table(a), table(b), Dis()
    bad = 0
    for key in FUNCS:
        for sa in pick(ta, key):
            sb = tb.get(sa['name'])
            if not sb:
                print('MISSING  %s' % sa['name']); bad += 1; continue
            wa = a.b[a.v2o(sa['value'] & ~1):][:sa['size']]
            wb = b.b[b.v2o(sb['value'] & ~1):][:sb['size']]
            delta = (sb['value'] & ~1) - (sa['value'] & ~1)
            if sa['size'] == sb['size'] and wa == wb:
                print('IDENTICAL %-6d donor 0x%05x car 0x%05x (delta %+#x) %s' % (sa['size'], sa['value'], sb['value'], delta, sa['name']))
                continue
            bad += 1
            print('DIFFERENT donor %d @0x%x, car %d @0x%x %s' % (sa['size'], sa['value'], sb['size'], sb['value'], sa['name']))
            for i in range(0, min(len(wa), len(wb)), 4):
                if wa[i:i+4] != wb[i:i+4]:
                    print('   +0x%03x donor %-40s car %s' % (i, d.one(wa[i:i+4], (sa['value'] & ~1) + i)[1],
                                                         d.one(wb[i:i+4], (sb['value'] & ~1) + i)[1]))
    for name in VTABLES:
        va, vb = vtable_slots(a, name), vtable_slots(b, name)
        if va is None or vb is None:
            print('MISSING  %s' % name); bad += 1; continue
        if va == vb:
            print('IDENTICAL vtable %s (%d words)' % (name, len(va)))
            continue
        bad += 1
        print('DIFFERENT vtable %s (%d vs %d words)' % (name, len(va), len(vb)))
        for k in range(max(len(va), len(vb))):
            x = va[k] if k < len(va) else '-'
            y = vb[k] if k < len(vb) else '-'
            if x != y:
                print('   word %2d (+0x%02x from symbol) donor %s car %s' % (k, 4 * k, x, y))
    print('RESULT: %s' % ('all identical' if not bad else '%d function(s) differ or are missing' % bad))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
