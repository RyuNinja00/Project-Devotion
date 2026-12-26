# Project Devotion 3.0 · Prototype 4

Blackthorn House is a private, single-user simulation of a fictional adult household. The starter cast includes Vivian, Elena, Jade and Claire. The local browser client talks to a Python server with a SQLite database. No package manager, browser extension, paid account or model is needed to try the simulation. Model weights are not bundled.

## New in Prototype 4

Open **House life → Decisions**. Pick a resident and **Inspect context**. In Local mode, choose **Make a choice → Advance to turn**. Look for the result in the diary, including a future aim and a link to the event. **More** and **Less** guide the resident’s future choices.

For AI choices, set **Model Lab → Connections → Estate decisions and background dialogue** to a working model and apply the routes. Then use **House life → Set up AI** to select residents and confirm which data the model can receive. For a first trial, leave the clock manual and turn off automatic decisions. Click **Ask the model**, wait for **AI · Planned**, then advance. No new provider calls are enabled by default.

Residents can choose partners, work on specific skills, seek your attention, propose exercises for you to edit or approve for practice, and pursue their own ideas through **Projects**. Their next choices can draw on prior aims, memories, relationships, approved lessons and your corrections. [Read the Prototype 3 review and Prototype 4 guide](docs/PROTOTYPE-4.md) for a test evening, model setup, costs, privacy and upgrade notes.

## House life and the character workshop from Prototype 3

Start with **House life → Advance → +24 h**. See invitations from residents, their rehearsal credits, private plans and the outcomes of meetings. Try **House life → Manual clock → 24× → Apply routine** to keep the house running with the browser closed. Leave the server running. On fresh estates the clock starts in manual mode.

Open **Residents → Add resident** to draft someone locally or import a card. Use **Drafts** to finish a character later. With a conversation model configured, try **Draft from an idea**. Each profile now has independent social, practice, attention and competition settings. **Reset** offers separate personality and progress resets with a safety checkpoint.

Read the [House life and character workshop guide](docs/HOUSE-LIFE.md) for a first evening, clock behavior, reset scope and controls. The Marinara companion is unchanged.

## Also included from Prototype 2

Go to **Rituals** for the current invitation. At the default evening start try **The velvet wager**. Gather the residents in the Billiard room and ask “What are your terms?” or convert their proposal into a lesson. Turn on a text model for open-ended conversation.

In **Academy → Browse disciplines** add a course such as Collar protocol. You can change each stage or write your own skill. Select its name in Personal training to prepare the exercise for your resident’s level. Practice it, request a correction and approve when ready. Give a named privilege on approval if you want one. You can retire it in Residents → Overview.

In **Messages**, choose **Scene** to set the voice, length, premise, context size and maximum output for that conversation. Write a draft and select **Inspect prompt** to review its context before sending. In a room use **Speakers** to choose who should reply. Everyone in the room can hear it.

See the [Prototype 2 review](docs/Devotion-Prototype-2-Audit.md) for the audit, provider behavior, data flow, preserved safeguards and remaining limitations.

## Model Lab and Marinara

**Model Lab** runs blind comparisons with scripted demos, twelve scenarios, timing, response checks, ratings and JSON export. Choose the conversation model independently of estate decisions and background dialogue. Open **Research & budget** for the comparison and RedPill Lite planner.

**Marinara** lets you preview scene context and exchange it with a chat through the included personal extension. The estate still runs independently. See the [prototype tour and installation guide](docs/PROTOTYPE.md) for the two-way workflow, provider setup and current limits.

## Start on Windows

1. Extract the whole ZIP to a writable folder outside your downloads preview. Keep the static folder alongside app.py.
2. Install Python 3.11 or later with SQLite if necessary. Python 3.12 is the tested version.
3. Double-click **Start-Devotion.bat**. Leave the console open. The launcher opens the app and signs you in using a temporary local password. If your browser doesn't open, visit http://127.0.0.1:8797 and use the password printed in the console.
4. To stop the server, press Ctrl+C in that console. Restarting it preserves your estate. Without a configured password, the local password changes each time the server starts.

For a terminal launch on Windows run `py -3 app.py --open`. On macOS or Linux run `sh start.sh`. The application needs no extra Python packages. Browser tests have separate optional requirements.

See [Hosting](docs/HOSTING.md) for Unraid and Docker Compose, [Connections](docs/MODELS.md) for local AI and photo generation, and [Testing](docs/TESTING.md) for verification details.

## Testing alongside 2.x or an earlier 3.0 prototype

For the first trial, use a new directory and a fresh database. For an upgrade test run `python backup.py` in your old folder and stop the old server. Copy the old data directory to the new folder, or use a separate copy of the database in a new Compose volume. Preserve the original as your rollback point. Check automatic generation settings before starting a copied estate. Use only one process per database. Startup adds the new personal settings and reset points. Your first upgraded profile is the starting point for a custom resident carried over from Prototype 2. No device session is restored.

### Studio in 2.1.1

Studio leaves clothing and explicitness decisions to the configured image provider. Use **Include saved wardrobe for this shot** to control whether the saved styling is part of a manual request. The setting starts on for each new composition. If you enabled daily photos, review your provider settings and wardrobe descriptions before running the clock. Existing queued or failed photos retain their original prompt. Create a new shot to use the updated template.

## Try this first

- In **Estate**, open **A lesson in timing**. Inspect the two-person library scene. Both solo reference portraits and the joint photo are bundled examples.
- Go to **Vault** and save an arrival checkpoint.
- In **Academy**, choose Elena, select Protocol, assign Vivian as mentor and enter “Wait for my nod before the greeting.” Give it two practice hours.
- Advance two hours. Review the assignment, give feedback and approve it or send it back. Open **Residents → Elena → Overview** to inspect the standing instruction. In **Messages**, ask “What do you remember?”.
- Select **Feedback** on a private reply. Choose an aspect and more or less of it. Personal notes, feedback and house-wide preferences can be reviewed under **Residents → Memory**. Chat feedback guides the selected language model. Offline, ask about feedback to inspect the last instruction.
- In **Rooms** arrange an encounter between Jade and Claire in the garden. Choose a direction. Advance 12 hours and look under **Chronicle → Outcome**. Use **Bonds** to compare their relationship.
- In **Studio** select Vivian, choose Elena as the second resident and preview the prompt. Check the two reference thumbnails. Connect an image server before requesting a new photograph.

- Go to **Handy**, choose a resident and **Build pass**. Preview the waveform offline. See [Handy control](docs/HANDY.md) to reuse your training files or set up direct control.

## What changes over time

Each resident has a daily routine, mood, private journal, interests, limits, current outfit, eight built-in trainable skills plus optional disciplines and separate bonds. You can add up to 16 residents total. Edit their routines, personality, role and goals. Add residents manually or use a JSON character card as a starting point. Check the imported fields and verify the fictional adult age before saving. Card import reads selected text fields. Image files are separate. Exported cards include character details and skill values, without private chat logs, gallery files or provider credentials.

Residents practice from 7 AM through 10 PM, one assignment at a time. Independent work and mentorship can take place while you are away. Passing an assessment grants skill progress and records the lesson. Instructor selection requires greater proficiency. Suggestions use the history of approved lessons and current skill levels. Repeated choices alter what the resident proposes next. A lesson demonstration is a simulated self-assessment. The user decides whether to approve it.

Private conversations can use pinned information, recent exchanges, relevant standing instructions, journals and feedback. Group conversations involve up to four responders in the current shared room. The model receives public profiles and dialogue each responder was present for. In scripted mode, replies cover selected topics and character-specific lines. Connect a chat model for open-ended adult roleplay. The app adapts saved context and statistics. It does not train new model weights.

All residents start with romance between residents turned off. Opt in separately on both profiles. Relationships can then develop through encounters when trust and warmth are high enough. Select **Immersive** to hide journals and unseen events, **Observer** for the full log or **Administrator** for the state inspector. These are storytelling views of one user's save, not independent accounts.

## Control and privacy

- The default clock is manual. Use house settings for real time or accelerated schedules. The server updates on whole estate hours. After downtime it catches up at most 48 estate hours. Background model calls and daily photographs default off. On accelerated time, several estate days can pass in one real day.
- **Stop** or sending the exact word **red**, **stop** or **safeword** halts the simulation, switches the clock to manual and cancels local work. Resume explicitly. A request already accepted by an external server may finish there and incur a charge even though its output is discarded here.
- The app includes adult fictional power-exchange themes. The model receives the limits you enter. Prompt instructions cannot guarantee a model's behavior. Photo Studio is for fictional adults aged 21 or older. Only upload references that you have permission to use. The app sends photo descriptions and selected reference files to the configured image engine. Review the provider and its own controls before enabling automated work.
- **Handy** uses the Handy Adaptive engine for preview, .funscript export and optional direct control via Handy REST v3. Each live pass requires a manual check and start. Stop requests are best effort. Use the physical controls immediately if movement continues or the stop is unconfirmed. No model, saved scene or background process can start a pass. Read [Handy control](docs/HANDY.md) before connecting.
- Working state, generated images and AI provider keys live in the local SQLite file. Keep it private. It is not encrypted by the application. Protect backups, provider logs and the machine hosting the server. Only bundled art and client scripts are public to someone who can reach the server. Uploaded and generated media require sign-in.
- The decision diary keeps the latest 64 turns plus outstanding plans. The activity feed retains the latest 300 events. Each conversation keeps 150 messages. Journals keep 40 entries, personal feedback keeps 40 examples, and active standing instructions keep 80. Pin important facts. Gallery removal does not erase media bytes from backups, older checkpoints or the local media table.
