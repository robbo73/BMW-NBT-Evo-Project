# engine.RPMSpeed value series: read-only observer

**Owner-gated car read; designed and fixture-tested offline only; not
scheduled.** See §3 of the
[Trial A hand-off](../../docs/2026-12-10-trial-a-discovery-and-recovery-handoff.md#3-optional-read-only-follow-up-enginerpmspeed-value-series).

It reads the stock `CEngineSpeed2` field that the `engine.RPMSpeed` getter
uses (valid `+0x60`, raw u16 `+0x78`, RPM = raw / 4). It takes a time
series while an external subscription, such as AAIdrive via Connected
Apps, is live. It also records the property's bind state before and after
the series.

It reuses the unchanged `../native-cache-reader` transport and checks: one
SSH session, stock `dd` on `/proc/PID/as`, fingerprints, vtable chain and
bounded walks. It makes no CDS call, packet, injection, write, library
load or restart.

- **Default mode.** Mappings-only, with zero memory reads. Sampling needs
  `--read-values`.
- **Bounds.**
  - at most four providers, and 1–120 samples per provider, 0.25–5 s apart;
  - sampling stops before 480 calls / 240 KiB, below the transport's
    512 / 256 KiB.
- **Provider selection.** It samples only the providers whose
  `engine.RPMSpeed` property is `bound_with_handlers`. If there are none,
  it samples all of them for context.
- **Fixed false flags.** `live_cds_callback_verified`,
  `delivery_to_our_app_verified` and `cluster_agreement_verified` are
  always false; freshness is `unverified`.

```sh
python3 -B -m unittest discover -s tools/rpm-value-observer -p 'test*.py' -v    # 14 tests
python3 -B tools/rpm-value-observer/rpm_value_series.py --pid PID --output m.json            # zero reads
python3 -B tools/rpm-value-observer/rpm_value_series.py --pid PID --read-values \
    --samples 40 --interval 0.5 --phone-note "AAIdrive 656-667" --output v.json
```

A fresh PID and a new output file are needed for every run.
