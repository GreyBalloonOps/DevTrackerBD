"""Back up the database: a consistent, compressed snapshot that is safe to take while the collector is running.

  python3 -m tracker.backup                       # into data/backups/
  python3 -m tracker.backup "/path/to/folder"     # into another folder (an external or synced drive protects against losing the Mac)

Keeps the five newest snapshots in the folder. The saved pages in data/raw/ are not included.
"""
import datetime, glob, gzip, os, shutil, sqlite3, sys, tempfile
from . import db

def main(dest):
    os.makedirs(dest, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    tmp = os.path.join(tempfile.gettempdir(), f"tracker_{stamp}.sqlite")
    src = sqlite3.connect(f"file:{db.PATH}?mode=ro", uri=True); out = sqlite3.connect(tmp)
    src.backup(out); out.close(); src.close()                      # SQLite's online backup: readers and the writer carry on
    path = os.path.join(dest, f"tracker_{stamp}.sqlite.gz")
    with open(tmp, "rb") as f, gzip.open(path, "wb", compresslevel=6) as g: shutil.copyfileobj(f, g)
    os.remove(tmp)
    for old in sorted(glob.glob(os.path.join(dest, "tracker_*.sqlite.gz")))[:-5]: os.remove(old)
    print(f"saved {path} ({os.path.getsize(path) / 1e6:.1f} MB)")

if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else "data/backups")
