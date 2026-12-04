"""Save a fresh runner output as the hosted demo's starting state, in demo/snapshot.

Run on a machine with the saved vision answers (.cache/perception) or a GROQ_API_KEY:
    python deploy/make_snapshot.py
Commit the result. The hosted app copies it into a throwaway folder on every start (see amber_lens/ui/demo.py).
"""

import shutil
import sqlite3
import tempfile
from pathlib import Path

from amber_lens.ui import runner
from amber_lens.ui.demo import FILES, SNAPSHOT


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = runner.run(Path(tmp))
        SNAPSHOT.mkdir(parents=True, exist_ok=True)
        for name in FILES:
            if name.endswith(".db"):  # fold the write-ahead log in, so the one file is the whole database
                con = sqlite3.connect(out / name)
                con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                con.close()
            shutil.copy(out / name, SNAPSHOT / name)
    print(f"saved {', '.join(FILES)} to {SNAPSHOT}")


if __name__ == "__main__":
    main()
