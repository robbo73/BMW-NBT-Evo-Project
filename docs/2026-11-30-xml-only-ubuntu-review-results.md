# XML-only review variant: Ubuntu output — 30 November 2026

The uploaded owner-generated review passes offline verification. All eight
review files are byte-identical to the frozen cloud output, including the
four proposed payload files. The manifest has the exact `{xmlOnly}` marker,
autoStart=no and the retained Etch connector ID 210. No custom ELF or shared
library is present. This verifies local assembly, not native HMI behavior.

## Archive and checks

Archive `nbt-xml-only-review.v4kxtp03.tar.gz`, 69626 bytes, SHA-256:

```text
308d01d52dd3d66bb5fb8df0bffb980b08f47366863f83f6cdb431d33eec6838
```

Checks passed:

- Eight unique ordinary members at the expected paths, without links or
  unexpected entries; all seven hashes in the included manifest agree.
- Every review file matches its frozen cloud counterpart byte-for-byte.
- REVIEW.json contains all eight original input pins and four payload hashes,
  matching the prepared helper and retained inputs.
- The manifest and description are well-formed XML with the expected roots,
  file marker, identity, resource paths and connector fields.
- Both unchanged resource ZIPs pass integrity checking and match their
  original source hashes.
- NATIVE-TRACE.json matches the retained 37-site static instruction audit.
- Payload names and file headers contain no shared library or ELF.

The [audit metadata](evidence/2026-11-30-xml-only-ubuntu-review-audit.json)
records archive, input and per-file hashes. Raw resource ZIPs and the full
review archive remain outside GitHub.

| Proposed payload file | Bytes | SHA-256 |
| --- | ---: | --- |
| NbtAadXmlOnlyCheck.manifest | 549 | 0f593cb72de523538875df1b08237bb86a7de2da7ff9bab525663f1e2b0b2a0f |
| NbtAad.xml | 10951 | 4a84717f83cee07e1f52cea95ddef932428e7c5470ee9227789dd045558d25e4 |
| NbtAad_ALL_Texts.zip | 7487 | 2b3ad02ec34cc476f53539070e5da7d9da4143ce75452e94499ad536532ad14b |
| NbtAad_ALL_Images.zip | 55671 | 38539939b8cf14343176e765d82144447918e6f26298f813fa6597381537047c |

The copied resource bytes remain the same AA-labelled control set. They
contain inherited action/focus/model IDs, not a new dashboard or CDS client.
The generated metadata reports the original inputs unchanged; this review
verifies the uploaded output and declared pins, not a second live inventory
of the Ubuntu working tree or its execution history.

## Scope and next step

The [static native-host review](2026-11-30-native-host-contract-and-xml-only-review.md)
identifies the firmware branch; XML syntax checks do not establish BMW schema,
resource, admission, connector or lifecycle acceptance. autoStart=no is not
a guarantee of inactivity in a registered discovery root. Exposing even this
library-free proposal is a real HMI operation and is not part of the completed
Ubuntu assembly.

No additional Ubuntu compile or existing-source change is needed for this
review variant. The next offline work is a concrete controlled admission/
resource observation plan, with identity/collision checks, bounded exposure,
observable native app stages, containment and recovery limits. Our custom
library's log banners cannot be evidence for an XML-only app. An expiring
manifest can limit discovery but does not unload a native app already created.

Keep the proposal local until that plan is reviewed. No vehicle staging,
activation, restart, native app construction, CDS subscription or RPM request
was performed by this review. Earlier hidden stages, full/init-only binaries
and Android Auto source remain unchanged. The restart investigation and live
RPM milestone remain unresolved.
