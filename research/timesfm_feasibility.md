# TimesFM 2.5 feasibility

## Sources inspected

- TimesFM GitHub README: https://github.com/google-research/timesfm
- Hugging Face checkpoint: https://huggingface.co/google/timesfm-2.5-200m-pytorch

## Identified checkpoint

- Checkpoint: `google/timesfm-2.5-200m-pytorch`
- Parameters: 200M / 0.2B
- Hugging Face repository size reported by the model files page: 925 MB
- TimesFM 2.5: up to 16k context; optional continuous quantile head; PyTorch usage documented

## License

The TimesFM repository README states that source code and pretrained weights up to 2.5 remain Apache-2.0.
A separate model-weight license file was not resolved on the Hugging Face 2.5 page (no LICENSE file at the
expected raw URL). Independent license review should verify the repository/package and checkpoint terms before
use.

## Local environment observed

- Python 3.13.3
- PyTorch 2.7.0+cpu installed
- CPU: Intel i5-11300H
- RAM: 8 GB
- C: free disk: approximately 49.8 GB
- GPUs: Intel Iris Xe and NVIDIA RTX 3050 Laptop; NVIDIA reported 4 GB adapter RAM

## Verdict

**POSSIBLE WITH DEPENDENCY CHANGES**

The checkpoint size fits available disk and likely fits RAM for CPU inference, but package/Python/PyTorch
compatibility and CUDA environment require verification. No checkpoint was downloaded.
