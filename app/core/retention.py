import asyncio
import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.core.jobs import JobManager

logger = logging.getLogger(__name__)

# A API nunca apagava o que gerava: em 07/12/2026 o volume tinha 4,9 GB em
# 206 áudios e 193 vídeos desde 12/09. Além do disco, cada arquivo mexido
# vira page cache cobrado do container, e o EasyPanel mostrava 716 MB de
# memória para um processo de 80 MB.
ARTIFACT_DIRS = ("audios", "videos", "uploads", "temp_video")


def remove_files_older_than(storage_dir: Path, cutoff: datetime) -> int:
    removed = 0
    for name in ARTIFACT_DIRS:
        folder = storage_dir / name
        if not folder.is_dir():
            continue
        for file in folder.iterdir():
            if not file.is_file():
                continue
            modified = datetime.fromtimestamp(file.stat().st_mtime, tz=UTC)
            if modified < cutoff:
                file.unlink(missing_ok=True)
                removed += 1
    return removed


async def purge_expired(manager: JobManager, storage_dir: Path, max_age: timedelta) -> None:
    cutoff = datetime.now(UTC) - max_age
    jobs = await manager.forget_finished_before(cutoff)
    files = remove_files_older_than(storage_dir, cutoff)
    if jobs or files:
        logger.info("Limpeza: %d tarefas e %d arquivos com mais de %s removidos.", jobs, files, max_age)


async def run_retention_loop(
    manager: JobManager, storage_dir: Path, max_age: timedelta, interval: timedelta
) -> None:
    while True:
        try:
            await purge_expired(manager, storage_dir, max_age)
        except Exception:
            logger.exception("Falha na limpeza de arquivos antigos.")
        await asyncio.sleep(interval.total_seconds())
