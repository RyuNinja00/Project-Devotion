"""Use the original Git tree to test P3 through P5 database upgrade in a temporary directory."""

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


P4_TREE = "81b23c0fc25e9a95b3fc8a1b7dcddf3ae1f04104"


P5_TREE = "f146fc75f66d924c87a7c5282aa72611c1f95a6b"


def exercise(root, version):
    data = root / "sample"
    try:
        archive = subprocess.check_output(
            [
                "git",
                "archive",
                "--format=zip",
                {3: P3_TREE, 4: P4_TREE, 5: P5_TREE}[version],
            ],
            cwd=app.ROOT,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as error:
        raise SystemExit(
            "This optional migration test requires Git and a full clone of Project-Devotion with the Prototype 3 through 5 trees."
        ) from error
    prior = root / ("prototype" + str(version))
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        z.extractall(prior)
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import app,engine as V,sys
assert app.VERSION.endswith("prototype."+sys.argv[1])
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
    if sys.argv[1] in ('4','5'):
        import agency
        s["agency"]["projects"]["jade"]=dict(title="A winter garden",room="Atelier",updated=19,steps=[dict(at=19,body="Plant violets.")])
        s["agency"]["auto"]=False
        if not agency.current(s):
            act("agencyPlan",id="elena")
        assert agency.current(s)
    act("checkpoint",name="Original P"+sys.argv[1])
    app.save(c,s)
""",
            str(version),
        ],
        cwd=prior,
        env={**os.environ, "DEVOTION_DATA": str(data)},
        check=True,
    )
    app.DATA = data
    app.init()
    with app.db() as c:
        s = app.load(c)
        assert s["time"] == 19 and s["version"] == 5 and len(s["people"]) == 5
        assert s["people"]["jade"]["goal"] == "Write a play"
        i = next(k for k, r in s["people"].items() if r["name"] == "Rei")
        assert s["people"][i]["memories"][0]["text"] == "I like tea at six."
        assert s["drafts"][0]["data"]["voice"] == "Wry"
        assert s["tasks"][0]["coached"] and s["tasks"][0]["done"] == 1
        assert s["agency"]["mode"] == "Local"
        if version >= 4:
            assert not s["agency"]["auto"]
            assert s["agency"]["projects"]["jade"]["title"] == "A winter garden"
            assert V.agency.current(s)
        assert s["agency"]["threads"] == [] and not s["agency"]["run"]
        V.action(c, s, dict(action="advance", hours=1))
        if version >= 4:
            assert s["agency"]["records"][0]["status"] == "Done"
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
            k["id"]
            for k in app.view(c, s)["saves"]
            if k["name"] == "Original P" + str(version)
        )
        V.action(c, s, dict(action="restore", save=old))
        assert s["version"] == 5 and s["tasks"][0]["done"] == 1
        assert not s["agency"]["auto"] and s["agency"]["mode"] == "Local"
        app.save(c, s)
    print(
        f"PASS P{version} tree ->",
        app.VERSION,
        "newcomer, personal memory, edits, draft, lesson, approval, restart, rollback",
    )


if __name__ == "__main__":
    for v in (3, 4, 5):
        with tempfile.TemporaryDirectory() as tmp:
            exercise(Path(tmp), v)
