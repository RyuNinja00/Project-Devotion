# Project Devotion

**3.0 · Prototype 6 cumulative candidate** · Development branch · Single-player estate simulation for fictional adults · Python 3.11+ · Windows, Linux, macOS or Docker

Run Blackthorn House, a household where four residents follow their own routines, form relationships, practice skills and ask for your attention. You set the household rules, give lessons and decide what earns approval. Optional AI turns let residents use remembered details, past corrections and ambitions to choose their next actions, propose exercises or work on personal projects.

**[Download current P6 candidate](https://github.com/RyuNinja00/Project-Devotion/archive/refs/heads/dev/p6-display-revision.zip)** · **[Install](INSTALL.md)** · **[Learn the app](docs/USER-GUIDE.md)** · **[Continue development](HANDOFF.md) · [Merge readiness](docs/MERGE-READINESS.md)**

## Start with Marinara Engine on Unraid

**Already running Prototype 6?** [Update Unraid Docker and the Marinara extension together](docs/UNRAID-UPDATE.md).

[Install Prototype 6](docs/PROTOTYPE-6.md) · [Devotion-Marinara.zip](static/Devotion-Marinara.zip) · [Test scope](docs/TESTING.md#prototype-6)

Keep Marinara as the main interface and use **Home → Estate** to run the house. Link an existing RP chat to preserve its character and chat IDs or create a new character and roleplay. Share a scene, pin a photo to a tracked location and review tracker facts before saving a memory. Your existing Handy Adaptive and Chroma Likeness panels stay in Marinara. A separate Unraid service advances the simulation with the browser closed once you set the clock.

![Estate tab during the packaged extension test](docs/images/estate-tab.jpg)

*Integration preview using a simulated Marinara shell with the real extension ZIPs. See the [hybrid setup guide](docs/PROTOTYPE-6.md) before pairing.*

## Standalone estate

**Included from [Prototype 5](docs/PROTOTYPE-5.md)** · Residents can negotiate plans, remember how a meeting went and seek your advice afterward. Start with **House life → Invitations** offline. Use **Play through** to give the estate model a limited number of consecutive turns while the browser is closed. Test with a copy of your save. The [original Prototype 4 comparison](https://github.com/RyuNinja00/Project-Devotion/tree/0c6a3b7a9c4fae545265d6c0b97a3269ea73572e) remains available at its pinned commit.

![The first evening at Blackthorn House with the four starter residents](docs/images/estate.jpg)

## Start on Windows

1. Install Python 3.11 or newer with SQLite. Python 3.12 is the tested version.
2. Use **Code → Download ZIP** on GitHub. Extract everything into a writable folder. Open the folder that contains `app.py`.
3. Double-click **Start-Devotion.bat**. Leave the console open. If necessary, open [the local app](http://127.0.0.1:8797/) and enter the temporary password shown in the console.
4. In **Vault**, save a checkpoint called **Arrival**. Try the [first evening walkthrough](docs/USER-GUIDE.md#first-evening).

For macOS or Linux, run `sh start.sh` in the extracted folder. See [Docker Compose and Unraid](INSTALL.md#docker-compose-and-unraid) for a server that can run with your browser closed.

**Coming from an earlier prototype?** Follow [Upgrade with your estate intact](INSTALL.md#upgrade-with-your-estate-intact) before launching a new copy. Your saved household, uploaded media and provider settings live in SQLite on your own host. GitHub holds the application and its development history.

## Choose how residents act

| What you want | Where to start |
| --- | --- |
| Explore without a model, account or device | **House life → Decisions → Make a choice**. Advance to the turn and read the event. |
| Watch two residents negotiate | **House life → Invitations → Consider an invitation**. Advance to the note, then let the other resident decide. |
| Let a language model choose the action | Set the estate route in **Model Lab → Connections**, then select residents under **House life → Set up AI**. |
| Use a local model such as Glimmer for decisions | Enter its server address and loaded model ID in **Model Lab**. Select that model for the estate, then choose **AI** in House life. The **Local** choice in House life runs the built-in simulation. |
| Keep the estate running in the background | Set a speed in **House life → Manual clock**. For automatic model calls, also enable automatic decisions. Keep the Python server or container running. |

A fresh estate uses a manual clock and local decisions. Chat, decision writing, extra dialogue and photos have separate controls. AI decisions start with an allowance of four attempts per **estate day**. At 24×, a day takes one real hour. [Check data sharing and cost controls](docs/PROTOTYPE-5.md#cost-and-interruption) before speeding up.

## Guides

| Task | Guide |
| --- | --- |
| Install, sign in, update or recover | [Installation and troubleshooting](INSTALL.md) · [Hosting and backup details](docs/HOSTING.md) |
| Use the menus and complete a first lesson | [Illustrated user guide](docs/USER-GUIDE.md) |
| Draft, import, edit or reset residents | [Character workshop and house life](docs/HOUSE-LIFE.md) |
| Try invitations and multiple AI turns | [Prototype 5 walkthrough and Prototype 4 review](docs/PROTOTYPE-5.md) |
| Inspect memories, review choices and follow projects | [Prototype 4 and the Prototype 3 audit](docs/PROTOTYPE-4.md) |
| Configure dialogue, Studio, reference images or ComfyUI | [Models and visual continuity](docs/MODELS.md) |
| Compare providers and connect Marinara Engine | [Model Lab](docs/PROTOTYPE.md) · [Estate tab](docs/PROTOTYPE-6.md) · [Companion ZIP](static/Devotion-Marinara.zip) |
| Preview motion, import a library or test direct control | [Handy setup and recovery](docs/HANDY.md) |
| Resume engineering or verify a build | [Handoff](HANDOFF.md) · [Testing](docs/TESTING.md) · [Version history](docs/history/README.md) |

## Privacy and controls

This project contains adult power-exchange themes. Residents are fictional adults aged 21 or older. **Stop** pauses the estate and cancels local work. A request already sent to a provider can still finish there. AI decisions cannot operate hardware or approve lessons. Live Handy playback has a separate manual check and start procedure.

Keep your running server private. The database and backups contain private messages, media and any saved provider keys in readable form. Never attach them to an issue or commit them. Use disposable estates for screenshots and bug reports. No accounts, subscriptions, model weights or private training libraries are included.
