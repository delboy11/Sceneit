"""filmcraft-cli를 공식 GitHub 릴리스에서 받아 bin/ 에 둔다. 버전과 SHA-256을 고정해 검사한다.

    python scripts/get_filmcraft.py

macOS(universal) 전용. 다른 OS는 소스에서 빌드:
    git clone https://github.com/storytold/filmcraft && cd filmcraft && cargo build --release -p filmcraft-cli
    그리고 SCENEIT_FC=<빌드된 filmcraft-cli 경로> 로 지정.
"""
import hashlib
import platform
import shutil
import ssl
import sys
import urllib.request
import zipfile
from pathlib import Path

VERSION = "0.19.0"
ASSET = f"filmcraft-cli-{VERSION}-macos-universal.zip"
SHA256 = "1461679ccbef12e3f343ef24cce48b1ed473bb6285da8acdb3f8c2368cb7d3cd"
URL = f"https://github.com/storytold/filmcraft/releases/download/v{VERSION}/{ASSET}"
BIN = Path(__file__).resolve().parent.parent / "bin"


def context():
    try:
        import certifi  # python.org 파이썬은 시스템 인증서를 못 읽을 때가 있다

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def main():
    if platform.system() != "Darwin":
        sys.exit("macOS 전용입니다. 다른 OS는 이 파일 맨 위 설명대로 소스에서 빌드하세요.")
    BIN.mkdir(exist_ok=True)
    zpath = BIN / ASSET
    if not zpath.exists():
        print(f"받는 중: {URL}")
        with urllib.request.urlopen(URL, context=context()) as r, open(zpath.with_suffix(".part"), "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        zpath.with_suffix(".part").rename(zpath)
    digest = hashlib.sha256(zpath.read_bytes()).hexdigest()
    if digest != SHA256:
        zpath.unlink()
        sys.exit(f"SHA-256 불일치({digest}). 받은 파일을 지웠습니다.")
    with zipfile.ZipFile(zpath) as z:
        z.extractall(BIN)
    target = BIN / ASSET.removesuffix(".zip") / "filmcraft-cli"
    target.chmod(0o755)
    link = BIN / "filmcraft-cli"
    link.unlink(missing_ok=True)
    link.symlink_to(target.relative_to(BIN))
    zpath.unlink()
    print(f"준비됨: {link} (FilmCraft {VERSION})")


if __name__ == "__main__":
    main()
