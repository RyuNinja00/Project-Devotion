# Update an existing Prototype 6 installation (Unraid + Marinara)

[Home](../README.md) · [Install](../INSTALL.md) · [Marinara setup](PROTOTYPE-6.md) · [Compatibility record](EXTENSION-COMPATIBILITY.md)

This guide upgrades an already working P6 Docker installation to the cumulative
Chroma .45 compatibility candidate at `fce72ccd4f15b077c233dd7054f2c21c8ee43ccd`.
The server still reports `3.0.0-prototype.6` and protocol 6; the Marinara
companion is **3.0.0-prototype.6.3**. This is a development candidate, not a
new stable release. The 225 Python and 58 JavaScript tests, synthetic
simulations, ZIP parity and historical upgrades passed. [Actual isolated Chromium verification](https://github.com/RyuNinja00/Project-Devotion/actions/runs/52250513149) passed all 11 suite invocations, including four historical/current pinned external extension combinations. Live Marinara/Unraid integration has not been verified. If the previous fully verified portrait-scope runtime is already installed, this pass is tests/docs only: no Devotion rebuild or companion replacement is necessary for Chroma .45 compatibility alone.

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
revision=fce72ccd4f15b077c233dd7054f2c21c8ee43ccd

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
git clone --branch dev/p6-chroma45-compat https://github.com/RyuNinja00/Project-Devotion.git "$new"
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
printf '%s\n' "$image" > "$save/rollback-image-id.txt"
printf '%s\n' "$owner" > "$save/rollback-user.txt"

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
test "$sha" = 4ade21cf9dafd02e9fe0dbd5c74e3229bec7a90d462b72f2c7783ddcf4cd199e
running=$(docker compose -p "$project" exec -T devotion python -c \
  'import hashlib; print(hashlib.sha256(open("/app/static/Devotion-Marinara.zip","rb").read()).hexdigest())')
test "$running" = "$sha"
# Also verify the server and current UI assets reached the container.
for file in engine.py static/main.js static/workshop.js static/events.js static/pages.js; do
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
across P6 candidates, so the procedure also checks the companion and updated server/client asset hashes inside the running container. Record the **Updated source** directory: use it for future
`docker compose -p devotion-p6 ps`, logs and upgrades; keep the original
Compose project name and data mount.

If the procedure stops after the old container was stopped, check the output
and do not try a fresh install. The original source, old image tag and verified
private database backup remain available.

### Roll back to the explicitly saved image (only if needed)

Changing only the source folder or the data mount does **not** select the
old image. The P6 builds share a Compose image tag; the update created a
separate rollback tag. Use it explicitly, with the saved immutable image ID,
the original .env, and a fresh restored database directory. The restored
copy reflects the backup time, not changes made after upgrading. Preserve
the current database for later recovery; do not overwrite it. Use the prior
source folder and backup path printed by the update you want to reverse.
If the backup predates this guide and lacks the image ID or numeric user,
verify those independently before using these instructions.

Edit the three path variables first. Run this only when you intend to
restore the backup and have paused outstanding work. It validates the
planned mount and image **before** stopping the current service.

```bash
(
set -euo pipefail
umask 077
old=/mnt/user/appdata/devotion-p6
save=/mnt/user/appdata/devotion-p6-backup.REPLACE_ME
project=devotion-p6

test -f "$old/compose.yaml"
test -f "$save/.env"
test -s "$save/estate.sqlite3"
tag=$(cat "$save/rollback-image.txt")
expected=$(cat "$save/rollback-image-id.txt")
owner=$(cat "$save/rollback-user.txt")
[[ "$tag" == project-devotion:rollback-* ]]
[[ "$expected" =~ ^sha256:[0-9a-f]{64}$ ]]
[[ "$owner" =~ ^[0-9]+:[0-9]+$ ]]
test "$(docker image inspect --format '{{.Id}}' "$tag")" = "$expected"

rollback=$(mktemp -d /mnt/user/appdata/devotion-p6-restore.XXXXXX)
restore="$rollback/data"
mkdir -m 700 "$restore"
cp "$save/estate.sqlite3" "$restore/estate.sqlite3"
cmp "$save/estate.sqlite3" "$restore/estate.sqlite3"
chown "$owner" "$restore" "$restore/estate.sqlite3"
chmod 600 "$restore/estate.sqlite3"
cp "$save/.env" "$rollback/.env"
chmod 600 "$rollback/.env"
test "$(grep -c '^DEVOTION_VOLUME=' "$rollback/.env")" = 1
sed -i "s|^DEVOTION_VOLUME=.*|DEVOTION_VOLUME=$restore|" "$rollback/.env"

# Avoid the shared build tag. The override selects the unique archived tag.
export DEVOTION_ROLLBACK_IMAGE="$tag"
cat > "$rollback/image.override.yaml" <<'YAML'
services:
  devotion:
    image: "${DEVOTION_ROLLBACK_IMAGE:?Missing rollback tag}"
    pull_policy: never
YAML
rollback_compose() {
  docker compose -p "$project" --env-file "$rollback/.env" \
    -f "$old/compose.yaml" -f "$rollback/image.override.yaml" "$@"
}
rollback_compose config --quiet
rollback_compose config --format json |
  jq -e --arg data "$restore" --arg owner "$owner" --arg image "$tag" '
    .services.devotion as $s |
    ($s.image == $image and $s.user == $owner and $s.pull_policy == "never") and
    ($s.volumes | map(select(.target == "/data")) |
      length == 1 and .[0].type == "bind" and
      .[0].source == $data and (.[0].read_only != true))
  ' >/dev/null

# Verify the restored copy with the exact old image, no network, no writes.
docker run --rm --pull never --network none --read-only --user "$owner" \
  --volume "$restore:/data:ro" "$tag" python -c \
  'import sqlite3,sys; c=sqlite3.connect("file:/data/estate.sqlite3?mode=ro", uri=True); result=c.execute("pragma integrity_check").fetchall(); c.close(); sys.exit("Database integrity check failed") if result!=[("ok",)] else print("Restored database verified")'

# Stop only this Compose project's Devotion service, then recreate it.
rollback_compose stop devotion
rollback_compose up -d --no-deps --no-build --pull never --force-recreate devotion
id=$(rollback_compose ps -q devotion)
test -n "$id"
test "$(docker inspect --format '{{.Image}}' "$id")" = "$expected"
mount=$(docker inspect --format '{{range .Mounts}}{{if eq .Destination "/data"}}{{.Type}}|{{.Source}}|{{.RW}}{{end}}{{end}}' "$id")
test "$mount" = "bind|$restore|true"
rollback_compose ps
printf '\nRestored database: %s\nRollback configuration: %s\nOld image: %s\n' \
 "$restore" "$rollback" "$tag"
)
```

Open the original private URL after startup, confirm your household,
checkpoint and clock state, and rotate the restored pairing key before
using the companion. Keep the rollback configuration (both .env and image
override) together for future Compose commands; starting from the old
folder alone can choose the newer shared image tag. The current upgraded
save and original backup remain intact. See [backup and upgrade](../INSTALL.md#upgrade-with-your-estate-intact)
and [Docker Compose startup flags](https://docs.docker.com/reference/cli/docker/compose/up/).

## 3. Update the personal extension in Marinara

The cumulative update includes a newer companion. Replace a prior 3.0.0-prototype.6.2
(or earlier) package with **3.0.0-prototype.6.3**; if already on 6.3, verify
the exact fingerprint. The creator remains on the Devotion admin page.

1. On the updated Devotion admin page, open **Marinara → Download
   Devotion-Marinara.zip**. Or download the exact pinned
   [companion ZIP](https://github.com/RyuNinja00/Project-Devotion/raw/fce72ccd4f15b077c233dd7054f2c21c8ee43ccd/static/Devotion-Marinara.zip).
   Do not import the entire source ZIP.
2. In Marinara 2.5.3, go to **Settings → Addons → Personal Extensions**.
   Use the existing Devotion entry's update/import workflow with this ZIP;
   ensure exactly one Devotion extension is enabled. Do not delete its stored
   settings or any of your existing chats. Review and approve full page
   access for the new fingerprint, then enable and reload the page.
3. Verify the Devotion extension version is **3.0.0-prototype.6.3**. Open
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
server.40 (worker 0.13.2) / server.44 (worker 0.17.0 historical) and current Chroma main server.45 (worker 0.17.1). These are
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
