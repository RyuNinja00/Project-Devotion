# Project Devotion 3.0 · Prototype 4

Blackthorn House has a new decision diary. At a free hour, a resident can choose what to do, whom to involve and what she hopes to try next. A model can also write an exercise for you to review, leave a personal note or develop an idea over several visits. The clock carries out the choice in the saved estate.

## Try one evening

1. Start with **Observer** view and the manual clock. In **Vault**, save a checkpoint. Open **Residents → Elena → Memory** and pin “I want to learn to wait for the second chime before greeting a guest.” Use a fictional detail you are comfortable sharing with your model.
2. Open **House life → Decisions**. Pick Elena, then **Inspect context**. This preview runs on the estate server without contacting the model. Look for the pinned memory, practice focus and available actions. **Make a choice** tests the local version immediately.
3. For an AI turn, open **Model Lab → Connections**. Save your provider key or local server address and loaded model ID. Under **Estate decisions and background dialogue**, choose a model and select **Apply routes**. If your existing chat connection works, you can use **Same as conversations**. No Marinara extension update is needed.
4. In **House life → Set up AI**, choose **AI · estate model**. For a first test select Elena and Vivian, with a limit of four. Turn off automatic decisions, private conversation history and the extra dialogue call. Confirm what the provider receives and save. Keep the clock manual for this first test.
5. In **Decisions**, inspect Elena’s new context and click **Ask the model**. Wait for **AI · Planned** before advancing time. If the result says **Fallback**, read the notice on the card. You can **Call off** a plan or **Advance to turn**. When it completes, open **Read event** and give **More** or **Less** feedback. Select the same rating again to clear it.
6. Look in **House life → Overview** for requests. A proposed lesson has a specific skill and exercise. Use **Edit first** to change the instructions, practice time or mentor. **Assign lesson** accepts the one-hour proposal directly. Revise it in the Academy if needed. Approval records your instruction, the latest correction and your final feedback. Inspect the next decision to see what carries over.
7. Open **House life → Projects** to see any ongoing work. A resident can choose to begin, continue and finish a project on three separate turns. She can work on other things between steps. The third entry presents a written result. **Discuss** prepares a private message for you to send. It preserves an existing draft.

The resident may choose a completely different action. For a controlled comparison, give the same resident different instructions in two copies of the checkpoint. Compare the context, actual choices, credits and relationships over several turns. Restoring a checkpoint turns off automatic generation and AI decisions, so reselect the model mode before comparing AI runs.

## What can change

| Choice | Effect in the estate |
| --- | --- |
| Practice | She rehearses a specific core, focused or recently taught skill. Credit accumulates up to three and applies when you approve a lesson. |
| Request a review | She offers to demonstrate a rehearsed skill using a level-appropriate exercise. |
| Propose her own lesson | The model drafts a new exercise in an available discipline, with a private request. You decide whether to assign it. |
| Seek company | She can invite you to the library, garden, music room or orangery through the writing desk and private messages. |
| Rehearse with a peer | She chooses a partner. The model can select an eligible skill for both residents. Otherwise each uses her usual practice preferences. |
| Play a duet, compete, confide or make amends | A specific bond changes. Challenges keep a score. A confidence needs trust and reconciliation needs existing tension. |
| Reflect | A private journal entry and a future aim become part of her next decision context. |
| Personal project | The model chooses the room, title and work. The latest project stays on the resident’s page under Projects until she starts a new one, at least a day after finishing. |

**More** and **Less** apply to the initiating resident and the action type. A vote for more rehearsals does not lock her to one partner. The local chooser adjusts its ranking. The model receives the balance and recent choices as guidance. The diary shows cue labels cited by the model, which cannot prove how strongly any particular fact influenced its output.

## Running while away

Turn on **Choose automatically as the clock advances** in decision settings. Under **House life → Manual clock**, choose a speed and **Apply routine**. Leave the server running. At 24×, one estate hour takes two and a half real minutes. Try 6× if your local model often needs longer. The browser can close.

- Every estate hour, the server handles schedules, lessons, appointments, any due decisions and incidental activity. A held visit or a formal assignment takes precedence. An unavailable participant can delay a turn. After a six-hour grace period, a blocked turn can be marked missed on the next waking check.
- During waking hours the server gives priority to eligible residents who have waited longest, with encouragement and initiative as tie breakers. Only selected residents enter AI decisions as initiators or potential partners. Everyday estate routines still run for the full cast. If you select just one person, only individual AI choices are available.
- An automatic advance can queue at most one new AI decision, at the end of the advance, when the generation queue is free. A large time jump simulates the intervening hours locally. It cannot recreate a sequence of AI calls retroactively. A plan is due the next waking hour, between 7 AM and 10 PM.
- **Local** uses a weighted simulation with skill gaps, ambition, initiative, relationships, relevant words in memories and goals, standing instructions and ratings. It is the default. It works without a provider. To run a local language model such as Glimmer, select **AI** and choose the local server in Model Lab.
- The default allowance is four attempts per estate day, adjustable from one through sixteen. AI and Local have separate counters. Manual and automatic choices share their mode’s allowance. Starting an attempt consumes a slot, including attempts cancelled or answered incorrectly. Switching modes does not replenish slots. The allowance renews at estate midnight.
- Each AI attempt uses up to one decision request. Optional two-person writing adds at most one more call when a partner is chosen. Four attempts can therefore mean up to eight decision-related calls in one estate day. At 24× that day takes one real hour. Chat, auditions, background encounter writing and photographs have separate controls and costs. The limit is per simulated day in the current save, not a billing limit.

## What the model sees

The decision prompt includes the resident’s profile, voice, limits, mood, drives, current skills, training descriptions and rehearsal credits. It includes excerpts from up to five related pinned memories, three household preferences, four approved lessons with feedback, three recent journal entries, three earlier decisions, recent requests, earned privileges, style feedback and current project. Potential partners contribute names, roles and bond information. Selection uses relevance and recency. Private conversation excerpts are optional and limited to the latest four messages.

A separate two-person writing request uses public character fields, limits, the activity, location and relationship stage. It omits the original decision prompt and private journal. Keep secrets out of public character descriptions. A character’s private conversation can recall her project and recent choices. In scripted chat, try “What did you choose?”, “What are your plans?” and “Tell me about your project.”

**Immersive** hides the decision diary, prompt preview and project entries. Switch to **Observer** to inspect them. The current view controls storytelling for one owner. It does not change provider permissions. The estate retains the latest 64 decisions plus any still pending. Personality resets cancel a resident’s upcoming turns and preserve completed work. Progress and full resets clear her decisions, project and guidance. As with previous versions, other residents can retain their own memories and earlier copies can remain in the Chronicle or Vault.

## Failure handling

- The server creates a finite set of available actions. Only an allowed selection can be scheduled. It validates references, field lengths and lesson skills. A failed call or invalid response produces a labeled local fallback if the context is still current. A failed secondary writer leaves the AI choice intact and uses local dialogue. There are no automatic retries or switches to another provider.
- If time advances or relevant context changes before a response arrives, the server discards it. Changes to the profile, pinned memories, rules or training can cancel a plan before it runs. A server restart cancels outstanding decision requests to avoid reissuing them. Completed and already planned choices persist.
- Changing the estate endpoint or model switches AI decisions back to Local on demand. **Stop** pauses time and cancels pending decisions. Requests already received by a provider may still incur costs.
- AI text has no access to administrative actions, device control, image dispatch, grades or privileges. You decide when to accept a request or approve an assignment. Generated writing can still contradict the estate. Use the recorded event and skill changes as the source of truth. Learning updates saved context and preferences. No model weights are trained.

## Review of Prototype 3

| Finding | Evidence and change |
| --- | --- |
| Private memories rarely influenced autonomous activity | In two ten-day runs with seed 19, changing Jade’s traits, personal goal and pinned memory left her practice record and the household bonds identical. The new comparison changes both. Her Composure choice cites a pinned memory. This comparison exercises the local chooser. |
| The model could write a conversation after the simulation had already chosen the event | Prototype 4 gives the estate model a decision before the event and records whether it happened. The model can write a new exercise or personal project. Routine movements, outcomes and availability are still simulated locally. |
| A mentor could leave a reserved visit to coach a student | The simulation now respects holds and replies in progress. It records actual attendance before adding the coaching bonus. An explicit new assignment releases an older room reservation for the student. |
| A private brief could appear in the Immersive feed | A witnessed ready-for-review event in the practice room included the assignment text. The event is now private. The owner still sees the assignment in the Academy and personal conversation. |
| Residents could invite someone who was already busy | Request creation and acceptance recheck participant availability. A resident cannot open a second overlapping request. |
| Earlier corrections could disappear from the standing instruction | Final approval previously replaced the feedback field. The most recent nonempty revision now travels with the approved rule, separately from the final note. |

## Upgrade

Back up the Prototype 3 database and stop the old server. Extract Prototype 4 alongside it and copy the old data folder to the new installation, or use a separate copy of the Docker volume. Start one server on the copy. Existing chat, photo and automation settings are retained. The new AI decision feature starts in Local mode. A partially practiced legacy mentored assignment is credited as having received coaching because the previous format lacked an attendance field. Keep the original database for rollback. See [testing and known limits](TESTING.md) and [the workshop guide](HOUSE-LIFE.md).
