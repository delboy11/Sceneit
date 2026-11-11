"""FilmCraft를 공식 GitHub 릴리스에서 받아 bin/ 에 둔다. 버전과 SHA-256을 고정해 검사한다.

    python scripts/get_filmcraft.py

- bin/filmcraft-cli : 헤드리스 엔진(원본 읽기·컷·자막·렌더). macOS(universal) 전용
- bin/filmcraft-web : 브라우저용 FilmCraft(채팅 화면 왼쪽 편집기). OS 상관없음

다른 OS의 CLI는 소스에서 빌드:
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
BASE = f"https://github.com/storytold/filmcraft/releases/download/v{VERSION}"
ASSETS = {
    # zip 이름: (SHA-256, bin/ 아래 링크 이름, 압축 푼 폴더 안 대상)
    f"filmcraft-cli-{VERSION}-macos-universal.zip": (
        "1461679ccbef12e3f343ef24cce48b1ed473bb6285da8acdb3f8c2368cb7d3cd",
        "filmcraft-cli",
        "filmcraft-cli",
    ),
    f"filmcraft-web-{VERSION}.zip": (
        "3215de38749b38126e5c12ace0cbb6ab8412cd59a6773f4d302bf9ff09edb22a",
        "filmcraft-web",
        "",
    ),
}
BIN = Path(__file__).resolve().parent.parent / "bin"


def context():
    try:
        import certifi  # python.org 파이썬은 시스템 인증서를 못 읽을 때가 있다

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def fetch(asset, sha):
    zpath = BIN / asset
    if not zpath.exists():
        print(f"받는 중: {BASE}/{asset}")
        part = zpath.with_suffix(".part")
        with urllib.request.urlopen(f"{BASE}/{asset}", context=context()) as r, open(part, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        part.rename(zpath)
    digest = hashlib.sha256(zpath.read_bytes()).hexdigest()
    if digest != sha:
        zpath.unlink()
        sys.exit(f"{asset}: SHA-256 불일치({digest}). 받은 파일을 지웠습니다.")
    return zpath


def install(asset, sha, link_name, inner):
    zpath = fetch(asset, sha)
    folder = BIN / asset.removesuffix(".zip")
    shutil.rmtree(folder, ignore_errors=True)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(BIN)
    target = folder / inner if inner else folder
    if inner:
        target.chmod(0o755)
    link = BIN / link_name
    if link.is_symlink() or link.exists():
        link.unlink()
    link.symlink_to(target.relative_to(BIN))
    zpath.unlink()
    print(f"준비됨: {link}")


def main():
    BIN.mkdir(exist_ok=True)
    for asset, (sha, link_name, inner) in ASSETS.items():
        if "macos" in asset and platform.system() != "Darwin":
            print(f"건너뜀: {asset} (macOS 전용. 이 파일 맨 위 설명대로 CLI를 소스에서 빌드하세요)")
            continue
        install(asset, sha, link_name, inner)
    print(f"FilmCraft {VERSION}")


if __name__ == "__main__":
    main()
