# CDS session close and pending RPM work

The saved vehicle libraries distinguish three events during shutdown. The app
removes its delegate, the provider closes the CDS session, and the framework
finishes dispatching app messages. Each protects a different lifetime.

| Question | Evidence from the stock implementation |
| --- | --- |
| Does ordinary unbind remove the pending get? | In libhmiremoting, CCarDataProvider2::unbindPropertyChangedEvent looks up the property in its subscription list map at +0x58. getPropertyValueAsync looks up its per-property queue at +0x70. onPropertyValueChanged has delivery paths for both. Unbind alone supplies no evidence of cancelling an outstanding get. |
| What happens to a late message that has yet to look up the app delegate? | AppFramework's invokeCDSUpdate at 0x57e8 looks up the property at delivery time. A missing key branches to return before calling the delegate. This covers a completed removal followed by a new lookup while the key remains absent. A callback that already passed lookup needs separate accounting. |
| What additional cleanup happens at shutdown? | The concrete provider interface slots used by the local adapter resolve to unbindProperty and closeSession. The corresponding libhmiremoting relocation slots are 0x69d0d0 and 0x69d0e4. For a found session, closeSession calls unbindAll, waitForPendingRequests, then uses a blocking marshal for close. The provider destructor also destroys the per-property pending queues. |
| What does the wait establish? | waitForPendingRequests takes and releases the session semaphore. In the get path, _getPropertyValue decrements the pending counter immediately after getPropertyValueAsync returns. Later value-change dispatch has its own increment/decrement pair. The counter covers marshalled work. A completed get submission can still be awaiting a value when its count is released. |

Selected libhmiremoting sites for reproducibility: subscription lookup
0x197fe8–0x197ff0, get queue lookup 0x198858–0x198864, delivery lookups
0x198378 and 0x19869c, session close 0x19c314, wait 0x196c70,
get submission return 0x19a87c–0x19a888, queue destruction 0x197044 and
0x1970a4–0x1970a8. Input SHA-256:
`f5e0c7e78bc7054b96817064b7cd9cc6502e103759bab63a56a0320693aa1d37`.
The [framework shutdown review](2026-12-03-cds-candidate-lifecycle-review.md)
places connector close after the app handler's stop-completion signal.

The Ubuntu fixture deliberately invokes a saved callback directly after
finalization, with its code still mapped. Stock message delivery normally
performs the property lookup above. The synthetic 600 RPM line cannot
measure native callback timing or establish a safe unload point.

The remaining offline check is at the app manager and dispatcher boundary:
determine whether the manager waits for an already executing app callback
before destroying the app or releasing the library. A timed delay, another
successful host compilation, or receipt of a single sample cannot answer
that question. No car or SDK action was involved in this analysis.
