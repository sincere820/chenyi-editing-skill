"""同文案多版本 B-roll 去重复核：读取多份 edit-plan.json，输出文件重复与画面指纹候选。

用途：一个文案底片剪出 V1…VN 多条版本时，核对跨版本/同版本内普通 B-roll 是否撞镜头。
仅做候选筛查，相似图卡布局、变形、局部复用与极短插片需回看原画面复核；不预测平台判定，
不自动调换素材。

依赖：
- Pillow、numpy 始终需要；
- OpenCV (cv2) 可选：安装后才做 DCT 感知哈希（pHash）；未安装时只保留完整文件 SHA-256 比对，
  报告内 `cv2_available=false`，画面指纹待补装 cv2 后复跑。

用法：
    python scripts/audit_broll_variants.py \
        --plan V1=/work/V1/edit-plan.json --plan V2=/work/V2/edit-plan.json \
        --output /work/batch-audit.json
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np

try:
    import cv2  # type: ignore
    HAS_CV2 = True
except ImportError:
    cv2 = None
    HAS_CV2 = False


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _phash_image(image: np.ndarray) -> list[int]:
    """对一张 BGR 图算多视角 DCT 哈希：全图 / 中心裁切 / 竖屏居中裁切。"""
    hashes: list[int] = []
    height, width = image.shape[:2]
    variants = [
        image,
        image[int(height * 0.1):int(height * 0.9), int(width * 0.1):int(width * 0.9)],
    ]
    if width / height > 0.7:
        crop_width = min(width, round(height * 9 / 16))
        x = (width - crop_width) // 2
        variants.append(image[:, x:x + crop_width])
    for variant in variants:
        gray = cv2.cvtColor(variant, cv2.COLOR_BGR2GRAY)
        values = cv2.dct(cv2.resize(gray, (32, 32)).astype(np.float32))
        values = values[:8, :8].flatten()[1:]  # 去直流分量
        hashes.append(int("".join("1" if x else "0" for x in values > np.median(values)), 2))
    return hashes


def fingerprints(path: Path, source_in: float, length: float, interval: float) -> list[int]:
    """抽入点/中点/出点及每秒采样帧，返回哈希列表；无 cv2 时返回空列表。"""
    if not HAS_CV2:
        return []
    images: list[np.ndarray] = []
    if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
        image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is not None:
            images.append(image)
    else:
        capture = cv2.VideoCapture(str(path))
        if not capture.isOpened():
            raise ValueError(f"Cannot decode {path}")
        offsets = sorted(set([0.0, length / 2, max(0, length - 0.04)] +
                             list(np.arange(0, length, interval))))
        for offset in offsets:
            capture.set(cv2.CAP_PROP_POS_MSEC, (source_in + offset) * 1000)
            ok, image = capture.read()
            if ok:
                images.append(image)
        capture.release()
    if not images:
        raise ValueError(f"No decoded samples for {path}")
    out: list[int] = []
    for image in images:
        out.extend(_phash_image(image))
    return out


def load_clips(spec: str, digest_cache: dict, sample_cache: dict, interval: float):
    name, separator, filename = spec.partition("=")
    if not separator or not name:
        raise ValueError(f"Each plan needs a unique VERSION=PLAN, got: {spec!r}")
    planfile = Path(filename).resolve()
    plan = json.loads(planfile.read_text(encoding="utf-8-sig"))
    clips = []
    assets = plan.get("assets", {})
    for index, segment in enumerate(plan.get("broll", [])):
        asset = assets.get(segment["asset_id"])
        if asset is None:
            continue
        path = Path(asset["path"])
        path = (planfile.parent / path).resolve() if not path.is_absolute() else path.resolve()
        start, end = float(segment["start"]), float(segment["end"])
        source_in = float(segment.get("source_in", 0))
        if end <= start or source_in < 0:
            raise ValueError(f"Invalid segment {name} #{index}")
        if path not in digest_cache:
            digest_cache[path] = file_hash(path) if path.is_file() else None
        key = (str(path), source_in, round(end - start, 3))
        if HAS_CV2 and key not in sample_cache:
            try:
                sample_cache[key] = fingerprints(path, source_in, end - start, interval)
            except ValueError:
                sample_cache[key] = []
        clips.append(dict(
            version=name, index=index, path=str(path),
            start=start, end=end, source_in=source_in, source_out=source_in+end-start,
            scene_group_id=segment.get("scene_group_id"),
            special_reuse_reason=segment.get("special_reuse_reason"),
            sha256=digest_cache[path], hashes=sample_cache.get(key, []),
        ))
    return name, clips


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", action="append", required=True, help="VERSION=PLAN.json，可重复")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--threshold", type=int, default=8)
    args = parser.parse_args()
    if args.interval <= 0 or not 0 <= args.threshold <= 63:
        parser.error("interval must be positive and threshold must be 0..63")

    clips, versions = [], []
    digest_cache: dict = {}
    sample_cache: dict = {}
    seen: set[str] = set()
    for spec in args.plan:
        name, plan_clips = load_clips(spec, digest_cache, sample_cache, args.interval)
        if name in seen:
            parser.error(f"Duplicate version label: {name}")
        seen.add(name)
        versions.append(name)
        clips.extend(plan_clips)

    findings = []
    for left, right in itertools.combinations(clips, 2):
        exact = bool(left["sha256"] and left["sha256"] == right["sha256"])
        if left["hashes"] and right["hashes"]:
            distance = min((a ^ b).bit_count() for a in left["hashes"] for b in right["hashes"])
        else:
            distance = None
        if not exact and (distance is None or distance > args.threshold):
            continue
        overlap = max(left["start"], right["start"]) < min(left["end"], right["end"])
        same_group = bool(left["scene_group_id"] and
                          left["scene_group_id"] == right["scene_group_id"])
        findings.append(dict(
            left=[left["version"], left["index"]],
            right=[right["version"], right["index"]],
            same_file=exact,
            source_interval_overlap=bool(exact and max(left["source_in"],right["source_in"]) < min(left["source_out"],right["source_out"])),
            source_intervals=[[left["source_in"],left["source_out"]],[right["source_in"],right["source_out"]]],
            minimum_hamming=distance,
            within_version=left["version"] == right["version"],
            cross_version=left["version"] != right["version"],
            same_time_position=overlap,
            same_scene_group=same_group,
            exception_notes=[left["special_reuse_reason"], right["special_reuse_reason"]],
        ))

    exact_n = sum(f["same_file"] for f in findings)
    cross_n = sum(f["cross_version"] for f in findings)
    report = dict(
        versions=sorted(versions),
        version_pair_count=len(versions) * (len(versions) - 1) // 2,
        clip_count=len(clips),
        sample_interval=args.interval,
        threshold=args.threshold,
        cv2_available=HAS_CV2,
        fingerprint_disabled_reason=None if HAS_CV2 else "cv2 未安装，仅完成文件 SHA-256 比对；补装 opencv-python 后复跑以获得 pHash 候选。",
        candidates=findings,
        summary=dict(
            exact_file_matches=exact_n,
            cross_version_candidates=cross_n,
            within_version_candidates=len(findings) - cross_n,
        ),
        clips=[{k: v for k, v in clip.items() if k != "hashes"} for clip in clips],
        review_status="候选需回看原画面复核；例外素材须记录复用理由、版本与时间。",
        scope="仅覆盖 B-roll 源区间；抽帧可能漏掉变形、局部复用与极短插片，相似图卡布局可能误报。",
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(dict(versions=len(versions), clips=len(clips),
                          candidates=len(findings), cv2=HAS_CV2), ensure_ascii=False))


if __name__ == "__main__":
    main()
