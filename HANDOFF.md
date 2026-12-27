# Project Devotion · developer handoff

**Development** · 3.0.0-prototype.6 · world schema 5 · [dev/prototype-6](https://github.com/RyuNinja00/Project-Devotion/tree/dev/prototype-6) · [Unchanged P4 baseline](https://github.com/RyuNinja00/Project-Devotion/tree/0c6a3b7a9c4fae545265d6c0b97a3269ea73572e)

[Installation](INSTALL.md) · [User guide](docs/USER-GUIDE.md) · [Prototype 6 integration](docs/PROTOTYPE-6.md) · [Prototype 5 design and audit](docs/PROTOTYPE-5.md) · [Tests](docs/TESTING.md) · [All earlier versions](docs/history/README.md)

## Where to resume

**Authentication lifetime follow-up (`dev/p6-auth-lifetime`).** Cumulative on `dev/p6-provider-cooldown` at `d9ad96e`. A forward wall-clock change could prematurely expire a valid session and clear the failed-login throttle, and a backward change could extend access past the intended lifetime. Session and failed-login deadlines now use process-local monotonic time, expire under a dedicated lock, and release the lock before sending responses. Login prunes unrelated stale peer entries. The 60-second/10-failure limit and 12-hour session remain unchanged. At 4096 active failure peers or 1024 active sessions admission fails closed instead of evicting live entries; existing valid sessions continue. Peer identity remains the actual socket address, not a caller-supplied forwarding header. The bridge's separate authorization is unchanged; no persistence or proxy trust changes. See [regression coverage](docs/TESTING.md#authentication-lifetime-follow-up). Continue from this cumulative candidate; next consider queue status consistency or bounded generic request handling without weakening access controls. No live deployment or personal data tested.


**Provider cooldown follow-up (`dev/p6-provider-cooldown`).** Cumulative on `dev/p6-job-cancellation` at `33d1f22`. A 429 on either the first provider call or the optional second writer previously allowed another request immediately. Detect throttling at the common HTTP boundary, so even callers that catch a partial failure register the cooldown. Respect Retry-After delta-seconds or HTTP-date using monotonic elapsed time (30 seconds if absent/malformed); no worker sleeps, automatic POST replay, model substitution or discarded valid decisions. Admission is scoped by configured origin and exact credential, hashed with a process-random salt; other configured scopes remain available. The bounded in-memory table expires entries and conservatively blocks untracked identities only on overflow. It does not infer shared quotas across different keys/origins and does not survive process restart. A blocked request is explicitly reported as not sent. The estate clock and existing local fallback remain unchanged. See [tests](docs/TESTING.md#provider-cooldown-follow-up) and [operator guidance](docs/MODELS.md#rate-limit-recovery). Continue from this reviewable branch; next consider independent generic reliability/security or better queue diagnostics rather than unrestricted provider concurrency.


**Cooperative provider cancellation follow-up (`dev/p6-job-cancellation`).** Cumulative on `dev/p6-upgrade-guard` at `1d2fafe`. A cancelled background request previously kept polling or downloaded an output after the job was already Cancelled, monopolizing the single general worker and delaying queued replies. The worker passes its persistent liveness callback into provider request boundaries; a cancelled request exits after the current blocking call returns (or the next poll boundary) without additional polling, output attachment or replay. An error after cancellation no longer increments the world revision for an unchanged job. Both same-host and separate-host synthetic queue fixtures verify that the pending reply runs after the cancelled work returns. The general worker remains serial: a still-running, uncancelled request can delay foreground work even on independent endpoints. The app cannot guarantee that remote work is cancelled or that a blocking HTTP request returns immediately. No remote interrupt, queue deletion or automatic POST retry was added. See [regression tests](docs/TESTING.md#cooperative-provider-cancellation-follow-up). Next investigate bounded provider failure handling and foreground queue protection without assuming separate endpoints imply separate GPU/account resources.


**Upgrade and backup protection follow-up (`dev/p6-upgrade-guard`).** Cumulative on `dev/p6-clock-recovery` at `549fbe9`. An upgrade could pass the write probe in an empty or different mounted directory and appear healthy with a fresh estate. The opt-in `--check-storage --expect-existing` refuses missing/empty estate files without creating or migrating anything; fresh setup remains unchanged. A separate read-only host checker compares resolved bind/named-volume identities before recreation, with an explicit staged-copy mode and manual jq guidance for Unraid hosts without Python. Both install guides now use the same SQLite probe and chain startup to success. Backup copies are verified in a private same-filesystem work directory and published atomically without overwriting any earlier backup. Copy/integrity failures and a name collision leave no apparent final backup. See [upgrade procedure](INSTALL.md#docker-upgrade-preflight) and [regressions](docs/TESTING.md#upgrade-and-backup-protection-follow-up). Live data and deployment were not touched; continue on this cumulative candidate after checking owner branch changes. Next prioritize general job recovery or provider failure handling.


**Clock recovery follow-up (`dev/p6-clock-recovery`).** Based on `dev/p6-storage-preflight` at `62c18f3`. An Unraid or other host wall-clock correction could previously leave an accelerated estate frozen until the old timestamp returned, and could extend a pending decision's nominal three-minute grace for hours. The worker now rebases a future clock anchor without advancing simulation time and clamps an untrustworthy future grace deadline to one normal grace period. Manual and paused estates stay unchanged. The normal catch-up ceiling and cancellation checks remain unchanged. See [clock recovery tests](docs/TESTING.md#clock-recovery-follow-up). The candidate is not deployed.


**Storage diagnostic follow-up (development branch `dev/p6-storage-preflight`).** Based on P6 at `9fbba66`, the new `python app.py --check-storage` verifies an existing data directory and disposable committed SQLite transaction without creating or modifying an estate. Startup now distinguishes the common storage error and tells the operator how to verify access. No migration or simulation changes. See [testing](docs/TESTING.md#storage-preflight-follow-up). Keep P6 and main intact for comparison; the live Unraid P6 deployment had already passed its health checks, and this follow-up has not been deployed there. The next development pass should build on the reviewable branch and recheck any concurrent P6 changes.

Continue on **dev/prototype-6**. Keep **main** as the Prototype 4 comparison until the owner requests a merge. Base [943d4a0 on dev/prototype-5](https://github.com/RyuNinja00/Project-Devotion/commit/943d4a0c6a15d32c61e139bfa23a9d91f3ac1183) remains available for comparison. P6 targets the Home browser in Marinara 2.5.3. A full-page personal extension uses its existing tab strip and narrow HTTP bridge to the Unraid process. A fixed left launcher handles chats and layouts without the tab strip. No upstream build or changes to either external extension are required.

First deployment check — import the bundled ZIP in the actual 2.5.3 host, verify exact-hash approval, select a test RP chat and try a scene, native room pin and agent update. Verify that the tab remounts after returning from chat and that existing panels keep their current character. Check the [test record](docs/TESTING.md#prototype-6) for unverified items. If a later Marinara release changes HomeBrowserHub or host state, retest the fallback and chat switching before updating DOM selectors.

Prototype 5 adds negotiated peer plans, shared outcomes, personal requests for advice and a server-side option to play through a few hours with a fixed cap on AI turns. It corrects double bookings, overnight expiry, stale relationship eligibility, truncated intentions and clock races with slow providers.

The [test notes](docs/TESTING.md) cover the checks on this branch. Start with **House life → Invitations**. For a model trial use two selected residents, three attempts and 12 hours. Check that one can disagree, suggest a different activity and then recall the outcome. Existing AI saves keep direct paired actions until invitations are enabled.

**Historical reference.** The original local branch called `master` ends at 2.0.0. Use the [version map](docs/history/README.md) to identify older snapshots. The original Prototype 4 commit was `1701647ecfc2acb75778d9aedaab1be395b0cc72`. Its imported GitHub commit is `67662ee406c114dc951f6bab03c594807641920e`. Both refer to tree `81b23c0fc25e9a95b3fc8a1b7dcddf3ae1f04104`.

The next useful step is a **live resident decision trial**. The full simulation and provider adapters have automated coverage using deterministic doubles. Whether an actual model makes interesting choices, retains an individual voice and responds to corrections still needs measurement. No live provider was used for this prototype.

### First session in a fresh clone

1. Read the [user walkthrough](docs/USER-GUIDE.md) and [decision audit](docs/PROTOTYPE-5.md#prototype-4-review). Check current issues and changes since this baseline. Keep any newer user changes.
2. Run `git status -sb` and `git log -5 --oneline` from the project root. Check that the selected branch has the intended Prototype 6 history.
3. Run `python3 tools/check.py` or `py -3 tools/check.py`. The default checks need only standard Python with SQLite. [Full checks](docs/TESTING.md) add Git, Node and browser tooling.
4. Use a disposable save. On PowerShell set `$env:DEVOTION_DATA = Join-Path $env:TEMP ("devotion-" + [guid]::NewGuid())` and run `py -3 app.py --open`. In a POSIX shell use `DEVOTION_DATA="$(mktemp -d)" python3 app.py --open`. If another instance owns port 8797, also choose a different `DEVOTION_PORT`.
5. Verify the health response, create a checkpoint, approve one lesson and let a resident choose a turn. A password generated for loopback is printed in the server terminal. Never paste it into a ticket or chat.
6. Before shipping, rerun the affected tests, update the docs and record observed results and untested integrations here. Keep the runnable source on the development branch. A ZIP is useful for distribution but cannot replace the history or a private database backup.

## Product decisions to preserve

- Blackthorn House is a single-owner simulation of fictional adults with consensual D/s roleplay. Residents have their own voices, ambitions, limits, opinions, rivalries, skills and requests. An important goal is believable initiative while the player is elsewhere.
- The estate process runs independently of Marinara. Keep all simulation jobs on the server. Use the existing Handy Adaptive and Chroma Likeness panels on the client. Hybrid mode disables the second hardware controller. Standalone Python and SQLite keep the Windows trial simple. Docker supports an always-on Unraid host. The UI is plain JavaScript with no bundler or runtime package installation.
- Local play works without credentials. Model Lab separates the primary conversation route from the estate route. RedPill, NanoGPT and a compatible local model host such as Glimmer can be selected. Model IDs in the lab are presets, and may need adjustment. The benchmark and budget planner are historical planning aids.
- Experience accumulates in the save through decisions, instructions, corrections, memories, journals, practice, bonds and ratings. No weights are updated. Scripted activity and model-driven turns coexist. Model output alone cannot grant a grade, permission or privilege.
- The image route is separately configured. Studio uses authorized identity references, optional wardrobe information and feedback. The standalone adapter uses its own configuration and queue. Chroma Likeness, ComfyUI and the Handy Adaptive trainer are separate projects.
- A device pass always requires an explicit check and start. No model response, invitation, startup job or background decision should start hardware. Keep Stop, heartbeat, cancellation and failure recovery covered by tests. Use the [device guide](docs/HANDY.md) before any hardware trial.

## Code map

| Change | Start here | Regression coverage |
| --- | --- | --- |
| Server startup, authentication, database locking, background threads and HTTP routes | [app.py](app.py), [backup.py](backup.py) | [Server tests](tests/test_devotion.py) |
| Action routing, state redaction, jobs, checkpoints, uploads and provider work | [engine.py](engine.py), [providers.py](providers.py) | [Server](tests/test_devotion.py), [integration](tests/test_iteration.py) |
| Initial cast, skills, assignments, approval and time | [estate.py](estate.py), [curriculum.py](curriculum.py), [manor.py](manor.py) | [House workflow](tests/house_browser.py) |
| Migrations, relationships, invitations, independent practice and drafts | [social.py](social.py), [life.py](life.py), [characters.py](characters.py) | [House life](tests/test_life.py), [workshop](tests/life_browser.py) |
| Decision context, choices, votes, validation and project stages | [agency.py](agency.py), [decision UI](static/agency.js) | [23 decision tests](tests/test_agency.py), [browser](tests/decision_browser.py), [two-week simulation](tests/decision_soak.py) |
| Negotiation, expiry, meeting outcomes and bounded AI runs | [invitations.py](invitations.py), [agency.py](agency.py), [engine.py](engine.py), [app.py](app.py) | [Invitation, timing and worker regressions](tests/test_invitations.py) |
| Prompt composition, group audience, provider routes and auditions | [scenes.py](scenes.py), [lab.py](lab.py), [lab UI](static/lab.js) | [Lab](tests/test_lab.py), [integration](tests/test_iteration.py) |
| Routing, forms, rendering and styles | [script order](static/index.html), [navigation](static/main.js), [actions](static/events.js), [pages](static/pages.js), [styles](static/design.css) | [Main browser test](tests/browser.py) |
| House UI, character maker and Academy | [life.js](static/life.js), [workshop.js](static/workshop.js), [house.js](static/house.js) | [Workshop](tests/life_browser.py), [rituals](tests/house_browser.py) |
| Device controller, preview and motion generation | [handy.py](handy.py), [handy.js](static/handy.js), [plan.js](static/plan.js), [synth.js](static/synth.js), [charstyle.js](static/charstyle.js) | [Device service](tests/test_handy.py), [motion plans](tests/plans.mjs) |
| Estate tab, roleplay, location pins and tracker memories | [Extension](marinara/extension.js), [styles](marinara/extension.css), [manifest](marinara/manifest.json) | [Browser fixture](tests/hybrid_browser.py) |
| CORS, narrow server commands, key rotation, projection | [Server](app.py), [bridge](hybrid.py), [Compose](compose.yaml) | [Bridge tests](tests/test_hybrid.py) |
| Legacy two-tab Marinara exchange | [estate bridge](static/bridge.js), [companion source](marinara/extension.js), [builder](marinara/build.py) | [Companion round trip](tests/companion.py) |

## Follow one turn

1. A browser action reaches `app.Handler`, then `engine.action`. The clock thread uses `app.update_time`. Ordinary time advances reach `engine.simmer`. One app process owns one database. Each saved change increments the revision used by browser polling.
2. `social.advance` loops over estate hours. `estate.tick` advances routines and lesson progress. `life.hour` resolves prior appointments, then `agency.carry_out` applies due choices before incidental meetings and independent work. Local choices can be planned inside this loop.
3. In AI mode, an ordinary `engine.simmer` call considers a single automatic decision at the end of a time advance. `agency.suggest` rotates eligible residents. Manual requests use `agencyPlan`. `agency.plan` charges an attempt, captures the prompt fingerprint and queues a decision job.
4. `app.run_job` takes a queued job, releases the database lock before provider I/O and rechecks the current state. `engine.work` chooses the estate route. `agency.generate` parses one allowed option and optional public dialogue. `agency.finish` drops stale work or stages the result. No provider text is evaluated as code.
5. The next waking tick rechecks the guard, availability, training and house settings. A completed event changes state and can enter future prompts. The private decision diary, paired dialogue, public encounters and group chat have separate audiences. Prompt previews should remain local and side-effect free.
6. `invitations.py` owns `agency.threads`. A single waiting or booked thread can involve either participant at a time. One reply gets priority after delivery. The peer sees shared notes in her own context. Every change refreshes the outcomes attached to earlier turns. The two participants share the real event result. Only the clock applies practice credit or a bond change.
7. The manual **Play through** path uses `engine.begin_run` and `engine.continue_run`. The worker resumes an active run when the queue becomes idle. It advances local hours, queues at most one decision at a time and checks the daily limit and per-run cap separately. Restart, cancellation and a failed primary response end the run. An ordinary manual advance still queues at most one AI choice at the end.

### Persistence and failure cases

- `DEVOTION_DATA/estate.sqlite3` defaults to `data/estate.sqlite3` under the app, or `/data/estate.sqlite3` inside the container. The `world` table holds JSON. The bridge table keeps the random installation ID, paired origin and key digest outside game checkpoints. Other tables hold media, saves, configuration and the current Lab run. Provider keys are stored on the server. Backups contain them.
- `social.migrate` handles both startup and checkpoint restore. The resident initialization functions must remain safe on repeated calls. Include fixtures for old saves and newly created residents. A partially completed mentored lesson from Prototype 3 lacks attendance data and is treated as coached during migration.
- Changes to the model endpoint or ID switch decisions to Local on demand. Restore disables the automatic clock and background generation. Stop cancels local work. A request already accepted externally may complete there. Restart cancels outstanding decision requests and preserves staged actions.
- An automatic tick defers for up to 180 seconds from decision queueing. A manual time change or a request that outlasts the grace period can still supersede the decision. A failed or malformed response can lead to a labeled fallback. A failed secondary writer uses local dialogue while keeping the primary AI action. Do not interpret a completed fallback as a successful provider test.
- Independent rehearsal credit is capped at three per skill and applied on approval. Retain the last meaningful correction separately from approval feedback. Respect held visits, replies, existing assignments and the selected AI cast.
- The recent history is bounded. The diary retains 64 recent entries plus pending choices. A resident has one latest personal project. Only selected context is included in model calls. Claims in the generated diary are distinct from the authoritative event and skill changes.

## Suggested next test, before adding another simulation system

Use synthetic profiles in a disposable estate with a manual clock. Start with one selected model, two residents, four attempts per estate day and optional pair writing disabled. Use a paid endpoint only when the account owner intends to spend requests. Keep the trial private.

| Trial | What to observe |
| --- | --- |
| Give Elena and Jade different goals and the same free hour | Compare who they seek out, which skills they rehearse and whether their notes have distinct voices. |
| Pin a specific cue, revise a lesson and approve it with different feedback | Inspect the next prompt for both the original correction and the approval note. Record whether the model uses them naturally. |
| Encourage a type of action and decline a request | Inspect the next decision and later invitation. Watch for repetitive requests and excessive repetition of the same activity. |
| Enable paired dialogue for one trial | Confirm that the second speaker responds to the first and that personal memories stay out of the shared writer’s prompt. |
| Test a slower local route against the manual clock, then 6× | Record completion time, fallback reason, missed turns and actual call count. A 24× estate hour is only 150 seconds. |
| Reopen an older save on a copy | Check profiles, draft shelf, lessons, bonds, requests, media and a restored checkpoint. Verify the old installation can still open its untouched original. |

Record aggregate counts, latency and sanitized failure types. Keep real chats, credentials and personal images out of reports. Consider model-specific formatting adjustments or a better time budget only after collecting evidence. Other pending live checks include Windows launch, Docker/Unraid persistence, real Marinara pairing, image reference quality and optional physical device testing. These are suggested follow-up checks.

## Release checklist

- Run the [verification commands](docs/TESTING.md). Preserve the previous save upgrade path. Use `python3 tests/upgrade_p3.py` in a full clone to replay the Prototype 3 and Prototype 4 migrations without a user database.
- Rebuild the companion with `python3 marinara/build.py` after editing its source. Commit both the reviewed sources and `static/Devotion-Marinara.zip`.
- When advancing the application version, inspect `app.VERSION`, the Compose image tag, the expected release checks in browser tests and the documentation. Increment the world schema only if persistence requires it.
- Verify the new package from an empty directory, then from a copy of an older save. Check `git status`, `git diff --check` and the staged file list for credentials and personal files. Preserve the prior release snapshot.
- Keep this handoff current with the commit or version being replaced, decisions made, tests actually run, what failed and the next test. Never store a live estate in Git.
