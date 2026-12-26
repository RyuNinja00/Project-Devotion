"""Advance two weeks of hourly decisions against a simulated model in an isolated estate."""

import json
import random
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import agency as A
import app
import engine as V


def run():
    rng = random.Random(17)
    calls = Counter()
    turns = {}

    def decide(cfg, messages):
        packet = json.loads(messages[1]["content"])
        if "options" not in packet:
            calls["shared"] += 1
            return "Play it again?\nThis time I’ll take the lead."
        calls["choices"] += 1
        key = rng.choice(list(packet["options"]))
        obj = dict(
            choice=key,
            sources=["SELF"],
            diary="A single note.",
            goal="New goal",
            message="Come and see?",
            project="Our song",
        )
        if packet["options"][key] == "Propose my own lesson":
            obj.update(skill="Service", brief="Try a new greeting.")
        return json.dumps(obj)

    app.init()
    with app.db() as c:
        s = app.load(c)
        s["seed"] = 19
        V.action(
            c,
            s,
            dict(action="config", text_url="http://127.0.0.1:1/v1", text_model="dummy"),
        )
        V.action(
            c,
            s,
            dict(
                action="agencySettings",
                mode="AI",
                confirm=True,
                auto=True,
                selected=list(s["people"]),
                limit=8,
                dialogue=True,
            ),
        )
        app.save(c, s)
    with patch.object(V.P, "text", side_effect=decide):
        for _ in range(24 * 14):
            with app.db() as c:
                s = app.load(c)
                V.simmer(c, s, 1)
                assert A.count(s) <= 8
                active = [i for z in A.current(s) for i in z["who"]]
                assert len(active) == len(set(active))
                for z in s["agency"]["records"]:
                    assert z["method"] == "AI", str(z)
                    turns[z["id"]] = (z["status"], z["kind"], z["who"][0])
                app.save(c, s)
            app.run_job()
    print("14-day synthetic estate", calls, len(turns), "turns")
    statuses, kinds, actors = [Counter(row) for row in zip(*turns.values())]
    print(statuses, kinds, actors, sep="\n")
    assert 80 < statuses["Done"] <= calls["choices"] <= 14 * 8
    assert len(actors) == 4 and len(kinds) >= 9


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        app.DATA = Path(d)
        run()
