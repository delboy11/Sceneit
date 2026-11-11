from . import fc


def scene_changes(path, sensitivity=50):
    """원본 안에서 화면이 크게 바뀌는 시각(초). FilmCraft의 Scene Edit Detection을 쓴다.
    로블록스 테스트 영상 2개에서 실제 컷 경계를 오탐 없이 찾았다(ffmpeg scene>0.35는 대부분 놓쳤다)."""
    tmp = fc.DATA / "_scenes.fcproj"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    fc.run([("file.newProject", {"name": "scenes"}), ("file.import", {"paths": [str(path)]}), ("file.newSequenceFromClip", {"items": [1]})], save_as=tmp)
    try:
        clip = fc.inspect_sequence(tmp)["video"][0]["items"][0]["clip"]
        # 저장하지 않으므로 컷을 실제로 넣어도(applyCuts) 프로젝트에는 남지 않는다. 결과의 원본 시각만 쓴다.
        r = fc.run([("clip.sceneEditDetection", {"clips": [clip], "sensitivity": sensitivity, "applyCuts": True, "wait": True})], project=tmp)
        return sorted(round(t / fc.TICKS, 2) for c in r[0]["clips"] for t in c.get("mediaCuts", []))
    finally:
        tmp.unlink(missing_ok=True)
        (tmp.parent / f".{tmp.name}.lock").unlink(missing_ok=True)
