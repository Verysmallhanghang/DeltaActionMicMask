#!/usr/bin/env python3
"""生成 models.json。GitHub 模式：相对路径，不依赖 --lfs-base。"""
import argparse, hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", choices=["github", "cnb"], default="github")
    ap.add_argument("--lfs-base", default=None)
    ap.add_argument("--previews-only", action="store_true")
    args = ap.parse_args()
    if args.host == "cnb" and not args.lfs_base:
        sys.exit("CNB 模式需要 --lfs-base")

    models = []
    models_dir = os.path.join(ROOT, "models")
    for mid in sorted(os.listdir(models_dir)):
        d = os.path.join(models_dir, mid)
        if not os.path.isdir(d) or mid.startswith("."):
            continue
        info_path = os.path.join(d, "info.json")
        if not os.path.isfile(info_path):
            print(f"跳过 {mid}：缺 info.json", file=sys.stderr)
            continue
        info = json.load(open(info_path, encoding="utf-8"))
        files = []
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".onnx"):
                p = os.path.join(d, fn)
                rel = f"models/{mid}/{fn}"
                if args.host == "github":
                    url = rel
                else:
                    url = f"{args.lfs_base.rstrip('/')}/{rel}"
                files.append({"url": url, "sha256": sha256(p), "size": os.path.getsize(p)})
        entry = {"id": mid, "name": info.get("name", mid), "gender": info.get("gender", "other"), "files": files}
        pv_dir = os.path.join(ROOT, "previews", mid)
        if os.path.isdir(pv_dir):
            preview = {}
            for key in ("male", "female"):
                p = os.path.join(pv_dir, f"{key}.m4a")
                if os.path.isfile(p):
                    preview[key] = {"url": f"previews/{mid}/{key}.m4a", "sha256": sha256(p), "size": os.path.getsize(p)}
            if preview:
                entry["preview"] = preview
        models.append(entry)

    out = {"models": models}
    with open(os.path.join(ROOT, "models.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"已写入 models.json：{len(models)} 个音色")

if __name__ == "__main__":
    main()
