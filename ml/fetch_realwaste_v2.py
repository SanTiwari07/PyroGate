"""Fetch a fixed RealWaste v2 review sample from the authors' public repository."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from prepare_batteries import sha256, write_json


REVISION = "156e8e9154eeb163df30fcfd767f55b19633bb06"
REPO = "sam-single/realwaste"
SOURCE = "https://doi.org/10.24432/C5SS4G"


def fetch(root, reserve):
    with urlopen(f"https://api.github.com/repos/{REPO}/git/trees/{REVISION}?recursive=1", timeout=30) as response:
        tree = json.load(response)
    if tree.get("truncated"):
        raise ValueError("GitHub did not return the full archive tree")
    blobs = {entry["path"]: entry["sha"] for entry in tree["tree"] if entry["type"] == "blob"}
    reserved = {row["file"] for row in json.loads(reserve.read_text(encoding="utf-8"))["files"]}
    targets = {
        "Metal": range(1, 791, 4),
        "Cardboard": range(9, 462, 37),
        "Paper": range(7, 501, 39),
        "Plastic": range(11, 922, 71),
    }
    files = [f"RealWaste/{kind}/{kind}_{number}.jpg" for kind, numbers in targets.items() for number in numbers]
    files = [name for name in files if Path(name).name not in reserved]
    root.mkdir(parents=True, exist_ok=True)

    def retrieve(name):
        target = root / Path(name).name
        if target.exists():
            data = target.read_bytes()
        else:
            url = f"https://raw.githubusercontent.com/{REPO}/{REVISION}/{quote(name)}"
            with urlopen(url, timeout=25) as response:
                data = response.read()
        git_blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if git_blob != blobs[name]:
            raise ValueError(f"Git blob checksum mismatch: {name}")
        if not target.exists():
            target.write_bytes(data)
        return {"file": target.name, "upstream_path": name, "git_blob_sha1": git_blob,
                "sha256": sha256(target)}

    with ThreadPoolExecutor(max_workers=8) as pool:
        records = list(pool.map(retrieve, files))
    write_json(root / "acquisition.json", {
        "source": SOURCE, "revision": REVISION, "license": "CC-BY-4.0",
        "creators": ["Sam Single", "Saeid Iranmanesh", "Raad Raad"], "files": records,
    })
    print(f"Verified {len(records)} original RealWaste image blobs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("reserved_packaging", type=Path)
    args = parser.parse_args()
    fetch(args.output, args.reserved_packaging)
