# CDS-first candidate and lifecycle review — 3 December 2026

The existing RPM candidate already contains subscription plus one initial
async-get. The immediate CDS work is native initialization/admission and
callback/lifecycle control, not adding another query. This review uses the
saved exact candidate, initialization-only source and actual car AppFramework.
No source/binary is changed, compiled, loaded or run, and no vehicle is contacted.

## Saved candidates are distinct controls

The full source remains SHA-256
`1b3b8e343dcabea75036e2c473ccc71a51a2cbd240c84d5de5eb070e0accf853`;
the initialization-only source remains
`d742b624263cc16f30d7809d942e6ac1e5267466fa312db985977f9a3dc3c776`.
The earlier [build reviews](2026-11-20-initial-get-build-review.md) and
[initialization-check review](2026-11-20-init-check-build-review.md) apply.

The full candidate is not RPM-only: its posted runnable has eight syntactic
subscription call sites, including loops/conditions for other properties,
plus one RPM async-get. Its onInit registers UI handlers and starts both the
subscription runnable and Android Auto status polling. Those two posts occur
even if the earlier base onInit result is false; only bridge initialization
is conditioned on that result. This is a source failure-path issue to avoid
in a minimal derivative, not proof that the historical failure took this path
or caused the reported head-unit restarts. Do not change working Android
Auto source speculatively as a consequence.

The separate initialization-check onInit just logs entry, calls base onInit,
logs its result and returns it. Its reviewed binary has no subscription,
async-get, post, action-registration or socket imports. It is useful for
separating initialization from CDS work, but its manifest has autoStart=yes
and connector ID 210. Exposing it is active loading, not an inert file check.
It remains a staged/reviewed candidate, not a proven safe admission path.

## Actual framework callback and cleanup paths

AppFramework SHA-256:
`057618b81375564f5255308a3c59111dd1e9eb57e43e38b7a858bff04ab41ce5`.
Twenty-eight selected instruction patterns, the exact empty-hook body and
the vtable relocation were checked against the original ELF.

| Path | Verified static behavior | Limit |
| --- | --- | --- |
| CDS message dispatch | handleMessage maps ID 0x40000005 to 0x643c; reads property string and UTF-16 value, then virtual +0x78 | Supports the standard framework message path, not measured thread affinity or all possible callers |
| CDS virtual target | Primary vtable relocation at 0xd1b8 is R_ARM_ABS32 to invokeCDSUpdate 0x57e8, addend 0 | Resolved from relocation; the file's raw slot is zero, not an absent target |
| Callback invocation | invokeCDSUpdate looks up app+0x128; loads delegate object at node+C and stub at node+10, then calls it | No implicit cancellation/quiescence proof |
| Remove property handler | 0x587c calls connector virtual +0xa0, then removes an existing key from app+0x128 | Does not prove an in-flight/queued callback has finished |
| Base onFinalize hook | 0x5124 is exactly prologue/return with no cleanup body | Calling this hook alone is not automatic CDS removal |
| Full stop/destruction | stop 0x66b4 calls PluginAppHandler::stop, waits on the app semaphore, invokes connector virtual +0xc; both D0/D1 destruction paths clear the CDS map and destroy the handler, with D0 also deleting storage | Separate machinery from the hook; full connector/dispatcher ordering and native quiescence remain unverified |

The source's finalizer calls b58 shutdown, clears its global app pointer and
calls the empty base hook. It has no explicit cdsRemovePropertyChangedEventHandler
call. This must not be restated as "the framework never cleans up": its full
stop/destruction paths demonstrably do more. Nor does that machinery establish
that arbitrary custom callbacks or pending Runnables are already quiescent.
Review their ordering before choosing where explicit removal belongs.

## Stop ordering follow-up

A further 26 selected instruction patterns and the relevant relocations
resolve the nominal stop sequence in this same framework:

1. PluginApp::stop calls finalize through virtual +0x1c; finalize invokes
   onFinalize through virtual +0x5c.
2. Only afterwards, PluginAppHandler::stop sets handler state 1 and posts
   message ID 1 with a completion Runnable.
3. Handling ID 1 clears the pending message list and sets handler state 2.
4. Dispatch invokes the completion Runnable, which is PluginApp::stopped
   at 0x66a0. It signals the app semaphore; it does not run the finalizer.
5. The outer stop wait returns, connector virtual +0xc is invoked, and the
   app state becomes 4.

This puts the custom onFinalize hook **before** the handler stop request.
It is therefore premature to treat that hook as a point where callbacks
have already stopped. The enqueue state gate also precedes its queue lock;
the static path alone does not prove a race-free fence or runtime dispatcher
serialization. Explicit handler removal and destruction placement still
need a lifetime argument, rather than a speculative patch in onFinalize.

The [stop-order audit](evidence/2026-12-03-cds-stop-order-audit.json) records
the checked sites and relocation targets. These are offline ELF addresses,
not instructions to call or modify the running head unit. This resolves the
completion Runnable's role; connector shutdown and actual callback quiescence
remain open, as do admission/loading and the earlier restart mechanism.

## Next CDS work

Use the existing native initialization/admission investigation as the first
gate; another standalone dlopen probe is not a substitute. The eight runtime
files and focused dependency closure are already collected/reviewed, and
the HMI binding and managed-record baselines do not need repeating.

Before a source-only RPM derivative, use the resolved handler-stop ordering
to finish reviewing connector shutdown and CDS callback ownership/removal.
A minimal variant should return immediately on failed base
initialization, avoid unrelated actions/subscriptions/AA polling, and isolate
one engine.RPMSpeed subscribe-plus-initial-get sequence with explicit outcome
logs. New receipt is not proven producer freshness; error JSON is not zero RPM.

No native trial or rebuild follows automatically from this review. Discovery/
admission, safe loading/recovery, callback lifetime and stable initialization
are still open; live CDS RPM remains unverified. MOST remains Claude's separate
offline task. This work and the [derived audit](evidence/2026-12-03-cds-lifecycle-audit.json)
stay local for the requested end-of-day update. Full source, vendor binaries
and annotated disassembly remain outside Git.
