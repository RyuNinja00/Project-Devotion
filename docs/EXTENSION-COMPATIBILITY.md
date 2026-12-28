# Extension compatibility · December 27, 2026

The Devotion companion is an independent Marinara personal extension. Its
local/bridge API and protocol 6 stay unchanged. In hybrid mode, the original
Handy Adaptive and Chroma Likeness packages own their configuration, state,
media, and services; the Devotion companion does not embed, fork, replace, or
operate them. Keep the client and any corresponding worker on matching versions.
Do not copy provider keys, trainer data, private chat history, media libraries
or device settings between these applications.

## Branch and package review

The previous integrated browser fixture used Handy 0.24.0 and Chroma
4.5.1-server.40. The following newer repository snapshots were inspected
read-only for package and generic metadata compatibility.

| Project | Exact branch/commit reviewed | Manifest or worker version | Result |
| --- | --- | --- | --- |
| [Handy Adaptive](https://github.com/RyuNinja00/handy-adaptive/tree/df6a2639a8736f5ead270b76ef59f0936d606838) | main · df6a263 | 0.24.1 | Package/source parity and manifest passed. Calibration fix lives in its original extension, not the Devotion bridge. |
| [Handy Adaptive candidate](https://github.com/RyuNinja00/handy-adaptive/tree/63678f4713bec1fe0e260690fb1971c56084876a) | dev/trainer-learning-026 · 63678f4 | 0.26.0 | Package/source parity and manifest passed. Trainer candidate remains separate; no import, migration or behavior changes in Devotion. |
| [Chroma Likeness](https://github.com/RyuNinja00/chroma-likeness/tree/5ad82d2c2bd4bef17ee142a1686cef4f85c71c3a) | main · 5ad82d2 | 4.5.1-server.40 / worker 0.13.2 | Package/source parity and manifest passed. |
| [Chroma Likeness candidate](https://github.com/RyuNinja00/chroma-likeness/tree/2d50056bbe8d6a32149b8456031b48df0fa7e9f8) | feature/picture-test and server-side · 2d50056 | 4.5.1-server.44 / worker 0.17.0 | Package/source parity and manifest passed. New provider negotiation and media lifecycle features remain in the independently installed worker/client. |

Reviewed ZIP SHA-256 values:

- Handy 0.24.1: `331c152550da18ea325bf9d14dbc24ddd42e7e1cdf16424cfc7f04af5dde47af`
- Handy 0.26.0 candidate: `aeafdae78582d968af422b41411e059c63a91caa0ea5b6ed5984879607d82c93`
- Chroma server.40: `c9157f79098858b9a570729096845686ec7c347fef73c94770596cccc038d511`
- Chroma server.44 candidate: `ff69cd64a51bbc9b4f241e56c2848f54c008b4d1cd43d5c1ae42e810502dfcca`

No browser or live-server integration is established merely by checking a
manifest. The cloud runner still lacks Chromium and Docker. The original
2.5.3 host test and the newer package pair tests still need to be run with
a genuine browser before a release is considered verified.

## Generic compatibility change in Devotion

Both newer Handy branches recognize Chroma media by the historical
`chromaLikeness` flag, message-level `chromaServerJob`, or per-attachment
`chromaServerJob`. The newer Chroma worker supplies attachment-level job
metadata for both image and video artifacts. Devotion previously excluded only
two historical message-level flags. It now excludes the newer markers too,
fails closed on malformed attachment metadata and hidden reply scope, and
skips empty or markup-only replies when selecting a reviewable text excerpt.
A normal assistant text reply with an independent Handy status marker is not
automatically discarded. The existing user review, chat identity checks,
maximum 800-character excerpt, and explicit save step are preserved. No media,
credentials, device commands or generation functionality are copied or invoked.

Both the original companion path and the in-page Estate panel share the same
text-excerpt selection. The rebuilt Devotion ZIP is version
`3.0.0-prototype.6.1` (server remains `3.0.0-prototype.6`, protocol 6).
Its SHA-256 is:

```
dbceab5574fdf7a6fb82935b1a565833e5d8d074fbe3591fbed8a55482592c89
```

An updated extension package requires its normal exact-fingerprint approval.
No live installation was changed.

## Repeatable offline package check

From Devotion's root, supply trusted, already-downloaded packages:

```sh
python3 tools/check_extension_packages.py \
  --handy /path/to/handy-adaptive-marinara.zip \
  --chroma /path/to/Chroma-Likeness-Marinara-4.5.1-server.44.zip
node --test tests/extension_contract.mjs
```

The preflight checks the expected names, package format, manifest version,
client runtime, declared capability and archive assets, and reports each ZIP's
SHA-256. It neither extracts nor executes extension code. A passing preflight
does not certify live compatibility. For the separate controlled browser test,
see [the test guide](TESTING.md#prototype-6).


## Review lifecycle and paired test coverage

Follow-up on December 27 (Pacific): the four pinned upstream branch tips
above remain unchanged. Review draft changes in the Devotion companion
are now versioned, and the panel, estate, connection, current chat and
binding identity are checked around delayed reads and before saving.
Four baseline failures were reproduced with the actual handler in a
neutral JavaScript VM fixture. Eight checks cover delayed excerpt/tracker
reads, a connection replacement, observed chat reset, remount, edits
during the initial chat check, successful explicit save, and preserving
a newer edit even when it returns to the same text. An acknowledged save
clears the exact unchanged draft; an ambiguous response is never replayed.

The companion package is now `3.0.0-prototype.6.2`, SHA-256
`7036cbf22478bedede0a0553ad48629d39d388c9a1f75c57fda7f675b44f8eb1`.
The server and protocol remain unchanged. The earlier hash above describes
the previous compatibility candidate.

The paired browser fixture now fails before startup when just one ZIP
is supplied, prints both validated versions and hashes (or explicitly
labels the Devotion-only mode), and has mock rows for legacy,
message-only and attachment-only job metadata. It asserts no memory is
written before explicit save, and an artifact-only response produces no
excerpt. The package selection validation has two disposable Python
regression tests; the single-ZIP command was also verified to fail.
Run the pinned main pair and candidate pair separately using fresh
browser contexts and the hashes above. These browser assertions have
**not yet been executed**: the cloud runner's Chromium wrapper exists
but its browser executable is missing. No actual Marinara host or
upstream worker was exercised in this follow-up.

```sh
node --test tests/review_sequence.mjs tests/extension_contract.mjs
python3 -m unittest discover -s tests -p test_extension_packages.py
```


## Deferred display revision follow-up

On the cumulative display revision candidate, the companion now retries
painting a newer cached revision after focus leaves the panel. An unchanged
poll no longer strands the old view; the advisory is cleared when the
display catches up. The separately installed Handy and Chroma main and
candidate branch tips above remained unchanged. Companion version
`3.0.0-prototype.6.3`, server and protocol remain P6/6. New ZIP SHA-256:

```
4ade21cf9dafd02e9fe0dbd5c74e3229bec7a90d462b72f2c7783ddcf4cd199e
```

An updated companion requires its normal exact-fingerprint approval.
The new revision check is tested with neutral JavaScript contracts. A later
isolated Chromium run also verified actual bundled panel coexistence in
the simulated host; see the result below.


## Final isolated browser verification

[Run 52236809510](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52236809510)
on December 27 Pacific passed on the exact cumulative runtime
`ae7cfd826a53abd3f68297d5bda1047eeefab14c` (verification-only commit
`166fe10edc11a70293c982a9471661555aa2f634` adds the workflow, not runtime changes).
Playwright 1.62.0, Chromium 151.0.7922.34. All four pinned ZIPs matched the
SHA-256 values above. Separate fresh contexts and no-egress containers
passed Devotion-only, Handy 0.24.1 + Chroma server.40, and Handy 0.26.0 +
Chroma server.44 hybrid runs, including updated artifact-selection and
explicit-save assertions. All remaining browser suites passed too. This
remains a simulated Marinara host with actual bundles, not a test against
a deployed Marinara installation or live workers, providers or devices.


### Portrait-scope follow-up re-verification

[Run 52237907952](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52237907952)
re-ran all nine isolated browser suite invocations successfully with the
current portrait-scope runtime `6e0946c46323ca9f48efb4b57a4fadc537645be5`
(verification commit `40f855335c1c9971bd4772adf907f0ef324b0961` differs only
by the workflow). All four archive checksums matched again and both pinned
pairs passed in separate simulated-host contexts. The companion remains
3.0.0-prototype.6.3 with unchanged hash. This does not establish live
worker, provider, device, deployed Marinara or Unraid compatibility.


## Chroma main server.45 / worker 0.17.1 review

Chroma main advanced to [5d2d773ada636c09e066f0c031a672fc2f6f25a0](https://github.com/RyuNinja00/chroma-likeness/tree/5d2d773ada636c09e066f0c031a672fc2f6f25a0)
on December 27 Pacific. The matching client is **4.5.1-server.45**, worker
**0.17.1**. The release ZIP manifest, JavaScript and CSS match their
checked-out source files exactly and pass Devotion's package preflight.
The worker tarball's 50 regular files also match checked-out source and
its published SHA-256.

- Client ZIP SHA-256: `d62e796cfb40dde76a9912ebdebff854aee106562d7579176ab7f6357c506556`
- Worker tarball SHA-256: `dacc02176d54a63a73ddd1c6a88d256db6b6978c1ec49b745659464a7525c47e`

The new video rows carry character-gallery video IDs and filenames rather
than a still-image gallery ID. The worker still marks the message and
attachment with its existing Chroma job metadata; the client still sets
the existing Chroma message marker. Devotion's current text-review
boundary handles those shapes without runtime or protocol changes.
Added neutral tests for the worker, attachment-only, and client video
receipts. The companion remains 3.0.0-prototype.6.3; no replacement
is necessary for this compatibility review alone. The original Chroma
worker/client should be kept matched using its own release instructions.
No live worker, media generation, device, provider or deployed service
was invoked. Current pair browser verification passed: [run 52250513149](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52250513149), job 161580463564, with exact candidate `fce72ccd4f15b077c233dd7054f2c21c8ee43ccd` plus verification-only workflow `53a92c6dbfd932b8dfccc7fc585ae4f159f922b4`. Playwright 1.62.0/Chromium 151.0.7922.34 passed all 11 invocations, both historical pairs and .45 paired separately with Handy 0.24.1 and 0.26.0. The five ZIP hashes and worker archive hash passed; the worker tarball was staged for integrity checking only. No external network during execution. No live host compatibility claim.


### Server early-authorization re-verification

[Run 52252978407](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52252978407)
passed all 11 invocations against the cumulative early-auth runtime
`f6588c9d5be29518671038423fb152225cb446df`, verification-only commit
`6ba8fc9f21eb9045ac6e59aa71680a687737abbd`. Current Chroma .45 with both
Handy packages and the historical .40/.44 combinations passed again.
The bridge now rejects unauthorized requests before body read and
rechecks admitted credentials afterward; no protocol or companion ZIP
revision changed. No live worker, deployed Marinara, or device/provider
calls were used.
