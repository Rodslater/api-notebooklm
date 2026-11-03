import shutil

import imageio_ffmpeg


def get_ffmpeg_path() -> str:
    """Retorna o caminho do executável do FFmpeg (sistema ou empacotado)."""
    system_path = shutil.which("ffmpeg")
    if system_path:
        return system_path
    return imageio_ffmpeg.get_ffmpeg_exe()
