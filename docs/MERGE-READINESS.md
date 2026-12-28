# Prototype 6 cumulative candidate · merge readiness

Current runtime: `f6588c9d5be29518671038423fb152225cb446df` on `dev/p6-early-auth`.
This is a reviewable candidate, not a deployed release.

- Original Prototype 4 baseline is pinned at `0c6a3b7a9c4fae545265d6c0b97a3269ea73572e`;
  as checked before this candidate main still points there and is an ancestor,
  so a fast-forward is possible if main has not advanced.
- Original Prototype 6 comparison remains at
  `9fbba66b28fe655a0c3751983f2bcbad23181262`.
- Full standard test suite: 230 Python tests, 58 JS fixtures, companion
  ZIP/source parity, two 14-day simulations and P3/P4/P5 upgrade, restart and
  rollback checks. Candidate source tree verified exactly after publication.
- Handy Adaptive main and candidate unchanged; Chroma main updated to server.45/worker 0.17.1 and package/source parity verified.
  See [pinned package compatibility](EXTENSION-COMPATIBILITY.md).
- **Actual browser verification passed** in
  [isolated runner 52252978407](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52252978407)
  (verification-only commit `6ba8fc9f21eb9045ac6e59aa71680a687737abbd`:
  exact runtime tree plus the isolated workflow). Playwright 1.62.0,
  Chromium 151.0.7922.34. Eleven suite invocations passed: all four composer
  cases (including same-resident keyboard focus), general desktop/mobile,
  house, life/creator (including the gated portrait import and late acknowledgment cases), decision, legacy companion, Devotion-only hybrid,
  and four separate historical/current extension combinations: the prior .40/.44 pairs and current Chroma .45 with both Handy 0.24.1 and 0.26.0. All five client ZIP hashes and the .17.1 worker tarball hash matched; worker archive was not executed. The container had outbound networking
  disabled during tests, no credentials, and disposable loopback state.
- **Not yet verified:** actual deployed Marinara 2.5.3 coexistence and live
  Unraid upgrade/rollback. The simulated host and real bundled panels are
  verified, not the deployed host, external workers, providers or devices.
- [Unraid update](UNRAID-UPDATE.md) pins the tested runtime, checks the
  real mount and backup, validates updated assets in the container, and
  installs the matching companion revision 6.3. The rollback procedure also
  records and checks the old immutable image ID, uses a separate restored
  writable bind with an explicit saved-image override and prohibits build/pull.
  Six disposable shell-mock rollback scenarios passed; no live Docker
  restore was rehearsed. [Fresh install](../INSTALL.md)
  points at the cumulative branch.
- The previous fully verified Chroma .45 candidate at `687b1d57059da93dbce0c82592e8ba8758aaeeea`, portrait-scope candidate at `37b79ff74e49aa43b33dc8ee3263741a031e3efa` and earlier display-revision candidate at `e4859a73ccfe12c5414081028de33cc3a523c637` remains a comparison/fallback.
- Before any merge into main, recheck owner commits, test and review the
  exact final candidate, and obtain explicit authorization. Do not make a
  live deployment or overwrite an existing save as part of a Git merge.
