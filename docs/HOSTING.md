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

To use a bind mount, create /mnt/user/appdata/project-devotion as an empty writable directory. Set DEVOTION_VOLUME to that path. Set DEVOTION_UID and DEVOTION_GID to the actual numeric owner and group of the prepared folder. The examples 99 and 100 apply only if those match your directory. The image defaults to UID and GID 10001. The service needs write permission on its data folder and runs with a read-only application directory. Do not use another app's database folder.

In Docker, 127.0.0.1 in model settings means the container itself. Use the reachable address of your Windows GPU computer for both local chat and ComfyUI. Restrict those services to trusted clients.

## Hybrid mode

See [Marinara and Unraid](PROTOTYPE-6.md). A configured `DEVOTION_MARINARA_ORIGIN` enables the browser bridge and disables standalone hardware control. Keep using Handy Adaptive in Marinara. When restoring a full database, rotate the pairing key before use.

## Standalone Handy access

Live controls in the browser require a secure context. For a phone or another LAN client use HTTPS with a trusted certificate. Keep the original Host header, avoid request body logs and allow outbound HTTPS to www.handyfeeling.com. Only one server process may control a device. Do not run two controllers, including the original extension, concurrently. See [Handy control](HANDY.md).

## Standalone configuration

Python reads environment variables from its process. The .env file is for Compose only. DEVOTION_DATA selects the database folder. DEVOTION_PORT controls the internal port. DEVOTION_HOST defaults to 127.0.0.1. Any non-loopback bind requires DEVOTION_PASSWORD of at least 12 characters. Passwords are never included in the distribution. The sign-in cookie lasts 12 hours or until the server is restarted.

## Backups

Use **Vault** to branch your current story. Restore makes a safety checkpoint first. If all 24 slots are full, remove one before restoring. Provider credentials are shared across checkpoints. Restore returns the estate to manual time with automatic provider jobs disabled.

For a full database backup run `python backup.py` alongside app.py, or `docker compose exec devotion python backup.py`. The backup uses SQLite's backup API and verifies its integrity. Backups live under data/backups or /data/backups. Copy a backup to separate private storage for disaster recovery.

To recover, stop the app completely, keep the old database folder intact elsewhere, create an empty writable data folder, and copy one verified backup there as estate.sqlite3. Restart with that folder. Pending jobs in a full database backup may resume. In-progress jobs are marked failed for manual review to avoid resubmitting them automatically. Remove configured keys before sharing any data. The ZIP contains no user data.
