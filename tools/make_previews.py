#!/usr/bin/env python3
"""生成 previews/<id>/male.m4a、female.m4a。
用法: python tools/make_previews.py yiyu [--force] [--mirror URL]
不写 id = 所有还没有试听的音色。
"""
import argparse, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def pitch_for(info, src_gender):
    if "previewPitch" in info and src_gender in info["previewPitch"]:
        return info["previewPitch"][src_gender]
    g = info.get("previewGender", info.get("gender", "other"))
    if g == "anime":
        g = info.get("previewGender", "female")
    if src_gender == "male":
        return 12 if g == "female" else 0
    if src_gender == "female":
        return -12 if g == "male" else 0
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--mirror", default=None)
    args = ap.parse_args()

    targets = args.ids or [d for d in os.listdir(os.path.join(ROOT, "models"))
                           if os.path.isdir(os.path.join(ROOT, "models", d)) and not d.startswith(".")]
    for mid in targets:
        info_path = os.path.join(ROOT, "models", mid, "info.json")
        if not os.path.isfile(info_path):
            print(f"跳过 {mid}：缺 info.json", file=sys.stderr); continue
        info = json.load(open(info_path, encoding="utf-8"))
        out_dir = os.path.join(ROOT, "previews", mid)
        os.makedirs(out_dir, exist_ok=True)
        meta = {"id": mid}
        for src in ("male", "female"):
            out = os.path.join(out_dir, f"{src}.m4a")
            if os.path.isfile(out) and not args.force:
                print(f"跳过 {mid}/{src}.m4a（已存在）"); continue
            pitch = pitch_for(info, src)
            # TODO: 用标准档合成器 + hubert_dyn8 + rmvpe_q8 转换
            # TODO: 响度归一（有声段 RMS -20 dBFS，峰值 ≤ -1 dBFS）
            # TODO: ffmpeg 压 AAC-LC 64k 48kHz 单声道 → out
            meta[src] = {"pitch": pitch}
            print(f"{mid}/{src}.m4a  pitch={pitch}（转换待补）")
        with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
