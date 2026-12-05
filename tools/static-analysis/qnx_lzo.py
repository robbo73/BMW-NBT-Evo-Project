#!/usr/bin/env python3
"""Read-only decoder for a QNX `deflate` LZO container (format as observed).

Header (32 bytes): signature ``00 e9 'LZO' ff 1a ac``, four LE words, block
size (LE u32) at 24 and total unpacked size (LE u32) at 28. Then blocks:
unpacked length (BE u32), packed length (BE u32), data. A block whose packed
length equals its unpacked length is stored; otherwise it is LZO1X. The data
is only decoded in memory; nothing is executed.

Usage: python3 -I qnx_lzo.py FILE   # prints unpacked size and SHA-256
"""
import hashlib
import struct
import sys


def lzo1x(src, ip, end, out_len):
    if not 0 <= ip <= end <= len(src) or out_len < 0:
        raise ValueError('invalid LZO block bounds')
    dst = bytearray()

    def read_byte():
        nonlocal ip
        if ip == end:
            raise ValueError('truncated LZO block')
        value = src[ip]
        ip += 1
        return value

    def require_output(n):
        if n > out_len - len(dst):
            raise ValueError('LZO output exceeds declared block length')

    def copy_literals(n):
        nonlocal ip
        if n > end - ip:
            raise ValueError('truncated LZO literal run')
        require_output(n)
        dst.extend(src[ip:ip + n])
        ip += n

    def extended_length(base):
        value = read_byte()
        while value == 0:
            base += 255
            value = read_byte()
        return base + value

    def copy_match(pos, n):
        if pos < 0:
            raise ValueError('lookbehind overrun')
        require_output(n)
        dist = len(dst) - pos
        if dist >= n:
            dst.extend(dst[pos:pos + n])
        else:
            for k in range(n):
                dst.append(dst[pos + k])

    state = 'start'
    t = 0
    while True:
        if state == 'start':
            t = read_byte()
            if t > 17:
                t -= 17
                if t < 4:
                    state = 'match_next'
                    continue
                copy_literals(t)
                state = 'first_literal_run'
                continue
            ip -= 1
            state = 'loop'
            continue
        if state == 'loop':
            t = read_byte()
            if t >= 16:
                state = 'match'
                continue
            if t == 0:
                t = extended_length(15)
            copy_literals(t + 3)
            state = 'first_literal_run'
            continue
        if state == 'first_literal_run':
            t = read_byte()
            if t >= 16:
                state = 'match'
                continue
            pos = len(dst) - (1 + 0x0800) - (t >> 2) - (read_byte() << 2)
            copy_match(pos, 3)
            state = 'match_done'
            continue
        if state == 'match':
            if t >= 64:
                pos = len(dst) - 1 - ((t >> 2) & 7) - (read_byte() << 3)
                copy_match(pos, (t >> 5) - 1 + 2)
            elif t >= 32:
                t &= 31
                if t == 0:
                    t = extended_length(31)
                pos = len(dst) - 1 - ((read_byte() >> 2) + (read_byte() << 6))
                copy_match(pos, t + 2)
            elif t >= 16:
                pos = len(dst) - ((t & 8) << 11)
                t &= 7
                if t == 0:
                    t = extended_length(7)
                pos -= (read_byte() >> 2) + (read_byte() << 6)
                if pos == len(dst):
                    break                       # end-of-stream marker
                pos -= 0x4000
                copy_match(pos, t + 2)
            else:
                pos = len(dst) - 1 - (t >> 2) - (read_byte() << 2)
                copy_match(pos, 2)
            state = 'match_done'
            continue
        if state == 'match_done':
            t = src[ip - 2] & 3
            if t == 0:
                state = 'loop'
                continue
            state = 'match_next'
            continue
        if state == 'match_next':
            copy_literals(t)
            t = read_byte()
            state = 'match'
            continue
    if ip != end or len(dst) != out_len:
        raise ValueError('block mismatch: consumed %d of %d, produced %d of %d'
                         % (ip, end, len(dst), out_len))
    return bytes(dst)


def unpack(buf):
    """Return (unpacked bytes, packed bytes used, block count, declared total)."""
    if len(buf) < 32 or bytes(buf[1:5]) != b'\xe9LZO':
        raise ValueError('not a QNX deflate LZO container')
    block, total = struct.unpack_from('<II', buf, 24)
    out = bytearray(); off = 32; blocks = 0
    while len(out) < total:
        if off + 8 > len(buf):
            raise ValueError('truncated block header at %#x' % off)
        ulen, clen = struct.unpack_from('>II', buf, off); off += 8
        if not 0 < ulen <= min(block, total - len(out)) or not 0 < clen <= len(buf) - off:
            raise ValueError('bad block header at %#x' % (off - 8))
        if clen == ulen:
            out += buf[off:off + clen]
        else:
            try:
                out += lzo1x(buf, off, off + clen, ulen)
            except ValueError as exc:
                raise ValueError('LZO block at %#x: %s' % (off - 8, exc)) from exc
        off += clen; blocks += 1
    if len(out) != total:
        raise ValueError('unpacked %d bytes, header says %d' % (len(out), total))
    return bytes(out), off, blocks, total


def main(argv):
    if len(argv) != 1:
        raise SystemExit('usage: qnx_lzo.py FILE')
    with open(argv[0], 'rb') as source:
        data = source.read()
    out, used, blocks, total = unpack(data)
    print('%d bytes from %d blocks (%d of %d packed bytes used): %s'
          % (len(out), blocks, used, len(data), hashlib.sha256(out).hexdigest()))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
