# DSI copied-message host review

Run on Ubuntu with Python 3.8+, Linux `cc` and binutils `nm`:

```sh
sha256sum -c SHA256SUMS &&
python3 -B review_mapping.py
```

No Docker, SDK or BMW connection is needed. The helper runs 21 host checks,
saves four synthetic field-mapping fixtures and creates a unique review
archive under your home. Upload the `.tar.gz` it prints and send the output.
Only our freshly compiled Linux decoder is loaded during tests; no captured
DSI/BMW library is loaded. Compiled files stay temporary, outside the archive.
No milestone-7 file or earlier reviewed tool is changed.

The [design](DESIGN.md) separates actual library alignment/callback behavior
from the upstream MOST schema and synthetic values. The main corrections are
a 32-byte aligned body prefix for that schema, copied-byte return counts,
and keeping header cookie, message-client word and requested cookie separate.
A routing match is not a response-correlation or RPM success claim.

This is not a car adapter. Headers refuse QNX builds, and no code connects
the decoder to live DSI or manufactures a session for the old model. A future
native reader must also establish actual available bytes rather than trust
the library's allocation-capacity bound. HMI/plugin execution remains paused.

`python3 -B review_mapping.py --check-local` verifies the eight source pins
without compiling or running tests. Earlier 32/14/26 test suites need no repeat.
MIT upstream provenance and its [LICENSE](LICENSE) are retained for the logical
field order. GitHub publication waits for the end-of-day request.
