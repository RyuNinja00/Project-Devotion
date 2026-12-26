# Version 2.0.0 test notes

The local version 1 milestone established the estate, server, assignment and approval flow, SQLite save and reload. Version 2 adds social events, memories, background time, group and private dialogue, a photo studio with likeness controls, feedback, saved branches, deployment and browser tests.

## Repeatable checks

From the extracted directory use Python 3.11 or newer.

```sh
python -m unittest discover -s tests -v
```

The 38 tests exercise the actual simulation and SQLite code. They include a full simulated year, accelerated clock recovery, private and shared memories, concurrent edits, learning, stop behavior, save and restore, media separation, credential redaction, authenticated HTTP calls and a backup integrity check. The model tests use local HTTP fixtures that accept chat requests, images and ComfyUI graphs and return known replies or an existing PNG. They do not measure generation quality.

To run the additional browser suite in a development environment, install Playwright for Python and Chromium. Set the CHROMIUM environment variable to a local browser executable if necessary.

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/browser.py
```

The browser test starts a disposable server and provider fixture, checks navigation at 1440, 390 and 320 CSS pixels, then exercises training, private feedback, shared events, room changes, gallery imports, model settings, a two-person queued photo, chat while typing, profile creation, restore and stop/resume. The first signed-out request to /state intentionally gets HTTP 401. Testing uses temporary data, not a running user's estate.

## Release verification scope

- Ran on Linux, Python 3.12 and headless Chromium. JavaScript syntax and Python lint checks were also run.
- Photo and dialogue protocols were exercised with fixtures. No live model host, paid service or local GPU was connected. Confirm quality, queue time, reference strength and GPU memory locally.
- Windows batch and Docker Compose launchers are included. A Windows host and a Docker daemon were unavailable for execution. Run the hosting checks on your target system before moving a permanent estate.
- No physical device was driven or tested. Rehearsal is an offline preview and timing file export.
- The studio's prompts target fully clothed adult photographs. Devotion does not include a separate image classifier for arbitrary provider results.
- A simulation tick can create a short scripted encounter. Optional background dialogue rewrites the most recent new encounter during an idle tick. Each automatic advance or manual time jump considers the latest encounter for a photo, with a ceiling of one automatic request per estate day. This is an event-driven simulation, not continuously running independent model processes.
