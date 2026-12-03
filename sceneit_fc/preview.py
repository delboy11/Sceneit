"""현재 편집 프로젝트의 미리보기를 필요할 때 만들고 재사용한다."""
import re
import tempfile
import threading
from pathlib import Path

from . import fc, run

_LOCKS = {}
_LOCKS_GUARD = threading.Lock()
_CACHE_LIMIT = 3


def revision(cfg):
    project = run.project_file(cfg)
    try:
        stat = project.stat()
    except FileNotFoundError:
        return None
    return f"{stat.st_mtime_ns:x}-{stat.st_size:x}"


def prepare(cfg, version=None):
    """완성된 고정 파일을 반환한다. 오래된 버전이 지워졌으면 다시 로드하도록 알린다."""
    project = run.project_file(cfg)
    with _LOCKS_GUARD:
        lock = _LOCKS.setdefault(str(project), threading.Lock())
    with lock:
        current = revision(cfg)
        if current is None:
            raise ValueError("컷 편집이 끝난 뒤 미리보기를 열어 주세요.")
        version = version or current
        if not re.fullmatch(r"[0-9a-f]+-[0-9a-f]+", version):
            raise ValueError("미리보기 버전이 올바르지 않아요.")
        cache = project.parent / ".sceneit-preview"
        output = cache / f"preview-{version}.mp4"
        if output.is_file():
            return output
        if version != current:
            raise ValueError("편집 내용이 바뀌었어요. 최신 미리보기를 열어 주세요.")
        cache.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache) as folder:
            draft = Path(folder) / "edit.fcproj"
            draft.write_bytes(project.read_bytes())
            if revision(cfg) != current:
                raise ValueError("편집 내용이 바뀌었어요. 최신 미리보기를 열어 주세요.")
            rendered = Path(folder) / "preview.mp4"
            fc.export_video(draft, rendered, preview=True)
            if revision(cfg) != current:
                raise ValueError("편집 내용이 바뀌었어요. 최신 미리보기를 열어 주세요.")
            rendered.replace(output)
        previous = sorted(
            (p for p in cache.glob("preview-*.mp4") if p != output),
            key=lambda p: p.stat().st_mtime_ns, reverse=True,
        )
        for stale in previous[_CACHE_LIMIT - 1:]:
            stale.unlink(missing_ok=True)
        return output
