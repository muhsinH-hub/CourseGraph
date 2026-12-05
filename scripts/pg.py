# helper for running sql through psql (so loading the data doesn't need any pip packages)
import glob
import os
import shutil
import subprocess

DB = os.environ.get("CG_DB", "coursegraph")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def find_psql():
    if shutil.which("psql"):
        return shutil.which("psql")
    # psql isn't on PATH by default on windows
    found = sorted(glob.glob(r"C:\Program Files\PostgreSQL\*\bin\psql.exe"), reverse=True)
    if found:
        return found[0]
    raise SystemExit("can't find psql, add the PostgreSQL bin folder to PATH")


def run(sql=None, file=None, db=DB, tuples=False):
    # password comes from pgpass.conf (see save_pgpass.ps1)
    env = dict(os.environ)
    env.setdefault("PGHOST", "localhost")
    env.setdefault("PGPORT", "5432")
    env.setdefault("PGUSER", "postgres")
    env["PGCLIENTENCODING"] = "UTF8"

    cmd = [find_psql(), "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", db, "-w"]
    if tuples:
        cmd += ["-A", "-t"]
    if file:
        cmd += ["-f", file]
    p = subprocess.run(cmd, input=sql, capture_output=True, text=True, encoding="utf-8", env=env)
    if p.returncode != 0:
        raise RuntimeError("psql error:\n" + p.stderr.strip())
    return p.stdout


def path(*parts):
    return os.path.join(ROOT, *parts)
