# Hosting and recovery

For the complete first installation and update walkthrough, start with [Install Project Devotion](../INSTALL.md).

Run a single server process per estate database. The software is meant for a private machine or trusted network. Keep the public internet away from the app. Use a private tunnel or HTTPS reverse proxy if accessing it remotely.

## Docker Compose

From the extracted project directory, copy .env.example to .env, enter a unique DEVOTION_PASSWORD of 12 or more characters, then run the following.

```sh
docker compose config --quiet
docker compose up -d --build
docker compose logs --tail 40 devotion
```

Visit http://127.0.0.1:8797 on the Docker host. A Docker named volume holds the database by default. Preserve the same Compose project name and volume on upgrades. Use `docker compose down` to stop the project. Do not remove the volume if you want to keep your data.

## Unraid

Store the extracted application in its own folder. With a Compose installation that supports local builds, run the same commands in that folder from the Unraid terminal. The deployment runs independently of Marinara, Handy Adaptive and Chroma.

For LAN access, set DEVOTION_BIND in .env to the host's specific private LAN IP. Choose an unused external port, default 8797. Open http://YOUR-UNRAID-IP:8797 in the browser. A bare HTTP connection does not protect passwords or messages in transit. Prefer an HTTPS reverse proxy for access from other devices. Forward the original Host header including its port. Set DEVOTION_HTTPS=1 only if the browser actually uses HTTPS.

For a new install follow [the Unraid setup](../INSTALL.md#docker-compose-and-unraid). The example uses `/mnt/user/appdata/devotion-p6-data` and user and group `99:100`. The image defaults to `10001:10001` when those variables are unset. Keep existing estates on their current storage, including named volumes.

In Docker, 127.0.0.1 in model settings means the container itself. Use the reachable address of your Windows GPU computer for both local chat and ComfyUI. Restrict those services to trusted clients.

## Check Unraid database access

Run these commands beside `compose.yaml`. Compare the configured path with the actual source mounted at `/data`. Docker can report a writable mount while the container user lacks filesystem permission to create files.

```sh
grep -E '^DEVOTION_(VOLUME|UID|GID)=' .env
docker compose ps -a
docker inspect --format '{{.Config.User}} {{range .Mounts}}{{if eq .Destination "/data"}}{{.Source}} -> /data RW={{.RW}}{{end}}{{end}}' "$(docker compose ps -aq devotion)"
```

An earlier Unraid template used `/mnt/user/appdata/project-devotion`. Check the actual mount for `estate.sqlite3` and related files before switching folders. If a save exists, preserve it and [back it up](#backups). Switching to an empty directory starts a fresh estate. For upgrades, use the [mount identity and existing-estate checks](../INSTALL.md#docker-upgrade-preflight). Avoid recursive permission changes or deleting volumes.

For a **fresh installation only**, if the intended data directory already exists and is empty, give that directory to the user and group configured in `.env`. The example below uses `99:100`. Check that the path is a dedicated directory before proceeding.

```sh
data=/mnt/user/appdata/devotion-p6-data
if [ -d "$data" ] && [ ! -L "$data" ] && files=$(ls -A "$data") && [ -z "$files" ]; then
  chown 99:100 "$data" && chmod 700 "$data"
else
  echo "Directory missing, linked or nonempty. Check the path and any existing save."
fi
```

Set `DEVOTION_VOLUME=/mnt/user/appdata/devotion-p6-data` in `.env` only if that is the intended location. Recheck the three settings above. Test the running user with a temporary SQLite database using the current Compose configuration. This requires the image built in the installation steps.

```sh
docker compose run --rm --no-deps -T devotion python app.py --check-storage
```

The check verifies the current directory and a disposable SQLite transaction; an existing estate file is opened without truncation or writing to verify access. It does not inspect its contents, verify integrity or prove the intended volume was selected. For a standalone install, run `python3 app.py --check-storage` with the existing `DEVOTION_DATA` path. An absent directory reports an error without creating it.

After the test passes, run `docker compose up -d --force-recreate devotion` and check `docker compose logs --tail=20 devotion`. Open `/health` on the configured Devotion address. If the write test passes but an existing estate still fails, verify the file permissions of the database and its journal files before changing anything.

## Hybrid mode

See [Marinara and Unraid](PROTOTYPE-6.md). A configured `DEVOTION_MARINARA_ORIGIN` enables the browser bridge and disables standalone hardware control. Keep using Handy Adaptive in Marinara. When restoring a full database, rotate the pairing key before use.

## Standalone Handy access

Live controls in the browser require a secure context. For a phone or another LAN client use HTTPS with a trusted certificate. Keep the original Host header, avoid request body logs and allow outbound HTTPS to www.handyfeeling.com. Only one server process may control a device. Do not run two controllers, including the original extension, concurrently. See [Handy control](HANDY.md).

## Standalone configuration

Python reads environment variables from its process. The .env file is for Compose only. DEVOTION_DATA selects the database folder. DEVOTION_PORT controls the internal port. DEVOTION_HOST defaults to 127.0.0.1. Any non-loopback bind requires DEVOTION_PASSWORD of at least 12 characters. Passwords are never included in the distribution. The sign-in cookie lasts 12 hours or until the server is restarted.

## Backups

Use **Vault** to branch your current story. Restore makes a safety checkpoint first. If all 24 slots are full, remove one before restoring. Provider credentials are shared across checkpoints. Restore returns the estate to manual time with automatic provider jobs disabled.

For a full database backup run `python backup.py` alongside app.py, or `docker compose exec devotion python backup.py`. The backup uses SQLite's backup API and verifies its integrity before atomically publishing a final .sqlite3 file without overwriting another backup. The backup folder must support hard links (including typical Linux local filesystems and NTFS); choose a compatible local destination if not. An interrupted process may leave a hidden .devotion-backup- work directory, not a verified backup; remove stale work directories only after ensuring no backup is running. Backups live under data/backups or /data/backups. Copy a backup to separate private storage for disaster recovery.

To recover, stop the app completely, keep the old database folder intact elsewhere, create an empty writable data folder, and copy one verified backup there as estate.sqlite3. Restart with that folder. Pending jobs in a full database backup may resume. In-progress jobs are marked failed for manual review to avoid resubmitting them automatically. Remove configured keys before sharing any data. The ZIP contains no user data.


## Interrupted or slow HTTP requests

POST requests use one explicit Content-Length (12 MB maximum for the local API, 8 KiB for the bridge), not transfer encoding. An incomplete or ambiguous request is rejected before action, and body reads stop after 25 seconds without progress or 120 seconds total. A body timeout returns 408. Proxies should forward a complete fixed-length body and allow enough time for legitimate uploads. If a response is lost after submission, refresh the state before repeating the action: a transaction may already have committed. Responses do not hold the estate database lock while writing to the client. These bounds are not a general public-internet DoS defense; connection threads and total header-read time are not capped here. Preserve the existing private network/HTTPS hosting setup.


### Request admission and partial uploads

Except for the login endpoint, a JSON POST with a missing or invalid
session is rejected before the server waits for its declared body. The
Marinara bridge likewise checks the allowed origin and bearer key before
reading a command; the key is verified again within the command
transaction. Admitted local sessions are checked again after body read.
An interrupted or ambiguous write is not automatically retried. These
checks limit unnecessary unauthorized body buffering, but do not make
the private server resistant to all connection/header floods. Keep
Devotion on a trusted private network or behind appropriate access
controls.
