# Sceneit

로블록스 플레이 영상과 상황 한 줄을 넣으면 AI가 장면을 고르고 한국어·영어 자막을 붙여 세로 쇼츠를 만듭니다. 브라우저에서 컷 순서와 자막을 직접 고친 뒤 1080×1920 MP4로 저장할 수 있습니다.

[![로블록스 왁뿌에서 젤리를 밟는 장면과 생성된 한글 자막](docs/demo/wakppu.jpg)](docs/demo/wakppu.mp4?raw=true)

**[왁뿌 완성 영상 보기 · 22초, 소리 있음](docs/demo/wakppu.mp4?raw=true)**
이 영상에는 ‘귀여움’ 자막 스타일을 사용했습니다. 게임마다 ‘박력’이나 ‘깔끔’을 직접 고르거나 자동 선택을 사용할 수 있습니다.

## macOS에서 시작하기

Git, Python 3.10 이상, 로그인한 Claude Code CLI가 필요합니다. AI 편집을 시작하면 영상에서 추출한 화면과 상황 설명을 Claude가 처리하며, 계정의 이용 방식에 따라 사용량이나 비용이 발생할 수 있습니다.

```sh
git clone https://github.com/penguin-in-forest/Sceneit.git
cd Sceneit
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/get_filmcraft.py
.venv/bin/python -m sceneit_fc.app
```

1. [로컬 편집 화면](http://localhost:8000)을 열고 **새 프로젝트**에서 원본 영상을 추가합니다.
2. 상황을 한 줄로 적습니다. 예를 들어 “왁뿌 맵에서 젤리, 뽁뽁이, 자판을 차례로 밟아봤어.” 한국어 게임 쇼츠에는 `roblox_ko` 프리셋을 선택하고 **시작**을 누릅니다.
3. 컷 미리보기를 확인하고 **자막 넣기**를 누릅니다. 자막을 확인한 뒤 **영상 뽑기 → MP4 받기**로 저장합니다.

설치 스크립트는 FilmCraft 0.19.0 CLI와 웹 편집기의 체크섬을 확인합니다. 다른 OS에서는 [FilmCraft](https://github.com/storytold/filmcraft)를 소스에서 빌드한 뒤 `SCENEIT_FC`에 CLI 경로를 지정하세요.

## 채팅 편집 화면

왼쪽은 FilmCraft 편집기(웹 버전, 데스크톱 앱과 같은 UI), 오른쪽은 채팅입니다. 데스크톱 앱은 필요 없습니다.

1. **컷 편집**: Claude가 원본을 0.5초 간격 화면으로 보고 쓸 구간을 고릅니다. FilmCraft 타임라인에 올려 왼쪽에 엽니다.
2. **자막**: 편집된 화면을 보고 자막 문구와 시간을 써서 자막 트랙으로 넣습니다.
3. **완성**: 서버에서 원래 크기로 렌더합니다(GPU).

단계마다 "좋아요"로 넘어가거나, 고칠 점을 채팅으로 말하면 그 단계를 다시 합니다(같은 Claude 대화를 이어 가서 빠르고 쌉니다).

왼쪽에서 직접 고친 뒤 위의 **편집 저장**(또는 ⌘S)을 누르면 서버의 `edit.fcproj`에 저장되고 최종 렌더에 그대로 들어갑니다.
- 자막을 채팅으로 다시 고치면 자막 트랙만 바뀌고, 직접 고친 컷 등은 남습니다. Claude는 직접 고친 자막 문구를 기준으로 고칩니다.
- 컷을 채팅으로 다시 고르면 프로젝트를 새로 만들기 때문에 직접 고친 내용은 사라집니다.
- 저장하지 않은 변경이 있으면 채팅·단계 버튼을 막습니다.

웹 편집기는 `/filmcraft/?host=parent`로 같은 서버에서 띄우고, 원본 영상과 프록시를 `/api/projects/<이름>/source|proxy/<번호>`로 넘깁니다.

**프록시(편집용 가벼운 사본)**: 웹 FilmCraft는 스레드가 하나라서 아이폰 HDR 원본을 그대로 재생하면 디코딩이 UI까지 막아 렉이 심합니다
(실측: 재생 중 화면 갱신 초당 8번, 표시 프레임 0). 그래서 새 프로젝트는 Claude가 컷을 고르는 동안 서버가 ¼ 크기 H.264 프록시
(`work/<이름>/proxy/`)를 만들어 프로젝트에 붙이고, 편집 화면은 프록시로 재생합니다(실측: 초당 60번, 누락 0).
렌더는 프록시가 붙어 있어도 원본으로 합니다. 프록시 없는 예전 프로젝트는 위의 **편집 화면 가볍게** 버튼이나 `run proxy <이름>`으로 붙입니다.
`bin/filmcraft-web`이 없으면 왼쪽은 절반 크기 미리보기 영상으로 대신합니다.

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

- 검사에 걸리면 문제 목록을 붙여 같은 Claude 대화로 한 번 다시 만들게 하고, 문제가 더 적은 쪽을 씁니다. 결과는 채팅 카드에 나옵니다.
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
| `sceneit_fc/sheets.py` | Claude가 보는 0.5초 간격 화면 시트 |
| `sceneit_fc/ai.py` | `claude -p` 호출, `--resume`로 대화 이어 가기 |
| `sceneit_fc/run.py` | 단계별 명령줄 |
| `sceneit_fc/app.py`, `web/index.html` | 채팅 편집 화면 (FilmCraft 웹 편집기 끼워 넣기, 저장 받기) |
| `sceneit_fc/prompts/` | 컷·자막·수정 프롬프트 |
| `sceneit_fc/assets/` | 기본 말투(style.md)·자막 규칙(rules.md)·자막 폰트 |
| `sceneit_fc/presets/`, `presets.py`, `checks.py`, `scenes.py` | 프리셋, 자동 검사, 장면 전환 감지 |
| `tests/` | 검사·프리셋 흐름 테스트 (`python -m unittest discover -s tests`) |

## 알아 둘 점

- FilmCraft는 아직 알파(0.19)입니다. 버전을 올릴 땐 `scripts/get_filmcraft.py`의 `VERSION`·`SHA256`을 함께 바꾸고 한 번 끝까지 돌려 보세요.
- 기본 자막 폰트는 나눔고딕 Bold입니다. 선택한 스타일에 따라 제목과 본문 폰트가 바뀝니다.
  웹 FilmCraft에는 한글 폰트가 없어서(그대로 두면 자막이 네모로 나옴), 편집 화면을 열 때 이 폰트를 넣은 그래픽 템플릿(`/api/fonts.fcgt`)을 한 번 적용해 등록합니다.
  서버 CLI는 `$HOME/Library/Fonts`를 읽으므로, CLI를 띄울 때만 HOME을 `work/.filmcraft/home`으로 바꿔 시스템에 설치하지 않고 씁니다.
  폰트 이름은 `fonts.list` 결과와 정확히 같아야 하고, 틀리면 경고 없이 다른 폰트로 그려집니다.
- 아이폰 HDR 원본도 그대로 읽습니다(SDR로 자동 변환). 렌더는 GPU를 쓰며, HDR 원본 20초 영상 기준 미리보기 약 20초, 최종 약 50초 걸립니다.


## 라이선스와 피드백

Sceneit 팀이 작성한 소스 코드와 문서는 [MIT 라이선스](LICENSE)로 제공합니다. 편집·렌더링에는 [FilmCraft](https://github.com/storytold/filmcraft)를 사용합니다. 설치 시 받는 FilmCraft 배포물에는 자체 라이선스와 고지가 포함되어 있습니다. 동봉한 [글꼴과 개별 라이선스](sceneit_fc/assets/fonts)는 각 저작권자의 조건을 따릅니다. 왁뿌 데모 영상·음원은 팀이 공개 허락을 받은 시연 자료이며 코드의 MIT 적용 범위에서 제외합니다.

설치나 편집에서 막힌 단계가 있으면 [GitHub Issues](https://github.com/penguin-in-forest/Sceneit/issues)에 사용한 OS, 실행 단계와 오류 메시지를 남겨 주세요.
