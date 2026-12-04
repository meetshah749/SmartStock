"""Start an explicitly isolated development-data workspace for manual acceptance."""

import argparse
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path


def stop(process):
    if process.poll() is not None:
        return
    try:
        if os.name == "nt":
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
        else:
            os.killpg(process.pid, signal.SIGKILL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fixture",
        action="store_true",
        help="Required explicit selection of DEVELOPMENT DATA and a disposable database",
    )
    parser.add_argument(
        "--build", action="store_true", help="Build the current frontend before starting"
    )
    parser.add_argument(
        "--configured-research",
        action="store_true",
        help="Explicitly enable configured Groq/Marketaux/local FinBERT with disposable user data and fixture market prices",
    )
    args = parser.parse_args()
    if not args.fixture:
        parser.error(
            "Choose --fixture for isolated manual tests. Configured-source setup is documented in UPSTOX_SETUP.md."
        )
    for port in [3100, 8011]:
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                parser.error(f"Port {port} is already in use. Stop that test instance first.")
    backend = Path(__file__).resolve().parents[1]
    frontend = backend.parent / "frontend"
    if args.build or not (frontend / ".next" / "BUILD_ID").is_file():
        subprocess.run(
            ["npm.cmd" if os.name == "nt" else "npm", "run", "build"], cwd=frontend, check=True
        )
    options = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
        if os.name == "nt"
        else {"start_new_session": True}
    )
    processes = []
    try:
        processes.append(
            subprocess.Popen(
                [sys.executable, "-m", "scripts.browser_test_server"]
                + (["--configured-research"] if args.configured_research else []),
                cwd=backend,
                **options,
            )
        )
        processes.append(
            subprocess.Popen(
                [
                    "node",
                    "node_modules/next/dist/bin/next",
                    "start",
                    "-p",
                    "3100",
                    "--hostname",
                    "127.0.0.1",
                ],
                cwd=frontend,
                env={**os.environ, "BACKEND_API_URL": "http://127.0.0.1:8011"},
                **options,
            )
        )
        print("Manual workspace: http://127.0.0.1:3100", flush=True)
        print(
            "DEVELOPMENT DATA prices. Register a temporary account. SMTP and prediction artifacts are disabled. "
            + (
                "Configured Groq/Marketaux/local FinBERT are explicitly enabled and may consume free API quota. "
                if args.configured_research
                else "External research providers and FinBERT are disabled. "
            )
            + "Data is discarded when stopped; existing user data is untouched. Press Ctrl+C to stop both servers.",
            flush=True,
        )
        while all(process.poll() is None for process in processes):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for process in reversed(processes):
            stop(process)


if __name__ == "__main__":
    main()
