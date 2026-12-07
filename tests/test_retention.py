import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.core.jobs import JobManager
from app.core.models import JobStatus
from app.core.retention import purge_expired


def _age(path: Path, days: int) -> None:
    when = (datetime.now(UTC) - timedelta(days=days)).timestamp()
    os.utime(path, (when, when))


@pytest.mark.asyncio
async def test_purge_expired_remove_so_o_que_passou_do_prazo(tmp_path: Path) -> None:
    manager = JobManager(tmp_path)
    old_done = await manager.create_job(title="velho concluído")
    old_running = await manager.create_job(title="velho em andamento")
    recent_done = await manager.create_job(title="recente")

    await manager.update_job_status(old_done.id, JobStatus.COMPLETED, "ok")
    await manager.update_job_status(old_running.id, JobStatus.GENERATING_AUDIO, "gerando")
    await manager.update_job_status(recent_done.id, JobStatus.COMPLETED, "ok")
    long_ago = datetime.now(UTC) - timedelta(days=40)
    old_done.updated_at = long_ago
    old_running.updated_at = long_ago

    (tmp_path / "audios").mkdir()
    (tmp_path / "videos").mkdir()
    old_audio = tmp_path / "audios" / "old.mp3"
    new_video = tmp_path / "videos" / "new.mp4"
    old_audio.write_bytes(b"x")
    new_video.write_bytes(b"x")
    _age(old_audio, 40)

    await purge_expired(manager, tmp_path, timedelta(days=30))

    assert await manager.get_job(old_done.id) is None
    assert not (tmp_path / "jobs" / f"{old_done.id}.json").exists()
    assert await manager.get_job(old_running.id) is not None
    assert await manager.get_job(recent_done.id) is not None
    assert not old_audio.exists()
    assert new_video.exists()
