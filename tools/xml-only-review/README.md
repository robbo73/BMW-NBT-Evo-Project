# XML-only native-host control: offline review preparation

This client-side Python script reads the existing milestone-7 project and
creates a separate local review variant. It has no network/SSH operation,
compiler call, vehicle staging, promotion, restart or native execution.
No original source, binary, manifest or resource file is opened for writing.

The actual captured HMI recognizes the exact file marker `{xmlOnly}`.
Static checks in NATIVE-TRACE.json establish its string initialization,
comparison, custom-library-load skip and later stock PluginApp construction.
The same audit finds no mismatch in the existing candidate's checked
factory/constructor call contract. None of that is a live XML-only test or
an explanation of the whole-unit restarts.

## Run on Ubuntu

No Docker, SDK, compiler, root or pip package is needed. After checking the
preparation's SHA256SUMS, run:

```sh
python3 -B prepare_xml_only_review.py "$HOME/milestone-7"
```

In the repository layout, use:

```sh
python3 -B tools/xml-only-review/prepare_xml_only_review.py "$HOME/milestone-7"
```

It validates eight original file hashes before creating output: the four
reviewed source/binary baseline files, original manifest, XML description
and two resource ZIPs. XML parsing and ZIP integrity are checked locally.
An unexpected input stops preparation; nothing is repaired or overwritten.
A fresh output directory/archive is created outside milestone-7, with hashes
and a JSON review record. Upload that resulting review archive for inspection.

## What is generated

Four local payload files under NbtAadXmlOnlyCheck:

- A proposed NbtAadXmlOnlyCheck.manifest with `<file>{xmlOnly}</file>`.
- The three unchanged NbtAad XML/text/image resources.

The proposal sets autoStart to **no** and retains the existing Etch connector
ID 210. It contains no ELF or shared library and makes no CDS/RPM request.
The unchanged resources still have Android Auto labels/actions; they are a
resource-loading control, not a working Android Auto or gauge app. Source
and ELF hashes of the current full/init-only candidates are preserved.

This is an offline proposal, not a ready vehicle trial. autoStart=no is not
a guarantee of inactivity when discovered. The native HMI can parse/admit
resources and instantiate an app; UI/action/focus IDs and connector 210 still
require conflict review. Exposure/observation/recovery must be designed and
reviewed before anything is placed in a real discovery root. Old hidden
stages remain untouched. Do not resume the standalone dlopen probe.

A pass here verifies local assembly and integrity only. BMW native XML/schema
acceptance, admission, connector behavior, lifecycle, discovery with an
expiring provider, loss-of-SSH recovery and live CDS remain unverified.
