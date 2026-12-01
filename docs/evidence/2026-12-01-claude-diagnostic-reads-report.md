# Laptop diagnostic reads and MOST prerequisites — 1 December 2026

**Direct DME and EGS reads over ENET/HSFZ now work from the owner's
Chromebook.** All 13 candidate gauge signals answered at warm idle, bootmod3
map slot and ethanol content were read by direct memory address, and the
MOST/DSI files that a cable-free worker would load exist on hu-omap.
These are laptop-side and read-only head-unit observations. **No plugin, HMI
activation, head-unit diagnostic request or MOST request was made.** Live CDS
RPM, adapter-free telemetry and plugin stability remain unverified.

## Conditions

- Owner's 2017 F20 M140i, B58, bootmod3 OTS "Multimap Stage 2+", MHD flex
  kit. Engine running, parked, about 670 RPM.
- ENET cable to the Chromebook. HSFZ gateway `192.168.16.102`, TCP 6801;
  head unit (SSH, `hu-jacinto`) is `192.168.16.101`. Requests to the head
  unit address on 6801 connected but received no DME reply.
- bootmod3 closed during the owner's own read scripts.

## 1. bootmod3 traffic captures (Wireshark)

| Capture | Bytes | SHA-256 | Content |
| --- | ---: | --- | --- |
| First (started mid-session) | 262376 | `571ba5be5f96828f07811d4b531fd24c4beb9f9f4adc0fc5cf00f8902b0de23b` | 24.3 s; only alternating `22 F3 00` / `22 F3 01` reads every 50 ms |
| Second (started before bm3) | 102300 | `867de1631245083ddcbb65befd69f6b8fdf780827ad5a1a46b03d56cce948f93` | Full connect sequence including `2C` definitions |

Both captures contain the vehicle VIN (`22 F1 90` to the gateway) and remain
outside Git. bootmod3 identifies the ROM by defining F301 over the marker at
`0x0977FE4C`; the reply contains `EPST:R1C9J8B3B` and `R1C900000CHKXA`.
`F300` is defined from standard identifiers (including `580F` intake air).
`F301` is defined from memory addresses; its first five entries are:

| F301 byte | Address | Size | Observed | Interpretation |
| ---: | --- | ---: | --- | --- |
| 0 | `0x4005E14A` | 1 | 210 (204 when ethanol read 48) | tracks ethanol; meaning unknown |
| 1 | `0x4005E096` | 1 | 49 | ethanol % candidate A |
| 2 | `0x4005E140` | 1 | 49 | ethanol % candidate B |
| 3 | `0x4005E141` | 1 | 65, 67, later 72 | rising; meaning unknown |
| 4 | `0x4005E006` | 1 | 3 | map slot index; owner confirms Map 4 |

bootmod3's dashboard displayed 49% ethanol. bm3 also sent `31 01 10 01 …` to
module 0x40 and `31 01 02 05 …` to the DME during connection. They are not
needed for, and must not be copied into, a read-only build.

## 2. Direct memory reads (`bm3_read_test.py`)

Script SHA-256 `d46436a3263922330da6af31eb78fdf1fbc2ced4dea44a96aa0af32209e73a99`.
It sends only `23 14 <addr> 01` to the DME (0x12).

| Address | Reply | Value |
| --- | --- | --- |
| `0x4005E006` | `63 03` | Map 4 |
| `0x4005E096` | `63 31` | 49 |
| `0x4005E140` | `63 31` | 49 |
| `0x4005E14A` | `63 D2` | 210 |
| `0x4005E141` | `63 48` | 72 |

The MEVD17 accepts direct `23` reads in this region; bm3's own `2C` path is
not required. Map address and decoding agree with iDriveDeck/EntryNav's
`R1C900000` profile. These addresses are ROM-specific and must be gated on
marker identification. Which ethanol address is the displayed value remains
open until the two diverge after a blend change.

## 3. Candidate gauge signals (`b58_did_check.py`)

Script SHA-256 `3a5963e8ec315a084ba5468d55b2572c61d15f5e14ce87804b2a27ed3fc5f8c2`.
UDS `22` and OBD mode `01` reads only; decodes from iDriveDeck
`gauge_core.c` (MIT). Three rounds, one second apart:

| Signal | Request | Observed range |
| --- | --- | --- |
| Ambient pressure | DME `22 4201` | 101.03–101.04 kPa |
| "Manifold absolute" | DME `22 4205` | 101.21–101.23 kPa |
| Lambda | DME `22 5889` | 1.00–1.02 |
| Ignition timing | DME `22 4A49` | −0.4 to +2.0° |
| Intake air | DME `22 580F` | 36.75 °C |
| Rail pressure | DME `22 56D7` | 98.2–100.3 bar |
| Oil pressure | DME `22 586F` | 2.50–2.58 bar |
| Oil temperature | DME `22 4300` / OBD `5C` | 100.55–100.65 °C / 103 °C |
| Gearbox temperature | EGS `22 DA12` | 42 °C |
| RPM | OBD `0C` | 667.5–669.5 |
| Coolant | OBD `05` | 100–101 °C |
| Voltage | OBD `42` | 14.26–14.32 V |

`4205` reads ambient at idle, so it is most likely pre-throttle boost
pressure, not post-throttle manifold pressure. A parked rev or OBD `0B`
comparison is needed before labelling the boost gauge. Values are plausible
for warm idle but not cluster- or logger-verified.

## 4. MOST prerequisites on hu-omap (read-only listing)

- `/opt/sys/bin/most` running (PID 32790, 11 threads); presumed provider of
  `DSYSMOSTServer`, not confirmed.
- `/opt/sys/lib` holds `libsys_dsi_base.cpp-ne.so.4` (38776 bytes, SHA-256
  `70f2182907599850094b013cd5794853cbc6517be4c24203659b73ec46d20896`, needs
  `libcpp-ne.so.4`) and `libsys_dsi_base.gpp.so.4` (38792 bytes, SHA-256
  `6a25bdb99fdfabccf5a8189c1fc21b5f74083229d8db179110357f64300871ed`, needs
  GNU `libstdc++.so.6`), plus colibry, servicebroker, trace and commonapi21.
- `/opt/sys/lib` is not visible through `/net/hu-omap/`; use `on -f hu-omap`.
- Offline: both variants export all 14 functions iDriveDeck's `dsi_bind.c`
  binds. Disassembly of the cpp-ne variant shows callbacks at app+0xCC
  (`DSIClientHandleServerAvailable`), +0xD4 (`DSIClientDataResponse`),
  +0xD0 and +0xDC, consistent with `dsi_abi.h`. The 460-byte client size,
  event offsets and interface version 4.5 are not verified.
- The DSI cpp-ne variant introduces `libcpp-ne.so.4`, distinct from the
  `libecpp-ne.so.4` that BMWOTFapi already brings into HMI. Any MOST client
  belongs in a separate worker process, never in HmiMain3D.

## Consequences

- Status "Direct DME communication: Unverified" can be narrowed to: verified
  from the laptop over ENET/HSFZ; unverified from the head unit and over MOST.
- The signals requested by the owner (boost, AFR, gearbox temperature,
  ethanol, map) exist and decode on this car over HSFZ. None of boost, AFR,
  ethanol or gearbox temperature is among the 263 catalogued CDS properties.
- Gearbox temperature requires the EGS, which iDriveDeck's MOST tunnel cannot
  reach; adapter-free gearbox temperature remains unavailable.
- A head-unit MOST read is the next unknown. It requires executing a worker
  on hu-omap and therefore falls under the existing execution pause.
