import asyncio
import os
import shutil
from datetime import datetime
from typing import Union

from pytdbot import types

from src import BACKUP_FOLDER


async def run_mongodump(uri: str, format_db: str = "gz") -> Union[str, types.Error]:
    """
    Dumps a MongoDB backup in the specified format.

    Args:
        uri: MongoDB connection URI.
        format_db: Either 'gz' for archive.gz or 'json' for bson/metadata zip.

    Returns:
        Path to the backup file, or types.Error on failure.
    """
    os.makedirs(BACKUP_FOLDER, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dump_folder = None
    backup_path = None

    if format_db == "gz":
        backup_path = f"{BACKUP_FOLDER}/mongo_backup_{timestamp}.gz"
        args = ["mongodump", f"--uri={uri}", f"--archive={backup_path}", "--gzip"]
    elif format_db == "json":
        dump_folder = f"{BACKUP_FOLDER}/mongo_backup_{timestamp}"
        args = ["mongodump", f"--uri={uri}", f"--out={dump_folder}"]
    else:
        return types.Error(code=400, message="Invalid format")

    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    _, stderr = await proc.communicate()

    if proc.returncode != 0:
        err_msg = stderr.decode(errors="replace").strip() or "mongodump failed"
        if dump_folder and os.path.exists(dump_folder):
            shutil.rmtree(dump_folder, ignore_errors=True)
        if backup_path and os.path.exists(backup_path):
            os.remove(backup_path)
        return types.Error(code=400, message=err_msg)

    if format_db == "json":
        zip_path = f"{dump_folder}.zip"
        shutil.make_archive(dump_folder, "zip", dump_folder)
        shutil.rmtree(dump_folder, ignore_errors=True)
        return zip_path

    return backup_path


async def run_mongorestore(uri: str, backup_path: str) -> Union[types.Ok, types.Error]:
    """
    Restores a MongoDB backup from a .gz archive, .zip archive, or folder.

    Args:
        uri: MongoDB connection URI.
        backup_path: Path to the backup file (.gz or .zip) or folder.

    Returns:
        types.Ok on success, or types.Error on failure.
    """
    unzip_dir = None
    try:
        lower_path = backup_path.lower()
        if lower_path.endswith(".gz"):
            args = ["mongorestore", f"--uri={uri}", f"--archive={backup_path}", "--gzip"]
        elif lower_path.endswith(".zip"):
            unzip_dir = backup_path[:-4]
            shutil.unpack_archive(backup_path, unzip_dir)
            args = ["mongorestore", f"--uri={uri}", unzip_dir]
        else:
            args = ["mongorestore", f"--uri={uri}", backup_path]

        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        _, stderr = await proc.communicate()

        if proc.returncode != 0:
            err_msg = stderr.decode(errors="replace").strip() or "mongorestore failed"
            return types.Error(code=400, message=err_msg)

        return types.Ok()
    finally:
        if unzip_dir and os.path.exists(unzip_dir):
            shutil.rmtree(unzip_dir, ignore_errors=True)
