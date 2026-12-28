# Using Project Devotion

[Home](../README.md) · [Install or update](../INSTALL.md) · [Marinara and Unraid](PROTOTYPE-6.md) · [Prototype 5](PROTOTYPE-5.md) · [AI decisions](PROTOTYPE-4.md) · [Residents](HOUSE-LIFE.md) · [Models and Studio](MODELS.md)

In **Marinara → Home → Estate**, select a resident or answer an invitation. Open a roleplay chat and click **♜ Estate** for scene updates, tracker memories and room photos. Use **Admin ↗** for the estate tools described below.

On a computer, use the left sidebar. On a phone, open **More** or the menu at the top. The clock shows **estate time**. It can advance even when you are away if you have selected a speed and left the server running.

## First evening

You can do this entire exercise without a model, a GPU or a connected device. The screenshots use an isolated example estate. Your house may choose different residents and activities.

1. **Save your starting point.** Open **Vault**. If you have not already done so, name a checkpoint **Arrival** and select **Save checkpoint**. A checkpoint lets you revisit a decision or try another direction.
2. **Give a lesson.** Open **Academy → New lesson**. Set the student to **Elena**, the discipline to **Service** and the mentor to **Vivian**. Enter “Serve tea. Wait for two taps before pouring.” Choose two estate hours and press **Assign lesson**. Look under **Active assignments**.
3. **Let time pass.** Select **Advance → +2 h**. Starting at 6 PM should put you at 8 PM. Click Elena’s **Ready** assignment. If it is still in progress, check the clock and any later visit you arranged. Lessons run between 7 AM and 10 PM.
4. **Review the demonstration.** Enter “Keep the pause before you pour.” Optionally grant “Choose the next tea service.” Choose **Approve lesson**. To ask for another attempt, press **Practice again** and advance through the practice time once more.

![The lesson review dialog with feedback and an optional privilege](images/lesson.jpg)

5. **Check what changed.** Open **Residents → Elena → Overview**. Find the instruction and any privilege you granted. **Skills** shows her new level. In **Messages → Elena**, try “What do you remember?” The scripted chat handles selected questions. Open-ended roleplay requires a conversation model.
6. **See what happened elsewhere.** Open **House life → Decisions**. Select a finished entry and press **Read event**. Press **More** to encourage that action or **Less** to discourage it. Click the same choice again to clear it.
7. **Give the house a day.** Open **House life → Overview → Advance → +24 h**. Check **For your attention**, **Their calendar** and **Around the house**. Use **Bonds** to see who spent time together.

![House life after a day away, including the writing desk and pending plans](images/house-life.jpg)

## Let a resident choose

Use **House life → Decisions** or **Residents → Overview → Decision diary**. If private entries are hidden, open **Settings**, select **Observer** and save the house rules.

1. In **Plan a turn**, choose an available resident. Select **Inspect context**. The preview shows personal details and choices available at this moment. It does not send a provider request.
2. In **Local** mode, click **Make a choice**. For AI decisions, [configure a model](../INSTALL.md#connect-the-first-model) and click **Ask the model**. Wait for the result before you advance. Choose two or more residents in AI settings for partner actions.
3. Read the plan and **Next aim**. Use **Call off** to cancel or **Advance to turn** to see the outcome. A prior commitment can delay it. If it involves another resident, inspect **Bonds**. If it is practice, check the rehearsal credit under **House life**.
4. Look for the next private invitation in **Overview**. **Meet her** opens a conversation. **Join them** opens a shared room. **Edit first** lets you change a proposed exercise, duration or mentor. **Assign lesson** accepts the one-hour exercise. **Later** defers the request by six estate hours. **Encourage** favors her next practice. **Decline** closes the invitation.
5. Visit **Projects** occasionally. Residents using the AI model may begin an idea, return to it, then present a result over three separate turns. **Discuss** drafts a message. Review it before sending.

![The decision diary showing one completed local turn and the next available choices](images/decisions.jpg)

| What the diary says | Meaning |
| --- | --- |
| Local | The built-in chooser ranked actions using drives, skills, relationships, words in memories and goals, and your feedback. |
| AI | Your estate language model selected an action. Labels name the cues it cited. |
| Fallback | The model was unavailable or returned an invalid choice. A local choice took its place. Read the notice. |
| Planned | Scheduled for a waking hour. Effects are pending. |
| Done | The clock applied the action. Follow **Read event** while the event is still in the Chronicle. |
| Cancelled or Missed | A rule, profile, assignment or other commitment changed, or someone called off the plan. A new turn can be requested when the resident is free. |

**Make this automatic.** In **House life → AI settings**, enable **Choose automatically as the clock advances**, set the daily allowance and save. Then use **Manual clock → 6× → Apply routine**. At this speed, an estate hour takes ten real minutes. Close the browser and keep the server running. Use **Mark caught up** to clear the summary counters on your return. It preserves invitations and history.

An hourly clock gives the model more chances to act than one large time jump. A single advance can queue at most one new AI choice. Automatic decisions, public dialogue, photos and chat have separate settings. See [what goes to the model](PROTOTYPE-4.md#what-the-model-sees).

## Follow a conversation between residents

In **House life → Invitations**, pick a free resident and click **Consider an invitation**. Play the turn to deliver her note, then let the recipient decide. A counteroffer goes back to the first writer. **Advance to meeting** takes you to a booked plan. Look for a result, a change in **Bonds** or a request to talk in the garden. **Ask [name]** prepares a private draft for you to edit and send.

On an existing AI save, turn on **Let residents invite each other and decide their own replies** in **AI settings** and select at least two residents. Changing decision settings calls off pending choices and open invitations. Local decisions also support invitations.

For several AI choices in one session, select **Play through** in House life while the clock is manual. Try 12 hours and a cap of three attempts. Read the displayed request limit before starting. You can close the browser and keep the server running, or press **End run** to stop further attempts. Review the [walkthrough and privacy notes](PROTOTYPE-5.md).

## Create, edit or reset a resident

1. Select **Residents → Add resident**. Choose a starting point and **Draft character**, fill the fields yourself, or expand **Import a character card** to read a JSON card. **Draft from an idea** appears in the creator and on the Residents/Drafts screen when a conversation model is active.
2. Give her a distinct voice and goal. For example, enter “Answers with a question when nervous” under **How she speaks** and “Lead a formal reception without a prompt” under **Personal ambition**. Choose an adult age from 21 through 99 and a unique name.
3. Set the four drives. For an independent student, raise **Independent practice** and reduce **Asking for attention**. Set **Practice focus** to a particular skill, or let her revisit lessons and weaker skills. Review interests and hard limits. Romance between residents requires both profiles to opt in.
4. Optionally select and review a starting portrait, confirm permission, then press **Move in**. The selected image becomes the first ♥ primary when the resident is created. Or check **Open portrait setup after moving in** to import or explicitly request an image afterward. **Save draft** keeps the written design out of play (no image is stored in drafts). Reopen it from **Drafts**. **Move in** creates the resident. If AI decisions are already enabled, add her to the selected residents in **AI settings**.
5. To change an existing character, choose her portrait, **Edit profile** and **Save profile**. To create a different resident from this one, use **Copy to draft**, choose a different name and save it. **Export card** saves a design separately from personal history and photographs.
6. Open **Reset** for the intended person. Choose **Restore personality only** to keep progress, **Reset progress** to keep the current design, or the combined reset. You can also save the current design and skills as the new starting point. A safety checkpoint covers the whole estate. [Check what each mode resets](HOUSE-LIFE.md#reset-without-losing-the-house).

## Shape conversations and memories

| Goal | Do this |
| --- | --- |
| Tell one resident something important | **Residents → her name → Memory → Personal memories → Remember**. You can also use **Remember** on a private message. |
| Set a preference for the household | Use **House preferences** under **Memory** or **Settings**. Avoid putting private details here. |
| Guide a reply style | In a private conversation, choose **Feedback** on a reply, pick the aspect and direction, and add an example. Review it under **Memory → Style feedback**. |
| Change a scene’s tone | In **Messages**, open **Scene** for the current conversation. Set the voice, length and premise. Type a draft and choose **Inspect prompt** to see the context before sending. |
| Talk to more than one resident | Use **Rooms**, select a shared room, choose a resident and press **Invite here**. Repeat if needed. Choose **Join conversation → Speakers**. Everyone present can hear the room, even if they do not reply. |
| Change or remove an instruction | Review **Residents → Overview → Standing instructions**. Remove the old rule and assign a revised exercise. Removing a rule does not erase earlier messages or backups. |

Leave secrets out of public roles and personality fields. A selected provider may receive personal context for a private conversation or decision. **Immersive**, **Observer** and **Administrator** are storytelling views of one owner’s save.

## Run rituals and develop relationships

- **Rituals** changes with the time of day. Choose the petitioner and second resident, then gather them for a shared conversation, defer, or expand **Give a private lesson instead**. Try the evening invitation **The velvet wager** from a fresh estate.
- **Bonds → Arrange an encounter** lets you select two residents and a room. Click **Gather and observe**. If **Your direction** appears, choose **Collaborate**, **Compete** or **Privacy**. Advance 12 estate hours and check **Chronicle → Outcome**. Some meetings remain private.
- For a new discipline, open **Academy → Browse disciplines → Preview exercises** or **Create skill**. Define the three levels, then choose **Add to Academy**. Click the discipline under **Personal training** to prepare an exercise for the selected resident. A custom skill can also be her practice focus.
- Independent work earns up to three rehearsal credits per skill. Approval applies eligible credit. A mentor must be more skilled and attend to earn the coaching bonus. **Practice again** keeps rehearsal credit for later. Approved lessons raise standing and can grant a named privilege.

## Studio, wardrobe and likeness

1. Open **Studio** and select the resident first. Choose **Import photo** for an authorized solo portrait or use a bundled portrait. Open a solo image in **Gallery** and choose **Set primary**. **Add angle** adds another view.
2. Open **Wardrobe → Outfit**. Name it, describe it, optionally attach an outfit photo and press **Save & wear**.
3. In **Camera**, select a composition, location and optional second person. A two-person shot needs a primary photo for both and support for two references. Use **Preview prompt** to inspect the text and thumbnails with image generation off.
4. To create an image, [configure your image engine](MODELS.md#studio-and-provider-decisions), return to **Camera** and press **Generate photograph**. Check **Queue** for the result. Rate the likeness in the gallery and describe a feature to preserve or correct. **Try a new face** is a one-off composition. Review it before changing the primary.

## Other connections

- **Model Lab** lets you try a scripted blind demo without an account. For a live audition, save connections, select a suite and check the request count before starting. The audition does not switch your estate route. [Comparison and routing](PROTOTYPE.md#compare-providers-and-choose-routes)
- **Marinara** issues and revokes pairing keys for the [Estate tab](PROTOTYPE-6.md). Only the older two-tab workflow uses the legacy message exchange.
- **Handy Adaptive in Marinara** owns hardware in hybrid mode. Use its STOP control directly.
- **Standalone Handy** supports offline previews and script export. Choose the resident and pattern, then **Build pass → Preview**. Optional imports are temporary in that tab. Live operation requires its own manual check and start. Read [device setup, testing and recovery](HANDY.md) before connecting hardware.

## Pause, save and come back

**Stop** pauses the estate, switches the clock to manual and cancels pending local work. It only requests a device stop for Devotion’s standalone controller. In Devotion chat, sending just **red**, **stop** or **safeword** also pauses the estate. An already dispatched provider request can still incur a charge. Cancelling a background job in Queue stops further local polling once the current network request returns; it does not stop a provider’s shared queue. A pending reply may have to wait for the current request to return. Check the provider separately before manually retrying interrupted work. For any unconfirmed hardware stop, check the device directly. **Resume** does not restart a live pass. Select a clock speed again if needed.

Changes save automatically. **Vault** makes optional checkpoints. Restoring one rolls back the entire estate and makes a safety copy. Keep a free slot out of 24. On restore the clock is manual and AI decisions need re-enabling. For a private backup outside the app, see [backup and recovery](HOSTING.md#backups).
