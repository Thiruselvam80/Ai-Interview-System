"""Produce a portable Windows installation in a fresh dist/ directory."""
from pathlib import Path
from hashlib import sha256
from importlib import metadata
import json
import os
import py_compile
import shutil
import subprocess
import sys

SRC = Path(__file__).resolve().parent
REPO = SRC.parent
OUT = REPO / "dist" / "SkillUp"
APP = OUT / "app"
PY = OUT / "runtime"
SITE = PY / "Lib" / "site-packages"
BASE = Path(sys.base_prefix)
MODEL = OUT / "models" / "whisper-base"
REV = "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"
UPSTREAM = "86098128c0b4f24f0e2aa2994de830614b474227"

def run(*args):
    subprocess.run([str(a) for a in args], check=True, cwd=REPO)

def download(url, path):
    run("curl.exe", "--fail", "--silent", "--show-error", "--location",
        "--retry", "3", "--retry-delay", "3", "--max-time", "240",
        "--proto", "=https", "--output", path, url)

def speech_files():
    MODEL.mkdir(parents=True)
    for name in ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt"):
        source = f"https://huggingface.co/Systran/faster-whisper-base/resolve/{REV}/{name}?download=true"
        download(source, MODEL / name)
    if (MODEL / "model.bin").stat().st_size != 145217532:
        raise RuntimeError("Incomplete speech model download")
    for name in ("config.json", "tokenizer.json"):
        json.loads((MODEL / name).read_bytes())
    base = f"https://raw.githubusercontent.com/openai/whisper/{UPSTREAM}"
    download(base + "/LICENSE", MODEL / "LICENSE.txt")
    (MODEL / "source.txt").write_text(
        f"Whisper base, CTranslate2 conversion by SYSTRAN\n"
        f"https://huggingface.co/Systran/faster-whisper-base/tree/{REV}\n"
        "https://github.com/openai/whisper\n", encoding="utf-8"
    )
    # Public speech test fixture. Only the runner uses this recording.
    fixture = REPO / "test-speech.flac"
    download(base + "/tests/jfk.flac", fixture)
    if fixture.stat().st_size != 1152693:
        raise RuntimeError("Incomplete test recording")

def install_runtime():
    PY.mkdir(parents=True)
    for name in ("python.exe", "python3.dll", "python311.dll", "LICENSE.txt"):
        shutil.copy2(BASE / name, PY / name)
    for dll in BASE.glob("vcruntime*.dll"):
        shutil.copy2(dll, PY / dll.name)
    omit = shutil.ignore_patterns("__pycache__", "test", "tests", "idlelib", "turtledemo",
                                  "ensurepip", "site-packages", "tkinter", "venv", "*.pyc")
    for src in ("Lib", "DLLs"):
        shutil.copytree(BASE / src, PY / src, ignore=omit)
    (PY / "python311._pth").write_text(".\nDLLs\nLib\nLib/site-packages\n", encoding="ascii")
    run(sys.executable, "-m", "pip", "install", "--only-binary=:all:", "--no-compile",
        "--disable-pip-version-check", "--target", SITE,
        "-r", "requirements.txt", "-r", "speech.txt")
    versions = {dist.metadata["Name"]:dist.version for dist in metadata.distributions(path=[str(SITE)])}
    versions.update(Python=sys.version.split()[0], WhisperBaseRevision=REV, GitCommit=os.environ.get("GITHUB_SHA"))
    (OUT / "versions.json").write_text(json.dumps(versions, sort_keys=True, indent=2), encoding="utf-8")

def compile_app():
    APP.mkdir(parents=True)
    shutil.copytree(REPO / "web", APP / "web")
    for name in ("courses.json", "weights.json"):
        shutil.copy2(REPO / name, APP / name)
    for module in ("app", "evaluate", "bank", "media", "learning", "launcher"):
        source = (SRC if module == "launcher" else REPO) / (module + ".py")
        py_compile.compile(str(source), str(APP / (module + ".pyc")), dfile=source.name,
                           doraise=True, invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
    shutil.copy2(SRC / "Start-here.txt", OUT / "Start-here.txt")
    shutil.copy2(REPO / "README.md", OUT / "Project-guide.md")
    compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    run(compiler, "/nologo", "/target:exe", "/platform:x64", "/optimize+",
        "/out:" + str(OUT / "SkillUp.exe"), SRC / "SkillUp.cs")

if __name__ == "__main__":
    if os.name != "nt" or sys.version_info[:2] != (3,11) or sys.maxsize < 2**32:
        raise SystemExit("Use Windows x64 and CPython 3.11 x64.")
    if OUT.exists():
        raise SystemExit("Build into a fresh checkout to protect existing app data.")
    install_runtime()
    compile_app()
    speech_files()
    for file in (OUT / "SkillUp.exe", MODEL / "model.bin", APP / "weights.json"):
        print(file.name, sha256(file.read_bytes()).hexdigest())
