# Host-only design boundary

This is a protocol policy plus a deterministic lifecycle model, not a native
MOST worker. It cannot compile for QNX. It never loads the captured libraries,
connects to DSI or sends a request. The caller provides simulated clock values
and already-copied fixture events. Host completion is not car success.

## Fixed request and provisional receive context

The only request builder output is eleven bytes:

```text
63 F0 31 01 0F 0B 12 00 02 01 0C
```

That field order comes from the previously reviewed upstream MOST tunnel.
The inner request is DME OBD RPM only. The outer RoutineControl 0F0B and
registration/setup still require separate review; the complete operation
must not be called passive or routine-free. No caller-supplied ECU, DID,
memory address, arbitrary routine or request payload can be encoded.

The receive profile pins key, function, device, operation, source/destination
and session. The examples use key 06F0 and function 0050 from the cached
source, plus **synthetic** device 1234, operation 12, reply F0->63 and session
7. Those receive values and their DSI extraction are not established for the
car. A real adapter must recover and verify them; it must not treat these
fixture guesses as a working profile. Wrong context is ignored without a
sample or quiet-deadline refresh.

A matching-context frame is at most 13 bytes. Exact outer positive routine,
DME address, declared length, OBD 41 0C prefix and two data bytes are required.
Truncated/appended/oversized requests, wrong ECU or routine, and malformed
NRCs cannot become RPM. Outer 7F 31 and inner 7F 01 distinguish pending from
refusals. Pending never extends the five-second request cap. RPM is retained
as integer quarters, with zero valid and existing application ceiling 9000
RPM preserved. This ceiling is policy, not the full OBD numerical range.

## Desired serialized lifecycle

| Model phase | Required next event/action | Limit in supplied model time |
| --- | --- | --- |
| Wait server | Server readiness -> request MOST client | 2 seconds |
| Wait client | Client identity -> register target | 2 seconds |
| Wait target | Target readiness -> fixed RPM send intent | 2 seconds |
| Wait send | Successful send confirmation once | 2 seconds |
| Wait reply | Exact matching value, pending, refusal or error | 2 seconds quiet; 5 seconds hard |
| Stopping | Actual loop stop/join confirmation | 2 seconds |
| Cleaning | Local cleanup confirmation after loop ended | 1 second |
| Closed | Candidate usable only if every required phase succeeded | 12-second global model cap |

Unexpected event order, duplicate sends, disconnect, cancellation, protocol
errors or late completion cannot yield model success. A positive reply is
only a candidate until stop/join and cleanup succeed. Failed/backwards clocks,
a global expiry, or a stuck stop/cleanup request containment and clear the
candidate. Once abandoned, later events cannot turn it into success. No
process signal or actual containment action exists here.

Callbacks during the send call must be bounded-copied and queued by a future
adapter, then fed after send confirmation by a serialized owner. This model
contains no queue, mutex, DSI callback or thread. Late callback fixtures never
restamp/replace the accepted candidate. That does not prove that real callbacks
are quiescent or that freeing native app storage is safe.

## Requirements not implemented by this preparation

- Actual DSI object/storage/event ABI, profile/device/session extraction and
  live version-4.5 service availability.
- Selection of one coherent cpp-ne or gpp family, loader ordering and explicit
  retained libsocket provider, checked in the eventual linked target output.
- A real monotonic clock source and failure handling at the OS boundary.
- An independent hard watchdog covering blocked initialization, sends, stop,
  thread join, cleanup and output. No timeout exists without model events;
  supplied-time tests cannot bound an actual blocked call or stdout pipe.
- Verified parent/child ownership if containment uses a supervisor, and real
  callback lifetime/join before free or unload.
- Target logs/capture/status gate, SDK build, relocation/import inspection,
  car staging/help/startup or any vehicle measurement.

The nominal model timeouts are design fixtures, not measured QNX timing or
a validated vehicle-test budget. A real caller cannot claim success merely
by labelling an unverified state as SERVER_UP, SEND_OK or STOP_OK.

## Scope and progression

The first Ubuntu step verifies these host fixtures and records their source,
compiler and outputs. It neither edits milestone-7 nor uses Docker/QNX.
After review, a separately bounded DSI adapter and native build could be
prepared. That is future work, not an activation supplied by this package.
Existing execution/HMI gates remain; no BMW action is requested here.
