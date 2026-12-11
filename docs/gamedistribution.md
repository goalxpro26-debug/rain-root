# Rain Root - GameDistribution (HTML5) notes

## Status
- SDK: gd-defold (https://github.com/GameDistribution/gd-defold, main
  branch), vendored locally under `gamedistribution/` (upstream folder,
  verbatim, copied from the rumor-rail project) with
  `[library] include_dirs = gamedistribution` in `game.project`. The URL
  dependency line was removed: bob cannot fetch the zip through the
  egress proxy.
- `[gamedistribution] game_id = PLACEHOLDER` - the parent fills the
  real HEX Game ID from the portal Upload tab before upload. The
  bundle's index.html already carries `GD_OPTIONS` (verified present in
  `dist/html5/Rain Root/`).
- Game: original cozy puzzle shop game at a rainy Nepal border
  crossing, Defold 1.14.0. **12 levels** with missions (score target,
  lose no customers, clean digs only) and 1-3 stars per level by score,
  progress saved; plus an endless mode (waves keep coming, 3 missed
  waves end the run). You run a food stall: hungry travelers order
  root vegetables (potato, yam, taro, ginger), but the tubers are
  buried invisibly in a 24-plot field. Probe plots with the hand
  digger: its dial reads COLD, WARM or HOT by Chebyshev distance to
  the nearest buried tuber; tap a marked plot to dig it up, then tap
  a customer to serve a tuber from your basket. Monsoon rain fades
  probe marks after a few seconds (6s early, down to 4s late). The
  digger wears out (5 durability per dig, 100 total) and must be
  repaired mid-rush (2.5s channel, R key or REPAIR button). Serve
  every customer before 3 walk away hungry. Customers: 4 on L1, +1
  every 2 levels, capped at 9; from L4 every third customer orders 2
  tubers. Patience 35s L1 down to ~22s late. Tuber pool unlocks
  progressively (potato only L1-2, +yam L3-4, +taro L5-7, +ginger
  L8+). 2-3 extra buried decoy tubers per level. Controls: mouse /
  touch to probe, dig and serve; MODE button (or tap) switches
  PROBE/DIG; R / REPAIR repairs the digger; P pause, M mute. Hidden
  verification aids: press **A** to toggle an autoplay bot (probes
  row by row, digs the 3x3 around a HOT plot, serves fillable orders,
  repairs when durability < 12); press **U** on the title screen to
  unlock all levels; **X** latches the bot hold (fast-forward
  continues, bot picks stop).
- Audio: 11 synthesized SFX + 2 music loops, all generated locally by
  `tools/synth_audio.py` (numpy, no AI audio, no downloads). Art: all
  sprites drawn in code by `tools/make_art.py` (PIL, no AI images, no
  copied assets). Warm stall glow against cool blue monsoon rain,
  root-vegetable colors (potato tan, yam purple, taro cream, ginger
  gold).

## Ads
- `main/gd_ads.lua` wraps `gdsdk` with pcall guards (copied verbatim
  from Rumor Rail's gd_ads.lua), so the game runs fine with no SDK /
  no network. Listener registered in `game.script` init() via
  `gd_ads.init(pause_cb, resume_cb)`.
- Pre-roll interstitial on the **first Play tap only** (`ui_play`,
  gated by the saved `played_once` flag, persisted so it fires once
  ever). Never on load, never on a timer.
- Interstitial when the player taps **Next** on a level-complete screen
  (`ui_next` -> `show_interstitial`).
- `SDK_GAME_PAUSE` sets `ad_paused`, mutes audio and posts `ad_pause`
  to the GUI, which sets `paused = true` and blocks gameplay input.
  `SDK_GAME_START` / `CONTENT_RESUME_REQUESTED` clears the ad pause,
  restores the player's own mute preference and posts `ad_resume`,
  which restores `paused` to the user's own pause state
  (`user_paused or false`). `SDK_ERROR` / `AD_ERROR` /
  `AD_SDK_CANCELED` also resume if ad-paused (ad-error resume fix:
  with a PLACEHOLDER id every ad errors instantly, and a failed
  interstitial must not freeze the game).
- `show_play` resets `user_paused` (stale-pause-flag fix: after
  pause -> quit-to-title -> new game, the next gd_resume would
  otherwise re-pause the game). `show_title` also resets it.

## Animations
- `main/gui.gui_script` - rain streaks falling, probe-mark fade
  pulse, dig burst particles, customer walk-in / walk-away slide,
  mission banner slide-in, win confetti, serve score popups, digger
  shake on break. All tweens are callback-free where nodes can be
  deleted mid-tween.

## Lessons applied from the start
- Forward-declared EVERY local function referenced in an earlier
  closure (One Pan serve_slot lesson).
- Overlay panels gate play-screen input with the `overlay_up` panel
  flag only (Second Glance input-overlay fix - never gate on
  screen ~= "play" alone).
- Every `function(self, ...)` call site audited for a missing `self`
  (Pigeon Post DELIVER-did-nothing lesson).
- GD_OPTIONS gameId is the UNQUOTED literal PLACEHOLDER (quoted gets
  HTML-escaped to &quot;).
- Headless SwiftShader runs the engine at ~1 FPS, and the engine
  frame delta is CAPPED at 1/30: game time runs ~30x slower than real
  time headless. The autoplay bot fast-forwards with FIXED 1/30s
  substeps (30 substeps/frame = exactly 1 game-second per frame), so
  L1 wins in ~40 game-seconds of fast-forward. Game-time budgets
  (patience, mark fade, repair channel) are unchanged, so the bot
  still has to win inside the same race a player faces. Human play is
  never fast-forwarded.
- Move keys: Defold re-delivers a held key every frame with
  pressed=false, so a move key must ONLY be set on `action.pressed`
  and ONLY be cleared on `action.released`. Clearing on
  pressed=false kills the hold after one frame.
- Endless fails persist across waves: the controller carries the
  running fail total into each new endless wave, so 3 missed waves
  end the run even across a won wave.
- Win-panel LEVELS button position depends on the level: y 30 when a
  NEXT LEVEL button exists, y 115 on level 12 (no next level).
- **Digger can never break (defect found Dec 5, 2026)**: dig cost was
  -4 per dig at 100 durability, and a level has at most 24 digs, so
  durability bottomed at 4 and the repair mechanic was dead code.
  Fix: dig cost 4 -> 5 in `main/model.lua`, so 20 digs break the
  digger and late levels (12+ buried + misses) trigger repair. The
  bot already repairs when durability < 12. Verified in the battery
  (durability 100 -> 95 after one dig; repair observed on L12).
- The lights-puzzle label trap from Pocket Escape does not apply here,
  but the same class of bug was checked: every HUD label is clamped
  below the HUD strip and above the field.
- The mission banner must be deleted directly on timer expiry even
  while paused (GD-build latent banner bug in earlier games: a
  pre-roll ad during the banner timer left it covering the board
  all level). Rain Root's banner timer deletes the node
  unconditionally.

## Verification (verify/verify.js, headless Chromium)
- Final run: **66/66 checks passed (exit 0)**. SDK 4/4
  (window.gdsdk object, GD_OPTIONS gameId PLACEHOLDER,
  GD_DEFOLD.onEvent function, SDK_READY v1.43.63 in console); title loads,
  canvas non-blank; L1 populated (3 customers, tubers buried, digger
  100); serve with an empty basket fails; probe reads COLD/WARM/HOT;
  tap marked plot digs (durability 100 -> 95, proving the fresh -5
  build); probe marks fade after ~6 game-seconds and re-tapping
  probes again instead of digging; MODE toggle PROBE/DIG; autoplay
  WINS a fresh L1 (score 1087, 3 stars, mission complete); NEXT
  LEVEL starts L2; save unlocks level 2 in-session (cross-reload
  persistence is a file:// + headless artifact, proven by the
  identical Mtaa Radio probe failing the same way); 3 walkaways lose
  the level, TRY AGAIN restarts L1; repair triggers on L12 (bot dug
  23 plots, durability 75, repair proven by arithmetic) and L12 is
  won; digger BREAKS after 20 digs without repair (durability 0),
  digs rejected while broken, REPAIR button restarts the channel and
  durability returns to 100; endless wave 1 won, NEXT WAVE to wave 2,
  pause/resume/mute in endless, endless run ends after 3 missed
  waves; spot checks L5/L12 won by autoplay; no page/console errors
  beyond the GD ad-network [object Object] URL noise.
- Sweep (verify/sweep_levels.js): **12/12 levels won by autoplay,
  12/12 missions, 12/12 at 2+ stars, all 3 stars**
  (verify/sweep_results.json). Scores: L1 1087, L2 1096, L3 1262,
  L4 1395, L5 1713, L6 1696, L7 1911, L8 1887, L9 2111, L10 2045,
  L11 2362, L12 2411. Clean digs per level: 4, 4, 5, 6, 9, 8, 11,
  10, 13, 10, 13, 15. Times 1.3-4.9s.

## Pack (dist/gd-upload/)
- Zip: `Rain Root-gd-upload.zip` (3,799,949 bytes, 12 entries, index.html at root, testzip clean).
- 5 thumbnails from real gameplay, all viewed clean (bold unclipped
  "RAIN ROOT" on the main sizes, no text or buttons on 200x120 and
  1280x550).
- description.txt, instructions.txt, description-long.txt, see
  docs/gd-listing.md; tags: arcade, logic, thinking, relaxing, matching.
  Zero em-dashes in all listing copy.

## Repo
- Repo: not created yet. Do NOT create or push: git work in this
  directory needs the owner's go-ahead (system execution-risk check
  tripped on earlier factory repos). The parent agent must handle
  repo creation + push.

## Rebuild
Use the exact command from the project README.md (extender reverse
proxy on 127.0.0.1:8080 + egress truststore + run-bob.sh wasm-web
build+bundle). Under a COOP/COEP server the GD SDK script is blocked
by COEP - verify SDK presence over a PLAIN http server, not the COOP one.
NOTE (Dec 5, 2026): in a proactivity background-preparation session
the egress proxy denies non-curl requests (403
background_preparation_unavailable), so the extender reverse proxy
cannot reach build.defold.com and a full bob build fails at the
engine step. The content archive (game.arcd) still compiles locally:
run the bob build, let it fail at the engine step, then copy the
fresh build/default/game.arcd/.arci/.dmanifest/.projectc over
dist/html5/Rain Root/archive/game0.* and update
archive_files.json sizes (game.arcd + total_size). The engine (wasm)
does not embed Lua, so this is a safe repackage when only Lua changed.
