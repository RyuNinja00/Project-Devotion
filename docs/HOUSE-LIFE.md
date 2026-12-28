# Project Devotion 3.0 · House life and character workshop

Read [the Prototype 4 guide](PROTOTYPE-4.md) for AI decisions, original lesson proposals, personal projects and model access. This page covers the daily routine and character tools.

## First evening

1. Open **House life → Advance → +2 h** from a fresh estate. At 8 PM, look for the first request. Choose **Meet her**, **Join them** or **Assign lesson** according to the request. You can also reply with encouragement, defer it for six estate hours, decline it or open a private message.
2. Advance another 24 hours. Read **Their calendar** and **Around the house**. Open an exchange to see who spoke. Select **Bonds** to see who has been keeping company, competing or making up. In a private message, try “How do you feel about Jade?”, “What are you planning?” or “What have you been practicing?”. For the first question, pick someone other than Jade.
3. Choose a skill in **Independent practice**. Set a lesson and let it finish. Check the rehearsal bonus before you approve. See the result under **Residents → Skills**.
4. For live play, open **House life → Manual clock**, choose a speed and select **Apply routine**. Try 24× for testing. At this speed an estate hour takes two and a half real minutes. Leave the Python server or Docker container running. You may close every browser tab.
5. Come back to **House life**. **Mark caught up** restarts the counters while keeping open requests and history. A small badge in the menu shows the number waiting. Requests are delivered inside Devotion. No lock-screen, email or external notifications are sent.

The clock starts in manual mode on a fresh estate. You can also choose real time, 6× or 60×. After a server shutdown the first clock update catches up at most 48 estate hours. Excess time is dropped. The **Stop** control sets the clock to manual and cancels local jobs. Resume and reselect a speed if you want it to run again.

## Daily life

The simulation runs locally in whole hours. Residents move according to their routines. Between 7 AM and 10 PM they can visit one another, practice independently and keep promises. A meeting can lead to a rehearsal, duet, wager, shared confidence or a walk to settle a disagreement. They can postpone plans while they are busy. A plan still blocked after a day can lapse. Deliberate invitations, teaching and formal practice take precedence over spontaneous meetings.

- **Bonds** shows the latest encounters and running wager scores. Daily visits matter less once a pair is close. Disagreements can still hurt, and time apart cools feelings. Romantic developments require both residents to opt in.
- **Independent practice** gives one credit per rehearsal, capped at three per skill. Approval of a lesson applies the saved bonus once, up to the skill ceiling of 100. A revision retains the credits. Practice alone never awards a rank or privilege. Choose a favorite skill in **Edit profile**, or let the resident revisit approved lessons and weaker core skills. For a custom discipline, select it as her focus or approve a lesson in that skill.
- **Requests** offers up to one, two or four opportunities per estate day on Quiet, Normal or Eager. Off suppresses future requests. The sender must be available, have a nonzero initiative score and have no unresolved invitation of her own. Most requests expire after 48 estate hours. Deferred requests remain accessible in the archive and return after six hours. **Encourage** increases trust and gives priority to her next solo rehearsal. **Message** opens the conversation and leaves the choice open.
- **Meet her** opens a private conversation. **Join them** takes you to the shared room and starts a short exchange. Check the audience before you speak. **Assign lesson** creates a one-hour practice assignment. You decide whether to approve it.
- **Observer** shows private encounters and plans. **Immersive** hides the private calendar, journals and unseen events. Your messages and training records stay available.

The writing desk retains the 48 latest invitations, each bond retains four recent encounters, each journal retains 40 entries and the Chronicle retains 300 events. Summary counts can exceed the visible history. Turning off social visits clears upcoming autonomous meetings. Turning off independent practice cancels pending peer rehearsals and keeps existing credits.

## Build a resident

Go to **Residents → Add resident**. Fill the form yourself or choose from six starting points and press **Draft character**. If a conversation model is configured, the same form also offers **Draft from an idea** as a separate AI-assisted starting point. Review the written draft before moving in. The local drafter combines a personality with a background, appearance, routine and starting skills. **Reroll personality** leaves name, age, appearance, outfit and skill values in place. **Reroll appearance** changes only the physical description and arrival outfit. Review the result before saving.

| Setting | What changes |
| --- | --- |
| Seeking company | Propensity to visit others or take part in spontaneous meetings |
| Independent practice | Propensity to rehearse on her own |
| Asking for attention | Relative likelihood of sending the next request |
| Competitive streak | How often a pair leans toward a wager, and how a clash of temperaments plays out |
| How she speaks | Voice guidance for the selected dialogue model, including shared conversations |
| Opening line when asking for attention | A personal phrase she can use in private invitations |
| Practice focus | The skill she chooses to rehearse |

A zero value turns off that drive. A partner may still propose a challenge. Personality writing guides AI dialogue. The local simulation uses the drives, goals, skill history, relationships and a collection of authored scenes. A specific sentence in the personality field does not create a new simulation rule.

**Save draft** needs a name. You can finish the rest later in **Residents → Drafts**. The shelf holds 32 drafts. **Move in** adds a fictional adult aged 21–99 to the household, which holds up to 16. Choose a unique name. A saved draft stays available for reuse. **Copy to draft** starts a new form with the selected resident’s design and skill values. It leaves out photos, chat history, memories, privileges and relationships. Save the draft explicitly if you want to return to it.

Once a conversation model is configured, **Residents → Draft from an idea** sends the written idea and generic character instructions to that model. A valid result goes into **Drafts**, ready to edit. The model receives no resident files, private conversation or gallery for this operation. It cannot grant itself romance permissions or add a resident. A malformed result leaves the cast unchanged. Review failed jobs in the generation queue. The selected provider may charge for an attempt.

**Import a character card** accepts selected JSON fields. A Devotion export includes personality, appearance, interests, limits, current outfit, voice, drives and built-in skill levels. Custom skill names and levels, photos and message histories stay separate. Check all imported fields. Use the optional starting portrait area in the creator, or Studio, to add an appropriate portrait.

## Choose the starting portrait

The create/editable-draft form has an optional **Starting identity portrait**
section. Select a solo PNG, JPEG or WebP up to 8 MB. The local thumbnail
lets you check which file you selected. Confirm the image depicts a fictional
adult aged 21 or older and is authorized for your use. Press **Move in** to
commit the new resident and the uploaded image together. The selected
portrait becomes the first ♥ primary; an invalid portrait prevents creation
rather than leaving a partial resident. Existing residents cannot use the
new-resident upload to change their primary.

If you prefer an AI-generated first appearance, select **Open portrait setup
after moving in** and leave the file empty. Move in, then explicitly choose
a photograph in the Studio camera using the configured image engine. No
image request is queued simply by creating a resident or opening Studio.
Review the resulting solo portrait in Gallery and use **Set primary** to
replace the anchor; the first successful solo image can initialize an empty
identity. Other images do not replace a primary automatically.

**Save draft** remains written-only. If a portrait was selected, the form
asks before leaving it behind; the file is uploaded only on move-in. The
draft remains reusable without copying photos, private history, or media.
If no image engine is configured you can still use manual editing and
portrait import.

## Reset without losing the house

Open **Residents → Reset** on the intended profile. Inspect the starting point and confirm the mode. Each change creates an automatic whole-estate checkpoint in **Vault** and stops device playback. Wait for jobs to finish first. Keep two of the 24 checkpoint slots available if you want to restore immediately afterward, since a restore also creates a safety copy.

| Mode | Effect |
| --- | --- |
| Restore personality only | Restores role, routine, personality, voice, goals, greeting, interests, focus and drives. Clears style feedback. Leaves progress and conversations in place. |
| Reset progress | Keeps the current design. Restores starting skills and clears personal lessons, privileges, practice credits, memories, notes, private messages, scene settings, journal, style feedback, requests and bonds. Clears her decision history, project and action ratings. Resets trust, mood, training pace and room. |
| Restore personality and reset progress | Combines both changes. |
| Set current personality and skills as starting point | Replaces the reference used by later resets. Keeps current progress. |

Every option preserves identity, age, appearance, gallery, wardrobe, hard limits and romance settings. Starter personalities and skills are based on the original cast. A new resident starts from her move-in profile. For custom residents already in a Prototype 2 save, the first upgraded copy becomes their starting point.

Resetting progress releases any active students from that resident’s mentorship. Their lessons survive. Affected pair plans, incoming requests and ritual records are retired. Other residents keep their personal memories. Shared chat and Chronicle history remain in the archive. A reset resident no longer receives her earlier room messages as chat context. Restoring a checkpoint rolls back the entire estate, including drafts and anyone else’s changes since that save.

## Costs and device behavior

House life and the local drafter need no model or account. Check **House life → AI settings** for automatic decisions. Existing opt-in public encounter dialogue and automatic photos can run when the clock advances, including catch-up after a restart. Check these options in **Settings** before using high speeds with a connected provider. An imported estate retains prior automation settings. The local simulation never starts the Handy. Direct control has its own manual check and start procedure.
