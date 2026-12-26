# Project history and recovery

[Home](../../README.md) · [Developer handoff](../../HANDOFF.md) · [Tests](../TESTING.md)

## Version map

Prototype 5 development continues on [dev/prototype-5](https://github.com/RyuNinja00/Project-Devotion/tree/dev/prototype-5). The [Prototype 4 baseline](https://github.com/RyuNinja00/Project-Devotion/tree/0c6a3b7a9c4fae545265d6c0b97a3269ea73572e) includes the installation and handoff update. Follow a GitHub link below for a frozen source snapshot. The GitHub import preserves the complete file tree of every original commit, including file modes and media. The imported commits have new IDs because the GitHub connection created them with its own author metadata and an initialization commit. The left column gives the original local tag labels. They can be restored locally using the instructions below.

| Original version | GitHub snapshot | Original ID | Milestone |
| --- | --- | --- | --- |
| v1.0.0 | [`fcc517b`](https://github.com/RyuNinja00/Project-Devotion/tree/fcc517b93c2246b5dc64de13e5f34e9636005f0e) | `1522176` | First local estate and SQLite saves |
| 2.0 development | [`4dab2fa`](https://github.com/RyuNinja00/Project-Devotion/tree/4dab2fa9e2009373d07883f9ad63b9cf676ffbaf) | `f5173fb` | Studio, relationships, preferences and session tests |
| v2.0.0 | [`cae50bf`](https://github.com/RyuNinja00/Project-Devotion/tree/cae50bf98e3e0d1c006a6a6e65346a5bc2b4d5cd) | `11c1910` | Distribution, hosting and launcher updates |
| v2.1.0 | [`d0c6f7b`](https://github.com/RyuNinja00/Project-Devotion/tree/d0c6f7b9bcfcaba3b1dad5b8408d5d76a4bc0773) | `3c06d1a` | Handy Adaptive preview, imports and manual control |
| v2.1.1 | [`7b818cd`](https://github.com/RyuNinja00/Project-Devotion/tree/7b818cddbfe59c0bb554ce71111c8592d7c1a18a) | `45c93bb` | Studio reference controls and provider diagnostics |
| v3.0.0-prototype.1 | [`473b778`](https://github.com/RyuNinja00/Project-Devotion/tree/473b778f4666eda2dc620020601506d85b7a714e) | `c2ccb50` | Marinara bridge, Model Lab and separate model routes |
| v3.0.0-prototype.2 | [`4c7e417`](https://github.com/RyuNinja00/Project-Devotion/tree/4c7e4174eafc4148b61a1b739f02d7180a517327) | `84d6a1f` | Rituals, custom skills and conversation direction |
| v3.0.0-prototype.3 | [`dd7c7e0`](https://github.com/RyuNinja00/Project-Devotion/tree/dd7c7e06531cae9301145faa05b5f8620fbe3b4a) | `ddc42e9` | House simulation, character workshop and resets |
| v3.0.0-prototype.4 | [`67662ee`](https://github.com/RyuNinja00/Project-Devotion/tree/67662ee406c114dc951f6bab03c594807641920e) | `1701647` | Resident decisions, training proposals and projects |

The [original standalone model comparison](Devotion-Model-Comparison.html) is included as a historical research artifact. Download and open it locally or use **Model Lab → Research & budget** in the app. Model availability, prices and plan limits can change. Confirm access in the selected account before using a preset.

## Reproduce a release

Use a full clone. The following command packages the imported Prototype 4 snapshot with the original top-level directory. Changing the snapshot ID switches versions. Run from the repository root.

```sh
git archive --format=zip --prefix=Project-Devotion/ -o ../Project-Devotion-P4.zip 67662ee406c114dc951f6bab03c594807641920e
```

Git archives include commit metadata, so an archive made from an imported commit can have a different checksum despite identical files. All seven previous distribution ZIPs from 2.0.0 through Prototype 4 were checked against the recovered Git trees by path and file content.

## Recover the original commit IDs and tags

This is optional. The application runs directly from main. The [original Git export](original.fast-export) is a small Git fast-export metadata stream. It refers to the file objects already present in the nine imported snapshots. A source ZIP or shallow clone alone cannot supply them.

Use Git Bash on Windows or a POSIX shell on Linux or macOS. Start in the root of a full clone. Create a **new, separate mirror** for the import. Use an unused path so that Git can recreate the original branch names and tags without touching your development checkout. Do not push a mirror to the project.

```sh
git clone --mirror --no-local . ../devotion-history.git
git -C ../devotion-history.git fast-import --quiet < docs/history/original.fast-export
git -C ../devotion-history.git fsck --full
git -C ../devotion-history.git tag --list
git -C ../devotion-history.git rev-parse v3.0.0-prototype.4
git -C ../devotion-history.git diff --exit-code v3.0.0-prototype.4 67662ee406c114dc951f6bab03c594807641920e
```

The import restores nine original commits, seven local branches and eight lightweight tags. The final original commit should be `1701647ecfc2acb75778d9aedaab1be395b0cc72`. The comparison should have no output. An original-tag archive can then be built with the original prefix.

```sh
git -C ../devotion-history.git archive --format=zip --prefix=Project-Devotion/ -o ../Project-Devotion-original-P4.zip v3.0.0-prototype.4
```

The original Prototype 4 ZIP had SHA-256 `1a0fc34b341086eafc7061150e3a187bfc2ebb86f43af0d82c84ed5add420e05`. The recovery test reproduced that exact archive using Git 2.56.1. Compression details can vary across Git versions. The tree ID is the authoritative check for source content.

## What belongs outside Git

The history covers the application, bundled fictional examples, guides, model comparison, tests and companion code. Development caches, personal character card inputs, device profiles, media imports, API keys, estate databases and backups stay private. [Back up the database](../HOSTING.md#backups) independently to preserve your actual story.
