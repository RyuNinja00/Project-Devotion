# Update an existing Prototype 6 installation (Unraid + Marinara)

[Home](../README.md) · [Install](../INSTALL.md) · [Marinara setup](PROTOTYPE-6.md) · [Compatibility record](EXTENSION-COMPATIBILITY.md)

This guide upgrades an already working P6 Docker installation to the cumulative
character-creator candidate at `e23c9a57e3466c935532da509ab64cf99bf40474`.
The server still reports `3.0.0-prototype.6` and protocol 6; the Marinara
companion is **3.0.0-prototype.6.2**. This is a development candidate, not a
new stable release. The 225 Python and 40 JavaScript tests, synthetic
simulations, ZIP parity and historical upgrades passed. Actual browser
coexistence with the latest extension pairs remains pending.

## 1. Before updating

- Open your existing Devotion admin page. Set the estate clock to Manual,
  disable automatic model calls and let outstanding work finish. Save a Vault
  checkpoint too, but do not rely on a checkpoint instead of a database backup.
- This example is for the default documented Unraid bind-mount installation:
  source `/mnt/user/appdata/devotion-p6`, data
  `/mnt/user/appdata/devotion-p6-data`, Compose project `devotion-p6`.
  If you already used the previous update guide, set `old` to the last printed
  **Updated source** directory. Change the project and data values only if your
  existing installation actually uses different values. Do not create a new empty data directory.
- Requires Git, Docker Compose v2, jq and standard Unraid shell tools. If a
  command fails, stop and investigate; do not run `down -v`.
  Keep the original source, backup, and old image until the upgrade is verified.

## 2. Upgrade the Docker application

Paste this block into the Unraid terminal as the administrator. It creates
a fresh source checkout without overwriting .env, preserves the existing
Compose project and writable /data bind, builds before stopping the service,
and makes a private verified backup before switching containers. No other
Docker service is replaced. It intentionally does not change permissions on
your data directory or regenerate credentials.

```bash
(
set -euo pipefail
umask 077

old=/mnt/user/appdata/devotion-p6
data=/mnt/user/appdata/devotion-p6-data
project=devotion-p6
revision=e23c9a57e3466c935532da509ab64cf99bf40474

command -v git >/dev/null
command -v jq >/dev/null
docker compose version
cd "$old"
test -f .env
test -s "$data/estate.sqlite3"
test ! -L "$data"

id=$(docker compose -p "$project" ps -q devotion)
test -n "$id"
mount=$(docker inspect --format '{{range .Mounts}}{{if eq .Destination "/data"}}{{.Type}}|{{.Source}}|{{.RW}}{{end}}{{end}}' "$id")
test "$mount" = "bind|$data|true" || { echo "Existing /data mount differs: $mount"; exit 1; }
owner=$(docker inspect --format '{{.Config.User}}' "$id")
image=$(docker inspect --format '{{.Image}}' "$id")

new=$(mktemp -d /mnt/user/appdata/devotion-p6-update.XXXXXX)
git clone --branch dev/p6-character-creator https://github.com/RyuNinja00/Project-Devotion.git "$new"
git -C "$new" checkout --detach "$revision"
cp "$old/.env" "$new/.env"
chmod 600 "$new/.env"

cd "$new"
docker compose -p "$project" config --quiet
docker compose -p "$project" config --format json |
  jq -e --arg data "$data" --arg owner "$owner" '
    .services.devotion as $s |
    ($s.user == $owner) and
    ($s.volumes | map(select(.target == "/data")) |
      length == 1 and .[0].type == "bind" and
      .[0].source == $data and (.[0].read_only != true))
  ' >/dev/null
echo "Existing mount and user match."

save=$(mktemp -d /mnt/user/appdata/devotion-p6-backup.XXXXXX)
cp "$old/.env" "$save/.env"
chmod 600 "$save/.env"
rollback_tag="project-devotion:rollback-$(date +%Y%m%d-%H%M%S)-${save##*.}"
docker image tag "$image" "$rollback_tag"
printf '%s\n' "$rollback_tag" > "$save/rollback-image.txt"

docker compose -p "$project" build devotion

cd "$old"
test "$(docker compose -p "$project" ps -q devotion)" = "$id"
backup=$(docker compose -p "$project" exec -T devotion python backup.py |
  sed -n 's/^Verified backup: //p')
case "$backup" in
  /data/backups/devotion-*.sqlite3) ;;
  *) echo "Could not identify a verified backup; stopping."; exit 1 ;;
esac
cp "$data/backups/${backup##*/}" "$save/estate.sqlite3"
chmod 600 "$save/estate.sqlite3"
test -s "$save/estate.sqlite3"
cmp "$data/backups/${backup##*/}" "$save/estate.sqlite3"
echo "Verified backup copied to $save"

docker compose -p "$project" stop devotion
cd "$new"
docker compose -p "$project" run --rm --no-deps -T devotion \
  python app.py --check-storage --expect-existing
docker compose -p "$project" up -d --no-deps --force-recreate devotion

for n in $(seq 1 15); do
  if docker compose -p "$project" exec -T devotion python -c \
    'import urllib.request as r; print(r.urlopen("http://127.0.0.1:8797/health", timeout=5).read().decode())'; then
    ready=1
    break
  fi
  sleep 2
done
test "${ready:-0}" = 1
sha=$(sha256sum static/Devotion-Marinara.zip | cut -d' ' -f1)
test "$sha" = 7036cbf22478bedede0a0553ad48629d39d388c9a1f75c57fda7f675b44f8eb1
running=$(docker compose -p "$project" exec -T devotion python -c \
  'import hashlib; print(hashlib.sha256(open("/app/static/Devotion-Marinara.zip","rb").read()).hexdigest())')
test "$running" = "$sha"
# The companion ZIP is unchanged in this candidate; verify the updated
# server and character creator assets actually reached the container too.
for file in engine.py static/workshop.js static/events.js static/pages.js; do
  expected=$(sha256sum "$file" | cut -d' ' -f1)
  actual=$(docker compose -p "$project" exec -T devotion python -c \
    'import hashlib,sys; print(hashlib.sha256(open("/app/"+sys.argv[1],"rb").read()).hexdigest())' "$file")
  test "$actual" = "$expected"
done
docker compose -p "$project" ps
printf '\nUpdated source: %s\nBackup: %s\nRollback image: %s\nCompanion SHA256: %s\n' \
  "$new" "$save" "$rollback_tag" "$running"
)
```

Open your existing Devotion URL and add `/health` to check access from your
browser. Sign in at the root with your existing password. Confirm residents,
saved memories, checkpoints and clock state. The health version is unchanged
across P6 candidates, so the procedure also checks the companion and updated character-creator
server/client asset hashes inside the running container. Record the **Updated source** directory: use it for future
`docker compose -p devotion-p6 ps`, logs and upgrades; keep the original
Compose project name and data mount.

If the procedure stops after the old container was stopped, check the output
and do not try a fresh install. The original source, old image tag and verified
private database backup remain available. For rollback, stop the newer
container, restore the verified backup into a **separate** writable data
directory as `estate.sqlite3`, copy the old configuration and point only the
rollback configuration at the restored copy. Check the expected bind and
owner, then start the old image with the same project name and port. Do not
open an upgraded database in older code or overwrite the current save.
See [backup and upgrade](../INSTALL.md#upgrade-with-your-estate-intact).

## 3. Update the personal extension in Marinara

If you already have companion **3.0.0-prototype.6.2**, no reinstall is needed
for the character-creator update; its ZIP is byte-identical. Otherwise follow
these steps. The new creator runs on the Devotion admin page.

1. On the updated Devotion admin page, open **Marinara → Download
   Devotion-Marinara.zip**. Or download the exact pinned
   [companion ZIP](https://github.com/RyuNinja00/Project-Devotion/raw/e23c9a57e3466c935532da509ab64cf99bf40474/static/Devotion-Marinara.zip).
   Do not import the entire source ZIP.
2. In Marinara 2.5.3, go to **Settings → Addons → Personal Extensions**.
   Use the existing Devotion entry's update/import workflow with this ZIP;
   ensure exactly one Devotion extension is enabled. Do not delete its stored
   settings or any of your existing chats. Review and approve full page
   access for the new fingerprint, then enable and reload the page.
3. Verify the Devotion extension version is **3.0.0-prototype.6.2**. Open
   **Home → Estate**; if the existing session reconnects, keep it. If pairing
   is required, issue a new pairing key from the Devotion admin Marinara page,
   enter the existing server root address and paste the key into Estate.
   A new key invalidates the previous one. Do not use your password as the key.
4. With the clock still manual, confirm an existing linked chat opens, the
   scene can be reviewed, and a visible ordinary text reply can be loaded
   for review without saving anything automatically. Check that both original
   extension panels remain present. Resume the clock only when satisfied.

## 4. Which other extensions need updating?

For this Devotion update alone, **neither** Handy Adaptive nor Chroma Likeness
must be replaced. They remain independently installed and keep their own
settings and data. The candidate recognizes the shared newer media metadata.
The pinned package review covers Handy 0.24.1 main / 0.26.0 development, Chroma
server.40 (worker 0.13.2) / server.44 (worker 0.17.0 development). These are
reviewed package pairs, not a claim of a fully verified live installation.
If you independently update Chroma, keep its client and worker matched and
follow its own upgrade guide. Do not install the development packages merely
because Devotion was updated. Preserve and back up their own data separately.


## 5. Final working-installation checklist

- **Devotion Docker:** healthy and reachable at the existing private URL; the
  correct data volume, password, UID/GID and browser origin are retained and
  the source/asset hashes match. If installing for the first time rather than
  updating, follow [the Unraid install guide](PROTOTYPE-6.md).
- **Marinara:** the matching Devotion companion is enabled and paired with
  the precise server root address. If pairing fails, follow
  [origin and reverse-proxy configuration](PROTOTYPE-6.md#recovery-and-limitations);
  do not weaken access controls. Verify that any independently installed
  extension panels still open.
- **AI is optional.** For AI-written character drafts, configure a
  conversation route in [Model Lab](../INSTALL.md#connect-the-first-model).
  The local creator, draft shelf and manual profile editing work offline.
  For optional first portraits from an image engine, use the
  [Studio setup](MODELS.md#studio-and-provider-decisions); portrait upload
  and explicit primary selection require no model service. Devotion uses its
  own configured routes, not automatically copied Marinara credentials.
- **Character creation:** [workshop guide](HOUSE-LIFE.md#choose-the-starting-portrait).
  Check manual/AI drafting as applicable, initial portrait choice and the
  resident gallery. No provider request is required to verify basic startup.
- **Separate extensions:** preserve their own data and update only as needed,
  following their own installation procedures. Devotion does not require
  replacing either Handy Adaptive or Chroma Likeness to run, and a Chroma
  worker/client pair must remain matched when it is separately updated.
