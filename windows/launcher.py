"""Desktop entry point. Bind only to loopback and open a browser after startup."""
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time

APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
sys.path.insert(0, str(APP_DIR))
os.chdir(APP_DIR)
TEST = "--self-test" in sys.argv
for key in ("QUESTION_MODEL", "EMBEDDING_MODEL", "SER_MODEL", "PROMETHEUS_MULTIPROC_DIR"):
    os.environ.pop(key, None)
os.environ.update(
    HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
    ALLOW_MODEL_DOWNLOAD="0", WHISPER_MODEL=str(ROOT / "models" / "whisper-base")
)

def main():
    scratch = tempfile.TemporaryDirectory() if TEST else None
    folder = Path(scratch.name) if TEST else ROOT / "data"
    folder.mkdir(exist_ok=True)
    os.environ["DATABASE_URL"] = "sqlite:///" + (folder / "skillup.db").as_posix()
    import uvicorn
    import app
    if TEST:
        import faulthandler
        faulthandler.dump_traceback_later(25, repeat=True)
    # Initialize native audio libraries before the console waits for keyboard input.
    print("Loading the offline speech engine...", flush=True)
    import av
    import numpy
    import media
    media.recognizer()
    print("Speech engine ready.", flush=True)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(("127.0.0.1", 8000))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}/"
        server = uvicorn.Server(uvicorn.Config(
            app.app, host="127.0.0.1", port=port, access_log=False,
            log_level="info" if TEST else "warning", proxy_headers=False, timeout_graceful_shutdown=20,
        ))

        def console():
            while not server.started:
                if server.should_exit:
                    return
                time.sleep(0.05)
            print("SkillUp is ready at " + url, flush=True)
            if not TEST:
                print("Keep this window open. Press Enter here to stop SkillUp.", flush=True)
                try:
                    os.startfile(url)
                except OSError:
                    print("Open the address above in your browser.")
            try:
                if sys.stdin and sys.stdin.readline():
                    server.should_exit = True
            except OSError:
                pass

        threading.Thread(target=console, daemon=True).start()
        try:
            server.run(sockets=[sock])
        except KeyboardInterrupt:
            pass
        finally:
            app.engine.dispose()
            if TEST:
                faulthandler.cancel_dump_traceback_later()
            if scratch:
                scratch.cleanup()
        if not server.started:
            raise SystemExit("The interview server could not start.")

if __name__ == "__main__":
    main()
