import fcntl, json, os, tempfile
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def file_lock(path: Path):
    lp = path.with_suffix(path.suffix + ".lock")
    lp.parent.mkdir(parents=True, exist_ok=True)
    with open(lp, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try: yield
        finally: fcntl.flock(lf.fileno(), fcntl.LOCK_UN)

def atomic_save(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp): os.remove(tmp)
        raise

def clean_str(val: str, max_len: int = 300) -> str:
    return " ".join(str(val or "").split())[:max_len]
