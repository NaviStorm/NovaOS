from pathlib import Path
import shutil


def repertoire(path, neuf):
    root = (Path(__file__).resolve().parents[3].parent / "OS-build").resolve(
        strict=True
    )
    path = path.resolve()
    if root not in path.parents or shutil.disk_usage(root).free < 31 << 30:
        raise ValueError("OS-build privé et réserve disque requis")
    if neuf:
        path.mkdir(mode=0o700, parents=True, exist_ok=False)
    return path
