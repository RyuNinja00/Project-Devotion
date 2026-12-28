# Prototype 6 · Marinara on screen, Blackthorn House on Unraid

Open Marinara Engine as usual. **Estate** sits beside the Home browser tabs. Click a resident to see her activity, training and relationships. Answer an invitation or open her linked roleplay. The **♜ Estate** button in chat gives you the scene preview, backgrounds, trackers and private memory editor. The separate Devotion site remains available under **Admin ↗** for the character workshop, Academy, model routing, advanced simulation settings, Studio and backups.

![The Estate view with four starter residents, a pending invitation, Likeness above and the existing Handy panel on the right](images/estate-tab.jpg)

*Browser test using the packaged Devotion extension, local Devotion server and original Handy Adaptive and Chroma Likeness extension packages. The surrounding Marinara navigation and API are a test fixture modeled on 2.5.3. No device or image service was connected.*

## 1. Prepare the two services

Keep your existing Marinara container, database, extensions, chat cards and provider settings. See the [extension compatibility record](EXTENSION-COMPATIBILITY.md) for the current checked package versions and separate browser verification status. Use the same Marinara browser address as before. Leave any Chroma worker on its matching release. This project adds a separate **devotion** Compose service and one personal extension. It does not replace your Marinara image or patch its source.

1. From the computer where you normally chat, record the **origin** of Marinara. For example, a page at `https://mari.example.net/home` has the origin `https://mari.example.net`. A LAN address such as `http://192.168.1.20:7860` includes its nondefault port. Use the actual address bar, not Marinara’s decorative internal address.
2. If upgrading, follow [back up and upgrade](../INSTALL.md#upgrade-with-your-estate-intact). For the first P6 trial use a copy of your estate with a separate data directory. Switch the old estate to Manual first. Avoid running two services on one database or letting both copies run paid jobs.
3. Download the [current P6 candidate source ZIP](https://github.com/RyuNinja00/Project-Devotion/archive/refs/heads/dev/p6-character-creator.zip) to Unraid and extract it, or run the following in a terminal with Git and Docker Compose. Use a fresh folder for this example.

```sh
cd /mnt/user/appdata
git clone --branch dev/p6-character-creator https://github.com/RyuNinja00/Project-Devotion.git devotion-p6
cd devotion-p6
data=/mnt/user/appdata/devotion-p6-data
mkdir -m 700 "$data" && chown 99:100 "$data"
stat -c '%u:%g %a %n' "$data"
test -f .env || cp .env.example .env
ls -l .env
```

4. The example assigns a newly created directory to user 99 and group 100. If it already exists, [check the data folder](HOSTING.md#check-unraid-database-access) before continuing. The copy command is silent and preserves an existing `.env`. Edit that file, remove the leading `#` from all three storage settings and verify the path, user and group match the directory above. Keep an existing installation’s save location when upgrading. Substitute your own server IP, ports, password and Marinara origin. Use a unique random password of at least 12 characters. Do not reuse an API key.

```dotenv
DEVOTION_PASSWORD=
DEVOTION_BIND=192.168.1.20
DEVOTION_EXTERNAL_PORT=8797
DEVOTION_VOLUME=/mnt/user/appdata/devotion-p6-data
DEVOTION_UID=99
DEVOTION_GID=100
DEVOTION_MARINARA_ORIGIN=http://192.168.1.20:7860
DEVOTION_HTTPS=0
```

5. Prefer HTTPS for both sites. Plain HTTP exposes credentials to network observers. For an HTTPS Marinara install use a second HTTPS origin for Devotion, set `DEVOTION_HTTPS=1`, and point that private reverse proxy at the Devotion service. Preserve the original Host header including any port. Support JSON POST and OPTIONS at `/bridge` and forward the Authorization header. Do not log bodies or authorization headers. Use a dedicated hostname with no subpath. Keep both services private. The browser must reach both addresses. Docker service names only work when your browser can resolve them.
6. For an existing estate or a changed data mount, use the [upgrade preflight](../INSTALL.md#docker-upgrade-preflight) before recreating the service. For a genuine first installation, run the following in the folder containing `compose.yaml`.

```sh
docker compose config --quiet &&
docker compose build devotion &&
docker compose run --rm --no-deps -T devotion python app.py --check-storage &&
  docker compose up -d devotion
docker compose ps
docker compose logs --tail 40 devotion
```

7. Open the Devotion address in your browser, for example `http://192.168.1.20:8797`. Append `/health` to verify `3.0.0-prototype.6`. Sign in at the root. Check **Vault** and save a checkpoint. In **Marinara** check that the allowed site matches your browser. When hybrid mode is configured, Devotion disables its separate device controller.

## 2. Install the Estate tab

Already installed? Follow the [Unraid + Marinara update procedure](UNRAID-UPDATE.md) for the cumulative P6 candidate and its matching extension.

1. In Devotion open **Marinara → Download Devotion-Marinara.zip**. You can also use [the extension ZIP in this branch](../static/Devotion-Marinara.zip). Import the small ZIP intact. The full source archive is for Unraid.
2. In Marinara 2.5.3, external personal extensions require the server setting `ENABLE_EXTERNAL_EXTENSIONS=true` and the external extensions opt-in in **Danger Zone**. If Handy Adaptive and Chroma Likeness already work, check these settings before making changes. Leave both panels installed.
3. In **Settings → Addons → Personal Extensions**, import or update **Devotion**. Disable any older Devotion companion so that only one copy runs. Review and approve full page access for this exact revision and enable it. Approval permits the extension to act as you on this Marinara page. Only use trusted code. Reapprove after updates. Reload the page once.
4. In **Devotion → Marinara**, click **Issue pairing key** and copy the key. In **Marinara → Home → Estate**, paste the Devotion address and the pairing key and choose **Connect to Unraid**. Use the server root address. Never enter the Devotion password, a model API key or the Handy connection key into this form.
5. The Estate tab should display Blackthorn House, four starter portraits on a new save, a clock, requests and a journal. Select **Professor** or **Home** to leave. On narrow screens, scroll the tab strip. If the host markup changes, use the lower-left **♜ Estate** launcher.

**Key lifetime.** The extension keeps the key in that tab’s session storage. Reloads can restore it. A new tab may need pairing again. Full-page extensions share the browser page. **Disconnect** forgets this tab’s key. **Revoke access** on Devotion invalidates all copies. Replacing a key invalidates the previous one. Neither action removes previously applied lorebook content. The server stores a digest and a random estate ID outside the game checkpoint. A full database backup includes them. After restoring an old database, rotate the key before use.

## 3. Try it without a model or device

1. **Run the house.** Leave decisions on Local. Press **+1 hour** and inspect the journal. Choose **60× real time → Set pace**, close both pages for a little over a minute and return. One real minute at 60× is one simulated hour. Use **6×** for ten real minutes per estate hour, or **Manual** to hold time. A request count appears beside Estate when there are open invitations. The service runs under Docker with `restart: unless-stopped`. Stopping the container stops processing. Startup catches up at most 48 hours per delayed clock calculation.
2. **Link an existing character first.** In Marinara open an existing **RP** chat, choose **♜ Estate**, select the corresponding resident, then **Link this chat**. This preserves existing Marinara IDs and leaves Chroma references, Handy settings, card and chat history in their original apps. The link is one resident to one chat. Choose a one-to-one RP for the first trial.
3. **Or start fresh.** On Home choose **Estate → resident → Preview new character → Create card & RP chat**. Review the character text. The character and RP chat are new records. Pick your preferred connection, preset, persona and portrait in Marinara. New cards start without the original chat’s learned data. The Estate tab shows initials for custom or replaced portraits. Private photos stay on the originating service. Use **Open roleplay** to return. If no host navigation API is loaded, refresh Marinara and use **Chats → RP**. If creation is interrupted, check Characters and Chats before attempting it again.
4. **Share the scene.** Open **Preview scene for this chat → Apply scene**. Review the chat-specific **Project Devotion** lorebook. Optional **Start auto updates** refreshes this entry as the estate changes while the linked chat is open and visible. It skips streaming when the host reports it and pauses when the estate is stopped. The active tab polls about every 15 seconds. Nothing auto-posts to the transcript. **Clear scene** switches updates off and disables and empties the entry. **Clear scene & unlink chat** also removes the mapping. If the old chat was deleted, **Forget link** on Home removes the shortcut only.
5. **Use the real panels.** Open **Likeness** at the top and check the active character. Check Handy Adaptive’s usual panel at the right while paused. Use the panel’s own STOP for the physical device. The estate clock, the Devotion Stop button and Marinara tracker controls do not stop Handy Adaptive. No Devotion command sends device instructions. Existing Chroma generation, monitoring, provider charges, references and any server worker remain under Chroma’s controls.
6. **Set a photo behind chat.** Add photos through Marinara’s Backgrounds library. In the linked chat choose **Estate → Browse backgrounds**, select one and choose **Use photo**. This saves the chat background. **Reset background** clears the explicit choice. Reopen the chat if the host cannot refresh it immediately. A default RP background may reappear.
7. **Let Marinara change rooms.** Select a background and choose **Pin to Library**, or the resident’s current room. This adds a native chat location pin. The World State agent can match the chat’s tracked place as the story moves. A change in the remote simulation alone does not move the chat. Edit alternate names or remove a pin in Marinara’s chat settings. Existing pins take priority. If time or weather variants are enabled, Marinara selects available matching versions.
8. **Turn on trackers when ready.** Check agent connections and prices first. **Enable World & Character trackers** turns on agents for this chat and preserves its previous selections, which can also run. Review the selection in Marinara. After a turn choose **Read trackers** to draft a memory using location, time, weather and present characters. **Load last reply** instead loads a visible recent assistant message. Edit the text and press **Save to estate**. Nothing returns automatically. Clear or delete a saved note in the resident’s Devotion memory editor.
9. **Enable AI on Unraid separately.** Use [Connect the first model](../INSTALL.md#connect-the-first-model) in Devotion and choose the estate model in Model Lab. For a bounded trial use [Play through](PROTOTYPE-5.md#use-the-estate-model) with a manual clock. For continuous decisions enable automatic choices and choose a nonzero clock rate. Keep separate spending limits for Marinara and Devotion. The bridge never copies provider credentials. Chroma’s image worker and Devotion Studio are separate queues. Leave Devotion’s automatic photos off if Chroma should handle them.

## Recovery and limitations

| Symptom | Check |
| --- | --- |
| Permission denied on `/data` or SQLite fails at startup | [Verify the storage path and container user](HOSTING.md#check-unraid-database-access). An earlier template used a different folder. |
| No tab | Confirm Home is open, Devotion is enabled and the exact imported revision has approval. Reload. The extension adds a tab to 2.5.3’s existing tab strip. It is absent from the built-in address history and package menu. |
| Pairing fails | Compare the origin displayed in Devotion with the actual Marinara address. Check the scheme, hostname, port, certificate, local network permissions and proxy. Replace the key after changing the allowed origin. |
| House seems still | Look for Manual, a stopped session, a bounded run, inactive hours or a stopped service. Manual time does not advance by itself. On a stale update refresh and review before retrying. |
| Previous scene stays in a chat | Reopen the linked chat and clear the scene. If disconnected, disable that chat’s Project Devotion lorebook in Marinara. Previously submitted prompts cannot be withdrawn. |
| Existing Handy or Chroma panel missing | Verify its own installation, extension approval and configuration. Disable only Devotion temporarily and compare after reload. Reconnect a matching Chroma worker separately if needed. |
| Roll back | Clear any unwanted chat scenes first. Revoke the key, disable the Devotion extension, stop only the P6 service and restart P5 with your prior data copy. Keep the P6 copy until recovery is verified. Avoid removing volumes. |

## Implementation references

The [2.5.3 Home browser](https://github.com/Pasta-Devs/Marinara-Engine/blob/v2.5.3/packages/client/src/components/chat/HomeBrowserHub.tsx) provides the host tab list. The [personal extension contract](https://github.com/Pasta-Devs/Marinara-Engine/blob/v2.5.3/docs/development/personal-extensions.md) and [browser policy](https://github.com/Pasta-Devs/Marinara-Engine/blob/v2.5.3/packages/server/src/middleware/security-headers.ts) informed the in-page view and direct API. See [background metadata](https://github.com/Pasta-Devs/Marinara-Engine/blob/v2.5.3/packages/client/src/lib/backgrounds.ts), [location pins](https://github.com/Pasta-Devs/Marinara-Engine/blob/v2.5.3/packages/client/src/hooks/use-location-background-pins.ts) and [tracker panel](https://github.com/Pasta-Devs/Marinara-Engine/blob/v2.5.3/packages/client/src/features/tracker-panel/hooks/use-tracker-panel-model.ts) before adapting to another version. See [test scope](TESTING.md#prototype-6) for what has actually run.
