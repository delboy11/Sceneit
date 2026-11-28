# Mac 앱 빌드

v0.1.0은 Apple Silicon Mac에서 python.org CPython 3.13.7, PyInstaller 6.22.3, Swift 컴파일러와 macOS SDK로 빌드했습니다. 저장소 루트에서 실행합니다. 빌드 경로는 비어 있어야 합니다.

```sh
build_root=$(mktemp -d)
PIP_CONSTRAINT="$PWD/macos/build-constraints.txt" python3.13 scripts/build_macos.py \
  --build-dir "$build_root/build" --output "$build_root/local"
open "$build_root/local/Sceneit.app"
```

빌드 과정에서 공식 FilmCraft 0.19.0을 SHA-256으로 검증해 내려받고 내장 서버의 자체 테스트를 실행합니다. 로컬 ZIP은 ad hoc 서명 후 다시 풀어 서명과 파일 무결성을 검사합니다.

## 외부 배포용 서명과 공증

배포 담당자의 Developer ID Application 인증서와 Apple 공증용 인증이 필요합니다. 아래 예시는 서명된 사본을 공증하고 티켓을 붙여 배포 ZIP을 만듭니다. `DEVELOPER_ID`는 키체인의 서명 인증서 이름 또는 SHA-1, `NOTARY_PROFILE`은 `notarytool`에 등록한 키체인 프로필 이름입니다. Xcode Organizer의 Developer ID 업로드로도 공증을 신청할 수 있습니다.

```sh
set -e
: "${DEVELOPER_ID:?Developer ID Application 인증서를 지정하세요}"
: "${NOTARY_PROFILE:?공증용 키체인 프로필을 지정하세요}"
release_dir=$(mktemp -d)
app="$release_dir/Sceneit.app"
ditto "$build_root/local/Sceneit.app" "$app"
python3.13 scripts/sign_macos.py "$app" "$DEVELOPER_ID"
ditto -c -k --keepParent "$app" "$release_dir/submission.zip"
xcrun notarytool submit "$release_dir/submission.zip" --keychain-profile "$NOTARY_PROFILE" --wait
xcrun stapler staple "$app"
xcrun stapler validate "$app"
ditto -c -k --sequesterRsrc --keepParent "$app" "$release_dir/Sceneit-macos-arm64.zip"
ditto -x -k "$release_dir/Sceneit-macos-arm64.zip" "$release_dir/check"
codesign --verify --deep --strict "$release_dir/check/Sceneit.app"
xcrun stapler validate "$release_dir/check/Sceneit.app"
spctl --assess --type execute -vv "$release_dir/check/Sceneit.app"
```

로컬 재빌드는 새 서명과 타임스탬프를 사용하므로 공식 배포 ZIP과 해시가 달라집니다.
