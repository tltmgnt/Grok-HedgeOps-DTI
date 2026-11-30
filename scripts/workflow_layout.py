"""Read workflow definitions without activating paused workflows."""
from pathlib import Path


def workflow_paths(root):
    base = Path(root) / ".github"
    found = {}
    if base.is_symlink():
        raise ValueError("symlink workflow parent rejected")
    for dirname in ("workflows", "workflows-paused"):
        directory = base / dirname
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ValueError("invalid workflow directory: " + dirname)
        if not directory.exists():
            continue
        for path in sorted(directory.iterdir()):
            if path.suffix not in (".yaml", ".yml"):
                continue
            if path.is_symlink() or not path.is_file():
                raise ValueError("invalid workflow file: " + path.name)
            if path.name in found:
                raise ValueError("ambiguous active and paused workflow: " + path.name)
            found[path.name] = path
    if not found:
        raise ValueError("no active or paused workflow definitions")
    return tuple(found[name] for name in sorted(found))


def workflow_file(root, name):
    for path in workflow_paths(root):
        if path.name == name:
            return path
    raise ValueError("required workflow definition missing: " + name)
