# Rain Root

An original cozy puzzle shop game at a rainy Nepal border crossing for
GameDistribution (HTML5), built with Defold 1.14.0. Game 18 of the GD
factory queue. Landscape 1136x640. Category: Casual / Puzzle.

## The game

A rainy Nepal border crossing, from Kakarbhitta Gate to Everest Gate.
You run a food stall: hungry travelers order root vegetables (potato,
yam, taro, ginger), but the tubers are buried invisibly in a 24-plot
muddy field. Probe plots with your hand digger: its dial reads COLD,
WARM or HOT by Chebyshev distance to the nearest buried tuber. Tap a
marked plot to dig it up, then tap a customer to serve a tuber from
your basket. Monsoon rain fades probe marks after a few seconds (6s
early, down to 4s late), so dig fast. The digger wears out (5
durability per dig, 100 total) and must be repaired mid-rush (2.5s
channel, R key or REPAIR button). Serve every customer before 3 walk
away hungry.

- 12 levels (Nepal border crossings), missions rotate score target /
  lose no customers / clean digs only. Stars by score.
- Customers: 4 on L1, +1 every 2 levels, capped at 9; from L4 every
  third customer orders 2 tubers. Patience 35s L1 down to ~22s late.
- Tuber pool unlocks progressively: potato only L1-2, +yam L3-4,
  +taro L5-7, +ginger L8+.
- 2-3 extra buried decoy tubers per level. Win bonus 100 + time bonus
  up to 300. +100 per tuber served, +25 clean dig (first probe of that
  plot), +50 per fully-served customer.
- Endless mode: waves keep coming, 3 missed waves end the run.
- Save data: unlocked level, stars, endless best, muted, played_once
  (sys.save file "rain_root").

## Controls

- Mouse / touch: tap a plot to probe, tap a marked plot to dig, tap a
  customer to serve, tap MODE to switch PROBE/DIG, tap REPAIR to fix
  the digger.
- Keyboard: R repair, P / Esc pause, M mute, Enter submit (PLAY / next
  / retry), A autoplay bot (verification aid), U unlock all levels
  (title only), X bot-hold latch (fast-forward continues, bot picks
  stop), Space action (repair).

## Ads (GameDistribution)

Pre-roll on first Play tap only (gated by the saved `played_once`
flag). Interstitial on Next Level. `SDK_GAME_PAUSE` mutes and pauses;
`SDK_GAME_START` / `CONTENT_RESUME_REQUESTED` resumes; `SDK_ERROR` /
`AD_ERROR` / `AD_SDK_CANCELED` also resume if ad-paused. All wrapped
in pcall guards, so the game runs fine with no SDK / no network.
`[gamedistribution] game_id = PLACEHOLDER` until the portal entry is
created.

## Build

Defold 1.14.0, platform `wasm-web` (NOT `js-web`):

```
cd ~/workspace/defold/projects/rain-root
export _JAVA_OPTIONS="-Djava.io.tmpdir=/home/hatch/workspace/defold/tmp"
# extender reverse proxy on 127.0.0.1:8080 + egress truststore
# (see ~/workspace/defold/README.md for the full command)
~/workspace/defold/run-bob.sh --build-server http://127.0.0.1:8080 \
  --platform wasm-web --variant release --archive \
  --bundle-output dist/html5 resolve build bundle
```

NOTE (Dec 5, 2026): in a proactivity background-preparation session
the egress proxy denies non-curl requests, so the extender is
unreachable and a full bob build fails at the engine step. The content
archive still compiles locally: run the bob build, let it fail at the
engine step, then copy the fresh `build/default/game.arcd/.arci/
.dmanifest/.projectc` over `dist/html5/Rain Root/archive/game0.*`
and update `archive_files.json` sizes. The engine (wasm) does not
embed Lua, so this is a safe repackage when only Lua changed.

## Verify

Headless Chromium (file://, manual EngineLoader.load; Chrome 157
blocks loopback http):

```
cd verify
node verify.js "file:///home/hatch/workspace/defold/projects/rain-root/dist/html5/Rain Root/index.html"
node sweep_levels.js "file:///home/hatch/workspace/defold/projects/rain-root/dist/html5/Rain Root/index.html"
```

The full battery covers: SDK presence (4/4), title + non-blank canvas,
how-to open/close, L1 population, serve-fail with empty basket,
probe dial, dig via mark (durability 100 -> 95, proving the -5 build),
probe-mark fade and re-probe, MODE toggle, autoplay wins a fresh L1
(score >= 700, mission complete, 2+ stars), NEXT LEVEL to L2,
save/load across a page reload, lose path (3 walkaways) + TRY AGAIN,
repair on L12, endless wave 1 win + NEXT WAVE + pause/resume/mute,
endless run ends after 3 missed waves, U unlock spot checks L5/L12,
no page/console errors. The sweep wins all 12 levels by autoplay and
compares scores against the star thresholds and mission targets in
`main/levels.lua`.

## Art and audio

All art is hand drawn in code (`tools/make_art.py`, PIL, no AI images,
no copied assets). All sound is synthesized locally
(`tools/synth_audio.py`, numpy, no AI audio, no downloads): 11 SFX +
2 music loops.

## Defect fixed during verification (Dec 5, 2026)

Digger could never break: dig cost was -4 per dig at 100 durability,
and a level has at most 24 digs, so durability bottomed at 4 and the
repair mechanic was dead code. Fix: dig cost 4 -> 5 in
`main/model.lua`. Verified: durability 100 -> 95 after one dig, and
repair triggers on L12.

## Pack

`dist/gd-upload/` holds the GD upload zip (index.html at root) + 5
thumbnails from real gameplay + description / instructions / tags /
activation text files. See `docs/gd-listing.md` and
`docs/gamedistribution.md`. Do NOT create a git repo or push without
the owner's go-ahead.
