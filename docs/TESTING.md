# Version 3.0 Prototype 6 test notes

[Developer handoff](../HANDOFF.md) · [Installation](../INSTALL.md) · [Version recovery](history/README.md)

## Run the checks together

The default check is suitable for a downloaded ZIP. Use Python 3.11+ from the project root. On Windows substitute `py -3` for `python3`.

```sh
python3 tools/check.py
```

This compares the packaged Marinara extension against its sources, runs the Python tests and simulates two 14-day estates, one with direct pair actions and one with invitations. Temporary data and simulated providers are used. No live model or hardware credentials are needed.

For the complete suite, use a full Git clone with Node 24 available. The migration check reads the pinned Prototype 3, 4 and 5 trees from Git. Install Playwright in a development Python environment, then run the following.

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tools/check.py --full
```

The complete suite adds the migration check, JavaScript syntax, motion tests and five browser suites. Set `CHROMIUM` if using another local Chromium executable. The reference environment used Python 3.12.16, Node 24.24.0 and Playwright 1.62.0 on Linux. A single signed-out 401 during the main browser test is expected.

To repeat only the upgrade from an old estate, run `python3 tests/upgrade_p3.py`. It creates disposable Prototype 3, 4 and 5 databases, upgrades each, verifies an active lesson across a restart and restores a checkpoint. To regenerate the four user guide images with the bundled cast and a fresh offline session, run `python3 tools/guide_screens.py`. This replaces the screenshots in `docs/images`. Review the images before committing.


## Repeatable checks

From the extracted directory use Python 3.11 or newer.

```sh
python -m unittest discover -s tests -v
```

The 152 tests exercise the actual simulation and SQLite code. They include a full simulated year, accelerated clock recovery, private and shared memories, concurrent edits, learning, stop behavior, save and restore, media separation, credential redaction, authenticated HTTP calls and a backup integrity check. The model tests use local HTTP fixtures that accept chat requests, images and ComfyUI graphs and return known replies or an existing PNG. They do not measure generation quality.

The device tests use an in-process Handy service double. They check the REST envelope, read-only preflight, firmware and capability gates, stroke and speed limits, initiating-tab ownership, single-use permits, lost Play replies, quota handling, buffering, starvation, missing heartbeats during blocked requests, urgent and final stops, unconfirmed stop handling and estate safewords.

The optional JavaScript suite uses Node 24. Run `node tests/plans.mjs` to exercise 1,152 generated passes across the starter acts and a sample trained library. The test checks timestamps, positions and speed caps. It also validates imports and banned motif handling.

To run the additional browser suite in a development environment, install Playwright for Python and Chromium. Set the CHROMIUM environment variable to a local browser executable if necessary.

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/browser.py
python tests/companion.py
python tests/hybrid_browser.py
python tests/house_browser.py
python tests/life_browser.py
python tests/decision_browser.py
```

The browser test starts a disposable server and provider fixture, checks navigation at 1440, 390 and 320 CSS pixels, then exercises training, private feedback, shared events, room changes, gallery imports, model settings, a two-person queued photo, chat while typing, profile creation, restore and stop/resume. The browser also checks library and profile import, waveform export, manual start, heartbeat, Escape, navigation, Stop and physical recovery prompts against the simulated Handy. The first signed-out request to /state intentionally gets HTTP 401. Testing uses temporary data, not a running user's estate.

The house browser test exercises a ritual gathering, private instruction, training approval, an earned privilege, prompt inspection, custom skill privacy, the D/s demo and mobile layouts. Server tests cover rank, revocation, migration defaults, retrying one-hour lessons, balanced record selection, structured failures, speaker order and cancellation between calls.

The companion test loads the shipping extension ZIP into a simulated Marinara tab. A separate origin runs the actual estate server. It exercises chat binding, scoped lorebook creation, update and removal, memory review, hidden-reply exclusion, disconnect on a chat change, the 16-response demo, JSON export, a four-request audition against a local HTTP fixture and the interactive budget planner. Lab unit checks also cover anonymization, saved ratings, startup recovery, key isolation, routing, quota failure, duplicate requests and late results after Stop.

A disposable save created by the 2.1.1 package was opened by the 3.0 server. Apart from the expected revision increment, its estate state was identical. The sample checkpoint, private note and selected test endpoint were preserved. A separate Prototype 1 to Prototype 2 upgrade test retained a sample memory, the active route, a saved checkpoint and eight audition results.

The Prototype 3 browser suite closes the app page, advances the server clock by a simulated day, then checks the inbox on return. It tests local generation, changing and retaining fields, draft saving and deletion, move-in, editing, copying, resetting, invitations, and the AI draft queue with a simulated writer. The new backend tests cover request timing, a twelve-week relationship run, archived messages, skill credits, reset isolation, draft validation, and private context.

Additional release checks used a disposable database created with the Prototype 2 ZIP, including a custom resident, edited starter, active lesson and checkpoint. Prototype 3 completed and approved the lesson, preserved progress on restart, reset the new resident and loaded the old checkpoint. A live server check used a backdated clock for restart catch-up and then observed the next regular clock update with no browser connected.

## Prototype 4

The 23 new decision tests cover profile and memory sensitivity, actual lesson and revision history, shared writing privacy, eligibility, the estate provider route, model failure, stale responses, Stop, clock catch-up, changing modes, grading, proposal acceptance, project persistence, reset scope and diary privacy. The additional browser test uses an isolated server and simulated model at 1400, 390 and 320 CSS pixels. It exercises the AI setup, context preview, project phases, guidance, fallback, cancellation and editing a proposed exercise.

Run `python tests/decision_soak.py` for a deterministic two-week simulation. A test double selects from real opportunities. With a limit of eight decisions per day and optional pair dialogue on, all 112 decisions completed across the four residents, including 37 shared writing calls. Eleven action types occurred. This measures the scheduler and effects. Live providers can return very different distributions.

An upgrade check created a disposable estate with the released Prototype 3 package. It included a new resident, edited goal, private memory, saved draft, partially completed mentored assignment and checkpoint. Prototype 4 loaded the data, finished and approved the assignment, retained the result across a restart and restored the original checkpoint with AI decisions disabled.

## Prototype 5

The 129 original backend checks passed on the unmodified Prototype 4 checkout. The [23 new checks](../tests/test_invitations.py) bring the count to 152. They cover independent acceptance, counteroffers, decline, expiry, one-time rehearsal effects, player follow-up, social settings, privacy, reset, stale bonds, long diaries, clock grace, missed appointments, bounded runs, restart, cancellation and malformed replies.

The [decision browser test](../tests/decision_browser.py) exercises the new Invitations page with two independent turns and a counteroffer, a scheduled match, a private draft and server-run controls. It checks 320, 390 and 1400 CSS pixel widths. To regenerate the invitation example, point `SHOTS` at an existing temporary folder before running this test. Review `p5-invitations.png` and copy it to `docs/images/invitations.png`.

The [simulated model](../tests/decision_soak.py) chooses from legal options using a fixed random seed. The invitation run deliberately favors responding to notes. Over 14 days it issued 112 decisions, including 24 offers, 18 counteroffers, 10 acceptances and 14 declines. All ten appointments were kept. Ten optional dialogue requests were issued. The companion direct-pair run issued 112 decisions and 40 dialogue requests. Its last choice was due after the end of the two weeks. These results measure transitions and request counts. They cannot predict how often a real writer accepts or declines.

A separate local stress check filled all 16 resident slots, advanced 30 days at a daily allowance of 16 and verified unique active invitation membership at the end of each day.

The historical database test imports the actual pinned trees. It checks an active mentored lesson, progress, draft, private memory, edited profile, restart and checkpoint recovery in each version. The Prototype 4 case also verifies that a staged decision remains executable and a project survives the upgrade. The AI upgrade test checks that invitations stay off until selected.

## Prototype 6

**Completed locally** on Python 3.12, Node 24 and Chromium 143. The complete `python3 tools/check.py --full` run passed. It covers 158 Python tests, two 14-day simulations, P3/P4/P5 database upgrades, the packaged ZIP, JS syntax, 1,152 offline motion samples and six browser scripts. The browser test starts signed out and expects a 401.

- [Six bridge tests](../tests/test_hybrid.py) cover exact origins, separate credentials, key replacement and revocation, restart and checkpoint behavior, private field filtering, stale writes, invitations and time. An additional process check used the Dockerfile’s application files, a temporary database and a 60× clock. After 68 seconds with no client connected, the time moved from 18 to 19. A process restart retained the clock speed, database identity and valid key.
- [Hybrid browser test](../tests/hybrid_browser.py) runs the shipping extension in a simulated HomeBrowserHub with a local mock Marinara REST API and a real Devotion server on a different origin. It tests the admin pairing UI, three viewport widths, clock and requests, linking, creating a card and chat, chat-scoped scene and auto updates, draft isolation across chat switches, sparse metadata, native background and location pins, preserving other agents, saving a reviewed note, cleanup and fallback without the host API. It blocks external browser requests.
- The optional test loaded the unmodified Handy Adaptive 0.24.0 package from `dev/trainer-context-024` and Chroma Likeness 4.5.1-server.40 from `main`. It opened and closed Likeness and used Playwright’s trial click to check STOP was reachable on Home and during RP. Handy stayed paused. No command was sent to hardware. The [preview](images/estate-tab.jpg) is from that fixture.
- The [2.5.3 integration guide](PROTOTYPE-6.md) covers installation, pairing and a manual acceptance run. A full deployed Marinara instance, its actual React lifecycle, network proxy and certificates, Docker on Unraid, scheduled model activity, external worker, live generation and device operation remain unverified. Compose YAML and service settings were inspected. No other repository is bundled or modified.

To repeat with local copies of the two packages, install the browser test prerequisites above, then run the following from the project root. Use trusted unmodified ZIPs. Omit both variables for the explicitly labeled isolated test. Supplying only one is an error. A paired run prints both validated versions and ZIP SHA-256 hashes before opening the browser; compare these with the pinned [compatibility record](EXTENSION-COMPATIBILITY.md). Run main and candidate pairs separately.

```sh
HANDY_ZIP=/path/to/handy-adaptive-marinara.zip \
CHROMA_ZIP=/path/to/Chroma-Likeness-Marinara-4.5.1-server.40.zip \
python3 tests/hybrid_browser.py
```

## Release verification scope

- Ran on Linux, Python 3.12 and headless Chromium. JavaScript syntax and Python lint checks were also run.
- Photo and dialogue protocols were exercised with fixtures. No live model host, paid service or local GPU was connected. Confirm quality, queue time, reference strength and GPU memory locally.
- Windows batch and Docker Compose launchers are included. A Windows host and a Docker daemon were unavailable for execution. Run the hosting checks on your target system before moving a permanent estate.
- No physical device or live Handy service was used. Check hardware operation separately using the [unloaded test procedure](HANDY.md). The sample imports use trainer-compatible data, without a private library or profile.
- Studio tests compare the preview against local mock requests for both image APIs. They cover saved styling, optional wardrobe references, visual feedback, daily photos, adult checks, provider declines and retries. No live moderation service or image classifier was tested.
- A simulation tick can create a short scripted encounter. Optional background dialogue rewrites the most recent public encounter during an idle tick. Each automatic advance or manual time jump considers the latest encounter for a photo, with a ceiling of one automatic request per estate day. This is an event-driven simulation, not continuously running independent model processes.

## Storage preflight follow-up

On the development branch based on P6 at `9fbba66`, six subprocess regression checks cover a fresh existing directory, a byte-identical existing database, a missing directory, a data path that is a regular file, a database-name collision with actionable startup diagnostics, and denied filesystem access (the last requires POSIX non-root permissions). The check uses an actual disposable SQLite transaction, never the owner's estate. Run `python3 -m unittest discover -s tests -p test_storage_preflight.py -v` and the normal release check. This is a local storage-access check, not a live Docker/Unraid or database integrity test.

Verified on 2026-12-26 in a fresh Linux clone running Python 3.12.16: 158 baseline tests passed; after the change, all 164 tests passed, the packaged companion matched source and both 14-day simulations completed with the same counts as baseline. P3, P4 and P5 upgrade/restart/checkpoint recovery checks also passed. The actual Docker daemon and Unraid host were not available for this follow-up; the user's preceding P6 installation passed its own health check.

## Clock recovery follow-up

Based on the storage preflight candidate at `62c18f3`, two regressions reproduced a frozen accelerated clock and a pending decision with an unbounded future grace deadline after a one-hour backward adjustment. The fix rebases the anchor without advancing the estate and bounds stale grace at 180 seconds from the latest observation. A third regression checks that manual and paused clocks are not changed. Existing forward catch-up and slow-decision tests remain intact. Tests use synthetic timestamps and a disposable SQLite estate; the host's actual clock is never changed and no real provider is called.

Run `python3 -m unittest discover -s tests -p test_invitations.py -k clock -v` for the clock-specific checks.

Verified 2026-12-26 on Linux/Python 3.12.16: all 167 Python tests passed, both 14-day simulations retained their baseline counts, the companion ZIP matched source, and P3/P4/P5 upgrade/restart/checkpoint recovery checks passed. Real Unraid clock corrections and a live Marinara instance were not exercised.


## Upgrade and backup protection follow-up

Three failures were reproduced against the clock-recovery baseline: upgrade preflight erroneously passed an empty writable directory; failed backup copy and integrity-check errors left seemingly usable final .sqlite3 files. The new upgrade-only probe preserves the fresh-install path, refuses missing/empty files and does not alter the existing synthetic file. The read-only mount checker tests captured-shape Compose JSON and Docker inspect fixtures, checks both named and bind mounts, rejects mismatches/read-only/ambiguous mounts, and supports deliberate staged bind copies. Backup tests inject partial copy and integrity errors, force a name collision, and verify a successful copy's contents and prior-file preservation. Test commands:

```sh
python3 -m unittest discover -s tests -p test_storage_preflight.py -v
python3 -m unittest discover -s tests -p test_upgrade_mount.py -v
python3 -m unittest discover -s tests -p test_backup_publication.py -v
```

No real Docker daemon, Unraid volume, provider, live data or hardware was used. Docker command responses are test doubles; use the documented host-side preflight on the actual deployment before replacing a container. Hard-link publication was exercised on the local Linux filesystem, not on every supported backup filesystem.

Verified 2026-12-26 on Linux/Python 3.12.16: all 180 Python tests passed (13 additional tests over the clock candidate), companion ZIP matched source, both 14-day synthetic simulations retained baseline counts, and P3/P4/P5 database upgrade/restart/checkpoint recovery passed.


## Cooperative provider cancellation follow-up

Two reproducible baseline failures occurred on the actual general-job worker: when a synthetic background history read was cancelled in flight, an empty result caused another history GET; a completed result caused an unwanted output GET. A foreground reply remained queued behind that worker even on a different configured host. The worker now checks persistent job liveness before and after provider requests and exits locally when cancellation is observed. It avoids changing already-cancelled jobs or committing late output. The existing restart rule still fails interrupted accepted work for manual review rather than repeating a submission.

Run `python3 -m unittest discover -s tests -p test_job_cancellation.py -v`. The event-controlled fixtures cover cancellation during empty/completed history reads, same-host and independent-host queue recovery, cancellation before submission or after uploading, after acceptance, during a poll delay, and non-replay on restart. All requests are mocked; the test uses the actual SQLite job queue and the actual worker entry point. It verifies no extra requests, no media attachment and completion of the waiting reply. It does not measure actual provider latency. Local cancellation can only take effect at a request boundary; an already-accepted generation can continue remotely. No shared remote cancellation, new concurrency or automatic POST retry was introduced.

Verified 2026-12-26 on Linux/Python 3.12.16: all 187 Python tests passed (seven additional tests), both baseline 14-day simulations, companion ZIP and P3/P4/P5 migration/restart/checkpoint checks passed. No live service was used.


## Provider cooldown follow-up

Two baseline failures reproduced a primary 429 and a second optional writer 429 followed by an immediate subsequent network call. A common request-admission mechanism now captures Retry-After on HTTP 429 even when a caller handles the exception, distinguishes cooldown-before-send from upstream rejection, and preserves valid partial results. Six tests exercise a real loopback fake HTTP provider and actual disposable SQLite worker for first/second call failure, independent credential and origin, actual clock progress while the cooldown remains active, monotonic expiration despite wall-clock changes, delta seconds and HTTP dates, invalid/missing header, long wait, non-429 errors, scope identity and bounded capacity. The content and policy validation paths are unchanged. No actual subscription, remote model, provider key, private save or hardware is used.

Run `python3 -m unittest discover -s tests -p test_provider_cooldown.py -v`. Tests do not claim live provider quotas or account aliases; process restart resets the local cooldown table and already-in-flight requests cannot be recalled.

Verified 2026-12-26 (Pacific) on Linux/Python 3.12.16: all 193 Python tests passed, both 14-day simulations retained baseline counts, companion ZIP matched source and P3/P4/P5 upgrade/restart/checkpoint recovery passed. The targeted cooldown suite was rerun after the final diagnostic wording edit.


## Authentication lifetime follow-up

`python3 -m unittest discover -s tests -p test_auth_lifetime.py -v` uses a real loopback HTTP server with disposable SQLite data, a fixture password, independent wall and monotonic test clocks and small patched capacity values. Seven regressions failed on the previous provider-cooldown branch: backward/forward wall clock session expiry, throttle bypass after a forward adjustment, unrelated stale peer and session cleanup, normal API session cleanup, and both admission-table capacities. The fixed suite also checks concurrent failed attempts share the same ten-attempt budget. Existing cookie attributes, logout, bridge and provider behavior remain covered by the regular suite. Expiry is process-local; restart clears sessions and failed-login records as before. No real reverse proxy, live installation or paid service was used.


## Superseded queue follow-up

`python3 -m unittest discover -s tests -p test_stale_queue.py -v` exercises manual advancement, profile/memory edit during grace, grace expiry while a fake provider is blocked, and an invalid context observed between provider calls then restored before commit. Four reproduced failures on the prior branch now pass. The fifth test checks that a valid queued decision still defers the accelerated clock. The event-gated blocked-call test also confirms that the newly queued choice does not start in parallel, late output produces no state change or new revision, and the original request is not replayed. These tests use disposable SQLite and in-process neutral model doubles; they do not prove that an external provider stops work.


## HTTP request lifecycle follow-up

`python3 -m unittest discover -s tests -p test_http_lifecycle.py -v` starts a real disposable loopback HTTP server. Six regressions failed on the previous branch: truncated valid JSON (local mutation and bridge read), conflicting body framing, slow body expiry, and blocked writes on unchanged polling and a bridge conflict. The fixed suite also verifies a normal body spanning multiple reads and the original size ceilings. Blocking response writes are event-gated in a test double while another authenticated loopback request commits a checkpoint and health remains available. No external services, credentials, real device or live installation are used. A request that has already committed may have its response lost; never infer rollback solely from a transport failure.


## Composer draft follow-up

Run `node --test tests/composer.mjs` (Node 24) to execute the actual main/page/event scripts against a minimal DOM contract fixture: form reset restores textarea default text, render replaces the composer, and fetch resolves only when the test releases the response. Three baseline failures reproduced, and all six fixed checks pass: restored draft, late success with newer text and caret, cross-thread drafts and focus, lost response without retry, identical text re-edited, and replacement of the draft store. The fixture is not a browser.

Run `python3 tests/composer_browser.py` with Playwright and Chromium for four real-browser/disposable SQLite checks; a gated fetch returns the real server response after its transaction commits. These cases are included in the full suite, but could not run in this cloud environment (system Chromium missing; Playwright download unavailable). Do not count them as passes or claim live-installation verification.


## Frontend session sequencing follow-up

Run `node --test tests/session_sequence.mjs tests/composer.mjs`. The sequencing fixture loads the actual main and event scripts with gated fetch/body promises. Seven baseline failures were reproduced: late old 401, old success after sign-out, old mutation overwriting new session, reverse forced poll order, old busy guard blocking a new session, overlap dropping the remaining busy guard, and delayed response decoding after sign-out. Ten fixed tests additionally verify current-session 401 behavior, same-session network failure without retry and suppression of late stale transport errors. The overlap test only exercises the pre-existing allowance for a stop action using a neutral fetch double; no physical control, provider or external service is invoked. This does not validate HTTP cookie ordering, cancel real network work, or substitute for a Chromium run.


## Extension compatibility follow-up

See [the compatibility record](EXTENSION-COMPATIBILITY.md) for exact upstream versions and source commits. The ZIP manifest check passed against both Handy releases and both Chroma client/worker pairs; archive members matched their checked-out package sources. Seven neutral JavaScript checks use the actual companion functions and synthetic message metadata: four failed on the previous branch, and all seven passed after aligning the review boundary. Four Python package preflight tests cover names/capabilities, missing/outside assets, multiple manifests and version/hash output. The new Devotion companion ZIP matches its source. This is not a Chromium coexistence test; the actual browser and Unraid installation remain unverified.


## Companion review lifecycle follow-up

`node --test tests/review_sequence.mjs tests/extension_contract.mjs` runs actual
companion code slices with gated neutral read/save fixtures. Four draft
lifecycle failures were reproduced before the fix, and eight sequencing
checks now pass. The package preflight tests cover partial and complete
pair configuration. The expanded hybrid browser test includes both forms
of the new shared media job marker, an artifact-only response, and the
explicit save boundary. Chromium itself was unavailable for this pass;
the fixture assertions are included but not claimed as browser-tested.

Verified follow-up: 219 Python tests, 31 JavaScript tests (composer,
session sequencing, extension contract and review sequencing), companion
ZIP/source parity, both 14-day synthetic simulations and three historical
upgrade/restart/rollback checks passed. No real services, hardware, or
live estate were used.


## Character creator and arrival portrait follow-up

`python3 -m unittest discover -s tests -p test_arrival_portrait.py` exercises
the actual profile/media action and disposable SQLite save. Six tests cover
the initial primary, explicit replacement, malformed and unconfirmed image
payloads, an attempted existing-profile overwrite, profile creation without
a file, duplicate-profile rejection, and rollback of media plus resident when
a downstream transaction fails. Before the fix the new portrait payload was
silently ignored; initial primary creation and rejection of invalid/overwrite
payloads failed. `node --test tests/workshop_arrival.mjs` runs nine neutral
client handler fixtures for file-free draft serialization, one atomic submit,
permission confirmation, stale form cancellation, optional Studio navigation,
ordinary edit, late save acknowledgment without navigation and no replay after transport failure. The life browser suite
adds a separately confirmed one-pixel fixture portrait to an AI-authored
draft and verifies primary identity and no automatic photo job. This browser
case remains **unrun** because the Chromium binary is unavailable.

Verified on this cumulative candidate: 225 Python tests, 40 JavaScript
fixtures, both 14-day synthetic simulations, companion ZIP parity and
P3/P4/P5 upgrade/restart/rollback checks passed. Browser verification remains
pending; no live provider, hardware or Unraid deployment was used.


## Deferred display revision follow-up

`node --test tests/display_revision.mjs` uses actual standalone refresh
and companion poll functions with gated neutral responses. Five defects
were reproduced: four stale-view cases after an acknowledged update and
unchanged response, and a companion stale view after leaving a focused
field. Eight checks pass, including dirty forms, modal protection,
navigation/busy, existing live-view repaint policy, a stale poll and
no repeated advisory. No new network, provider, or device behavior.

Verified on this cumulative candidate: 225 Python and 48 JS checks,
both synthetic simulations, companion ZIP/source parity, and P3/P4/P5
upgrade/restart/rollback checks passed. Real browser verification pending.


## Semantic composer focus and browser harness

In the isolated browser run on the previous display candidate, eight
suite invocations passed including the isolated, pinned main-pair and
pinned candidate-pair hybrid tests, but three composer cases raised
Chromium's CSP error evaluating the harness's string predicates. The
fixture now uses bounded page.evaluate polling as in the other suites;
the application's CSP is unchanged. The stronger roster-focus assertion
is also covered by a deterministic DOM fixture, which reproduced the
missing semantic focus before the fix. Delayed chat acknowledgment and
ordinary polling now preserve the same focused roster button or the
matching text field and caret; they don't focus a different control.
225 Python and 50 JS checks, both simulation runs, ZIP parity and the
three historical upgrade checks passed. The final isolated Chromium rerun below passed.


## Final cumulative Chromium verification

[GitHub Actions run 52236809510](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52236809510),
job 161536898712, concluded success with runtime
`ae7cfd826a53abd3f68297d5bda1047eeefab14c` and a verification-only workflow
commit `166fe10edc11a70293c982a9471661555aa2f634`.
Playwright 1.62.0 with Chromium 151.0.7922.34 ran all seven browser suites,
plus both pinned pair variants in separate no-egress disposable containers.
The composer suite's four cases passed, including preserved keyboard focus;
the creator's initial portrait, both pinned external extension pairs, explicit
review/save, and all earlier tested browser flows passed. All four ZIP hashes
matched. No real provider, physical device, deployed host or private save
was used. The prior run reproduced the focus loss; the final run verifies
the fix. Keep the workflow-only branch separate from the runtime candidate.

The expanded Unraid update and rollback commands passed shell parsing and
disposable mock scenarios (seven update checks, six rollback checks); the
rollback explicitly selects and verifies the archived immutable image and
separate restored bind. These are not actual host Docker restore results.


## Solo portrait import scope follow-up

`node --test tests/portrait_upload.mjs` executes the actual Studio upload
submit handler with a gated local image decode, gated read and response.
Before changing it, a closed import switched to another resident and then
sent the file to that resident. Seven checks now cover cancelling before
the request, explicit confirmation, preserved destination, late receipt
and ambiguous response, and sign-out. The life browser suite additionally
gates actual local decode and a committed loopback upload receipt, switches
residents and checks both disposable galleries and modal state. No real
photo generation, paid provider, hardware, or personal file was used.

Current candidate's 225 Python and 57 JS checks, two simulations,
companion ZIP parity and three historical upgrade/restart/rollback checks
passed. Exact-runtime Chromium [run 52237907952](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52237907952), job 161540408489, passed all nine suite invocations (runtime `6e0946c46323ca9f48efb4b57a4fadc537645be5`, verification-only commit `40f855335c1c9971bd4772adf907f0ef324b0961` differs only by workflow). The added life-browser cases passed with real Chromium 151.0.7922.34 / Playwright 1.62.0; both pinned Handy/Chroma pair tests also passed. No network egress during test execution and no deployed services.


## Chroma server.45 metadata compatibility

Added neutral .45 native and client video-gallery receipt shapes to the
actual review contract and hybrid-browser fixture. Existing runtime
passes the new assertions; no code or companion bundle change. Archive
parity and exact hashes are documented in the compatibility record.
225 Python and 58 JS checks and existing simulations, bundle and upgrade
checks passed. Exact candidate's [browser run 52250513149](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52250513149), job 161580463564, passed all 11 Chromium suite invocations, including .45 with both Handy packages and the two historical pairs. All five client ZIPs and the worker archive matched hashes. The verification-only commit `53a92c6dbfd932b8dfccc7fc585ae4f159f922b4` differs from candidate `fce72ccd4f15b077c233dd7054f2c21c8ee43ccd` only by the workflow.


## Early request authorization follow-up

Five additional Python cases (with missing/invalid credential subcases)
exercise real loopback requests. Four baseline cases returned 408 while
waiting for an unauthorized body. The new admission boundary rejects
missing/invalid local sessions and bridge keys before body reads, with
the existing origin/CSRF rules and response headers preserved. A full
unauthorized payload never invokes the JSON reader; revocation while
an already admitted body arrives is still enforced after the read.
Existing login, valid body caps, framing and CORS preflight remain.
No auth or SQLite lock is held during a body read. This is not a general
DoS defense or change to server network exposure.

230 Python tests, 58 JavaScript fixtures, both 14-day simulations,
companion ZIP parity and P3/P4/P5 historical upgrade/restart/rollback
checks passed on the early-auth source. [Exact-runtime isolated browser
run 52252978407](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52252978407),
job 161588360572, passed all 11 invocations on runtime
`f6588c9d5be29518671038423fb152225cb446df` with verification-only
commit `6ba8fc9f21eb9045ac6e59aa71680a687737abbd` (only workflow differs).
All five ZIP and worker archive hashes matched, all four pinned pairs,
composer, life, decision and other browser suites passed. No live service.
