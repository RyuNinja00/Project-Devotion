# Install Project Devotion

[Home](README.md) · [First evening](docs/USER-GUIDE.md#first-evening) · [Backup and recovery](docs/HOSTING.md#backups) · [Technical handoff](HANDOFF.md)

**Using Marinara as your main screen?** Follow [Prototype 6 on Unraid](docs/PROTOTYPE-6.md) for the two services, extension update, pairing, background clock and first roleplay. Keep your existing Handy Adaptive and Chroma Likeness installations.

Choose **one** way to run the estate. Windows is the simplest first trial. A server on Unraid can keep the simulation running while your PC or phone is disconnected. You can change hosts later by moving a verified backup.

| Situation | Start here |
| --- | --- |
| I have an existing estate | [Upgrade with your estate intact](#upgrade-with-your-estate-intact) |
| I want to double-click an application on my PC | [Windows](#windows) |
| I want to run it from a Mac or Linux terminal | [macOS and Linux](#macos-and-linux) |
| I want an always-on server | [Docker Compose and Unraid](#docker-compose-and-unraid) |
| The app is running and I want AI | [Connect the first model](#connect-the-first-model) |
| Something went wrong | [Troubleshooting](#troubleshooting) |

## Get the files

**ZIP download.** Select **Code → Download ZIP** on the [current development branch](https://github.com/RyuNinja00/Project-Devotion/tree/dev/p6-character-creator) or use the [current P6 candidate ZIP](https://github.com/RyuNinja00/Project-Devotion/archive/refs/heads/dev/p6-character-creator.zip). Extract the entire folder. You can rename it. Keep `static`, `app.py` and the other files together. The smaller ZIP under `static` is only for Marinara.

**Git checkout.** If Git is available and you plan to update regularly, run these commands in the parent directory where you want the project.

```sh
git clone --branch dev/p6-character-creator https://github.com/RyuNinja00/Project-Devotion.git Project-Devotion-P6
cd Project-Devotion-P6
```

All terminal commands below assume you are in the folder containing `app.py` and `compose.yaml`. In Windows File Explorer, open that folder, type `powershell` in the address bar and press Enter.

## Windows

1. Install [Python for Windows](https://www.python.org/downloads/windows/) with the standard library, SQLite and either the Python launcher or Python on PATH. The app requires 3.11 or newer. The prototype was tested with 3.12. The app runs on the CPU with Python’s standard library. Model connections are optional.
2. Close and reopen the terminal after installing Python. To check your installation, run the command below. If `py` is unavailable, use `python` in place of `py -3`.

   ```powershell
   py -3 -c "import sqlite3, sys; print(sys.version); print(sqlite3.sqlite_version)"
   ```

3. Place the extracted folder somewhere writable, for example `C:\Apps\Project-Devotion`. Keep it outside public or shared folders. Double-click **Start-Devotion.bat**. The equivalent terminal command is `py -3 app.py --open`.
4. Keep the console open. The browser should sign you in automatically. Otherwise open [http://127.0.0.1:8797/](http://127.0.0.1:8797/) and enter the **Local session password** from this launch. It changes each time the server starts unless you supply a password.
5. Complete [the first launch check](#first-launch-check). To shut down the server, press **Ctrl+C** in its console. To continue later, run the same launcher from the same folder.

**Optional alternate location or port.** Close the old server first. These PowerShell settings apply to processes launched from this terminal. A new empty data directory starts a new estate. Choose the same folder each time to reopen it.

```powershell
$env:DEVOTION_DATA = "$HOME\DevotionData"
$env:DEVOTION_PORT = "8798"
py -3 app.py --open
```

For a permanent location outside the checkout, set `DEVOTION_DATA` in your Windows user environment and open a new terminal. The double-click launcher inherits that environment. The standalone launcher does not read `.env`.

## macOS and Linux

1. Install Python 3.11+ including SQLite. Open a terminal at the extracted folder and run the check below.
2. Run the launcher. On a headless server use `python3 app.py` to skip browser launch.

   ```sh
   python3 -c "import sqlite3, sys; print(sys.version); print(sqlite3.sqlite_version)"
   sh start.sh
   ```

3. Open [the local app](http://127.0.0.1:8797/) on that machine. Use the terminal password if prompted. Complete [the first launch check](#first-launch-check). Press **Ctrl+C** in the server terminal to shut down.

To store your data outside the checkout, set `export DEVOTION_DATA="$HOME/DevotionData"` before launching each time. For access from another machine see [Hosting](docs/HOSTING.md).

## Docker Compose and Unraid

Use Docker with the Compose plugin and support for local builds. The image builds from this repository. No prebuilt registry image or separate Python installation on the host is required.

1. Open a terminal on the Docker host. On Unraid put the source in its own directory, such as `/mnt/user/appdata/devotion-p6`. Keep application data separate so that replacing the source cannot discard your save.
2. In the source directory, verify Compose and create the configuration if it does not already exist.

   ```sh
   docker compose version
   test -f .env || cp .env.example .env
   ls -l .env
   ```

3. Edit `.env` in a text editor. Set `DEVOTION_PASSWORD` to a unique password of at least 12 characters. A long random alphanumeric value avoids special-character interpolation. Use [the template](.env.example) as a reference. Keep the file private.
4. **Docker on this computer** can keep the default `DEVOTION_BIND=127.0.0.1` and the default named volume. For a **new Unraid installation**, use the same data folder in the shell and in `.env`. These commands assign ownership only if they create a new directory. Substitute your chosen numeric user and group for `99:100` in both places if necessary.

   ```sh
   data=/mnt/user/appdata/devotion-p6-data
   mkdir -m 700 "$data" && chown 99:100 "$data"
   stat -c '%u:%g %a %n' "$data"
   ```

   In `.env`, uncomment `DEVOTION_VOLUME=/mnt/user/appdata/devotion-p6-data`, `DEVOTION_UID=99` and `DEVOTION_GID=100`. The copy command in step 2 is silent and keeps any existing `.env`. When upgrading, preserve the existing save location. If the directory already exists, [check its contents and write access](docs/HOSTING.md#check-unraid-database-access) first.

5. **Network access.** For LAN clients, set `DEVOTION_BIND` to the host’s actual private IP. The default loopback bind works only on the Docker host. Choose a free `DEVOTION_EXTERNAL_PORT`, normally `8797`. Use a trusted HTTPS reverse proxy for remote access. Preserve the Host header and port. Set `DEVOTION_HTTPS=1` only when the browser uses HTTPS. Keep the server off the public internet.
6. For hybrid mode add `DEVOTION_MARINARA_ORIGIN` to `.env` using the exact Marinara browser origin. Leave it empty for standalone operation. Start the service and check its status.

   ```sh
   docker compose config --quiet &&
   docker compose build devotion &&
   docker compose run --rm --no-deps -T devotion python app.py --check-storage &&
     docker compose up -d devotion
   docker compose ps
   docker compose logs --tail 40 devotion
   ```

   These commands are for a new installation. If upgrading, use the [upgrade-specific preflight](#docker-upgrade-preflight) instead before starting. The preflight writes and commits a disposable SQLite database in the configured data directory, checks access to an existing estate file without changing it, then removes the probe. It does not create a new estate, run migrations, check an existing database for corruption or verify you chose the correct volume.

7. On a local Docker desktop, visit [http://127.0.0.1:8797/](http://127.0.0.1:8797/). On a phone or another computer use the configured private host and port or HTTPS address. Sign in with the password from `.env`. Plain HTTP does not encrypt the connection. In hybrid mode control the device only in Marinara. Standalone live controls require a secure browser context.
8. Follow [the first launch check](#first-launch-check). To stop without deleting data, run `docker compose stop`. To restart, run `docker compose start`. Keep the same Compose project name and volume when updating. Avoid `down -v` because it removes named volumes.

**Running a model on a separate Windows PC?** From the container, `127.0.0.1` means the container. In the app, enter the reachable private address of the model host. Use the model server’s actual port and restrict access to trusted devices. The image route and the conversation route can use different servers.

## First launch check

1. Open [the health endpoint](http://127.0.0.1:8797/health) on the same computer or append `/health` to your configured address. For this build expect `{"version":"3.0.0-prototype.6"}`.
2. Sign in. A fresh estate opens at **Blackthorn House** with Vivian, Elena, Jade and Claire, a manual clock and no model requirement.
3. Open **Vault**, enter **Arrival** and press **Save checkpoint**. Click **House life → Advance → +2 h**. The clock should advance from 6 PM to 8 PM on a fresh save. If a model was never configured this runs offline.
4. Reload the page. Check the time and the **Arrival** checkpoint. Restart the server once and check again. This verifies that the selected data location is persistent.
5. Continue with the [illustrated guide](docs/USER-GUIDE.md). Its first exercise also works starting at 8 PM.

## Connect the first model

You can use RedPill, NanoGPT or a compatible local server. The estate does not inherit Marinara’s credentials. To test with one request, keep the clock manual and disable automatic choices when you enable AI.

1. In **Model Lab → Connections**, enter the key for the provider you use, or set the local base URL ending in `/v1` and the exact loaded model ID. Press **Save connections**.
2. In **Use in the estate**, set **Private & group conversations** and **Estate decisions and background dialogue**. Choose **Same as conversations** to share the main route or choose a second model. Press **Apply routes**.
3. Open **House life → Set up AI**. Select **AI · estate model**, pick two residents, enable **Let residents invite each other and decide their own replies**, turn off automatic decisions and optional extra dialogue, confirm data sharing and save. You can leave private conversation history off.
4. In **Decisions**, select a free resident. Use **Inspect context** to preview locally. Press **Ask the model** once. Wait for **AI · Planned** and then choose **Advance to turn**. With a valid response the card changes to **AI · Done**. A **Fallback** label means the local simulation took over. Read the notice before retrying.
5. For a short test use [House life → Play through](docs/PROTOTYPE-5.md#use-the-estate-model) with two attempts and the manual clock. This is optional.
6. Turn on automatic decisions when ready. Set the clock speed separately if you want time to pass by itself. See [data sharing and cost controls](docs/PROTOTYPE-5.md#cost-and-interruption) and [Studio setup](docs/MODELS.md#studio-and-provider-decisions).

## Upgrade with your estate intact

For the cumulative P6 character-creator candidate, see the [copy/paste Unraid Docker and Marinara extension update guide](docs/UNRAID-UPDATE.md).

Only one server should use a given estate database. Before switching versions, let outstanding jobs finish, stop live playback, set the clock to manual and turn off any automatic model calls. That prevents surprises when testing a copy.

1. **Back up from the old version.** Run the appropriate command from the old folder, with the same `DEVOTION_DATA` setting or Compose volume you use to run the app. Keep the printed backup file somewhere outside the project.

   | Installation | Backup command |
   | --- | --- |
   | Windows | `py -3 backup.py` |
   | macOS or Linux | `python3 backup.py` |
   | Docker or Unraid | `docker compose exec devotion python backup.py` |

   The backup tool verifies SQLite integrity. By default its output goes into `data/backups` or `/data/backups` in Docker. With a named volume, use `docker compose cp devotion:/data/backups/<printed-filename> ./` with the actual filename before stopping the container. Treat that file like a password. A Vault checkpoint lives inside the database and cannot recover a deleted database.

2. **Stop the old server.** For a first upgrade test, keep the original folder and database untouched. Extract or clone the new release to a different location.
3. **Use a copy.** For standalone Python, create an empty `data` directory in the new folder and copy the verified backup there under the exact name `estate.sqlite3`. Check for hidden filename extensions on Windows. If you use `DEVOTION_DATA`, point it at the new copy. For Unraid, use a new writable bind mount with the copy at its root. Preserve the original volume for rollback.
4. **Preflight, then start the new server.** For standalone Python run `python app.py --check-storage --expect-existing` (or `py -3` on Windows). For Docker follow the [upgrade-specific preflight](#docker-upgrade-preflight). A missing or empty estate file fails the check. Start only after it passes; the app upgrades the save on startup. Check your residents, a memory, any active lesson, saved checkpoints and the clock. Prototype 5 keeps world schema 5. Prototype 6 creates a separate pairing table. Prototype 3 imports in Local mode. Prototype 4 keeps its decision preferences, current projects, history and staged choices. Existing AI saves need to enable the invitation option explicitly. No AI run starts during an upgrade. Existing conversation and image provider configuration can carry over.
5. **Keep or roll back.** Once satisfied, continue using the new location. To roll back, stop the new server and start the old build against its original data. Avoid opening an upgraded database in older code.

For later Git updates, first back up and stop the service. Run `git status` and review local changes, then `git pull --ff-only` on the selected P6 development branch. For standalone, rerun the upgrade preflight before restarting the launcher. For Docker, follow the preflight below with the existing volume and container preserved. Do not commit your data or `.env`.

### Docker upgrade preflight

Run from the **new** source folder with the intended Compose configuration and Docker project name. Before removing or recreating the old container, compare its actual mount to the planned mount. A different writable directory may contain a different estate and still pass a storage probe. A health endpoint cannot detect this.

- **In-place upgrade:** run `python3 tools/check_upgrade_mount.py`. It compares the existing container's actual bind source or resolved named volume to the planned `/data` source. If the old container is in another Compose project, pass its known ID/name with `--container OLD_CONTAINER`. The old container can be stopped; do not remove it before the check. If the sources differ, stop and correct the intended configuration rather than creating a fresh estate.
- **Intentional staged-copy upgrade (new bind path):** run `python3 tools/check_upgrade_mount.py --expect-bind /absolute/path/to/the/verified-copy`. This compares against the independently chosen destination, not the old container. Verify the copied backup and the exact destination separately; keep the old database untouched.

The checker requires Python 3 and Docker Compose v2 with JSON config support on the host. It prints only the selected mount identities, never the complete Compose configuration. For a bind mount ensure the source already exists; Compose short syntax can create a path after a typo. These checks do not make a backup or inspect the database's contents. Path aliases are rejected rather than guessed.

If Python is unavailable on the Docker host but `jq` is installed, you can compare the two selected mount records manually (replace `OLD_CONTAINER` with the actual old container name or ID):

```sh
docker inspect --format '{{json .Mounts}}' OLD_CONTAINER |
  jq -r '.[] | select(.Destination == "/data") | [.Type, (if .Type == "volume" then .Name else .Source end), .RW] | @tsv'
docker compose config --format json |
  jq -r '. as $c | .services.devotion.volumes[] | select(.target == "/data") | [.type, (if .type == "volume" then $c.volumes[.source].name else .source end), (.read_only != true)] | @tsv'
```

Require exactly one line from each command, identical mount type and source/name, and `true` in both writable columns. For an intentional staged backup copy, compare the planned bind source to your independently selected destination instead. If a command fails or the output is missing, ambiguous or different, do not start the service.

After the mount check succeeds, run the following with the old server stopped. Do not continue on a failure.

```sh
docker compose config --quiet &&
  docker compose build devotion &&
  docker compose run --rm --no-deps -T devotion python app.py --check-storage --expect-existing &&
  docker compose up -d devotion
```

The upgrade check requires a nonempty, accessible estate file and performs the same disposable SQLite write probe. It is not an integrity check or a guarantee of estate identity. The separate mount check plus the verified backup are essential. Do not use `--expect-existing` for a genuine first installation.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Double-click opens a ZIP preview or the launcher closes | Extract everything. Open PowerShell in the folder containing `app.py` and run `py -3 app.py --open` to see errors. |
| Python is missing or the version check fails | Install Python 3.11+ including SQLite, reopen the terminal and rerun the version check. |
| Port already in use | Check whether a server is already running. Stop it before reusing the same database. For a separate test, use a different port and data directory. |
| Password rejected after restart | Enter the password from the current console or the one configured for the running service. Check whether `DEVOTION_HTTPS=1` is being used on plain HTTP. |
| A fresh household appeared after an update | Stop the server. Verify the folder containing `estate.sqlite3`, `DEVOTION_DATA`, Compose project name and volume mapping. Locate the original before copying anything over it. |
| Container restarts with `unable to open database file` or a read-only database | [Check the actual mount and test access as the container user](docs/HOSTING.md#check-unraid-database-access). The directory must allow SQLite to create files. |
| Phone cannot connect | Use the host’s address, verify the bind setting, port and firewall. On a phone, localhost points to the phone. |
| No one acts while the browser is closed | Check **Resume**, a non-manual clock, the running server and the current estate hour. Automatic AI choices have a separate switch and daily limit. |
| AI replies work but decisions say Local | Configure both the model route and **House life → Set up AI**. Changing the estate endpoint or model disables AI decisions until you enable them again. |

For additional configuration see [Hosting](docs/HOSTING.md). For behavior once signed in, use [the user guide](docs/USER-GUIDE.md).


### Login limits and host clock adjustments

The local password session is valid for 12 hours from login, and ten failed attempts from a socket peer within 60 seconds temporarily block more attempts. These are elapsed-time limits, independent of wall-clock adjustments. Ordinary requests prune expired sessions, and new login attempts prune stale failure records. At the safety ceilings (4096 active failure peers or 1024 active sessions), new admission is temporarily rejected rather than evicting active throttle records or valid sessions. Wait for the failure window to clear, or sign out of an existing session if the active session limit is reached. Behind a reverse proxy, clients may share a socket peer; forwarded IP headers are intentionally not trusted. Restart clears local sessions and throttles, as before. Marinara's separately paired bridge key is unaffected.
