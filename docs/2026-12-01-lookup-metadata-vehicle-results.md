# Dummy metadata trial refusal — 1 December 2026

The original capture confirms a refused first metadata request, before any
successful redirect/stat, ordinary-open or held-file test. This result remains
REJECT. The failure identifies a receive-capacity assumption in the dummy
parser; no new HMI, CDS or RPM behavior is established.

## Original evidence

Owner archive `nbt-metadata-results-e81mne8b.tar.gz`: 1040 bytes, SHA-256
`1c6f96ba269a792cb1bada94cdb5b82125da53a0fd0331af999f21ff11278895`.
Four ordinary files and one directory; no links or unsafe members. All owner
reported raw hashes and lengths match. The 595-byte stdout is the exact
560-byte capture plus the final status-1 shell trailer. Stderr is empty.
Program and SSH status both 1; the unchanged assessor reproduces REJECT.

Started `2026-11-30T21:02:18.019008+00:00`, 08:02 on 1 December in Sydney.
Parent PID 5406837, provider PID 5410934. Endpoint and backing use that
provider's reviewed metadata prefix. Reported fields:

- STAT_FRAME: policy 7, msglen 56, capacity 2056, offset 0, captured 56, clipped 0.
- HELPER: exit 1, accepted 0, opens 0, stats 0, refused 1, backing preserved.
- STOP: phase metadata-control, errno snapshot 13, fixtures preserved if created.

`STAT_BEFORE`, `HELD`, successful expiry probes and `CLEANED` are absent.
The reported diagnostic errno is a consequence of refusal, not proof of an
independent permission or authentication problem. The native helper status
is reported by the program; the separately observed program/SSH statuses
also agree. The original first-frame bytes match the terminal-pasted frame
used in the [offline reproduction](2026-12-01-lookup-metadata-terminal-diagnosis.md).

## Capacity explanation from captured libc

The old parser refuses any context capacity over 2048, returning bounds
code 7 before inspecting the stat profile. The source requests
`resource.msg_max_size=2048`, but that request is not the context's exact
capacity in the captured runtime.

Static review of the actual captured `libc.so.3` verifies 27 instruction
sites and two PLT bindings. On the resource-manager attachment path:

1. `resmgr_attach` at 0x320c0..0x320d8 sizes the allocation using the requested
   message size, a 0x5c-byte base, and eight bytes per IOV part. The trial's
   2048 bytes and one part produce 2148 bytes. A runtime minimum is below
   2048 and does not change this case.
2. `_dispatch_attach` retains the required allocation maximum. The trial
   creates a private dispatcher; this calculation is consistent with the
   observed capacity. Other attached handlers could require a larger size.
3. `dispatch_context_alloc` at 0x30780..0x307a0 positions the message at
   context + 0x54 + parts*8, then stores allocation minus that offset in
   `msg_max_size` at context + 0x44. For this configuration:
   `2148 - 84 - 8 = 2056`.

Thus the extra eight bytes are explained by the captured allocation code,
without a malformed input request. The exact 56-byte frame passes all other
current header/path/tail checks in the unchanged pure host parser when only
the capacity argument is counterfactually changed to 2048. That reproduction
is diagnostic only: native metadata forwarding has not passed.

## Next step and limits

Do not repeat the unchanged revision-1 trial or reuse its gate for a modified
binary. Preserve the rejected capture and fixtures. Next work is offline:
prepare a narrowly bounded revision, add the exact observed frame/capacity
regression, update the paired strict assessor, and cross-build/review on
Ubuntu before generating a new pinned Chromebook package. Keep the exact
56-byte frame, complete-buffer check, operation allowlist, identity checks,
alarms and cleanup policy. Do not accept arbitrary capacities or requests.

No further BMW test is needed for this diagnosis. The older successful
ordinary-open result remains separate. No native source, executable or
assessor was changed during this review. GitHub remains unchanged pending
the owner's end-of-day update.

Evidence: [original capture audit](evidence/2026-12-01-lookup-metadata-vehicle-audit.json),
[capacity instruction audit](evidence/2026-12-01-lookup-capacity-static-audit.json).
