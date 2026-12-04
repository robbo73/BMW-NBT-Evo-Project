#!/usr/bin/env python3
"""Read-only static ARM32 disassembly of an ELF via LLVM's C API.

The target file is only read as bytes; it is never loaded or executed.
Usage: armdis.py FILE syms REGEX | func NAME_OR_ADDR [LEN] | plt
"""
import ctypes, re, struct, subprocess, sys

def demangle(names):
    out = subprocess.run(['c++filt'], input='\n'.join(names), capture_output=True, text=True).stdout
    return out.split('\n')

class Elf:
    def __init__(self, path):
        self.b = open(path, 'rb').read()
        b = self.b
        assert b[:4] == b'\x7fELF' and b[4] == 1 and b[5] == 1, 'need ELF32 LE'
        (self.shoff,) = struct.unpack_from('<I', b, 0x20)
        self.shentsize, self.shnum, self.shstrndx = struct.unpack_from('<HHH', b, 0x2e)
        (self.phoff,) = struct.unpack_from('<I', b, 0x1c)
        self.phentsize, self.phnum = struct.unpack_from('<HH', b, 0x2a)
        self.secs = []
        for i in range(self.shnum):
            f = struct.unpack_from('<IIIIIIIIII', b, self.shoff + i * self.shentsize)
            self.secs.append(dict(name=f[0], type=f[1], addr=f[3], off=f[4], size=f[5], link=f[6], entsize=f[9]))
        if self.secs:
            st = self.secs[self.shstrndx]
            for s in self.secs:
                s['n'] = self.cstr(st['off'] + s['name'])
        self.syms = self.load_syms()
        self.plt = self.load_plt()

    def cstr(self, o):
        return self.b[o:self.b.index(b'\0', o)].decode('latin1')

    def sec(self, name):
        return next((s for s in self.secs if s.get('n') == name), None)

    def v2o(self, va):
        for i in range(self.phnum):
            p = struct.unpack_from('<IIIIIIII', self.b, self.phoff + i * self.phentsize)
            if p[0] == 1 and p[2] <= va < p[2] + p[4]:
                return p[1] + va - p[2]
        raise ValueError(hex(va))

    def load_syms(self):
        out = []
        ds = self.sec('.dynsym')
        if not ds:
            return out
        stroff = self.secs[ds['link']]['off']
        for i in range(ds['size'] // 16):
            n, v, sz, info, oth, shn = struct.unpack_from('<IIIBBH', self.b, ds['off'] + i * 16)
            out.append(dict(i=i, name=self.cstr(stroff + n), value=v, size=sz, type=info & 15, bind=info >> 4, shn=shn))
        return out

    def load_plt(self):
        """Map PLT stub addresses to imported names via .rel.plt order."""
        rp, plt = self.sec('.rel.plt'), self.sec('.plt')
        res = {}
        if not rp or not plt:
            return res
        relocs = [struct.unpack_from('<II', self.b, rp['off'] + i * 8) for i in range(rp['size'] // 8)]
        # ARM PLT: 20-byte header then 12-byte entries, one per R_ARM_JUMP_SLOT, in order.
        for k, (off, info) in enumerate(relocs):
            res[plt['addr'] + 20 + 12 * k] = (self.syms[info >> 8]['name'], off)
        self.gotplt = {off: self.syms[info >> 8]['name'] for off, info in relocs}
        return res

class Dis:
    def __init__(self):
        L = ctypes.CDLL('/usr/lib/x86_64-linux-gnu/libLLVM-12.so')
        for f in ('LLVMInitializeARMTargetInfo', 'LLVMInitializeARMTargetMC', 'LLVMInitializeARMDisassembler'):
            getattr(L, f)()
        L.LLVMCreateDisasm.restype = ctypes.c_void_p
        L.LLVMCreateDisasm.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
        L.LLVMDisasmInstruction.restype = ctypes.c_size_t
        L.LLVMDisasmInstruction.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_char_p, ctypes.c_size_t]
        self.L = L
        self.ctx = L.LLVMCreateDisasm(b'armv7-unknown-unknown-eabi', None, 0, None, None)
        assert self.ctx

    def one(self, code, pc):
        buf = ctypes.create_string_buffer(256)
        n = self.L.LLVMDisasmInstruction(self.ctx, code, len(code), pc, buf, 256)
        return n, buf.value.decode().strip().replace('\t', ' ')

def disasm(e, d, start, length, names):
    o = e.v2o(start)
    code = e.b[o:o + length]
    pc, i = start, 0
    while i < len(code):
        chunk = code[i:i + 4]
        n, t = d.one(chunk, pc)
        if n == 0:
            t, n = '.word 0x%08x' % struct.unpack('<I', chunk.ljust(4, b'\0'))[0], 4
        m = re.match(r'(bl|blx|b)(\w*)\s+#(-?\d+)$', t)
        note = ''
        if m:
            tgt = pc + 8 + int(m.group(3))
            t = '%s%s 0x%x' % (m.group(1), m.group(2), tgt)
            note = names.get(tgt) or (e.plt.get(tgt, ('',))[0])
        m2 = re.match(r'ldr\w*\s+(\w+), \[pc, #(-?\d+)\]$', t)
        if m2:
            lit = pc + 8 + int(m2.group(2))
            try:
                (val,) = struct.unpack_from('<I', e.b, e.v2o(lit))
                note = 'lit=0x%x' % val
            except Exception:
                pass
        print('%8x: %08x  %-44s %s' % (pc, struct.unpack('<I', chunk)[0], t, note))
        pc += n; i += n

def main():
    e = Elf(sys.argv[1])
    cmd = sys.argv[2]
    funcs = [s for s in e.syms if s['type'] == 2 and s['value']]
    dem = dict(zip([s['name'] for s in funcs], demangle([s['name'] for s in funcs])))
    names = {s['value'] & ~1: dem[s['name']] for s in funcs}
    if cmd == 'syms':
        rx = re.compile(sys.argv[3])
        for s in sorted(funcs, key=lambda s: s['value']):
            if rx.search(dem[s['name']]) or rx.search(s['name']):
                print('0x%06x %5d %s' % (s['value'], s['size'], dem[s['name']]))
    elif cmd == 'plt':
        for a, (n, _) in sorted(e.plt.items()):
            print('0x%06x %s' % (a, demangle([n])[0]))
    elif cmd == 'func':
        key = sys.argv[3]
        if key.startswith('0x'):
            start = int(key, 16)
            s = next((s for s in funcs if s['value'] & ~1 == start), None)
        else:
            rx = re.compile(key)
            cands = [s for s in funcs if rx.search(dem[s['name']])]
            assert len(cands) == 1, [dem[c['name']] for c in cands]
            s = cands[0]; start = s['value'] & ~1
        length = int(sys.argv[4], 0) if len(sys.argv) > 4 else s['size']
        print('== 0x%x size %d %s' % (start, s['size'] if s else -1, dem[s['name']] if s else '?'))
        disasm(e, Dis(), start, length, names)

if __name__ == '__main__':
    main()
