# NBT Evo SWFL 007_047_001 comparison

Claude's offline report for `swfl_00002720.bin.007_047_001` identifies
plain and LZO-packaged copies of `HmiMain3D`. The plain executable and
the decompressed copy agree at 58,217,296 bytes, SHA-256
`601ebca3aaa20f8e36bdfa68c237b35d5cb7ba87cb253595d717ffbda6955424`.
The saved BMW executable is 58,795,504 bytes, SHA-256
`027cf939eb503cb55048fba575b4155d28acfaec62020d40d6ea1caa3204b8cf`.
The BMW copy remains the reference for discovery and app lifecycle.

The saved vehicle frameworks carry the build tag `NBTevo_ID5_1903_Release`.
The saved donor files carry `NBTevo_ID5_2111_Release`. Claude reports the
package's frameworks carry `NBTevo_ID5_2211_Release` and differ from the
donor files only in the embedded build paths. The reported framework
similarity does not establish compatibility of the HMI executable or a
validated IDEmu profile.

The saved BMW and donor sizes, hashes and framework tags were independently
checked. Observations about the SWFL itself are attributed to Claude's
report, SHA-256
`231b3425b98acd6f4d12bf12975d181302ddcd22a9657cdca42c7063d0b49570`.
The [documented IDEmu profiles](https://github.com/herrbimmer/IDEmu/blob/b6bb8087b423184a814d82c1344d4a5c8d931310/docs/NBT_PROFILES.md)
identify other HMI builds. This result leaves the vehicle admission and
recovery questions in the [trial plan](2026-11-30-xml-only-observation-recovery-plan.md)
open.
