"""Use the original Git tree to test a P3 database upgrade in a temporary directory."""

import io
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
import engine as V

# Both the original and imported Prototype 3 commits refer to this checked tree.
P3_TREE = "0a7443b2d825d793ad9c9eb37b4a5b91cff4c295"


def exercise(root):
    data = root / "sample"
    try:
        archive = subprocess.check_output(
            ["git", "archive", "--format=zip", P3_TREE], cwd=app.ROOT
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as error:
        raise SystemExit(
            "This optional migration test requires Git and a full clone of Project-Devotion with the Prototype 3 tree."
        ) from error
    prior = root / "prototype3"
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        z.extractall(prior)
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import app,engine as V
assert app.VERSION.endswith("prototype.3")
app.init()
with app.db() as c:
    s=app.load(c)
    s["seed"]=19
    def act(a,**kw):
        return V.action(c,s,dict(action=a,**kw))
    i=act("profile",name="Rei",age=38,traits="Ink and paper",skills={"Service":20},focus="Service")
    act("draft",data={"name":"Margot","age":37,"voice":"Wry"})
    act("memory",id=i,text="I like tea at six.")
    act("profile",id="jade",goal="Write a play")
    act("lesson",id=i,brief="Wait by the door.",skill="Service",mentor="vivian",duration=2)
    act("advance",hours=1)
    assert s["tasks"][0]["done"]==1
    act("checkpoint",name="Original P3")
    app.save(c,s)
""",
        ],
        cwd=prior,
        env={**os.environ, "DEVOTION_DATA": str(data)},
        check=True,
    )
    app.DATA = data
    app.init()
    with app.db() as c:
        s = app.load(c)
        assert s["time"] == 19 and s["version"] == 4 and len(s["people"]) == 5
        assert s["people"]["jade"]["goal"] == "Write a play"
        i = next(k for k, r in s["people"].items() if r["name"] == "Rei")
        assert s["people"][i]["memories"][0]["text"] == "I like tea at six."
        assert s["drafts"][0]["data"]["voice"] == "Wry"
        assert s["tasks"][0]["coached"] and s["tasks"][0]["done"] == 1
        assert s["agency"]["mode"] == "Local"
        V.action(c, s, dict(action="advance", hours=1))
        V.action(
            c, s, dict(action="review", task=s["tasks"][0]["id"], result="approve")
        )
        assert s["people"][i]["skills"]["Service"] > 20
        app.save(c, s)
    app.init()
    with app.db() as c:
        s = app.load(c)
        assert s["people"][i]["skills"]["Service"] > 20
        old = next(
            k["id"] for k in app.view(c, s)["saves"] if k["name"] == "Original P3"
        )
        V.action(c, s, dict(action="restore", save=old))
        assert s["version"] == 4 and s["tasks"][0]["done"] == 1
        assert not s["agency"]["auto"] and s["agency"]["mode"] == "Local"
        app.save(c, s)
    print(
        "PASS P3 tree ->",
        app.VERSION,
        "newcomer, personal memory, edits, draft, lesson, approval, restart, rollback",
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        exercise(Path(tmp))
