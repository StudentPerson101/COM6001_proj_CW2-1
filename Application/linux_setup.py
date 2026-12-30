"""First-run fallback for Linux distributions without a complete Python 3.13."""

import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path

UV_VERSION = "0.9.30"
WHEELS = {
    "x86_64": "4366dd740ac9ad3ec50a58868a955b032493bb7d7e6ed368289e6ced8bbc70f3",
    "aarch64": "93049ba3c41fa2cc38b467cb78ef61b2ddedca34b6be924a5481d7750c8111c6",
}


def get_uv(folder):
    existing = shutil.which("uv")
    if existing:
        return existing
    digest = WHEELS.get(platform.machine())
    if not digest:
        raise RuntimeError("Install uv or Python 3.13 with venv for this processor.")
    print("Downloading the uv setup tool from PyPI…", flush=True)
    with urllib.request.urlopen(
        "https://pypi.org/pypi/uv/" + UV_VERSION + "/json", timeout=30
    ) as response:
        files = json.load(response)["urls"]
    url = next((f["url"] for f in files if f["digests"]["sha256"] == digest), "")
    if not url.startswith("https://files.pythonhosted.org/"):
        raise RuntimeError("Could not find the verified setup tool.")
    with urllib.request.urlopen(url, timeout=90) as response:
        wheel = response.read()
    if hashlib.sha256(wheel).hexdigest() != digest:
        raise RuntimeError("Setup tool verification failed.")
    binary = Path(folder) / "uv"
    with zipfile.ZipFile(io.BytesIO(wheel)) as archive:
        binary.write_bytes(archive.read("uv-" + UV_VERSION + ".data/scripts/uv"))
    binary.chmod(0o700)
    return str(binary)


def setup():
    base = Path(__file__).resolve().parent
    runtime = base / "runtime"
    runtime.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=runtime) as folder:
        env = dict(
            os.environ,
            UV_PYTHON_INSTALL_DIR=str(runtime / "python"),
            UV_CACHE_DIR=folder + "/cache",
            UV_PYTHON_BIN_DIR=str(runtime / "bin"),
            UV_LINK_MODE="copy",
            UV_SYSTEM_CERTS="true",
        )
        subprocess.run(
            [
                get_uv(folder),
                "--no-config",
                "--native-tls",
                "venv",
                "--python",
                "3.13",
                "--seed",
                str(base / ".venv"),
            ],
            cwd=base,
            env=env,
            check=True,
        )


if __name__ == "__main__":
    try:
        setup()
    except (
        OSError,
        RuntimeError,
        subprocess.CalledProcessError,
        ValueError,
        KeyError,
        zipfile.BadZipFile,
    ) as error:
        print("Setup could not finish.", error)
        print(
            "Check your connection and folder permissions, or install Python 3.13 with venv and retry."
        )
        raise SystemExit(1)
