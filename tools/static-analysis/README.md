# Read-only ARM32 static-analysis helpers

Host-only tools for reviewing the private BMW framework libraries without
running or loading them. Each target file is opened as bytes and parsed as
ELF32; instructions are decoded with the ARM disassembler in the system
LLVM 12 library (`/usr/lib/x86_64-linux-gnu/libLLVM-12.so`, called through
`ctypes`). `c++filt` is used for demangling. No BMW binary, and no code
from one, belongs in this folder.

Run with `python3 -I` so nothing is imported from the current directory.

## `armdis.py`

```sh
python3 -I armdis.py LIB.so syms REGEX          # functions matching a demangled-name regex
python3 -I armdis.py LIB.so func 0xADDR [LEN]   # disassemble one function (or NAME regex)
python3 -I armdis.py LIB.so plt                 # PLT stub addresses and imported names
```

Branch targets are annotated with local function or PLT names, and
`ldr rX, [pc, #n]` with the literal value.

## `compare_funcs.py`

```sh
python3 -I compare_funcs.py DONOR.so CAR.so                # AppFramework set
python3 -I compare_funcs.py --set core DONOR.so CAR.so     # CoreFramework set
```

The `core` set covers every `AbstractHandler`, `Dispatcher`, `IDispatcher` and
`Looper` function in the donor and those four vtables.

Compares the CDS/handler functions listed in `FUNCS` (18) word for word, and
the `bmw::PluginApp` vtable slot by slot (by relocation symbol). Each item is
IDENTICAL, RELOCATED or DIFFERENT; differing words are printed, with
disassembly for DIFFERENT ones. Exit status is 0 unless something is
DIFFERENT or missing.

RELOCATED is reported only when every differing word in a function is a
literal that a single unconditional `LDR` loads and an `ADD …, PC, …` turns
into an address, and that address resolves in both builds to the same GOT
slot or the same defined symbol. For a GOT address, every slot the function
could index through it with its other literals must also match. Anything
else stays DIFFERENT. The full rule is in the script's docstring.

Tests (synthetic words, no BMW binary or LLVM needed):

```sh
python3 -I -m unittest discover -s tools/static-analysis -v
```

Result on 4 December 2026, donor `libAppFramework.A.so` (SHA-256 `75aff211…`)
against the car build (SHA-256 `057618b8…`, 51,580 bytes): 14 functions and
the vtable IDENTICAL; `PluginApp::handleMessage` and the three
`PluginAppHandler` destructors RELOCATED (GOT-base literal; code moved by
`0x1c`, GOT by `0x20`). Donor against itself: all IDENTICAL.

Result on 5 December 2026, `--set core`, donor `libCoreFramework.A.so`
(SHA-256 `235d275f…`) against the car build (SHA-256 `7c6ad2a7…`, 95,400
bytes): 19 functions and all four vtables IDENTICAL, 13 RELOCATED, 6 DIFFERENT
(constructors, `popLooper`, `Looper::run`). The six were resolved by hand to
string literals with the same text, except the assertion source path, plus a
GOT-base literal whose `ADD …, PC` falls just outside the window. See
[the 5 December note](../../docs/2026-12-05-coreframework-dispatcher-lifetime.md).
