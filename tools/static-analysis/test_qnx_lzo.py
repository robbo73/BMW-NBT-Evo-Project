"""Synthetic tests for qnx_lzo.py. Streams are hand-encoded LZO1X; no firmware.

Run: python3 -I -m unittest discover -s tools/static-analysis -v
"""
import struct
import unittest

import qnx_lzo

END = b'\x11\x00\x00'            # LZO1X end-of-stream marker


def block(data, packed):
    return struct.pack('>II', len(data), len(packed)) + packed


def container(blocks, total, block_size=16):
    head = b'\x00\xe9LZO\xff\x1a\xac' + struct.pack('<IIII', 1, 1, 1, 9)
    head += struct.pack('<II', block_size, total)
    assert len(head) == 32
    return head + b''.join(blocks)


def decode(stream, n):
    return qnx_lzo.lzo1x(stream, 0, len(stream), n)


class Lzo1x(unittest.TestCase):

    def test_initial_literal_run_only(self):
        self.assertEqual(decode(bytes([17 + 4]) + b'abcd' + END, 4), b'abcd')

    def test_m3_overlapping_match(self):
        # 4 literals, then an M3 match of length 8 at distance 4.
        s = bytes([21]) + b'abcd' + bytes([32 | 6, 3 << 2, 0]) + END
        self.assertEqual(decode(s, 12), b'abcdabcdabcd')

    def test_m2_match_with_trailing_literals(self):
        # M2: length 3 at distance 1, then 2 trailing literals from the low bits.
        s = bytes([21]) + b'abcd' + bytes([(2 << 5) | 2, 0]) + b'xy' + END
        self.assertEqual(decode(s, 9), b'abcddddxy')

    def test_long_literal_run_with_zero_extension(self):
        # Opcode 0 then 5: a run of 15 + 5 + 3 = 23 literals.
        lit = bytes(range(65, 65 + 23))
        self.assertEqual(decode(bytes([0, 5]) + lit + END, 23), lit)

    @staticmethod
    def long_run():
        """16,388 literals: opcode 0, 64 zero extension bytes, then 50."""
        lit = bytes((i * 7 + 3) & 0xff for i in range(16388))
        return bytes([0] + [0] * 64 + [50]) + lit, lit

    def test_m4_match_beyond_16k(self):
        # M4 (opcode 17, distance bytes 4,0): length 3 at distance 0x4000 + 1.
        head, lit = self.long_run()
        out = decode(head + bytes([17, 4, 0]) + END, len(lit) + 3)
        self.assertEqual(out, lit + lit[3:6])

    def test_m1_match_after_first_literal_run(self):
        # Opcode < 16 straight after a literal run: length 3 at distance 2049.
        head, lit = self.long_run()
        out = decode(head + bytes([0, 0]) + END, len(lit) + 3)
        self.assertEqual(out, lit + lit[len(lit) - 2049:len(lit) - 2046])

    def test_match_before_start_is_refused(self):
        # M3 at distance 9 after only 4 literals.
        s = bytes([21]) + b'abcd' + bytes([32 | 1, 8 << 2, 0]) + END
        with self.assertRaises(ValueError):
            decode(s, 7)

    def test_wrong_declared_length_is_refused(self):
        with self.assertRaises(ValueError):
            decode(bytes([21]) + b'abcd' + END, 5)

    def test_literal_run_stops_at_packed_block_end(self):
        stream = bytes([21]) + b'abcd' + END
        with self.assertRaisesRegex(ValueError, 'truncated LZO literal run'):
            qnx_lzo.lzo1x(stream, 0, 3, 4)

    def test_match_respects_declared_output_size(self):
        stream = bytes([21]) + b'abcd' + bytes([38, 12, 0]) + END
        with self.assertRaisesRegex(ValueError, 'output exceeds declared block length'):
            decode(stream, 8)


class Container(unittest.TestCase):

    def test_stored_and_lzo_blocks(self):
        b1 = block(b'0123456789abcdef', b'0123456789abcdef')                    # stored
        b2 = block(b'abcdabcdabcd', bytes([21]) + b'abcd' + bytes([38, 12, 0]) + END)
        out, used, blocks, total = qnx_lzo.unpack(container([b1, b2], 28))
        self.assertEqual(out, b'0123456789abcdefabcdabcdabcd')
        self.assertEqual((blocks, total), (2, 28))
        self.assertEqual(used, 32 + len(b1) + len(b2))

    def test_trailer_after_last_block_is_not_consumed(self):
        b1 = block(b'abcd', bytes([21]) + b'abcd' + END)
        data = container([b1], 4) + b'\x00\x00\x00\x00' + b'tail'
        out, used, _, _ = qnx_lzo.unpack(data)
        self.assertEqual((out, len(data) - used), (b'abcd', 8))

    def test_not_a_container(self):
        with self.assertRaises(ValueError):
            qnx_lzo.unpack(b'\x7fELF' + b'\x00' * 40)

    def test_truncated_block_is_refused(self):
        b1 = block(b'abcd', bytes([21]) + b'abcd' + END)
        with self.assertRaises(ValueError):
            qnx_lzo.unpack(container([b1], 4)[:-3])

    def test_block_larger_than_block_size_is_refused(self):
        b1 = block(b'x' * 20, b'x' * 20)
        with self.assertRaises(ValueError):
            qnx_lzo.unpack(container([b1], 20, block_size=16))

    def test_missing_blocks_are_refused(self):
        b1 = block(b'abcd', b'abcd')
        with self.assertRaises(ValueError):
            qnx_lzo.unpack(container([b1], 8))


if __name__ == '__main__':
    unittest.main()
