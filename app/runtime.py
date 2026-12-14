"""Identify the backend code actually loaded by this local server process."""
import hashlib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_TITLE = 'KomaBanana 3 - Comic Studio'


def source_revision(root: Path = PROJECT_ROOT) -> str:
    # Creative work, reference photos, and credentials never enter this digest.
    digest = hashlib.sha256()
    paths = [*root.joinpath('app').rglob('*.py'), root / 'run.py', root / 'requirements.txt']
    for path in sorted(paths):
        if path.is_file():
            digest.update(str(path.relative_to(root)).encode())
            digest.update(b'\0')
            digest.update(path.read_bytes())
    return digest.hexdigest()


LOADED_SOURCE_REVISION = source_revision()


def runtime_info() -> dict:
    disk_revision = source_revision()
    return dict(app=APP_TITLE, source_revision=LOADED_SOURCE_REVISION,
                disk_revision=disk_revision, restart_required=disk_revision != LOADED_SOURCE_REVISION)
