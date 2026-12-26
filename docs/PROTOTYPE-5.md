# Prototype 5 · Invitations and a living estate

[Install the development build](../INSTALL.md) · [App guide](USER-GUIDE.md) · [Decision diary and projects](PROTOTYPE-4.md) · [Test notes](TESTING.md)

In Blackthorn House, Elena can invite Vivian to practice. Vivian can agree, propose a match instead, decline or spend her turn on something else. Elena then has a chance to answer a counteroffer. Only an agreement puts a meeting on the calendar. If they keep it, the actual outcome becomes part of both their stories. Either can come to you afterward to discuss it.

![Elena and Vivian negotiate a duet and a match on the Invitations page](images/invitations.png)

*Example from a disposable estate. The browser test supplies the lines in this screenshot to exercise the interface. A real model makes its own choices.*

## Try the first exchange without a provider

1. Start a fresh estate in **Observer** view. Leave the clock on **Manual** and the decision mode on **Local**. Open **House life → Invitations**.
2. Select a free resident such as Elena and click **Consider an invitation**. She chooses a partner and an activity, or she can take a quiet hour. This spends one turn. The card shows when the choice will take effect.
3. Click **Advance to turn** to deliver the note. The recipient needs a free decision turn. Click **Let [name] decide**, then **Advance to turn** again. A counteroffer switches the next turn back to the original writer. In automatic mode the scheduler gives a new reply priority once.
4. For a **Booked** plan, click **Advance to meeting**. Their appointment can move if a visit, assignment or reply takes priority. An unanswered note expires after 36 estate hours. A counteroffer gets its own 36 hours. A booked meeting has a six-hour grace period measured from the scheduled time, including overnight.
5. Afterward, use **Read meeting** for the scene and **Bonds** for the relationship. **Ask [name]** prepares a private message. It preserves an existing draft. Use **House life → Overview** to see whether either resident has requested your attention. You still decide which lessons to assign and approve.

If no one is free, check the estate clock, pending decisions, active visits and outstanding lesson reviews. Check that social activity is on in the clock settings. A resident needs sociability above zero to take part. Turn off automatic decisions while stepping through the first test if you prefer to choose every turn yourself.

## Use the estate model

1. [Connect your model](../INSTALL.md#connect-the-first-model). In **House life → Set up AI** or **AI settings**, choose **AI · estate model**, select at least two residents and enable **Let residents invite each other and decide their own replies**. Existing Prototype 4 AI estates start with invitations off. Local estates start with them on.
2. Try four attempts per day. Leave the two optional checkboxes for private messages and extra meeting dialogue off initially. Review what goes to the model, confirm, and save.
3. **Decisions → Inspect context** shows the regular decision prompt without making a call. Check the earlier aim, approved skills, corrections, goals and relationship history. On **Invitations**, click **Inspect context** by the writer or next to a reply to inspect the narrower social prompt. Its menu includes invitations and reflection. A regular AI turn can also choose practice, player requests, a personal project or another available action.
4. Choose a way to let time pass. For an initial trial, use **Play through** with 12 hours and a cap of 3 attempts. Afterward, review **Decisions**, **Invitations** and the writing desk. A run can contain several solo choices, an unresolved plan, or a completed exchange. Results depend on the selected residents, their obligations and the writer.

| Control | When to use it | Model activity |
| --- | --- | --- |
| **Advance** | Jump ahead quickly | Simulates intervening hours locally. Can queue one new automatic decision at the end. |
| **Play through** | Give the residents several consecutive AI turns now | Manual clock only. Choose 1–24 hours and 1–6 attempts, then confirm. Operates even with automatic choices off. No automatic photos or separate ambient AI dialogue during this run. |
| **Manual clock → 6×** and **Choose automatically as the clock advances** | Let life continue while you are away | One estate hour every ten real minutes. The scheduler spaces attempts across waking hours. Keep the server running. |

### Cost and interruption

Every AI attempt counts against the daily allowance, including cancellations and malformed replies. The daily allowance renews at estate midnight. The separate **Play through** cap applies across the entire run, even across midnight. A three-attempt run uses at most three decision requests with extra dialogue off, or at most six requests with it enabled. Initiating and countering an invitation each use a single request. With dialogue on, accepting a meeting can use a second request for the two lines spoken there. Chat and manually requested generation have separate costs.

A run is processed by the server and survives closing the tab. The remaining hours run locally when the cap is exhausted. **End run** stops further turns and cancels any pending decision for that run. Completed actions remain in the estate. A failed primary call leaves a labeled local fallback for review and ends the run. A failed optional dialogue call keeps the AI choice with local dialogue. Restarting the server ends any unfinished run. **Stop** also pauses the estate and calls off pending choices and open invitations. Changes to decision settings cancel open invitations. Already submitted provider requests can still be billed.

The automatic clock waits up to 180 real seconds from when a decision enters the queue. It then catches up from its original time. Manually advancing while the model is still writing can invalidate that answer. For a slow model, use the manual clock and wait for the planned turn.

### What carries forward

- Each deciding resident gets her own profile, pinned memories, goals, journal, feedback, training and recent choices. A partner's private prompt is never copied into hers. See the [full decision context](PROTOTYPE-4.md#what-the-model-sees).
- A recipient sees the shared invitation messages. The model writes each note from the sender's private context, so it may include personal details. Keep secrets out of roleplay data. Optional meeting writing receives the two public profiles, house limits, bond stage, activity, room, skill and earlier shared notes. The controls for private chat excerpts and extra dialogue remain separate.
- The decision prompt can include up to three recent invitation summaries. The active plan takes priority. A completed meeting updates earlier diary outcomes for both participants. A private chat can recall the result. Shared chat receives no invitation history field. **Immersive** hides the thread list, decisions, projects and prompt inspector.
- A joint rehearsal earns normal practice credit, capped at three per skill. A match records its actual winner. A confidence requires sufficient trust and a peace walk requires existing tension. A refusal gives the pair a day before another invitation. Routines and incidental encounters continue around their commitments.
- For up to 24 estate hours after a kept meeting, a resident may invite you to the garden for advice. This uses the existing writing desk, daily request count and personal cooldown. A resident who already has an open request may be unable to send one. Set the request cadence to **Off** to silence player requests while preserving resident invitations.
- The estate keeps 40 recent threads plus any older active ones. A progress or full reset clears that resident's threads. Older events and other residents' memories can remain. Learning here means saved experience and retrieved context. Model weights stay unchanged.

## Prototype 4 review

The unchanged baseline passed all 129 existing backend tests. Targeted scenarios exposed timing and memory issues outside that coverage.

| Finding | Prototype 5 behavior |
| --- | --- |
| A scheduled duet and a request could occupy the same writer in the same hour. | Prior commitments reserve the hour. The desk chooses a free writer before allocating incidental encounters and practice. |
| A blocked 10 PM choice could execute at 7 AM despite a six-hour grace period. | The clock checks expiry before applying a newly available action. |
| A staged confidence could proceed after the bond lost the required trust. | Relationship conditions are rechecked at execution and during pending invitations. |
| A long diary entry could hide the next aim and rating from later decisions. | The diary excerpt has its own budget. The aim, rating and actual outcome stay available. |
| A slow request crossing an automatic clock boundary could lose its entire turn. | A bounded wait preserves the clock anchor and still discards a stale response after changes. |
| A partner accepted a paired decision without a separate choice. | Invitations give the other resident her own decision. Turn invitations off for the earlier immediate paired choices. |
| Skipping a day gave the estate model only one chance to act. | **Play through** schedules successive turns with explicit time and request limits. |

The model selects from available actions. The simulation controls the clock, eligibility, relationship changes, grades and outcomes. Scripted routines and local dialogue remain available when no model is connected. No autonomous feature can start a device.
