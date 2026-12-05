"""Synthetic tests for compare_funcs' RELOCATED rule.

The instruction words are hand-encoded ARM; no BMW binary, LLVM or target is
used. Run: python3 -I -m unittest discover -s tools/static-analysis -v
"""
import unittest

import compare_funcs as cf

PUSH = 0xe92d4800            # push {r11, lr}
POP = 0xe8bd8800             # pop {r11, pc}
ADD_R7_PC_R7 = 0xe08f7007    # add r7, pc, r7
LDR_R3_R7_R3 = 0xe7973003    # ldr r3, [r7, r3]
MOV_R7_0 = 0xe3a07000        # mov r7, #0
ADD_R7_R7_R6 = 0xe0877006    # add r7, r7, r6
LDREQ_R7_PC = 0x059f7000     # ldreq r7, [pc, #imm]


def ldr_pc(rt, imm):
    """ldr rt, [pc, #imm] (unconditional, positive offset)."""
    return 0xe59f0000 | (rt << 12) | imm


class View:
    """Minimal stand-in for ElfView over a dict of words."""

    def __init__(self, words, got, slots, names=None):
        self.words, self.got, self.slots = words, got, slots
        self.names = names or {}

    def word(self, addr):
        return self.words[addr]

    def symbol_at(self, addr):
        n = self.names.get(addr)
        return frozenset(n) if n else None

    def slot_identity(self, off):
        return self.slots.get(off)


SLOTS = {0: ('header', 0), 0xd0: ('symbol', 'initData')}


def build(start, got_addr, body=None, slots=SLOTS, names=None, target=None):
    """A six-instruction function with two literals.

    +0x00 push            +0x10 ldr r3, [r7, r3]
    +0x04 ldr r7, =L1     +0x14 pop
    +0x08 add r7, pc, r7  +0x18 L1: offset to target (default: GOT base)
    +0x0c ldr r3, =L2     +0x1c L2: 0xd0 (GOT index)
    """
    words = body or [PUSH, ldr_pc(7, 0x18 - 0x04 - 8), ADD_R7_PC_R7,
                     ldr_pc(3, 0x1c - 0x0c - 8), LDR_R3_R7_R3, POP, None, 0xd0]
    words = list(words)
    if words[6] is None:
        words[6] = ((got_addr if target is None else target) - (start + 0x08 + 8)) & 0xffffffff
    return View({start + 4 * i: w for i, w in enumerate(words)}, (got_addr, 0xdc), slots, names)


DONOR, CAR = 0x6000, 0x6000 - 0x1c
GOT_D, GOT_C = 0xd378, 0xd378 - 0x20
SIZE = 0x20


def run(a, b, sa=DONOR, sb=CAR, size=SIZE):
    return cf.compare_function(a, sa, size, b, sb, size)


class RelocatedRule(unittest.TestCase):

    def test_got_base_literal_with_matching_slots_is_relocated(self):
        status, notes = run(build(DONOR, GOT_D), build(CAR, GOT_C))
        self.assertEqual(status, 'RELOCATED')
        self.assertEqual([n[:2] for n in notes], [(0x18, 'RELOCATED')])
        self.assertIn('+0xd0 initData', notes[0][2])

    def test_same_shift_everywhere_is_identical(self):
        self.assertEqual(run(build(DONOR, GOT_D), build(CAR, GOT_D - 0x1c))[0], 'IDENTICAL')

    def test_indexed_slot_naming_another_symbol_is_different(self):
        other = {0: ('header', 0), 0xd0: ('symbol', 'somethingElse')}
        status, notes = run(build(DONOR, GOT_D), build(CAR, GOT_C, slots=other))
        self.assertEqual(status, 'DIFFERENT')
        self.assertIn('+0xd0', notes[0][2])

    def test_unknown_target_slot_is_different(self):
        status, _ = run(build(DONOR, GOT_D, slots={0xd0: SLOTS[0xd0]}),
                        build(CAR, GOT_C, slots={0xd0: SLOTS[0xd0]}))
        self.assertEqual(status, 'DIFFERENT')

    def test_different_got_offsets_are_different(self):
        status, notes = run(build(DONOR, GOT_D), build(CAR, GOT_C, target=GOT_C + 8))
        self.assertEqual(status, 'DIFFERENT')
        self.assertIn('GOT offsets differ', notes[0][2])

    def test_same_symbol_outside_got_is_relocated(self):
        a = build(DONOR, GOT_D, target=0x9000, names={0x9000: {'sym'}})
        b = build(CAR, GOT_C, target=0x8fe0, names={0x8fe0: {'sym'}})
        status, notes = run(a, b)
        self.assertEqual(status, 'RELOCATED')
        self.assertIn('symbol sym', notes[0][2])

    def test_other_symbol_outside_got_is_different(self):
        a = build(DONOR, GOT_D, target=0x9000, names={0x9000: {'sym'}})
        b = build(CAR, GOT_C, target=0x8fe0, names={0x8fe0: {'other'}})
        self.assertEqual(run(a, b)[0], 'DIFFERENT')

    def test_unnamed_address_outside_got_is_different(self):
        a = build(DONOR, GOT_D, target=0x9000)
        b = build(CAR, GOT_C, target=0x8fe0)
        self.assertEqual(run(a, b)[0], 'DIFFERENT')

    def test_differing_instruction_is_different(self):
        a, b = build(DONOR, GOT_D), build(CAR, GOT_D - 0x1c)
        b.words[CAR] = 0xe92d4830                     # push {r4, r5, r11, lr}
        status, notes = run(a, b)
        self.assertEqual(status, 'DIFFERENT')
        self.assertEqual(notes[0][:2], (0, 'DIFFERENT'))

    def test_literal_used_without_add_pc_is_different(self):
        body = [PUSH, ldr_pc(7, 0x18 - 0x04 - 8), ADD_R7_R7_R6,
                ldr_pc(3, 0x1c - 0x0c - 8), LDR_R3_R7_R3, POP, None, 0xd0]
        status, notes = run(build(DONOR, GOT_D, body=body), build(CAR, GOT_C, body=body))
        self.assertEqual(status, 'DIFFERENT')
        self.assertIn('ADD PC', notes[0][2])

    def test_register_reused_before_add_pc_is_different(self):
        body = [PUSH, ldr_pc(7, 0x18 - 0x04 - 8), MOV_R7_0, ADD_R7_PC_R7,
                LDR_R3_R7_R3, POP, None, 0xd0]
        self.assertEqual(run(build(DONOR, GOT_D, body=body), build(CAR, GOT_C, body=body))[0], 'DIFFERENT')

    def test_conditional_literal_load_is_different(self):
        body = [PUSH, LDREQ_R7_PC | (0x18 - 0x04 - 8), ADD_R7_PC_R7,
                ldr_pc(3, 0x1c - 0x0c - 8), LDR_R3_R7_R3, POP, None, 0xd0]
        self.assertEqual(run(build(DONOR, GOT_D, body=body), build(CAR, GOT_C, body=body))[0], 'DIFFERENT')

    def test_second_reference_to_literal_is_different(self):
        body = [PUSH, ldr_pc(7, 0x18 - 0x04 - 8), ADD_R7_PC_R7,
                ldr_pc(3, 0x18 - 0x0c - 8), LDR_R3_R7_R3, POP, None, 0xd0]
        status, notes = run(build(DONOR, GOT_D, body=body), build(CAR, GOT_C, body=body))
        self.assertEqual(status, 'DIFFERENT')
        self.assertIn('2 PC-relative references', notes[0][2])

    def test_unreferenced_differing_word_is_different(self):
        a, b = build(DONOR, GOT_D), build(CAR, GOT_C)
        a.words[DONOR + 0x1c], b.words[CAR + 0x1c] = 0xd0, 0xd4    # index literal differs
        status, _ = run(a, b)
        self.assertEqual(status, 'DIFFERENT')

    def test_thumb_function_is_different(self):
        status, notes = run(build(DONOR, GOT_D), build(CAR, GOT_C), sa=DONOR | 1)
        self.assertEqual(status, 'DIFFERENT')
        self.assertEqual(notes[0][2], 'Thumb function')

    def test_size_mismatch_is_different(self):
        a, b = build(DONOR, GOT_D), build(CAR, GOT_D - 0x1c)
        self.assertEqual(cf.compare_function(a, DONOR, SIZE, b, CAR, SIZE - 4)[0], 'DIFFERENT')


class Selection(unittest.TestCase):

    def test_core_set_takes_only_the_four_classes(self):
        names = ['_ZN3bmw15AbstractHandler8scheduleEv', '_ZN3bmw10Dispatcher8shutdownEv',
                 '_ZN3bmw11IDispatcherD0Ev', '_ZN3bmw6Looper3runEv',
                 '_ZN3bmw16PluginAppHandler5startEv', '_ZN3bmw6Thread4joinEv']
        t = {n: {'name': n, 'value': 0x100 + 4 * i} for i, n in enumerate(names)}
        funcs, vtables = cf.selection('core', t)
        self.assertEqual([f['name'] for f in funcs], names[:4])
        self.assertEqual(vtables, cf.CORE_VTABLES)

    def test_unknown_set_is_refused(self):
        with self.assertRaises(SystemExit):
            cf.selection('other', {})


class Decoding(unittest.TestCase):

    def test_ldr_literal(self):
        self.assertEqual(cf.ldr_literal(ldr_pc(7, 12), 0x1000), (7, 0x1014))
        self.assertIsNone(cf.ldr_literal(LDREQ_R7_PC | 12, 0x1000))
        self.assertIsNone(cf.ldr_literal(LDR_R3_R7_R3, 0x1000))

    def test_add_pc_both_orders(self):
        self.assertEqual(cf.add_pc(0xe08f7007, 7), 7)   # add r7, pc, r7
        self.assertEqual(cf.add_pc(0xe087700f, 7), 7)   # add r7, r7, pc
        self.assertIsNone(cf.add_pc(0xe08f7007, 3))
        self.assertIsNone(cf.add_pc(0xe09f7007, 7))     # adds (flag-setting)

    def test_pc_refs_include_adr_and_ldrd(self):
        self.assertIn((0x1010, 0x1011), cf.pc_refs(0xe28f0008, 0x1000))      # adr r0, pc+8
        self.assertIn((0x1010, 0x1018), cf.pc_refs(0xe1cf00d8, 0x1000))      # ldrd r0, [pc, #8]


if __name__ == '__main__':
    unittest.main()
