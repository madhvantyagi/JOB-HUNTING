#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import signal
import socket
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path


WORKSPACE = Path(__file__).resolve().parents[1]
PROJECT = WORKSPACE / "job_outreach_agent"
BACKEND = PROJECT / "backend"
FRONTEND = PROJECT / "frontend"
VENV = PROJECT / ".venv"
VENV_PYTHON = VENV / "bin" / "python"
PROMPT_DIR = BACKEND / "app" / "prompts"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the local job outreach LangGraph agent.")
    parser.add_argument("--check", action="store_true", help="Validate files without starting servers.")
    parser.add_argument("--backend-port", type=int, default=8787)
    parser.add_argument("--frontend-port", type=int, default=5177)
    args = parser.parse_args()

    if args.check:
        return check_project()

    check_project()
    ensure_backend()
    ensure_frontend()

    backend_port = find_free_port(args.backend_port)
    frontend_port = find_free_port(args.frontend_port)
    backend_url = f"http://127.0.0.1:{backend_port}"
    frontend_url = f"http://127.0.0.1:{frontend_port}"

    env = os.environ.copy()
    env["VITE_API_URL"] = backend_url

    backend_proc = subprocess.Popen(
        [
            str(VENV_PYTHON),
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(backend_port),
            "--reload",
        ],
        cwd=BACKEND,
        env=env,
    )
    frontend_proc = subprocess.Popen(
        ["npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", str(frontend_port)],
        cwd=FRONTEND,
        env=env,
    )

    print("")
    print("Job Outreach Agent is starting.")
    print(f"UI:      {frontend_url}")
    print(f"Backend: {backend_url}")
    print("")
    print("Add your key in job_outreach_agent/.env as DEEPSEEK_API_KEY before generating.")
    print("Press Ctrl+C to stop both servers.")

    procs = [backend_proc, frontend_proc]
    try:
        while all(proc.poll() is None for proc in procs):
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping servers...")
    finally:
        for proc in procs:
            stop_process(proc)

    return 0


def check_project() -> int:
    required = [
        BACKEND / "app" / "main.py",
        BACKEND / "app" / "agent.py",
        BACKEND / "requirements.txt",
        FRONTEND / "package.json",
        FRONTEND / "src" / "App.jsx",
        PROJECT / ".env.example",
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise SystemExit("Missing required files:\n" + "\n".join(missing))

    for prompt in sorted(PROMPT_DIR.glob("*.xml")):
        line_count = len(prompt.read_text(encoding="utf-8").splitlines())
        if line_count < 200:
            raise SystemExit(f"{prompt} has {line_count} lines; expected at least 200.")
        ET.parse(prompt)

    backend_files = sorted((BACKEND / "app").glob("*.py"))
    subprocess.run([sys.executable, "-m", "py_compile", *map(str, backend_files)], check=True)
    print("Project check passed.")
    return 0


def ensure_backend() -> None:
    if not VENV_PYTHON.exists():
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    subprocess.run(
        [str(VENV_PYTHON), "-m", "pip", "install", "-r", str(BACKEND / "requirements.txt")],
        check=True,
    )


def ensure_frontend() -> None:
    if not (FRONTEND / "node_modules").exists():
        subprocess.run(["npm", "install"], cwd=FRONTEND, check=True)


def find_free_port(preferred: int) -> int:
    for port in range(preferred, preferred + 40):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"No free port found near {preferred}")


def stop_process(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    proc.send_signal(signal.SIGINT)
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())

