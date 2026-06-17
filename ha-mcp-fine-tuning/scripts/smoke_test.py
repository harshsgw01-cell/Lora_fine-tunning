import json
import sys
import os
import logging
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUTS_DIR = Path(__file__).resolve().parent.parent / "outputs"
SMOKE_DIR = OUTPUTS_DIR / "smoke_test"

GEMMA_CHAT_TEMPLATE = "{{ bos_token }}{% for message in messages %}{% if (message['role'] == 'user') != (loop.index0 % 2 == 0) %}{{ raise_exception('Conversation roles must alternate user/assistant/user/assistant/...') }}{% endif %}{% if message['role'] == 'user' %}{{ '<start_of_turn>user\n' + message['content'] | trim + '<end_of_turn>\n<start_of_turn>model\n' }}{% elif message['role'] == 'assistant' %}{{ message['content'] | trim + '<end_of_turn>\n' }}{% endif %}{% endfor %}}"


def check_environment() -> dict[str, Any]:
    results = {}

    import torch
    results["torch_version"] = torch.__version__
    results["cuda_available"] = torch.cuda.is_available()
    results["cuda_device_count"] = torch.cuda.device_count() if torch.cuda.is_available() else 0
    if torch.cuda.is_available():
        results["cuda_device_name"] = torch.cuda.get_device_name(0)
        results["cuda_vram_gb"] = round(torch.cuda.get_device_properties(0).total_mem / 1e9, 2)
    else:
        results["cuda_device_name"] = "N/A"
        results["cuda_vram_gb"] = "N/A"

    import psutil
    results["ram_gb"] = round(psutil.virtual_memory().total / 1e9, 2)
    results["ram_available_gb"] = round(psutil.virtual_memory().available / 1e9, 2)

    logger.info(f"PyTorch: {results['torch_version']}")
    logger.info(f"CUDA: {results['cuda_available']}")
    if results["cuda_available"]:
        logger.info(f"  Device: {results['cuda_device_name']} ({results['cuda_vram_gb']} GB VRAM)")
    logger.info(f"RAM: {results['ram_available_gb']}/{results['ram_gb']} GB available")

    return results


def create_smoke_dataset(n_samples: int = 100) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    import random
    random.seed(42)

    with open(DATA_DIR / "train.jsonl", "r", encoding="utf-8") as f:
        all_train = [json.loads(line) for line in f if line.strip()]

    with open(DATA_DIR / "validation.jsonl", "r", encoding="utf-8") as f:
        all_val = [json.loads(line) for line in f if line.strip()]

    rng = random.Random(42)
    train_subset = rng.sample(all_train, min(n_samples, len(all_train)))
    val_subset = rng.sample(all_val, min(max(10, n_samples // 10), len(all_val)))

    smoke_dir = DATA_DIR / "smoke_test"
    smoke_dir.mkdir(parents=True, exist_ok=True)

    with open(smoke_dir / "train.jsonl", "w", encoding="utf-8") as f:
        for s in train_subset:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    with open(smoke_dir / "validation.jsonl", "w", encoding="utf-8") as f:
        for s in val_subset:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    logger.info(f"Smoke dataset: {len(train_subset)} train, {len(val_subset)} validation")
    return train_subset, val_subset


def test_tokenizer(model_name: str) -> dict[str, Any]:
    logger.info("Test 1: Tokenizer loading and chat template...")
    results = {"test": "tokenizer", "passed": False}

    try:
        from transformers import AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        tokenizer.chat_template = GEMMA_CHAT_TEMPLATE

        test_messages = [
            {"role": "user", "content": "Turn on the bedroom light"},
            {"role": "assistant", "content": '{"tool": "ha_call_service", "arguments": {"domain": "light", "service": "turn_on", "entity_id": "light.bedroom"}}'},
        ]
        formatted = tokenizer.apply_chat_template(test_messages, tokenize=False, add_generation_prompt=False)
        tokens = tokenizer.encode(formatted)
        decoded = tokenizer.decode(tokens)

        results["passed"] = True
        results["vocab_size"] = tokenizer.vocab_size
        results["format_chars"] = len(formatted)
        results["tokens"] = len(tokens)
        results["format_preview"] = formatted[:200]
        logger.info(f"  PASS: Tokenizer loaded, {len(tokens)} tokens for sample")
    except Exception as e:
        results["error"] = str(e)
        logger.error(f"  FAIL: {e}")

    return results


def test_model_loading(model_name: str, use_4bit: bool) -> dict[str, Any]:
    logger.info("Test 2: Model loading...")
    results = {"test": "model_loading", "passed": False}

    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        tokenizer.chat_template = GEMMA_CHAT_TEMPLATE

        quantization_config = None
        device_map = "auto"

        if use_4bit and torch.cuda.is_available():
            quantization_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.bfloat16,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
            )
        elif not torch.cuda.is_available():
            device_map = "cpu"
            logger.info("  CPU mode: loading model in float32 (may take significant RAM)")

        start = time.time()
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            quantization_config=quantization_config,
            device_map=device_map,
            trust_remote_code=True,
            torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
        )
        model.config.use_cache = False
        load_time = time.time() - start

        results["passed"] = True
        results["model_type"] = model.config.model_type
        results["params"] = model.num_parameters()
        results["load_time_s"] = round(load_time, 1)

        import torch
        if torch.cuda.is_available():
            results["memory_allocated_gb"] = round(torch.cuda.memory_allocated() / 1e9, 2)
            results["memory_reserved_gb"] = round(torch.cuda.memory_reserved() / 1e9, 2)

        logger.info(f"  PASS: Model loaded ({model.config.model_type}, {model.num_parameters():,} params) in {load_time:.1f}s")
    except Exception as e:
        results["error"] = str(e)
        logger.error(f"  FAIL: {e}")

    return results


def test_lora_creation(model_name: str, use_4bit: bool) -> dict[str, Any]:
    logger.info("Test 3: LoRA adapter creation...")
    results = {"test": "lora_creation", "passed": False}

    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        from datasets import Dataset

        with open(CONFIG_DIR / "lora_config.json", "r") as f:
            lora_config = json.load(f)
        lora_config = {k: v for k, v in lora_config.items() if not k.startswith("_")}

        tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        tokenizer.chat_template = GEMMA_CHAT_TEMPLATE

        quantization_config = None
        device_map = "auto"
        if use_4bit and torch.cuda.is_available():
            quantization_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.bfloat16,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
            )
        elif not torch.cuda.is_available():
            device_map = "cpu"

        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            quantization_config=quantization_config,
            device_map=device_map,
            trust_remote_code=True,
            torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
        )

        if use_4bit and quantization_config and torch.cuda.is_available():
            model = prepare_model_for_kbit_training(model)

        peft_config = LoraConfig(**lora_config)
        model = get_peft_model(model, peft_config)

        trainable = model.print_trainable_parameters()

        results["passed"] = True
        results["lora_config"] = lora_config
        results["trainable_params"] = sum(p.numel() for p in model.parameters() if p.requires_grad)
        results["total_params"] = sum(p.numel() for p in model.parameters())
        results["trainable_pct"] = round(
            results["trainable_params"] / results["total_params"] * 100, 3
        )

        logger.info(f"  PASS: LoRA created - {results['trainable_params']:,} trainable params ({results['trainable_pct']}%)")
    except Exception as e:
        results["error"] = str(e)
        logger.error(f"  FAIL: {e}")

    return results


def test_training_step(model_name: str, use_4bit: bool) -> dict[str, Any]:
    logger.info("Test 4: Training step (1 batch)...")
    results = {"test": "training_step", "passed": False}

    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, TrainingArguments
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        from datasets import Dataset
        from trl import SFTTrainer
        from transformers import DataCollatorForLanguageModeling

        with open(CONFIG_DIR / "lora_config.json", "r") as f:
            lora_config = json.load(f)
        lora_config = {k: v for k, v in lora_config.items() if not k.startswith("_")}

        tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        tokenizer.chat_template = GEMMA_CHAT_TEMPLATE

        with open(DATA_DIR / "smoke_test" / "train.jsonl", "r") as f:
            train_small = [json.loads(line) for line in f][:5]

        with open(DATA_DIR / "smoke_test" / "validation.jsonl", "r") as f:
            val_small = [json.loads(line) for line in f][:2]

        quantization_config = None
        device_map = "auto"
        if use_4bit and torch.cuda.is_available():
            quantization_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.bfloat16,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
            )
        elif not torch.cuda.is_available():
            device_map = "cpu"

        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            quantization_config=quantization_config,
            device_map=device_map,
            trust_remote_code=True,
            torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
        )
        model.config.use_cache = False

        if use_4bit and quantization_config and torch.cuda.is_available():
            model = prepare_model_for_kbit_training(model)

        peft_config = LoraConfig(**lora_config)
        model = get_peft_model(model, peft_config)

        train_dataset = Dataset.from_list(train_small)
        val_dataset = Dataset.from_list(val_small)

        def tokenize_fn(examples):
            texts = []
            for sample in examples:
                msgs = sample.get("messages", [])
                if not msgs:
                    msgs = [
                        {"role": "user", "content": sample.get("instruction", "")},
                        {"role": "assistant", "content": sample.get("expected_response", "")},
                    ]
                texts.append(tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=False))

            tokenized = tokenizer(texts, truncation=True, padding=False, max_length=512)
            tokenized["labels"] = tokenized["input_ids"].copy()
            return tokenized

        tokenized_train = train_dataset.map(tokenize_fn, batched=True, remove_columns=train_dataset.column_names)
        tokenized_val = val_dataset.map(tokenize_fn, batched=True, remove_columns=val_dataset.column_names)

        smoke_out = SMOKE_DIR / "training_check"
        SMOKE_DIR.mkdir(parents=True, exist_ok=True)

        training_args = TrainingArguments(
            output_dir=str(smoke_out),
            per_device_train_batch_size=1,
            per_device_eval_batch_size=1,
            gradient_accumulation_steps=1,
            num_train_epochs=1,
            learning_rate=2e-4,
            max_steps=2,
            logging_steps=1,
            save_strategy="steps",
            save_steps=1,
            evaluation_strategy="steps",
            eval_steps=1,
            bf16=False,
            fp16=False,
            save_total_limit=1,
            report_to="none",
            dataloader_num_workers=0,
            remove_unused_columns=True,
            gradient_checkpointing=False,
            disable_tqdm=True,
        )

        data_collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False)

        trainer = SFTTrainer(
            model=model,
            args=training_args,
            train_dataset=tokenized_train,
            eval_dataset=tokenized_val,
            tokenizer=tokenizer,
            max_seq_length=512,
            dataset_text_field="input_ids",
            packing=False,
            data_collator=data_collator,
        )

        start = time.time()
        train_result = trainer.train()
        elapsed = time.time() - start

        adapter_path = SMOKE_DIR / "adapter_test"
        trainer.save_model(str(adapter_path))
        tokenizer.save_pretrained(str(adapter_path))

        results["passed"] = True
        results["loss"] = train_result.training_loss
        results["steps"] = train_result.global_step
        results["time_s"] = round(elapsed, 1)
        results["adapter_saved"] = adapter_path.is_dir()
        results["adapter_files"] = [f.name for f in adapter_path.iterdir()] if adapter_path.is_dir() else []

        logger.info(f"  PASS: Training step completed - loss={train_result.training_loss:.4f}, time={elapsed:.1f}s")
        if results["adapter_files"]:
            logger.info(f"  Adapter files: {results['adapter_files']}")

    except Exception as e:
        results["error"] = str(e)
        logger.error(f"  FAIL: {e}")
        import traceback
        logger.error(traceback.format_exc())

    return results


def generate_report(results: list[dict[str, Any]]) -> str:
    lines = []
    lines.append("# Smoke Test Report")
    lines.append(f"")
    import datetime
    lines.append(f"**Date**: {datetime.datetime.now().isoformat()}")
    lines.append("")

    env = results[0]
    lines.append("## Environment")
    lines.append(f"- **PyTorch**: {env.get('torch_version', 'N/A')}")
    lines.append(f"- **CUDA Available**: {env.get('cuda_available', False)}")
    if env.get('cuda_available'):
        lines.append(f"- **GPU**: {env.get('cuda_device_name', 'N/A')} ({env.get('cuda_vram_gb', 'N/A')} GB)")
    lines.append(f"- **RAM**: {env.get('ram_available_gb', 'N/A')} GB available")
    lines.append("")

    all_passed = True
    for r in results[1:]:
        status = "✅ PASS" if r.get("passed") else "❌ FAIL"
        if not r.get("passed"):
            all_passed = False
        lines.append(f"## {r.get('test', 'Unknown')}: {status}")
        for k, v in r.items():
            if k in ("test", "passed"):
                continue
            if isinstance(v, dict):
                lines.append(f"- **{k}**: {json.dumps(v)}")
            elif isinstance(v, float):
                lines.append(f"- **{k}**: {v:.4f}")
            else:
                lines.append(f"- **{k}**: {v}")
        lines.append("")

    lines.append("## Overall Result")
    lines.append(f"**{'ALL TESTS PASSED' if all_passed else 'SOME TESTS FAILED'}**")
    lines.append("")

    if not all_passed:
        lines.append("### Recommendations")
        for r in results[1:]:
            if not r.get("passed"):
                lines.append(f"- Fix `{r.get('test')}`: {r.get('error', 'Unknown error')}")
        lines.append("")

    lines.append("---")
    lines.append("*Generated by smoke_test.py*")
    return "\n".join(lines)


def cleanup():
    import shutil
    smoke_data = DATA_DIR / "smoke_test"
    if smoke_data.is_dir():
        shutil.rmtree(smoke_data, ignore_errors=True)
    if SMOKE_DIR.is_dir():
        shutil.rmtree(SMOKE_DIR, ignore_errors=True)


def main():
    logger.info("=" * 60)
    logger.info("HA MCP LoRA - Smoke Test")
    logger.info("=" * 60)

    model_name = os.environ.get("MODEL_NAME", "google/gemma-4-E2B")
    use_4bit = os.environ.get("USE_4BIT", "true").lower() == "true"

    results = []

    logger.info("\n--- Environment Check ---")
    env_result = check_environment()
    results.append(env_result)

    logger.info("\n--- Creating smoke dataset ---")
    create_smoke_dataset(100)

    logger.info("\n--- Running pipeline validation ---")
    results.append(test_tokenizer(model_name))

    results.append(test_model_loading(model_name, use_4bit=False))

    results.append(test_lora_creation(model_name, use_4bit=False))

    results.append(test_training_step(model_name, use_4bit=False))

    logger.info("\n--- Generating report ---")
    report = generate_report(results)
    report_path = OUTPUT_DIR / "smoke_test_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    logger.info(f"Report saved: {report_path}")

    logger.info("\n--- Cleanup ---")
    cleanup()

    all_passed = all(r.get("passed", False) for r in results[1:])
    logger.info(f"\n{'=' * 60}")
    logger.info(f"Smoke Test: {'ALL PASSED' if all_passed else 'SOME FAILED'}")
    logger.info(f"{'=' * 60}")

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
