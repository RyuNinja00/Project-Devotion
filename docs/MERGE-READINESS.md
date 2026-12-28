# Prototype 6 cumulative candidate · merge readiness

Current runtime: `ae7cfd826a53abd3f68297d5bda1047eeefab14c` on `dev/p6-display-revision`.
This is a reviewable candidate, not a deployed release.

- Original Prototype 4 baseline is pinned at `0c6a3b7a9c4fae545265d6c0b97a3269ea73572e`;
  as checked before this candidate main still points there and is an ancestor,
  so a fast-forward is possible if main has not advanced.
- Original Prototype 6 comparison remains at
  `9fbba66b28fe655a0c3751983f2bcbad23181262`.
- Full standard test suite: 225 Python tests, 50 JS fixtures, companion
  ZIP/source parity, two 14-day simulations and P3/P4/P5 upgrade, restart and
  rollback checks. Candidate source tree verified exactly after publication.
- Existing Handy Adaptive / Chroma Likeness branch tips were unchanged.
  See [pinned package compatibility](EXTENSION-COMPATIBILITY.md).
- Actual isolated Chromium run [52236431832](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52236431832)
  verified the eight general/house/life/decision/companion/hybrid invocations
  (including both pinned external pairs); composer had one real keyboard
  focus regression. The candidate resolves that regression with a shared
  semantic focus fence, and the exact-runtime rerun
  [52236809510](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52236809510)
  is pending. Earlier fixture-only CSP errors were corrected without
  weakening the application's policy.
- **Not yet verified:** the exact-runtime browser rerun, actual deployed
  Marinara 2.5.3 coexistence and live Unraid upgrade/rollback. Browser tests
  use a simulated host and loopback fixtures, never real services or devices.
- [Unraid update](UNRAID-UPDATE.md) pins the tested runtime, checks the
  real mount and backup, validates updated assets in the container, and
  installs the matching companion revision 6.3. The rollback procedure also
  records and checks the old immutable image ID, uses a separate restored
  writable bind with an explicit saved-image override and prohibits build/pull.
  Six disposable shell-mock rollback scenarios passed; no live Docker
  restore was rehearsed. [Fresh install](../INSTALL.md)
  points at the cumulative branch.
- Before any merge into main, recheck owner commits, test and review the
  exact final candidate, and obtain explicit authorization. Do not make a
  live deployment or overwrite an existing save as part of a Git merge.
