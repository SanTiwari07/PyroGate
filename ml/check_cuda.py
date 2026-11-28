"""Verify the local PyTorch CUDA stack before running detector training."""

import torch
import torchvision


def main() -> None:
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is unavailable in this PyTorch environment.")

    major, minor = torch.cuda.get_device_capability()
    architecture = f"sm_{major}{minor}"
    trainable = torch.ones(8, device="cuda", requires_grad=True)
    optimizer = torch.optim.SGD([trainable], lr=0.25)
    trainable.square().sum().backward()
    optimizer.step()
    torch.cuda.synchronize()
    torch.testing.assert_close(trainable.cpu(), torch.full((8,), 0.5))

    print(f"PyTorch {torch.__version__}, torchvision {torchvision.__version__}")
    print(f"{torch.cuda.get_device_name()} ({architecture}), CUDA {torch.version.cuda}")
    print("CUDA forward, backward, and optimizer step passed.")


if __name__ == "__main__":
    main()
