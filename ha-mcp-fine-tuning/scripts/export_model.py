import json
import sys
import logging
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

OUTPUTS_DIR = Path(__file__).resolve().parent.parent / "outputs"
CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


def save_adapter_only():
    logger.info("LoRA adapter already saved during training")
    logger.info(f"Adapter location: {OUTPUTS_DIR / 'adapter_model'}")
    logger.info("Files:")
    for f in (OUTPUTS_DIR / "adapter_model").iterdir():
        logger.info(f"  {f.name}")


def merge_with_base_model(
    base_model_name: str = "google/gemma-4-2b-it",
    output_path: str | None = None,
    use_4bit: bool = False,
):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from peft import PeftModel

    if output_path is None:
        output_path = str(OUTPUTS_DIR / "merged_model")

    adapter_path = str(OUTPUTS_DIR / "adapter_model")

    logger.info(f"Loading base model: {base_model_name}")
    if use_4bit:
        from peft import prepare_model_for_kbit_training
        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
        )
        model = AutoModelForCausalLM.from_pretrained(
            base_model_name,
            quantization_config=quantization_config,
            device_map="auto",
            trust_remote_code=True,
            torch_dtype=torch.bfloat16,
        )
    else:
        model = AutoModelForCausalLM.from_pretrained(
            base_model_name,
            device_map="auto",
            trust_remote_code=True,
            torch_dtype=torch.bfloat16,
        )

    tokenizer = AutoTokenizer.from_pretrained(base_model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    logger.info(f"Loading LoRA adapter from: {adapter_path}")
    model = PeftModel.from_pretrained(model, adapter_path)

    logger.info("Merging LoRA weights into base model...")
    merged_model = model.merge_and_unload()
    logger.info("Merge complete!")

    output_dir = Path(output_path)
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Saving merged model to: {output_dir}")
    merged_model.save_pretrained(str(output_dir), safe_serialization=True)
    tokenizer.save_pretrained(str(output_dir))
    logger.info("Merged model saved successfully!")

    return str(output_dir)


def push_to_hub(
    repo_id: str,
    adapter_path: str | None = None,
    token: str | None = None,
):
    from huggingface_hub import HfApi

    if adapter_path is None:
        adapter_path = str(OUTPUTS_DIR / "adapter_model")

    logger.info(f"Pushing adapter to Hugging Face Hub: {repo_id}")
    api = HfApi()
    api.upload_folder(
        folder_path=adapter_path,
        repo_id=repo_id,
        token=token,
        repo_type="model",
    )
    logger.info(f"Uploaded to https://huggingface.co/{repo_id}")


def export_onnx(base_model_name: str = "google/gemma-4-2b-it", output_path: str | None = None):
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from peft import PeftModel
        from optimum.onnxruntime import ORTModelForCausalLM
        from pathlib import Path
    except ImportError:
        logger.error("optimum library required for ONNX export. Install with: pip install optimum[onnxruntime]")
        return

    if output_path is None:
        output_path = str(OUTPUTS_DIR / "onnx_model")

    logger.info("ONNX export requires a merged model first.")
    merged_path = merge_with_base_model(base_model_name, str(OUTPUTS_DIR / "merged_model_temp"))
    if not merged_path:
        logger.error("Merge failed, aborting ONNX export")
        return

    logger.info(f"Exporting to ONNX: {output_path}")
    from optimum.exporters import TasksManager
    ORTModelForCausalLM.from_pretrained(
        merged_path,
        export=True,
        provider="CPUExecutionProvider",
    ).save_pretrained(output_path)
    logger.info(f"ONNX model saved to {output_path}")


def quantize_gguf(base_model_name: str = "google/gemma-4-2b-it", output_path: str | None = None):
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from peft import PeftModel
    except ImportError:
        logger.error("Required libraries not installed")
        return

    logger.warning("GGUF quantization requires llama.cpp. This is a manual step.")
    logger.warning("1. Merge model first: python export_model.py --merge")
    logger.warning("2. Use llama.cpp's convert.py on the merged model")
    logger.warning("3. Then run quantize with: llama-quantize <output-path>/ggml-model-f16.gguf <output-path>/ggml-model-Q4_K_M.gguf Q4_K_M")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Export HA MCP LoRA model")
    parser.add_argument("--merge", action="store_true", help="Merge LoRA adapters with base model")
    parser.add_argument("--base-model", type=str, default="google/gemma-4-2b-it", help="Base model name or path")
    parser.add_argument("--output", type=str, default=None, help="Output directory")
    parser.add_argument("--push-to-hub", type=str, default=None, help="Push adapter to Hugging Face Hub repo ID")
    parser.add_argument("--hf-token", type=str, default=None, help="Hugging Face token")
    parser.add_argument("--onnx", action="store_true", help="Export to ONNX format")
    parser.add_argument("--gguf", action="store_true", help="Export GGUF quantization config")

    args = parser.parse_args()

    if args.merge:
        merge_with_base_model(args.base_model, args.output)

    if args.push_to_hub:
        push_to_hub(args.push_to_hub, token=args.hf_token)

    if args.onnx:
        export_onnx(args.base_model, args.output)

    if args.gguf:
        quantize_gguf(args.base_model, args.output)

    if not any([args.merge, args.push_to_hub, args.onnx, args.gguf]):
        save_adapter_only()
        logger.info("\nUse --merge to merge with base model")
        logger.info("Use --push-to-hub <repo> to upload to Hugging Face Hub")
        logger.info("Use --onnx for ONNX export")
        logger.info("Use --gguf for GGUF quantization instructions")


if __name__ == "__main__":
    main()
