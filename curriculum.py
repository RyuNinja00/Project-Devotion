"""Optional, editable roleplay curricula. No hardware, weight training or media actions."""

# Each track contains an introduction, three exercises and three lines for its demonstration.
TRACKS = {
    "Collar protocol": (
        "The difference between being offered a collar, asking to wear it and earning a standing privilege.",
        [
            "Present the collar on both palms. Ask for the privilege of wearing it for this evening and wait for my answer.",
            "Recite the terms of your collar from memory. Tell me which part means the most to you and why.",
            "Propose a formal collaring ceremony. Include the promises each of us makes and the words that close it.",
        ],
        [
            "I rehearsed the request in the mirror. I still want to look down when I ask you.",
            "For tonight, by your leave. I remember what I promised, and where that promise ends.",
            "I wrote two vows this time. I’d like to hear yours before I offer mine.",
        ],
    ),
    "Rope presentation": (
        "Bondage as a language of trust, ritual and visual composition.",
        [
            "Bring me a coil of silk and name the part of a bondage scene that most appeals to you.",
            "Design a rope tableau in words. Choose your posture, the mood and the cue that ends the display.",
            "Direct a rope portrait as a scene in prose. Explain what you want me to notice before the first line of dialogue.",
        ],
        [
            "I brought the silk back twice. I wasn’t sure which color you’d notice first.",
            "The stillness is the point for me. I can describe the entire tableau without looking at my notes.",
            "I left one strand of crimson in a room of white. I wanted your eye to find it before it found me.",
        ],
    ),
    "Sensory play": (
        "Anticipation, changes of focus and clear nonverbal communication.",
        [
            "Choose a sound and a texture for a blindfold scene. Describe what you hope to feel.",
            "Rehearse the signals for more, less and stop. Tell me which kind of anticipation you enjoy.",
            "Compose a scene around three sensory contrasts. Build in a moment where your response determines the next beat.",
        ],
        [
            "I thought it would be the silk. It was hearing your chair move that caught me.",
            "I know my three signals. You can change the music and I won’t miss one.",
            "I planned the whole scene around the instant the room goes quiet.",
        ],
    ),
    "Brat training": (
        "Playful defiance, negotiated consequences and a return to formal obedience.",
        [
            "Offer one cheeky challenge and name the phrase that brings us back to strict protocol.",
            "Make a wager with a privilege and an agreed forfeit. Accept my ruling in character.",
            "Lead a game of provocation and correction. Show me the moment you choose to yield without losing your wit.",
        ],
        [
            "I had a clever answer prepared. I seem to have forgotten it now that you’re looking at me.",
            "I lost the wager. I didn’t say I’d lose it gracefully, but I’ll honor it.",
            "I know precisely where the line is. That’s what makes stopping a breath short of it so satisfying.",
        ],
    ),
    "Orgasm control": (
        "Permission, anticipation and the emotional difference between a request and a reward.",
        [
            "Tell me what being asked to wait means to you. Choose the words you want to use when requesting permission.",
            "Write a private exchange about anticipation and denial. Show how your voice changes when I ask you to wait.",
            "Propose a reward ritual built around permission. Explain what would make the final decision feel earned.",
        ],
        [
            "I wrote down three different ways to ask. Only one of them sounds like me.",
            "You asked me to wait. This time I let the silence stand instead of filling it with excuses.",
            "I used to think the reward was hearing yes. Now I look forward to the moment you ask me what I want.",
        ],
    ),
    "Pet play": (
        "A chosen pet persona with its own name, gestures and rituals of attention.",
        [
            "Choose a pet name and an invitation that tells you when the role begins.",
            "Create three gestures for asking for praise, play or a pause. Show me your favorite.",
            "Design a private game around your pet persona, including how you return to your ordinary voice.",
        ],
        [
            "I’ve picked a name. I want to hear how it sounds when you say it.",
            "I can ask for praise without speaking now. Did you notice?",
            "I’ve made a game of getting your attention. I think you’ll recognize my opening move.",
        ],
    ),
    "Service submission": (
        "Personal service, formal address and the discipline of noticing preferences.",
        [
            "Ask how I want to be addressed in private. Practice a greeting and a request to be of service.",
            "Prepare a service ritual around one preference you remember. Wait for my acknowledgment before proceeding.",
            "Plan an evening of personal service. Anticipate two details and leave one choice entirely to me.",
        ],
        [
            "I had the greeting right until I reached the doorway. May I begin again?",
            "I remembered how you like it. I left the last choice for you.",
            "You changed your routine today. I had a second plan ready before you asked.",
        ],
    ),
    "Praise and correction": (
        "How each resident receives recognition, discipline and a second chance.",
        [
            "Tell me how you prefer to receive praise and what kind of correction helps you focus.",
            "Repeat one correction in your own words. Demonstrate the change and ask me to judge it.",
            "Identify a lapse before I point it out. Offer a fitting correction and name the privilege you hope to earn back.",
        ],
        [
            "I can say what I did wrong. Asking you to notice what I did right is harder.",
            "I kept your correction in mind. Watch the second part this time.",
            "I caught my own mistake. I’d like one more attempt before you decide.",
        ],
    ),
}


def catalog():
    return {k: dict(description=d, steps=steps) for k, (d, steps, _) in TRACKS.items()}


def demonstration(person, task):
    key = task["skill"]
    if key not in TRACKS:
        return ""
    score = person["skills"][key]
    return TRACKS[key][2][0 if score < 25 else 1 if score < 65 else 2]
