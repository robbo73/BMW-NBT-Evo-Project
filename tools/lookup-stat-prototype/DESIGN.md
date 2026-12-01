# Bounded metadata policy; no target integration

## Evidence motivating this step

The original HmiMain3D scanner calls stat before accepting a plugin child
directory (0x2439c2c; mode-directory check at 0x2439c38..0x2439c44), then
again before reading a .manifest (0x2439678; return checked at 0x24396b4).
A readonly fopen-only trial does not cover those operations.

Captured car libc SHA-256
7d1199d75bd1187dc3e1842fa89320e9eb82d7215ccf4ce251edcf033cf46baf:

- stat at 0x19d7c supplies mode 0 and branches to 0x19d10.
- That routine builds type 0x104, combine length 8 and reserved word 0 at
  0x19d2c..0x19d5c. It passes flags 0x880 and the operation pointer/length
  to _connect_combine through a relocation-resolved stub at 0x19d60.
- _connect_combine at 0x60b2c supplies subtype 1 at 0x60b58/0x60b5c and
  access 0 at 0x60b6c/0x60b7c to _connect. Its extra length/pointer carry
  that single stat operation. The later connect flag normalization keeps
  non-access flag bits and applies the requested access mask.
- Captured SDK names those values _IO_STAT=0x104,
  _IO_CONNECT_COMBINE_CLOSE=1 and O_NOCTTY|O_NONBLOCK=0x880. The operation
  is eight bytes: uint16 type, uint16 combine_len, uint32 zero.

This traces a specific readonly request constructor. It does not imply that
all COMBINE_CLOSE operations are readonly. _IO_CHMOD and _IO_CHOWN are
different valid I/O messages that must remain refused. The prior ordinary
open policy is unchanged.

## Deliberate boundary

The pure policy receives individual fields, an exact one-byte empty path
and a separately bounded operation slice. It accepts only the exact eight
known bytes and expected field values. It reads no operation bytes unless
the supplied operation length is exactly eight. It uses byte comparisons
without unaligned casts or host-endian struct assumptions, writes nothing
and returns only a policy code.

No complete-message parser is supplied. A future parser must establish the
actual received bytes and buffer bounds, validated pathname handling,
correct eight-byte alignment/padding, exact operation placement and absence
of any hidden second message. It must not reuse invalid srcmsglen or accept
an unchecked eight-byte prefix of a larger compound request. Native
dispatch framing still needs observation; this build supplies no car test.

This step checks the proposed policy and SDK interface before any helper
change. It intentionally does not manufacture struct stat results or
register metadata handlers. Whether forwarding only such a validated
request through a zero-entry link reply works on QNX remains untested.

## Other scan/recovery limits

The selected direct branch scan of HmiMain3D .text finds a registered-root
scan via 0x100e308 -> 0x2439f5c -> 0x2439ee0. It also finds an internal
CHmiGenMain addPlugins path at 0x100e8e0 -> 0x2439860, identified by its
diagnostic name. No supported external trigger for that method is
established. This is not permission to inject a call, write manager flags,
kill HMI or change startup configuration. A direct branch search cannot
exclude indirect call paths.

The successful dummy normal-expiry result establishes opened-file survival
only in that case. Forced helper death, parent death and emergency timers,
directory enumeration/metadata, actual XML/resource handling, scan timing
and HMI recovery remain unverified. No exposure/activation command belongs
in this prototype.
