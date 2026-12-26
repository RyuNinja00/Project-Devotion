# Handy control in Project Devotion 2.1

The **Handy** page replaces Rehearsal. You can still preview and export motion offline. Live mode uses the Handy REST v3 service over the internet and the HSP buffered playback protocol. This release targets a physical Handy slider with firmware 4 or newer. It does not include Bluetooth, firmware 3, a fallback transport, automatic chat commands or background playback.

## Start with a preview

1. Open **Handy** from the sidebar, mobile menu or a private conversation. Select a resident. The page reads her role, traits and goal through Handy Adaptive’s style engine. Her Rhythm skill controls the experience value used for timing variation.
2. Optionally select a second resident. **Take turns** alternates by phrase. A short pass can end before the first handoff. Choose 15 seconds or more to include both styles. **Blend** merges the two styles.
3. Choose a pattern and duration, then review the tempo, low and high positions, speed cap and direction. **Save tempo** records the selected resident’s tempo in the estate. Other controls are temporary. A cap of 45 means the planned motion can travel up to 45 percentage points of the device’s configured range per second. These are requested positions and slopes. Mechanical response varies with the device and load.
4. Choose **Build pass**, then **Preview**. The line shows requested position over time. Build again to get a new variation. Changing a setting clears the previous pass and confirmation.
5. **Export .funscript** downloads the points shown. Live playback adds a transition from the checked start position. It can also subdivide and slightly lengthen segments to preserve the requested cap after rounding. The exported file excludes this device-specific adjustment.

## Use your Handy Adaptive data

In **Bring your training**, select your trainer’s motion_library.json and optionally the extension’s exported handy-profile.json. Import before checking the connection. Each file can be up to 32 MB. Loading an export resets the controls and preview.

- The library supplies act statistics and motion motifs. Without a library the bundled starter set works.
- Profile import uses act settings, motif scores, phase-specific scores, transitions and blocked motif IDs. Use a matching library so motif IDs line up. Character records, logs, favorites and device keys are ignored. Resident styles come from Devotion.
- Imports are temporary in this tab. Reload, sign out or choose **Clear imports** to remove them. No changes are written back to the trainer or extension.
- A Devotion pass sends the resulting points to the local server only for live playback. The server forwards short batches to Handy. The resident card, conversation, profile export and library file are not sent to Handy.

## Connect and test

Start with a stationary, unloaded device, clear of obstructions. Keep access to the physical controls throughout. Follow the manufacturer’s operating instructions. Do not use another controller, including the Handy Adaptive extension, at the same time.

1. Put your Handy online. Obtain a REST v3 **Application ID** from the [Handy user portal](https://user.handyfeeling.com/) and the Handy’s **connection key**. The administrative Authentication Key is a different credential. Never paste credentials into chat.
2. Open Devotion on localhost or via HTTPS. A plain HTTP LAN origin can preview and export but the browser hides the credential fields. For Unraid, use a trusted HTTPS reverse proxy or a local tunnel. Run exactly one Devotion server process per device.
3. Enter both values on the Handy page and choose **Check connection**. This reads connectivity, firmware, slider capability, stroke limits and current position. It does not set up a stream, move the slider or change global limits. A required firmware update blocks playback.
4. Verify the displayed position and the requested range. The preview window is relative to the current device limits. If the device is outside the requested window, release the check, verify the device’s position while stopped and check again. Do not force the mechanism or enlarge a limit just to pass validation.
5. For a first test choose a short five-second pass, conservative travel and a low cap. Build and preview it. Confirm only when ready, then choose **Start live pass**. Each check is valid for up to 60 seconds for one start in the same tab. A fresh check is needed for every subsequent pass.
6. Press **Stop Handy** during this unloaded test and verify that motion stops. If Stop is unconfirmed or movement continues, use the physical controls immediately. Confirm physical stop in the app only after verifying the device is stationary. An online acknowledgment cannot establish physical safety.

## Stop and recovery

- **Stop Handy** ends the device pass without pausing the household. Escape requests a device stop. The estate’s **Stop** button and sending exactly **red**, **stop** or **safeword** also stop the household. Resume never starts a pass.
- Navigation away from the control page, changing residents, hiding the control tab, signing out, restoring a checkpoint and a normal server shutdown request Stop. Browser exit and network delivery are best effort. A crashed host cannot send Stop. Inspect the physical device after any interruption.
- The server waits for a heartbeat from the initiating tab before preparing playback. A missing heartbeat expires after 1.8 seconds. It sends points at most 1.8 seconds ahead of the last reported stream time and never requests looping. These values do not guarantee a physical stop time. The service, firmware and network can delay commands.
- The server checks the active stream ID, buffer acknowledgments and play state. It requests Stop after completion, faults and cancellations. A delayed Play can race an urgent Stop, so the worker sends a final Stop after the outstanding call returns. A lost Play reply or unverified Stop requires a physical check. Playback is never automatically retried. A slow link can cause a pass to end early.
- On a low remaining service quota the controller reserves requests for Stop. Wait for the quota to reset before trying again. If the access session expires, sign in again after verifying that motion has stopped.
- The app clears the key fields on check. It retains device credentials in server memory for the check and pass. They do not enter SQLite, checkpoints, downloaded scripts or app request logs. Avoid saving them in a browser password manager and disable request-body logging on your proxy.

## Implementation and verification

The unmodified synth.js and charstyle.js modules are from your [Handy Adaptive repository](https://github.com/RyuNinja00/handy-adaptive). The Devotion adapter uses the extension’s v3 HSP approach with server-side validation, short buffers and a single owner. No running extension is required.

- synth.js Git blob ad3b6892fb3bd094d069f15a4d5457dad81358d7
- charstyle.js Git blob 8d037df590f4d23fc89a64d6168e0cb1ca846c27

The test suite uses a simulated device. No physical Handy or live account was used to verify this release. See [Testing](TESTING.md) and the [official Handy REST v3 documentation](https://devs.handyfeeling.com/apis/handy-rest-v3/) for the protocol and prerequisites.
