"""GPU環境の確認。実行（mlフォルダで）: uv run scripts/check_env.py"""
import torch
import torchvision

print(f"torch: {torch.__version__} / torchvision: {torchvision.__version__}")
print(f"CUDA available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}")
x = torch.randn(1, 3, 224, 224)
m = torchvision.models.resnet18(weights=None).eval()
with torch.inference_mode():
    print("output shape:", tuple(m(x).shape))
print("ALL OK")
