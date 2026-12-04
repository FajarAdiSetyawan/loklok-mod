# DEAD ENDS

Approaches already tried and **refuted with evidence**. Each entry states the failure
signature so you can recognise it instead of burning hours re-deriving it. Do not retry
these: the conclusion came from hardware evidence, not from lack of effort.

## Runtime hooking

**LSPosed** — dead on this ROM. LSPlant fails with
`Failed to find GetMethodShorty` inside every process. Nothing loads.

**Zygisk** — enabling it makes iJiami silently exit any injected process: the target app
dies at packer init. Keep Zygisk off.

**Frida** — detected regardless of renamed binary or custom port. Attach times out (the
app self-ptraces); spawn produces a silent native exit while the agent maps are scanned.
The app also hangs at startup whenever `frida-server` is running. Renaming the server does
not help.

Consequence: there is **no working dynamic instrumentation path** on this device. Patch
statically.

## TLS interception (for the paywall investigation)

`res/xml/m.xml` is a network-security-config with **no `<pin-set>`**, only
`cleartextTrafficPermitted=true` and trust-anchors for `system`, `@raw/certum_ca`,
`@raw/ecc`. That appearance is a decoy.

1. **Rebuilding the NSC** with `aapt2` produces `xml_m.xml.flat`, which is not the final
   compiled form. Installing it crashes at startup:
   `Failed to parse XML configuration from m` / `Unable to instantiate application s.h.e.l.l.S`.
2. **Installing the proxy CA as a real system CA** (Magisk module writing into
   `/system/etc/security/cacerts/`) still gets rejected:
   `Client TLS handshake failed ... tls alert certificate unknown` for
   `api.meicaizi.com`.

So pinning is enforced in native/VM-protected code, not through the NSC.
`libsigner.so` is only the Adjust SDK (`Java_com_adjust_sdk_sig_NativeLibHelper_nSign`),
not the pinning site — do not chase it.

**Cleanup is mandatory after any such attempt.** Remove `/data/adb/modules/mitmca`, then
**reboot** (the overlay stays mounted until reboot; `rm` on
`/system/etc/security/cacerts/<hash>.0` reports read-only and the file still lists), then
`settings put global http_proxy :0`. After an interrupted MITM test the app showed
"Request data is abnormal" and recovered only after a clean reboot.

## Client-side bypass of the 1080P "VIP benefit" dialog

Closed after three investigations. Every attempt below was tested on device and failed:

| Attempt | Result |
|---|---|
| set `flutter.np_GrootPlayerDefinition`=GROOT_HD + `GrootPlayerAdvanced`=true, before launch and at runtime | dialog unchanged — these keys are *effects* of the reward, not causes |
| set `sp_try_quality_time`=now | no trial activated |
| reset/clear `sp_try_quality_count` | app resets it itself |
| disable network so the ad fails | no fallback reward, only "Network disconnected, unable to play" |
| Firebase Remote Config flags | RC cache holds exactly one encrypted key (`high_defense_domain_prd`), no VIP/quality flags |

Why it cannot work: the player list comes from
`https://api.meicaizi.com/woden/dynamic/talk/getPlayerList`, and only `-sd` renditions are
ever delivered. CDN URLs carry a per-directory, short-expiry `hdnts` token; a stale token
returns HTTP 499. HD is minted server-side per request, so no local patch can conjure a
stream that was never issued.

Additional refutation of the "just remove the dialog" idea: even blocking ad domains kills
the reward callback, so you get no reward at all. And after a successful ad the UI label
reads "1080P+" while the process still only ever requests `...-microframe-sd.m3u8` — the
label is cosmetic.

**The one thing that does work** (user-discovered, reproduced twice): while the rewarded ad
plays, tapping the ad creative itself — not the close button — fires the SDK's focus-loss
path, which closes the ad early **and still grants the reward**. A 22 s ad becomes ~5 s.
Needs no root, no patch, and survives app updates. Caveat: the reward is per video.

Do not re-run the bypass experiments. If the user asks again, lead with the tap trick and
state plainly that the dialog itself is server-authorized.

## Manifest surgery (embedding an accessibility service in the APK)

Declined as a plan. The manifest is iJiami-protected and does not parse cleanly —
`apktool` complains `Content is not allowed in trailing section` plus an unbound
`android` prefix. Adding a component to a protected manifest would very likely trip
integrity checks and kill the app at startup, which is the failure class already observed
many times here. On-screen tapping needs the accessibility permission regardless, so the
host has to be an external app anyway.

## Static reading of gate logic

iJiami's VM interpreter means there is no app dex to decompile — not in memory, not on
disk. `work/jadx_out` shows only the `s.h.e.l.l.S` loader stub. Plan around observed
behaviour, not decompilation.

## Memory-scan pitfalls

Earlier sessions concluded certain strings "never exist in process memory". That was a
scan-coverage artifact, not a finding. Two specific traps:

1. **The 1 GB Dalvik main space is one region and was skipped.** `maps`-driven region lists
   filtered out anything over ~100 MB, which excluded `0x02000000–0x42000000` — where the
   app's real strings actually live.
2. **`maps`-driven `dd` produced 0-byte files** on this ROM. Only the hardcoded range loop
   reading 8 MB chunks (`ibs=4096 skip=$((off/4096)) count=2048`) reads reliably.

Also: an m3u8 URL is no longer resident mid-playback (ExoPlayer consumed it), so a heap
scan while a video is playing finds nothing. Scan during the first seconds of a fresh play.

Treat any older "not in memory" verdict as unproven.

## Player UI control traps (if you drive the UI)

Two look-alike header icons near `(873,138)` and `(1005,138)` — one is fullscreen, the
other opens the Cast page. Tapping the wrong one navigates away; recover with BACK.

In portrait detail view the header fullscreen icon is unreliable. Dependable route: tap the
video area (`~300,250`) to go fullscreen, tap mid-video (`~540,400`) to reveal controls,
then tap the quality label bottom-right (`x≈2029–2053, y≈988`). Controls auto-hide within
~2 s, so the reveal-tap and quality-tap must be back to back (≤1 s apart).
