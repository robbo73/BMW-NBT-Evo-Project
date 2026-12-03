# Copied DSI message mapping: evidence boundary

This is a host-only decoder of **already copied, explicitly length-bounded
fixture bytes**. It is neither a native stream reader nor a DSI client.
Headers refuse QNX compilation. There is no network, callback registration,
library binding, app memory access, thread or child process here.

## Primary library facts

Offline ARM instruction checks on both captured DSI base variants support:

- DataResponse reads sixteen bytes into its stack, requires a return count
  of sixteen (otherwise __assert), then passes app, stream and that stack
  pointer to app+D4. Copy fields during the callback; retain neither pointer.
- Header word3 is stored at app+C4 for the callback and cleared afterwards.
  SendRequest stores its third argument into outgoing header word3 and returns
  that word when the lower send does not return -1. This does **not** show that
  a separately registered informationProcessMessage echoes a one-shot cookie.
- Read aligns its cursor at stream+C, reads from buffer+10, copies without
  byte-order conversion and returns the copied count. Write also aligns its
  cursor and initially reserves sixteen header bytes. Scalar alignments used
  by the upstream reader are 1, 2 and 4.
- Read checks the capacity at stream+0, not the used-length word at +4.
  Reset sets capacity exactly, while later growth rounds allocation size.
  A future adapter must establish the actual available bytes; a successful
  DSIRead is not by itself proof of a complete, exact received record. This
  decoder instead checks its caller-supplied owned-copy length throughout.
- DSISend supplies -1 to the timed-send wrapper. The wrapper has blocking
  MsgSendv/EINTR paths. A plain send is not given a finite timeout by its name;
  independent process containment remains necessary design work.

There are 49 selected pattern checks per library in the derived static audit.
They are disassembly observations, not emulation or target execution.

## Upstream schema, not a verified native MOST profile

The cached MIT source reads header +4 as type and +8 as event ID, and selects
0x80000001 for a message. Its fake uses type 0x200. Its reader skips types
0x201/204/205. Those selectors and MOST field meanings remain **upstream
reconstruction**, not facts proved by the generic DSI base library.

Given that source's read order for kind 1/2, the primary library's alignment
rules imply this copied-body layout (header has already consumed sixteen
bytes, so body-relative four-byte alignment is the same):

| Body offset | Width | Upstream logical field |
| --- | ---: | --- |
| 0 | 4 | transport |
| 4 | 4 | kind |
| 8 | 4 | flags |
| 12 | 2 | target device |
| 14 | 2 | source device |
| 16 | 1 | FBlock |
| 17 | 1 | instance |
| 18 | 2 | function |
| 20 | 1 | operation |
| 21 | 3 | opaque alignment padding |
| 24 | 4 | message client word, meaning unverified |
| 28 | 4 | payload length |
| 32 | length | payload, host cap 13 |

The upstream fake Read ignores its align argument and returns zero rather
than the native copied count. Its fake DME packs client/length immediately
after operation, yielding a 29-byte prefix; these two simplifications cancel
in its own tests. They do not test the 32-byte aligned body. A regression here
rejects that specific packed fixture. No upstream source or prior passing
suite is modified, and the finding does not invalidate unrelated tests.

## Decoder and routing result

Header copying preserves all four little-endian words, with word0 explicitly
opaque; it is not assumed to authorize a buffer length. For the upstream's
candidate message/type selectors, structural decoding retains every field,
checks exact bounded payload length and copies bytes into an owned result.
Padding can contain any bytes and has no authorization meaning. Kind 1 is
decoded for observation but is not a received-status match. Other schemas
are ignored/refused and never decoded as an RPM value. Empty payloads can be
structurally valid but are not measurements. This code does not decode RPM.

The separately supplied fixture route checks transport=0, kind=2, flags=0,
device pair, key, function and operation. Zero issues means only that these
fixture routing fields match. It does not establish live status flag/opcode
semantics, event registration ownership, request correlation or freshness.

Header cookie, message-client word and synthetic requested cookie are retained
as separate concepts. The demonstration deliberately uses unequal values.
No function populates the old mr_profile.session as if these were interchangeable,
and no fixture claims an available live bridge. The old queue's reduced
profile/payload does not retain all of this metadata; a native adapter needs
an explicit owned envelope before the serialized policy can judge it.

The upstream g_h.report interface itself passes only function, operation and
payload, discarding the other context. Reusing that simplified callback
unchanged would not provide the checks we require. Confirmation needs the
actual MOST service contract/callers or reviewed live evidence; none has been
supplied by running this decoder. No native test is requested here.

## Ubuntu review scope

Twenty-one host tests use independently packed synthetic records, including
nonzero padding, misaligned host addresses, every truncation/append, oversized
lengths, copied-result lifetime, 500 seeded cases, cookie separation and the
packed-fake regression. Four saved fixtures explicitly exclude native/live
results and request-cookie echo proof. They are not captures from the car.
Only the newly compiled Linux fixture library is loaded by ctypes. No target
ELF, SDK output or BMW file is included in the review archive.
