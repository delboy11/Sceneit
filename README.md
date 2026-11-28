# Sceneit FC

**[Mac 앱 다운로드 (.zip)](https://github.com/penguin-in-forest/Sceneit/releases/download/v0.1.0/Sceneit-macos-arm64.zip)** · Apple Silicon(M 시리즈), macOS 14 이상

ZIP을 풀고 `Sceneit.app`을 두 번 클릭하세요. 편집기가 열리면 **로그인 없이 샘플 편집해 보기**로 바로 시작할 수 있습니다.

촬영 원본과 상황 한 줄을 넣으면 선택한 AI가 컷을 고르고 자막을 써서 세로 숏폼(1080x1920)을 만들어 주는 도구.
[Sceneit](https://github.com/penguin-in-forest/Sceneit)의 편집·렌더 엔진(Remotion, ffmpeg)을
[FilmCraft](https://github.com/storytold/filmcraft)(오픈소스 NLE, MIT/Apache-2.0)로 통째로 바꾼 버전입니다.

- 영상 읽기·자르기·HDR 변환·흐린 배경·자막·렌더를 전부 `filmcraft-cli` 한 실행 파일로 합니다. Node, 크롬, ffmpeg가 필요 없습니다.
- 결과는 FilmCraft 프로젝트(`work/<이름>/edit.fcproj`)이고, 미리보기의 **타임라인 편집**에서 컷과 자막을 직접 다듬을 수 있습니다.
- 자막은 꾸미지 않습니다. 나눔고딕 Bold 흰 글씨 + 검은 테두리, 아래 가운데, 한 가지 크기. 기본 스타일에서는 AI가 문구와 시간을 정합니다.

## Mac에서 처음 편집하기

공식 Release의 Mac 앱은 Developer ID로 서명하고 Apple 공증을 받았습니다.

앱이 열리면 기본 브라우저에서 편집할 수 있습니다. **로그인 없이 샘플 편집해 보기**에서 컷이나 자막을 바꾸고 **편집 저장 → 영상 뽑기 → MP4 받기**를 눌러 보세요. 작업은 Mac의 `~/Library/Application Support/Sceneit/work`에 보관됩니다.

내 영상을 편집하려면 새 프로젝트에서 영상을 고르고 상황을 한 줄 적은 뒤 상단 **모델 선택**을 여세요. 버튼 아래 드롭다운에서 **ChatGPT**, **Claude**, **API** 중 하나를 고르세요. 새 프로젝트의 기본값과 이미 열린 프로젝트의 선택은 따로 저장됩니다.

- **Claude 연결**은 Claude Code를 통해 Anthropic 계정으로 로그인합니다.
- **GPT 연결**은 Codex를 통해 ChatGPT 계정으로 로그인합니다. 두 연결 모두 해당 계정의 드롭다운에서 공식 도구 설치와 로그인을 시작할 수 있습니다.
- **API**에서는 이미지 입력을 지원하는 모델 ID를 입력하세요. GPT는 OpenAI, Claude는 Anthropic, Kimi는 Moonshot, DeepSeek는 DeepSeek로 연결됩니다. OpenRouter는 `공급자/모델` 형태의 ID와 OpenRouter 키를 사용합니다. 공급자는 직접 고를 수도 있습니다. 키 입력란에 표시된 회사의 키를 넣고 **모델 사용**을 누르세요. 키는 앱을 종료하면 지워지며 실제 편집 요청에는 해당 API 요금이 적용됩니다.

컷 선택·자막 생성·채팅 수정 시 해당 회사에 영상 프레임과 편집 문맥이 전달됩니다. 편집기에서 직접 수정하고 MP4를 뽑는 작업은 로컬에서 진행됩니다.

## 소스에서 실행하기 (macOS)

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/get_filmcraft.py   # bin/filmcraft-cli + bin/filmcraft-web (FilmCraft 0.19.0, SHA-256 검사)
```

명령줄의 기본 연결은 Claude Code입니다. GPT는 `--model codex:`, OpenAI API는 `--model openai:gpt-4.1-mini`와 환경 변수 `OPENAI_API_KEY`로도 사용할 수 있습니다.
다른 OS는 FilmCraft를 소스에서 빌드하고 `SCENEIT_FC=<filmcraft-cli 경로>`를 지정하세요.

Mac 앱을 직접 빌드하려면 [macOS 패키징 안내](macos/README.md)를 참고하세요.

## 채팅 편집 화면

```sh
.venv/bin/python -m sceneit_fc.app      # http://localhost:8000
```

왼쪽에서 영상을 재생하고 오른쪽에서 컷과 자막을 확인합니다. **타임라인 편집**을 누르면 FilmCraft의 상세 편집기가 열립니다.

1. **컷 편집**: 선택한 AI가 원본을 0.5초 간격 화면으로 보고 쓸 구간을 고릅니다. FilmCraft 타임라인에 올리고 미리보기를 제공합니다.
2. **자막**: 편집된 화면을 보고 자막 문구와 시간을 써서 자막 트랙으로 넣습니다.
3. **완성**: 서버에서 원래 크기로 렌더합니다(GPU).

단계마다 "좋아요"로 넘어가거나, 고칠 점을 채팅으로 말하면 그 단계를 다시 합니다.

**타임라인 편집**에서 고친 뒤 위의 **편집 저장**(또는 ⌘S)을 누르면 서버의 `edit.fcproj`에 저장되고 최종 렌더에 그대로 들어갑니다.

자막 단계에서 **따라가는 반응 자막**을 누르고 시작 시점을 고릅니다. 장면에서 캐릭터의 눈처럼 무늬가 뚜렷한 곳을 찍고, 짧은 문구와 표시 시간(1~3초)을 정하세요. 선택한 무늬를 초당 10번 찾아 FilmCraft 그래픽의 위치 키프레임으로 저장합니다. 컷이 끝나거나 대상이 가려져 위치를 구분하기 어려워지면 일찍 멈춥니다. 편집 화면에서 결과를 확인하고 **영상 뽑기**로 MP4를 저장할 수 있습니다.

- 자막을 채팅으로 다시 고치면 자막 트랙만 바뀌고, 직접 고친 컷 등은 남습니다. 선택한 AI는 직접 고친 자막 문구를 기준으로 고칩니다.
- 컷을 채팅으로 다시 고르면 프로젝트를 새로 만들기 때문에 직접 고친 내용은 사라집니다.
- 저장하지 않은 변경이 있으면 채팅·단계 버튼을 막습니다.

웹 편집기는 `/filmcraft/?host=parent`로 같은 서버에서 띄우고, 원본 영상과 프록시를 `/api/projects/<이름>/source|proxy/<번호>`로 넘깁니다.

**프록시(편집용 가벼운 사본)**: 웹 FilmCraft는 스레드가 하나라서 아이폰 HDR 원본을 그대로 재생하면 디코딩이 UI까지 막아 렉이 심합니다
(실측: 재생 중 화면 갱신 초당 8번, 표시 프레임 0). 그래서 새 프로젝트는 AI가 컷을 고르는 동안 서버가 ¼ 크기 H.264 프록시
(`work/<이름>/proxy/`)를 만들어 프로젝트에 붙이고, 편집 화면은 프록시로 재생합니다(실측: 초당 60번, 누락 0).
렌더는 프록시가 붙어 있어도 원본으로 합니다. 프록시 없는 예전 프로젝트는 위의 **편집 화면 가볍게** 버튼이나 `run proxy <이름>`으로 붙입니다.
`bin/filmcraft-web`이 없으면 타임라인 편집 없이 미리보기와 채팅 편집을 사용할 수 있습니다.

## 명령줄

```sh
.venv/bin/python -m sceneit_fc.run all 이름 --video a.mov [--video b.mov] --situation "상황 한 줄"
```

단계별: `new` → `prep`(원본 시트) → `plan`(컷 고르기) → `cut`(타임라인) → `subs`(자막) → `render`.
그 밖에 `build`(plan.json·subs.json으로 프로젝트 다시 만들기), `captions`(subs.json을 자막 트랙으로만 다시 넣기), `proxy`(편집 화면용 프록시 만들어 붙이기), `preview`(절반 크기 미리보기).

| 옵션 | 값 |
|---|---|
| `--cut` | `minimal` 원본 흐름 유지(기본) / `paced` 짧은 컷으로 재구성 |
| `--layout` | `auto`(기본) / `cover` 세로로 꽉 채움 / `fit` 가운데 + 흐린 배경 |
| `--preset` | `roblox_ko` / `roblox_en` (아래) |
| `--length` | 목표 길이(초), 기본 `15~30` (프리셋이 있으면 프리셋 값) |

## 프리셋

채팅 화면의 새 프로젝트 양식이나 `--preset`으로 고릅니다. 말투(style.md)·규칙(rules.md)·기본값·자막 트랙 모양·자동 검사를 한 번에 정합니다.
`roblox_ko`·`roblox_en`은 2026-11 인스타 로블록스 릴스 조사 결과로, [Sceneit](https://github.com/delboy11/Sceneit)에서 옮겨 왔습니다.

| | roblox_ko | roblox_en |
|---|---|---|
| 길이 | 20~30초 | 45~60초 |
| 컷 | `rhythm`: 10~20초마다 장면 전환 | `flow`: 흐름대로 3~8초마다 |
| 화면 | 가로 원본은 가운데 + 검은 여백 | 같음 |
| 자동 검사 | 길이, 장면 전환 리듬, 본문 자막 75% 이상·3초 넘는 빈 구간, 제목 점검 | 길이 |

- 검사에 걸리면 문제 목록을 붙여 같은 연결로 한 번 다시 만들게 하고, 문제가 더 적은 쪽을 씁니다. 결과는 채팅 카드에 나옵니다.
- 자막은 역할마다 FilmCraft 자막 트랙 하나로 들어갑니다: **제목**(위쪽 고정 큰 글씨), **본문**(아래쪽, `roblox_en`은 가운데 큰 글씨), **반응**(화면 40%쯤 작은 글씨), **라벨**.
  트랙마다 모양이 하나라서, Sceneit판에 있던 자막별 색(노란 펀치라인, 화자별 색), 배경 박스, 등장 효과는 없습니다.
- 인스타 설명란(해시태그 포함)을 `work/<이름>/caption.txt`와 채팅 카드에 남깁니다.
- 장면 전환은 ffmpeg 대신 FilmCraft의 Scene Edit Detection(민감도 50)으로 셉니다. 로블록스 테스트 영상 2개에서 실제 컷 경계를 오탐 없이 찾았고,
  조사 때 쓴 ffmpeg 기준(scene > 0.35)은 대부분 놓쳤습니다. 그래서 조사에서 나온 "10~20초마다 한 번" 기준은 실제보다 느슨하게 잡혔을 수 있습니다.

## 파일

| 경로 | 내용 |
|---|---|
| `sceneit_fc/fc.py` | filmcraft-cli 호출 (probe, 명령 스크립트 실행, 프레임 뽑기, 렌더) |
| `sceneit_fc/timeline.py` | plan.json·subs.json → FilmCraft 프로젝트 (컷 배치, 화면 맞춤, 블러 배경, 자막 트랙) |
| `sceneit_fc/sheets.py` | AI가 보는 0.5초 간격 화면 시트 |
| `sceneit_fc/ai.py`, `connections.py` | 계정 및 API 연결 설정, 컷·자막·수정 요청 전달 |
| `sceneit_fc/run.py` | 단계별 명령줄 |
| `sceneit_fc/app.py`, `web/index.html` | 채팅 편집 화면 (FilmCraft 웹 편집기 끼워 넣기, 저장 받기) |
| `sceneit_fc/prompts/` | 컷·자막·수정 프롬프트 |
| `sceneit_fc/assets/` | 기본 말투(style.md)·자막 규칙(rules.md)·자막 폰트 |
| `sceneit_fc/presets/`, `presets.py`, `checks.py`, `scenes.py` | 프리셋, 자동 검사, 장면 전환 감지 |
| `tests/` | 검사·프리셋 흐름 테스트 (`python -m unittest discover -s tests`) |

## 알아 둘 점

- FilmCraft는 아직 알파(0.19)입니다. 버전을 올릴 땐 `scripts/get_filmcraft.py`의 `VERSION`·`SHA256`을 함께 바꾸고 한 번 끝까지 돌려 보세요.
- 자막 폰트는 `sceneit_fc/assets/fonts/NanumGothic-Bold.ttf`(SIL OFL 1.1, `OFL-NanumGothic.txt`)입니다.
  웹 FilmCraft에는 한글 폰트가 없어서(그대로 두면 자막이 네모로 나옴), 편집 화면을 열 때 이 폰트를 넣은 그래픽 템플릿(`/api/fonts.fcgt`)을 한 번 적용해 등록합니다.
  서버 CLI는 `$HOME/Library/Fonts`를 읽으므로, CLI를 띄울 때만 HOME을 `work/.filmcraft/home`으로 바꿔 시스템에 설치하지 않고 씁니다.
  폰트 이름은 `fonts.list` 결과와 정확히 같아야 하고, 틀리면 경고 없이 다른 폰트로 그려집니다.
- 아이폰 HDR 원본도 그대로 읽습니다(SDR로 자동 변환). 렌더는 GPU를 쓰며, HDR 원본 20초 영상 기준 미리보기 약 20초, 최종 약 50초 걸립니다.
