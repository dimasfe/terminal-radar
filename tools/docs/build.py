"""Bangun ulang semua dokumentasi terminal-radar.

    build.bat                       dokumen saja (pakai screenshot & diagram yang ada)
    build.bat --shots               ambil ulang 15 screenshot dulu (server demo dinyalakan otomatis)
    build.bat --diagrams            render ulang diagram Mermaid dulu

Aturan versi: dokumen di docs/ yang versinya bukan versi aplikasi saat ini dipindah ke docs/history/,
dokumen baru disimpan sebagai terminal-radar_<Nama>-v<versi>.docx/.pdf.
"""
import argparse
import json
import os
import runpy
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
HISTORY = DOCS / "history"
DEMO = HERE / ".demo-data"
PORT = 8766


def app_version() -> str:
    return runpy.run_path(str(ROOT / "backend" / "version.py"))["VERSION"]


def archive(version: str):
    HISTORY.mkdir(parents=True, exist_ok=True)
    for f in sorted(DOCS.glob("terminal-radar_*.*")):
        if f.suffix.lower() not in (".docx", ".pdf") or f.stem.endswith(f"-v{version}"):
            continue
        target = HISTORY / f.name
        if "-v" not in f.stem.split("_", 1)[-1]:  # file lama tanpa nomor versi
            target = HISTORY / f"{f.stem}-vlama{f.suffix}"
        shutil.move(str(f), str(target))
        print("arsip ->", target.relative_to(ROOT), flush=True)


def port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def take_shots():
    if port_open(PORT):
        sys.exit(f"Port {PORT} sudah dipakai. Matikan prosesnya dulu.")
    shutil.rmtree(DEMO, ignore_errors=True)
    DEMO.mkdir()
    (DEMO / "settings.json").write_text(json.dumps({"sheet_id": ""}), encoding="utf-8")
    py = ROOT / ".venv" / "Scripts" / "python.exe"
    env = dict(os.environ, TR_DATA_DIR=str(DEMO))
    server = subprocess.Popen([str(py), "-m", "uvicorn", "backend.app:app", "--host", "127.0.0.1", "--port", str(PORT)],
                              cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            if port_open(PORT):
                break
            time.sleep(0.5)
        else:
            sys.exit("Server demo tidak menyala.")
        subprocess.run([sys.executable, str(HERE / "shots.py"), str(HERE / "shots")], check=True)
    finally:
        server.terminate()
        server.wait(10)
        shutil.rmtree(DEMO, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", action="store_true", help="ambil ulang screenshot")
    ap.add_argument("--diagrams", action="store_true", help="render ulang diagram")
    ap.add_argument("--no-pdf", action="store_true", help="lewati konversi PDF")
    a = ap.parse_args()

    version = app_version()
    print(f"terminal-radar v{version}", flush=True)
    archive(version)
    if a.diagrams:
        subprocess.run([sys.executable, str(HERE / "render_diagrams.py")], check=True)
    if a.shots:
        take_shots()
    for js in ("panduan.js", "lengkap.js", "teknis.js"):
        subprocess.run(["node", str(HERE / js)], check=True, cwd=HERE)
    if not a.no_pdf:
        subprocess.run([sys.executable, str(HERE / "topdf.py"), version], check=True)
    print("selesai ->", DOCS, flush=True)


if __name__ == "__main__":
    main()
