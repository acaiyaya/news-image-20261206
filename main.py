"""Publish the checked-in broadsheet to the grading output directory."""

import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    source = Path(__file__).resolve().with_name("entry.png")
    output = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output.mkdir(parents=True, exist_ok=True)
    target = output / source.name
    if source == target.resolve():
        return
    with TemporaryDirectory(dir=output) as staging:
        staged = Path(staging) / source.name
        shutil.copyfile(source, staged)
        staged.replace(target)


if __name__ == "__main__":
    main()
