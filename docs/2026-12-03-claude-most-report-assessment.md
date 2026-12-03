# Assessment of Claude's MOST schema report — 3 December 2026

The owner supplied [Claude's original note](evidence/2026-12-03-claude-most-schema-report.md).
Its serializer offsets are useful, but the correlation conclusion uses a
misidentified routine. The original is preserved unchanged as reported
evidence; this note records the independent check. CDS remains the main task.

## Identity and supported serialization

The note is 10241 bytes, SHA-256
`262048352c95286bfa7044b612cf8720020ee2b3aa2f6c0de415a12bcc45bce4`.
The saved HMI matches its abbreviated fingerprint in full:
`027cf939eb503cb55048fba575b4155d28acfaec62020d40d6ea1caa3204b8cf`.
Forty-six selected instruction patterns and eight veneer/PLT resolutions were
checked offline. Nothing was loaded, emulated or executed.

InformationProcessMessageStub at 0x2423c9c loads proxy+0x1a8 and branches to
0x2423b48. That helper reads the reported struct fields, skips operations
10/11, obtains a CHmiBufferStream buffer and emits a 12-byte prefix plus
vector data. Length, device and function are big-endian; bytes 2/3 are 02/DB,
operation is byte 10, and byte 11 normalizes struct word0. Payload comes via
pointer+0x1c, vector count+0 and data+8. Count+12 is narrowed to u16; this is
not a general size-safety review.

This supports **an HMI forwarding-buffer serialization reached from the
notification stub**. The sink at handler+0xec/+4/virtual+0x18 remains unresolved.
Calling it physical MOST bus wire or the native DSI body is premature. The
decoder's 32-byte aligned prefix remains conditional on the upstream schema;
the new 12-byte buffer does not independently confirm or replace that schema.

## Correction to the correlation finding

The report treats 0x2423cfc as the incoming-handler body and its +0x14/bit-4
test as operation filtering. Resolved calls show a different interpretation:

| HMI call target | Resolved import |
| --- | --- |
| 0x24f75c0 | OTF_CppScopeUse constructor |
| 0x24f7830 | OTF_CppScopeUse destructor |
| 0x24f75b8 | bio_probe_create |
| 0x24f7898 | getHmiTimer(IHmiProcUnit*) |
| 0x24f8180 | OTF_trace |
| 0x24f7ac8 | HmiAssertComment |
| 0x24f7498 | CHmiBufferStream::getBufferSetSize |
| 0x24f7ff0 | memcpy |

In that range, the +0x14 test follows loading the stack-held OTF scope pointer
and controls logging. The routine creates a BIO probe and HMI timer and stores
their handles. It does not support the reported message-correlation analysis.
The 30000 constant is not evidence of rate-limiting incoming MOST messages.

The short forwarding helper shows no request-cookie comparison in its selected
path. That local observation cannot prove global absence: uninspected fields,
generated dispatch, registration state, the proxy or service may carry context.
The strong assertion that a notification cannot be correlated is not established.
Our conclusion remains **request correlation unverified**. It is also too narrow
to say that only the generic DSI base can settle service-specific correlation.

## Follow-up and boundaries

Both original DSI bases already exist here; Claude's missing copies are a
handoff gap, not a reason to collect them from the car again. Supply them
privately with hashes and ask for one revised note following the actual MOST
proxy registration/receive dispatcher, resolving the forwarding sink if possible.
The HMI directly needs the **gpp** base and gpp broker alongside other DSI
libraries. Undefined DSI API names do not imply dependence on both variants.
This observation does not select a family for a new worker.

Keep primary findings distinct from upstream/fixture selectors, opcode
conventions and session hypotheses. Ask for exact missing primary files if
necessary; no worker, rerun, car command or activation. The earlier decoder,
queue and model remain unchanged. Live MOST RPM is unverified.

The [derived audit](evidence/2026-12-03-claude-most-report-audit.json) records
sites and resolutions. Vendor binaries, full disassembly and the private
follow-up archive stay outside Git. CDS continues independently, and
publication waits for the requested end-of-day update.

## Revised report and independent check

Claude withdrew the earlier interpretation of the OTF routine. The revised
report has SHA-256 `885de59e4058d59b4afbd3ead36f225ffa1b23a01835f0f3427ad7d2b076fef4`.
Inspection of the saved HMI shows two distinct branches in the receive
dispatcher. Within the relevant header-class branch, event 0x80000001
selects message deserialization and callback slot +0x10c. Event 0x80000000
branches separately to the client response. Header class participates in
routing before the event ID check.

For message kinds 1 and 2, the scalar helper widths and alignment agree
with the host decoder's 32-byte little-endian **serialized body prefix**.
Offsets start after the 16-byte callback header. On the stream, offset 28
holds the payload length and offset 32 starts the bytes. In the decoded
object, offset 28 holds a buffer pointer. The saved gpp base's DSIReadBuffer
reads the length separately and stores a pointer in the destination.
The internal 12-byte big-endian forwarding prefix belongs to a later step.
Its ultimate consumer and the RPM-specific operation and flags remain open.

The message branch passes both the proxy and the decoded object to its
callback. The base keeps header word 3 in the client during that call.
Consequently, absence of a comparison in the dispatcher leaves open what
downstream code can access. The client-response stub also obtains a handler
from the proxy before storing the registration fields. A semaphore signal
there supports registration completion but alone cannot establish that
only one registration is outstanding or identify a subsequent RPM reply.
The earlier DSI field audit already covers the outgoing cookie assignment.
The remaining evidence gap is an end-to-end association between a specific
request and its returned status. No live RPM sample was obtained.

Claude's subsequent text revision (SHA-256
`c138cb1e0e8e83ca82dadecd06d808e5ad421ba07e7c50ca89bb8396e5dc96c1`)
adopts this narrower attribution finding. Header word 3 remains available
in the client during callback execution. Whether it echoes the outgoing
request cookie remains open. The dispatcher branches on header class and
event ID. The message branch decodes body fields for the callback, which
alone establishes neither filtering on those fields nor sample freshness.

## Callback lifetime in the GNU DSI client

The saved GNU DSI base and matching service broker support the worker's
stop-and-join rule. A successful `DSIClientStop` posts the internal stop
event. The run thread clears its running flag when it handles that event.
Responses processed before then can still call the response handler.
On the normal teardown path the thread can call the disconnected callback,
conditionally clear the broker notification and detach the interface, destroy
its channels, and call the exit-loop callback. It loads the exit code **before**
calling the exit-loop callback and returns the saved value afterward.

`DSIClientFree` clears 224 bytes of client storage. The owner must retain the
client, callback target and code through a successful join of the run thread.
If the wait expires, keep ownership while containing the isolated worker.
Both broker cleanup wrappers reach `devctl` via the same helper. Neither
wrapper sets a deadline, and the capture supplies no worst-case latency.
The base entry at `0x2100` resolves to the `DSISend` linkage stub.

Evidence is specific to the GNU base (SHA-256
`6a25bdb99fdfabccf5a8189c1fc21b5f74083229d8db179110357f64300871ed`)
and the [matching service broker](2026-12-01-dsi-dependencies-review.md).
The CDS dashboard uses the [app handler's stop acknowledgement and subsequent
connector close](2026-12-03-cds-handler-shutdown.md). Its callback target
has a separate owner and lifetime.

## Jacinto server-side follow-up

Claude's report identifies a distinction between a DSI call with a defined
reply and a MOST property status delivered to a registered listener. For the
former it traces a saved request cookie into a response. For the latter it
reports that the generated send stub calls the implementation directly and
the notification stub selects a listener. The stock property handler accepts
a status without checking for an outstanding Get. This agrees with the
earlier client-side observation that message delivery alone cannot attribute
a sample to a particular request.

The same message path can also carry transmission reports. The exact
receive classification and the identity of an RPM property on this vehicle
remain open. Receipt time can measure how recently the client heard a value.
The producer's measurement time and the request that caused it need separate
evidence. The [diagnostic RPM fixture](2026-12-01-most-rpm-host-ubuntu-results.md)
uses a tunneled diagnostic request, which has its own response matching
requirements. A generic property Status does not validate that fixture.

The input report SHA-256 is
`68f80e73de635cb907c0f8f87d47c15517cf5e5bae272daaa4d33920faaaa42b`.
Its reported Jacinto DSI base hash differs from the independently hashed
OMAP copy. The server-side disassembly findings are attributed to Claude.
The four Jacinto inputs were not supplied with this report for independent
inspection. The adapter's cookie handling for forwarded notifications and
routing among multiple listeners remain open.

In iDriveDeck revision `8567aba`, the RPM diagnostic uses MOST to carry a
request to the engine ECU. In `most_link.c`, a waiting caller accepts a
matching diagnostic service and parameter echo. Pending responses can extend
the wait up to the overall five-second cap. This matches reply content but
leaves a delayed reply to an identical earlier request ambiguous. Our Ubuntu
RPM policy also checks the ECU byte and expected source/destination context
in synthetic replies. The source fields and actual delivery on the M140i
still need vehicle evidence. The separate CDS RPM test remains first.

## Claude’s source reports

The initial client note is retained as review history. The revised client report
supersedes its receive-path interpretation. The assessment above records the
scope of each finding and the subsequent shutdown correction.

- [Initial client note](evidence/2026-12-03-claude-most-schema-report.md)
- [Revised client report](evidence/2026-12-03-most-schema-correlation-revised.md)
- [Jacinto server-side report](evidence/2026-12-03-most-server-side-review.md)
