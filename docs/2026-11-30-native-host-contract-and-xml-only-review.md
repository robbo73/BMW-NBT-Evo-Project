# Native-host contract and XML-only review — 30 November 2026

The owner returned to Ubuntu. All four reported full/init-only source and
binary hashes still match the retained reviewed inputs; the VM remains
192.168.8.157. No rebuild, source patch or runtime replacement is needed to
restore that baseline.

The verified HMI binding snapshot supplies a measured existing context, but
not a crash fix. This follow-up checks the native creation contract and
identifies a distinct stock XML-only path that can separate manifest/
resource discovery from loading our custom library. It is statically traced,
not vehicle-tested, and no activation is included in this preparation.

## Existing candidate contract

[Thirty-seven instruction checks](evidence/2026-11-30-native-host-contract-audit.json)
verify the selected loader, factory and constructor sites in the original
HMI, actual car AppFramework and retained initialization-check binary.

- The native create callback at 0x243addc loads descriptor+0x10 and supplies
  dispatcher in r0, raw name pointer in r1, parameters Bundle in r2 and
  configuration Bundle in r3. This agrees with the existing createApp
  declaration. A BasicString object is not passed as that callback's name.
- The existing compiled check allocates 0x200 bytes and invokes the exact
  exported PluginApp constructor signature. Its ARM argument setup agrees:
  this in r0, dispatcher r1, BasicString temporary r2, major 1 in r3;
  minor 0, RHMI 1, params and config on the stack.
- The candidate copies 0x90 bytes from native vtable address point minus
  eight: two header words plus 34 primary slots. Earlier symbolic slot
  checks remain applicable. This does not validate every object field or
  the full manual-vtable lifecycle technique.
- The native default base-app path allocates 0x160 bytes. The candidate's
  larger 0x200 allocation is not an identified overflow or reason to replace
  it with upstream sizeof assertions. No constructor-contract mismatch was
  identified in these selected checks; this is not full ABI certification.

The previous onFinalize return-type and compiler-version questions remain
insufficient grounds for a speculative patch. Actual initialization and
shutdown stability remain unverified.

## Built-in XML-only route

The actual firmware initializes ManagedPluginApp::XML_ONLY_PLUGIN to the
exact string **`{xmlOnly}`**, not a guessed filename:

| Static stage | Verified site |
| --- | --- |
| Marker string | 0x30433df |
| BasicString constant initialization | 0x243be48..0x243be60 |
| Managed init compares file value to marker | 0x243cb58..0x243cb6c |
| Equality stores flag at managed record+0x85 | 0x243cb70..0x243cb74 |
| Equality skips custom-library load section | 0x243cb78 → 0x243d060 |
| Native managed-init state/success | 0x243d060..0x243d070 |
| Later app creation tests the flag | 0x243ad00..0x243ad08 |
| Default base allocation / native constructor | 0x243ad34..0x243ad5c |

The native branch bypasses this custom dlopen/pluginAppInfo path and later
constructs BMW's existing base PluginApp. It still requires connector,
manifest, description, resources, admission and lifecycle handling. Those
can fail independently of a custom library. This is a candidate control for
that distinction, not evidence that an XML-only app has worked on this car.
The native default branch also uses fallback version values when no custom descriptor is present, so it is not a test of our custom version triplet. It does not call cdsAddPropertyChangedEventHandler or cdsGetPropertyAsync.

## Offline-only review variant

The [local preparation helper](../tools/xml-only-review/README.md) reads eight
pinned milestone-7 inputs: the four existing source/binary baseline files,
original manifest, description XML and both resource ZIPs. It checks original
hashes, basic XML parsing and ZIP integrity before creating any output.

It writes only a fresh local directory outside milestone-7. The proposed
NbtAadXmlOnlyCheck payload has four files and no ELF/shared library:

- NbtAadXmlOnlyCheck.manifest, with `<file>{xmlOnly}</file>` and autoStart=no.
- The three unchanged NbtAad description/text/image resources.

The connector remains Etch ID 210. The resources retain the original
Android Auto labels/actions as a controlled resource set; they do not
implement Android Auto or a telemetry screen without app logic. Their
UI/action/focus IDs and connector ID need conflict review before any HMI
exposure. autoStart=no is a preparation default, not a guarantee that a
registered/discovered app cannot be instantiated or affect HMI.

The helper contains no network, SSH, compiler, promotion, restart or target
execution command. The full/init-only binaries are read for identity only
and are not copied into the review payload. Source/staged candidates remain
unchanged. Merely preparing this archive is not a vehicle trial plan.

## Verification and Ubuntu handoff

A disposable host fixture assembled from the retained exact inputs passes
all identity/XML/ZIP checks. Changing the source manifest is refused before
creating output; trying to put output inside the project is also refused.
The frozen prep was re-extracted and rerun. All eight resulting review files
are byte-identical to the first run, including the four payload files.
There was no new unit suite, QNX build or native execution for this file
preparation. The instruction checks are static assertions, not live tests.

The [preparation metadata](evidence/2026-11-30-xml-only-review-preparation.json)
records these checks and the delivery identity:

```text
nbt-xml-only-review-prep.tar.gz
6932 bytes
SHA-256 01873e7a373768025cd1db816a1392c4aa6cef6a1c72a59d69e335e193897925
```

The prep contains exactly five source/metadata files, no BMW binary or
resources. On Ubuntu its helper reads the owner's own current resources
and produces the separate review archive. No Docker, SDK, compiler, pip,
root or BMW connection is needed. An owner-generated review archive is
pending independent inspection at this checkpoint.

## Remaining decision

After local assembly is checked, design and review the smallest concrete
exposure/observation/recovery procedure for this XML-only control. A future
result should identify discovery, managed initialization, resource loading
and native app creation separately; it cannot rely on our custom library's
log markers because no such library is present. Existing path registration
and admission predicates are supporting evidence, not actual app success.
An expiring discovery file is still not an app unload or guaranteed HMI
recovery mechanism.

Do not expose the proposal, restart HMI or resume standalone dlopen probes
from this preparation. Plugin/HMI activation trials remain paused. If a
future XML-only control succeeds, it narrows the native-host investigation;
it does not validate our custom factory/lifecycle, live CDS or RPM. Those
remain separate milestones.

Follow-up: the [owner-generated review archive](2026-11-30-xml-only-ubuntu-review-results.md) now passes all archive/hash/XML/ZIP checks and matches the frozen cloud output across all eight review files. No vehicle operation follows from that local assembly result.
