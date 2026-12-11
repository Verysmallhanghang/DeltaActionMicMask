#!/usr/bin/env python3
"""RVC v2 .pth → MicMask 流式 ONNX（48kHz，int8 静态量化，双档）。
用法: python tools/convert_rvc.py 忆雨.pth yiyu 忆雨 --gender female --rvc rvc --out .
"""
import argparse, json, os, sys, subprocess

def check_rvc_version(rvc_dir):
    try:
        rev = subprocess.check_output(["git", "-C", rvc_dir, "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        rev = "unknown"
    if rev != "81eed5e" and not rev.startswith("81eed5e"):
        print(f"警告：rvc 版本 {rev}，脚本按 81eed5e 编写，可能不兼容", file=sys.stderr)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pth")
    ap.add_argument("mid")
    ap.add_argument("name")
    ap.add_argument("--gender", required=True, choices=["male", "female", "anime", "other"])
    ap.add_argument("--rvc", default="rvc")
    ap.add_argument("--out", default=".")
    args = ap.parse_args()

    check_rvc_version(args.rvc)
    # TODO: 1) 读 .pth config，判断 v1/v2 和是否带 f0，v1 或 no-f0 直接 sys.exit
    # TODO: 2) 加载模型，重采样到 48kHz
    # TODO: 3) 用 tools/calib.npz 做 int8 静态量化，导出两档 onnx
    # TODO: 4) 写 models/<mid>/info.json
    out_dir = os.path.join(args.out, "models", args.mid)
    os.makedirs(out_dir, exist_ok=True)
    info = {"name": args.name, "author": "…", "desc": "…", "license": "第三方模型，使用前请确认授权", "gender": args.gender}
    with open(os.path.join(out_dir, "info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    print(f"已写 {out_dir}/info.json（模型转换待补）")

if __name__ == "__main__":
    main()
