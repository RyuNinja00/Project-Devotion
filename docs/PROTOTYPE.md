# Project Devotion 3.0 · Prototype 4

Start with [AI decisions and the Prototype 3 review](PROTOTYPE-4.md), then [House life and the character workshop](HOUSE-LIFE.md). The [Prototype 2 review](Devotion-Prototype-2-Audit.md) covers the earlier training changes. The bundled Devotion-Marinara.zip uses the same tab protocol as Prototype 1. An existing companion still works. The new preview options and note-to-lesson flow run in the estate tab.

**For Prototype 6 use the [Estate tab and Unraid pairing instructions](PROTOTYPE-6.md).** The two-tab instructions below are historical. Cross-origin isolation in Marinara 2.5.3 can disconnect the older workflow.

## A ten-minute tour

1. Start with a fresh estate. Enter **Model Lab → Try a blind demo**. You should see 16 responses, two scripted examples for each of eight tasks. Give a few responses a score, reveal identities, then export the JSON. **New audition** clears the current results after confirmation.
2. In **Academy**, give Elena two hours of Protocol practice with Vivian. Try “Wait for two taps before the greeting.” Advance two hours and approve the demonstration. Check **Residents → Elena → Overview**. A pending lesson should never appear as approved.
3. In **Marinara**, select Vivian and Elena. Include bonds and their latest witnessed encounter. Choose the approved lesson option if you want that instruction shared. Preview the scene and check the identities, ranks and boundaries. Copy works even without the extension.
4. For a round trip, follow the installation steps below. Send the reviewed scene, apply it inside a test chat, then return one sentence to Elena’s memory. Verify the saved text under **Residents → Memory**. A private note should never appear in the next exported snapshot.
5. In **Model Lab → Connections**, configure your preferred providers for comparisons. Choose **Audition**, select the scenes and review the exact number of calls. Running an audition never changes the estate’s models.

## Install in Marinara Engine

The companion runs in the browser. Devotion’s Python server owns the clock, household, memory, learning and persistence. Marinara owns its chats, model connections, generation and other extensions. The two applications can be upgraded separately.

1. Keep the estate server running. In Devotion, open **Marinara → Download companion ZIP**. The same ZIP is in the static folder of the release. Do not import the whole application ZIP.
2. Import **Devotion-Marinara.zip** as a personal extension in Marinara Engine. Review the exact code before approving its full page access and enabling it. The source is in the marinara directory. A changed build may require new fingerprint approval. No Engine patch or server extension is needed.
3. Open a disposable roleplay chat. Tap **◇ Devotion**, enter the estate web address, such as http://127.0.0.1:8797, then choose **Open estate in a new tab**. This address is relative to the browser’s machine. For Unraid, use the actual private address or trusted HTTPS origin with no path, query or fragment.
4. In the new tab, sign in if asked. Check that the origin shown is your own Marinara site. Click **Connect this chat**. Pick residents, review the snapshot and send it. Switch back to Marinara and review it again. **Apply to this chat** creates or updates one constant entry in a Devotion lorebook scoped to that chat. It may appear in future prompts to Marinara’s models. Inspect your prompt preview and refresh the chat if needed.
5. In the companion, write a short private note or load a recent visible assistant reply. Edit it before sending. In Devotion choose the resident, review the note, then save it. Each note can be 800 characters. Choose Draft a lesson instead for notes up to 600 characters. You must still assign the draft and review the training before granting progress. It becomes eligible for that resident’s private model context.
6. Select any optional skill, privilege and approved-lesson fields for sharing deliberately. A new snapshot replaces the prior entry in the same chat. Clearing a privilege in Devotion does not automatically edit existing snapshots.
7. **Clear this chat’s Devotion scene** blanks and disables the entry. Disconnecting, switching chats or closing the tab ends the bridge. Saved context stays in the lorebook until cleared. Clearing cannot retract prompts already sent or delete chat history.

Only share snapshots with trusted origins. Full page access lets the extension read the current chat and use Marinara’s signed-in API. If configured, the existing Marinara admin credential is used on same-origin API requests only. The companion saves the estate origin in Marinara’s extension preferences. It uses an explicit tab handshake, browser origin and window checks, and a random per-launch token. The estate never receives Marinara credentials. Models and API keys are configured separately in the two apps.

If the button is absent, confirm full page access and that the chat composer has loaded. Allow pop-ups for Marinara. A proxy or browser isolation policy can sever the link between tabs. Use **Copy scene** to populate a chat-specific lorebook manually and **Write a note** for the return path. Reloading or changing chats requires reopening Devotion from the extension. Treat snapshots as a point in time. Send a new one after the scene changes.

## Compare providers and choose routes

- **RedPill Lite** is the starting assumption. Use your subscription key with balance overage turned off. With only RedPill configured, the first pair selected for the quick audition is Kimi Pro Phala and the original DeepSeek Flash 1214. Compare Qwen4 and DeepSeek on Continuity for a structured task.
- **NanoGPT** is optional. The research planner assumes Pro and lets you change input capacity. Use a subscription-only key. When NanoGPT is configured the starting pair is its DeepSeek and Kimi variants. You can mix providers manually.
- **Local** accepts a compatible chat completions server such as your Glimmer host. Copy the loaded model ID exactly. From Docker, use the Windows machine’s reachable LAN address. The local slot does not verify where that server forwards requests.
- **Research & budget** opens sortable benchmark data and an adjustable weekly estimator. Amounts are assumptions for planning. Confirm plan access and spending restrictions at the provider. A saved key does not prove access. Presets use fixed model IDs. If a model disappears, choose a different route. **Settings** also supports a custom endpoint for regular conversation.
- **Audition** takes one to six models. Quick uses 4 requests per model, Continuity uses 3, D/s dynamics uses 4 and Core uses 8. Each is an independent non-streaming text call at temperature 0.75 with up to 1,024 output tokens. Some reasoning models may run out of output tokens. The long recall task replays 100 scripted exchanges in one call. Timing is total response time and excludes the browser’s request to Devotion. Empty answers, invalid protocol responses and HTTP errors stop the batch. Format or content check failures are recorded and the batch continues. No automatic retries.
- Score from 1 to 5. Labels are randomized per run and fixed within a run. A high score on mechanical checks alone does not establish personality, judgment or quality. Reveal before exporting if the JSON should identify the models. A demo is always marked as scripted. The database keeps one audition outside estate checkpoints. Export before removing it. Up to 48 calls are possible in a full run.
- Keep the tab open during an audition. If interrupted, reopen the Lab and choose **Continue** after the current call finishes, or **Stop audition**. A server restart, estate Stop, sign-out or restored checkpoint ends a running batch. A request already sent may still use quota. In multi-tab sessions refresh the Lab before continuing.
- **Apply routes** sets primary conversation separately from estate decisions and background dialogue. Regular background dialogue still requires the household setting. Choosing the Settings route uses your existing endpoint. With that empty, the estate uses scripted replies. Conversation errors stay on the chosen provider. For decisions only, an invalid or failed response can produce a labeled local choice. A scene in a group conversation can issue up to four calls.
- Keys are stored on the server in SQLite. They are redacted from the client and exports. Protect the database and backups. Switch active routes away from a provider before deleting its key.

## Limits of this build

The extension shares reviewed text snapshots and notes. It does not auto-import chats, transfer images or synchronize generation jobs. The existing photo and Handy workflows remain separate. Only one controller should operate the physical device at a time. The comparison tool has no image or device dispatch. No downloaded model, hosted account or third-party extension is bundled with the audition service.

To rebuild the extension archive from the packaged source, run `python marinara/build.py` before rebuilding the Docker image. The manifest and API shapes were checked against the [Engine repository](https://github.com/Pasta-Devs/Marinara-Engine) and the packaging pattern used in Handy Adaptive. Compatibility with the installed Engine, its auth proxy and other extensions still needs a local check.
