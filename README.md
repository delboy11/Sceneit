# Sceneit

로블록스 플레이 영상과 상황 한 줄을 넣으면 AI가 장면을 고르고 한국어 또는 영어 자막을 붙입니다. 브라우저에서 컷 순서와 자막을 고친 뒤 1080×1920 세로 MP4로 저장할 수 있습니다.

[![왁뿌에서 젤리를 밟는 장면에 ‘귀여움’ 스타일 한글 자막을 적용한 예시](docs/demo/wakppu.jpg)](docs/demo/wakppu.mp4?raw=true)

[왁뿌 플레이로 만든 쇼츠 보기 · 22초, 소리 있음](docs/demo/wakppu.mp4?raw=true)

## macOS에서 시작하기

Git, Python 3.10 이상, 로그인한 Claude Code CLI가 필요합니다.

```sh
git clone https://github.com/penguin-in-forest/Sceneit.git
cd Sceneit
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/get_filmcraft.py
.venv/bin/python -m sceneit_fc.app
```

터미널을 열어 둔 채 브라우저에서 [로컬 편집 화면](http://localhost:8000)을 엽니다. 다른 운영체제에서는 [FilmCraft CLI 빌드 안내](scripts/get_filmcraft.py)를 참고하세요.

## 첫 쇼츠 만들기

1. **새 프로젝트**에서 원본 영상을 추가하고 상황을 한 줄 적습니다. 예를 들어 “왁뿌에서 젤리, 뽁뽁이, 자판을 차례로 밟아 봤어.”
2. 한국어 쇼츠는 `roblox_ko`, 영어 쇼츠는 `roblox_en` 프리셋을 선택합니다. 자막 스타일을 고르거나 자동 선택으로 두고 **시작**을 누릅니다.
3. 컷 미리보기를 보고 **좋아요, 자막 넣기**를 누릅니다. 편집기에서 컷과 자막을 직접 고치면 **편집 저장**을 누르세요. 채팅으로 “마지막 자막을 짧게 해줘”처럼 수정을 요청할 수도 있습니다.
4. **좋아요, 영상 뽑기**를 누르고 완성된 MP4를 내려받습니다. 미리보기에는 가벼운 영상 사본을 쓰고, 최종 출력에는 원본을 사용합니다.

명령줄에서도 같은 편집을 실행할 수 있습니다.

```sh
.venv/bin/python -m sceneit_fc.run all gameplay --video clip.mp4 --preset roblox_ko --situation "왁뿌에서 젤리를 밟아 봤어"
```

## 편집 전에 알아두기

- **AI 사용량** · AI 편집을 시작하면 영상에서 추출한 화면과 상황 설명을 Claude가 처리합니다. 계정의 이용 방식에 따라 사용량이 차감되거나 비용이 발생할 수 있습니다.
- **수정 내용 저장** · 자막만 다시 생성하면 직접 고친 컷이 유지됩니다. 컷을 다시 생성하면 타임라인이 새로 만들어져 직접 편집한 내용이 사라집니다.

## 라이선스와 피드백

Sceneit 코드와 문서는 [MIT 라이선스](LICENSE)를 따릅니다. 편집·렌더링에 사용하는 [FilmCraft](https://github.com/storytold/filmcraft)와 [동봉한 글꼴](sceneit_fc/assets/fonts)에는 각각의 라이선스가 적용됩니다. 왁뿌 데모 영상과 음원은 공개 허락을 받은 시연 자료로, MIT 라이선스 적용 대상에서 제외합니다.

설치나 편집 중 문제가 생기면 사용한 운영체제, 막힌 단계와 오류 메시지를 [GitHub Issues](https://github.com/penguin-in-forest/Sceneit/issues)에 알려 주세요.
