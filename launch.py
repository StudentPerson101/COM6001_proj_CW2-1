"""Local launcher. Run using the installation's Python 3.13 environment."""

import importlib.metadata as packages
import os
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

BASE = Path(__file__).resolve().parent


def dependencies():
    if sys.version_info[:2] != (3, 13) or sys.prefix == sys.base_prefix:
        raise RuntimeError("Use a Python 3.13 virtual environment.")
    required = BASE / "requirements.txt"
    for line in required.read_text().splitlines():
        name, version = line.split("==")
        try:
            if packages.version(name) == version:
                continue
        except packages.PackageNotFoundError:
            pass
        print(
            "Installing missing or updated dependencies. Internet access may be required."
        )
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(required)], check=True
        )
        break


def lock_instance(folder):
    folder.mkdir(exist_ok=True, parents=True)
    handle = (folder / "instance.lock").open("a+b")
    handle.seek(0)
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return handle


def prepare():
    from django.apps import apps
    from django.conf import settings
    from django.core.management import call_command
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor
    from mdi.reference_data import check_installed

    db = settings.DATABASES["default"]["NAME"]
    marker = settings.DATA.parent / "runtime" / "installed"
    if marker.exists() and (not db.exists() or not db.stat().st_size):
        raise RuntimeError(
            "Expected database missing. Restore the data folder before restarting."
        )
    existing = db.exists() and db.stat().st_size
    if existing:
        with connection.cursor() as c:
            if (
                c.execute("PRAGMA quick_check").fetchall() != [("ok",)]
                or c.execute("PRAGMA foreign_key_check").fetchone()
            ):
                raise RuntimeError(
                    "Database integrity check failed. Restore a verified backup."
                )
            if "django_migrations" not in connection.introspection.table_names():
                raise RuntimeError(
                    "Unrecognised database. Keep the original file and review the guide."
                )
    executor = MigrationExecutor(connection)
    if executor.migration_plan(executor.loader.graph.leaf_nodes()):
        if existing:
            backup = settings.DATA / f"before-upgrade-{time.time_ns()}.sqlite3"
            target = sqlite3.connect(backup)
            try:
                connection.connection.backup(target)
                if (
                    target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
                    or target.execute("PRAGMA foreign_key_check").fetchone()
                ):
                    raise RuntimeError("Backup did not verify. Upgrade cancelled.")
            finally:
                target.close()
        try:
            call_command("migrate", interactive=False, verbosity=0)
        except Exception:
            connection.close()
            raise
    check_installed(apps)
    marker.touch()
    connection.close()


def run():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mdi_config.settings")
    folder = (
        Path(os.environ.get("MDI_DATA", BASE / "data")).resolve().parent / "runtime"
    )
    with lock_instance(folder):
        dependencies()
        from mdi_config.lifecycle import delivered
        from mdi_config.wsgi import application
        from waitress import create_server

        prepare()
        server = create_server(
            application, host="127.0.0.1", port=0, asyncore_loop_timeout=0.1
        )
        worker = threading.Thread(target=server.run, daemon=True)
        worker.start()
        try:
            url = f"http://127.0.0.1:{server.effective_port}/"
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(url, timeout=5) as page:
                if b"Motivation Dimension" not in page.read():
                    raise RuntimeError("Readiness check failed.")
            print("Ready. Paste into a local browser:", url, flush=True)
            if input("Open in default browser? (y/n) ").strip().lower() in ("y", "yes"):
                try:
                    webbrowser.open(url)
                except (webbrowser.Error, OSError):
                    print("Open the displayed URL manually.")
            print("Use Close Application or Ctrl+C to stop.", flush=True)
            delivered.wait()
        except KeyboardInterrupt:
            print("Stopping MDI.")
        finally:
            server.task_dispatcher.shutdown(cancel_pending=False, timeout=10)

            def stop():
                for channel in list(server.active_channels.values()):
                    channel.close()
                server.close()

            server.trigger.pull_trigger(stop)
            worker.join(5)


if __name__ == "__main__":
    try:
        run()
    except RuntimeError as error:
        print(error)
        sys.exit(1)
    except Exception as error:
        print(
            "Startup failed.",
            type(error).__name__,
            "Check for another instance, permissions and storage. Preserve data.",
        )
        sys.exit(1)
