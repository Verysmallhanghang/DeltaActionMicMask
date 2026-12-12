#!/usr/bin/env python3
"""RVC v2 .pth → MicMask 流式 ONNX（48kHz，int8 静态量化，双档）。
用法: python tools/convert_rvc.py SJZ-bite.pth bite 咬咬 --gender female --rvc rvc --out .
"""
import argparse, json, os, sys, subprocess
import numpy as np
import torch

def check_rvc_version(rvc_dir):
    try:
        rev = subprocess.check_output(["git", "-C", rvc_dir, "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        rev = "unknown"
    if not rev.startswith("81eed5e"):
        print(f"警告：rvc 版本 {rev}，脚本按 81eed5e 编写，可能不兼容", file=sys.stderr)

def load_ckpt(pth):
    ckpt = torch.load(pth, map_location="cpu", weights_only=False)
    ver = ckpt.get("version")
    f0 = ckpt.get("f0")
    cfg = ckpt.get("config")
    if ver != "v2":
        sys.exit(f"只支持 RVC v2，当前 {ver}")
    if not f0:
        sys.exit("只支持带音高(f0)的模型")
    if not isinstance(cfg, list) or len(cfg) < 18:
        sys.exit(f"config 异常：{cfg}")
    if cfg[4] != 768:
        sys.exit(f"v1 模型需要 256 维 hubert 特征，当前 {cfg[4]}")
    return ckpt

def build_model(cfg):
    sys.path.insert(0, "rvc")
    from infer.module.models import SynthesizerTrnMs768NSFsid
    (spec_channels, segment_size, inter_channels, hidden_channels, filter_channels,
     n_heads, n_layers, kernel_size, p_dropout, resblock, resblock_kernel_sizes,
     resblock_dilation_sizes, upsample_rates, upsample_initial_channel,
     upsample_kernel_sizes, spk_embed_dim, gin_channels, sr) = cfg
    model = SynthesizerTrnMs768NSFsid(
        spec_channels, segment_size, inter_channels, hidden_channels, filter_channels,
        n_heads, n_layers, kernel_size, p_dropout, resblock, resblock_kernel_sizes,
        resblock_dilation_sizes, upsample_rates, upsample_initial_channel,
        upsample_kernel_sizes, spk_embed_dim, gin_channels, sr, is_half=False,
    )
    return model

class InferWrapper(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, hubert, f0, f0_coarse, sid):
        # hubert: [1, 768, T] → [1, T, 768]
        phone = hubert.transpose(1, 2)
        T = phone.shape[1]
        phone_lengths = torch.full((phone.shape[0],), T, dtype=torch.long, device=phone.device)
        print("DEBUG phone", tuple(phone.shape), "f0_coarse", tuple(f0_coarse.shape),
              "f0", tuple(f0.shape), "sid", tuple(sid.shape), "lengths", tuple(phone_lengths.shape))
        o, x_mask, _ = self.model.infer(
            phone, phone_lengths, f0_coarse, f0, sid,
        )
        return o

def export_onnx(model, ckpt, out_path, block_sec, sr=48000):
    model.load_state_dict(ckpt["weight"], strict=False)
    model.eval().float()
    import torch.nn.utils as nn_utils
    for name, module in model.named_modules():
        if hasattr(module, "weight_g") and hasattr(module, "weight_v"):
            try:
                nn_utils.remove_weight_norm(module)
            except Exception:
                pass
    wrapper = InferWrapper(model).eval()
    T = int(block_sec * 50)
    dummy_hubert = torch.randn(1, 768, T)
    dummy_f0 = torch.randn(1, T)
    dummy_f0_coarse = torch.randint(0, 256, (1, T)).long()
    dummy_sid = torch.zeros(1, dtype=torch.long)
    with torch.no_grad():
        torch.onnx.export(
            wrapper,
            (dummy_hubert, dummy_f0, dummy_f0_coarse, dummy_sid),
            out_path,
            input_names=["hubert", "f0", "f0_coarse", "sid"],
            output_names=["audio"],
            dynamic_axes={
                "hubert": {2: "T"},
                "f0": {1: "T"},
                "f0_coarse": {1: "T"},
                "audio": {2: "T_out"},
            },
            opset_version=17,
            do_constant_folding=True,
            dynamo=False,
        )
    print(f"已导出 {out_path}")

def quantize_int8(src, dst, calib_npz=None):
    from onnxruntime.quantization import quantize_static, CalibrationDataReader, QuantType
    from onnxruntime.quantization.shape_inference import quant_pre_process

    tmp = dst + ".pre.onnx"
    quant_pre_process(src, tmp)

    if calib_npz and os.path.isfile(calib_npz):
        data = np.load(calib_npz)
        hubert = data["hubert"] if "hubert" in data else np.random.randn(1, 768, 100).astype(np.float32)
    else:
        hubert = np.random.randn(1, 768, 100).astype(np.float32)

    class Reader(CalibrationDataReader):
        def __init__(self):
            self.done = False
        def get_next(self):
            if self.done:
                return None
            self.done = True
            T = hubert.shape[2]
            return {
                "hubert": hubert,
                "f0": np.random.randn(1, T).astype(np.float32),
                "f0_coarse": np.random.randint(0, 256, (1, T)).astype(np.int64),
                "sid": np.zeros(1, dtype=np.int64),
            }

    quantize_static(tmp, dst, Reader(), quant_format=QuantType.QInt8, per_channel=False)
    os.remove(tmp)
    print(f"已量化 {dst}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pth")
    ap.add_argument("mid")
    ap.add_argument("name")
    ap.add_argument("--gender", required=True, choices=["male", "female", "anime", "other"])
    ap.add_argument("--rvc", default="rvc")
    ap.add_argument("--out", default=".")
    ap.add_argument("--calib", default="tools/calib.npz")
    args = ap.parse_args()

    check_rvc_version(args.rvc)
    ckpt = load_ckpt(args.pth)
    model = build_model(ckpt["config"])

    out_dir = os.path.join(args.out, "models", args.mid)
    os.makedirs(out_dir, exist_ok=True)

    std_path = os.path.join(out_dir, f"{args.mid}_stream_qdq.onnx")
    eco_path = os.path.join(out_dir, f"{args.mid}_stream_b50_qdq.onnx")

    export_onnx(model, ckpt, std_path + ".tmp.onnx", 0.35)
    quantize_int8(std_path + ".tmp.onnx", std_path, args.calib)
    os.remove(std_path + ".tmp.onnx")

    export_onnx(model, ckpt, eco_path + ".tmp.onnx", 0.55)
    quantize_int8(eco_path + ".tmp.onnx", eco_path, args.calib)
    os.remove(eco_path + ".tmp.onnx")

    info = {
        "name": args.name,
        "author": "…",
        "desc": "…",
        "license": "第三方模型，使用前请确认授权",
        "gender": args.gender,
    }
    with open(os.path.join(out_dir, "info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    print(f"完成：{out_dir}")

if __name__ == "__main__":
    main()
