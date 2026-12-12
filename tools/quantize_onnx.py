import os, sys, numpy as np
from onnxruntime.quantization import quantize_dynamic, QuantType

def quantize(src, dst):
    print(f"正在量化 {src} -> {dst} ...")
    quantize_dynamic(src, dst, weight_type=QuantType.QInt8)
    print(f"完成: {os.path.getsize(dst) / 1024 / 1024:.1f} MB")

if __name__ == "__main__":
    mid = sys.argv[1]
    src = f"models/{mid}/{mid}_raw.onnx"
    std = f"models/{mid}/{mid}_stream_qdq.onnx"
    eco = f"models/{mid}/{mid}_stream_b50_qdq.onnx"
    
    # 量化并生成两个档位（目前用同一个量化模型，App 端会根据文件名处理块大小）
    quantize(src, std)
    quantize(src, eco)
    
    # 删掉未量化的临时大文件
    os.remove(src)
    print(f"✅ {mid} 处理完成！")
