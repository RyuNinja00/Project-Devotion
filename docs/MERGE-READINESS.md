# Prototype 6 cumulative candidate · merge readiness

Current runtime: `d4155b5a87d2559154d1ad1537d2d01ccefee5bd` on `dev/p6-display-revision`.
This is a reviewable candidate, not a deployed release.

- Original Prototype 4 baseline is pinned at `0c6a3b7a9c4fae545265d6c0b97a3269ea73572e`;
  as checked before this candidate main still points there and is an ancestor,
  so a fast-forward is possible if main has not advanced.
- Original Prototype 6 comparison remains at
  `9fbba66b28fe655a0c3751983f2bcbad23181262`.
- Full standard test suite: 225 Python tests, 48 JS fixtures, companion
  ZIP/source parity, two 14-day simulations and P3/P4/P5 upgrade, restart and
  rollback checks. Candidate source tree verified exactly after publication.
- Existing Handy Adaptive / Chroma Likeness branch tips were unchanged.
  See [pinned package compatibility](EXTENSION-COMPATIBILITY.md).
- **Not yet verified:** actual Chromium browser suites on this candidate,
  current external panel pairs on the simulated host, real Marinara 2.5.3
  coexistence and the live Unraid upgrade. Do not present synthetic tests
  as live browser/device/provider evidence.
- [Unraid update](UNRAID-UPDATE.md) pins the tested runtime, checks the
  real mount and backup, validates updated assets in the container, and
  installs the matching companion revision 6.3. [Fresh install](../INSTALL.md)
  points at the cumulative branch.
- Before any merge into main, recheck owner commits, test and review the
  exact final candidate, and obtain explicit authorization. Do not make a
  live deployment or overwrite an existing save as part of a Git merge.
