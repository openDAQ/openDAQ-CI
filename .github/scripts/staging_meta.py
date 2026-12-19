"""Gives a staging artifact that staging-pull.yml pulled its staging-meta.json back.

staging-push.yml turns a staging's staging-meta.json into its package's com.opendaq.* annotations and pushes the
payload alone, so a pull gets the payload and staging-pull's manifest.json, which lists the packages pulled. For each
folder given, this writes staging-meta.json beside the payload, rebuilt from the annotations of the package's manifest
in the registry (oras manifest fetch; oras logged in already):

  python3 staging_meta.py <folder>...

A folder with a staging-meta.json is left as it is. One without manifest.json is no pull, and one whose manifest.json
lists several packages gets none (one staging-meta.json could not tell whose it is), nor does one whose package has no
com.opendaq.* annotations. A manifest the registry does not give is an error, and the exit code is 1.

The meta comes back as its stage wrote it, but for the empty values, which the push leaves out, and every value is a
string again but the schema. staging-push.yml's flatten is what this undoes: keep the two in step.
"""

import json
import pathlib
import subprocess
import sys

PREFIX = "com.opendaq."
META = "staging-meta.json"


def unflatten(annotations):
    """staging-push's flatten undone: the com.opendaq.* annotations as staging-meta.json.

    The meta's shape decides the nesting, as flatten cannot keep it: dependencies.<name>.<key>, every other
    group.<key> with the key whole ("package.version.suffix" is package's "version.suffix",
    "settings.compiler.version" settings' "compiler.version"), a key without a group at the top."""
    meta = {}
    for key, value in sorted(annotations.items()):
        if not key.startswith(PREFIX):
            continue
        group, _, rest = key[len(PREFIX):].partition(".")
        if not rest:
            meta[group] = int(value) if group == "schema" and value.isdigit() else value
        elif group == "dependencies" and "." in rest:
            name, _, field = rest.partition(".")
            meta.setdefault(group, {}).setdefault(name, {})[field] = value
        else:
            meta.setdefault(group, {})[rest] = value
    return meta


def rebuild(folder):
    """Writes folder's staging-meta.json when it is a pull of one package; False when the registry fails it."""
    if (folder / META).is_file():
        print(f"{folder}: has its {META}")
        return True
    manifest = folder / "manifest.json"
    if not manifest.is_file():
        print(f"{folder}: no manifest.json, no pull")
        return True
    paths = sorted({entry["path"] for entry in json.loads(manifest.read_text(encoding="utf-8"))})
    if len(paths) != 1:
        print(f"{folder}: {len(paths)} packages, no {META}")
        return True

    run = subprocess.run(["oras", "manifest", "fetch", paths[0]], capture_output=True, text=True)
    if run.returncode != 0:
        print(f"::error title={folder.name}::the manifest of {paths[0]} cannot be fetched: {run.stderr.strip()}")
        return False
    meta = unflatten(json.loads(run.stdout).get("annotations", {}))
    if not meta:
        print(f"::warning title={folder.name}::{paths[0]} has no {PREFIX}* annotations: no {META}")
        return True

    (folder / META).write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"{folder}: {META} from the annotations of {paths[0]}\n{json.dumps(meta, indent=2)}")
    return True


def main(folders):
    results = [rebuild(pathlib.Path(folder)) for folder in folders]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
