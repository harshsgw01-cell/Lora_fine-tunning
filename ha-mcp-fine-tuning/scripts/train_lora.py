import json
import sys
import os
import logging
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

GEMMA_CHAT_TEMPLATE = "{{ bos_token }}{% for message in messages %}{% if (message['role'] == 'user') != (loop.index0 % 2 == 0) %}{{ raise_exception('Conversation roles must alternate user/assistant/user/assistant/...') }}{% endif %}{% if message['role'] == 'user' %}{{ '<start_of_turn>user\n' + message['content'] | trim + '<end_of_turn>\n<start_of_turn>model\n' }}{% elif message['role'] == 'assistant' %}{{ message['content'] | trim + '<end_of_turn>\n' }}{% endif %}{% endfor %}}"


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    samples = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                samples.append(json.loads(line))
    return samples


def format_chat(sample: dict[str, Any], tokenizer: Any) -> str:
    messages = sample.get("messages", [])
    if not messages:
        instruction = sample.get("instruction", "")
        response = sample.get("expected_response", "")
        messages = [
            {"role": "user", "content": instruction},
            {"role": "assistant", "content": response},
        ]
    return tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=False,
    )


def main():
    logger.info("=" * 60)
    logger.info("HA MCP LoRA Fine-Tuning Pipeline")
    logger.info("=" * 60)

    model_name = os.environ.get("MODEL_NAME", "google/gemma-4-E2B")
    output_dir = os.environ.get("OUTPUT_DIR", str(OUTPUTS_DIR / "checkpoints"))
    use_4bit = os.environ.get("USE_4BIT", "true").lower() == "true"
    lora_config_path = CONFIG_DIR / "lora_config.json"
    training_config_path = CONFIG_DIR / "training_config.json"
    train_path = DATA_DIR / "train.jsonl"
    val_path = DATA_DIR / "validation.jsonl"

    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    logger.info(f"Model: {model_name}")
    logger.info(f"Output dir: {output_dir}")
    logger.info(f"Use 4-bit: {use_4bit}")

    with open(lora_config_path, "r", encoding="utf-8") as f:
        lora_config = json.load(f)
    with open(training_config_path, "r", encoding="utf-8") as f:
        training_config = json.load(f)

    lora_config = {k: v for k, v in lora_config.items() if not k.startswith("_")}
    training_config = {k: v for k, v in training_config.items() if not k.startswith("_")}

    logger.info(f"LoRA config: r={lora_config['r']}, alpha={lora_config['alpha']}, target_modules={lora_config['target_modules']}")
    logger.info(f"Training config: bs={training_config['per_device_train_batch_size']}, "
                f"grad_acc={training_config['gradient_accumulation_steps']}, "
                f"epochs={training_config['num_train_epochs']}, "
                f"lr={training_config['learning_rate']}")

    logger.info("Loading datasets...")
    train_samples = load_jsonl(train_path)
    val_samples = load_jsonl(val_path)
    logger.info(f"  Train: {len(train_samples)} samples")
    logger.info(f"  Validation: {len(val_samples)} samples")

    from datasets import Dataset
    train_dataset = Dataset.from_list(train_samples)
    val_dataset = Dataset.from_list(val_samples)

    logger.info("Loading tokenizer and model...")
    import torch
    from transformers import (
        AutoTokenizer,
        AutoModelForCausalLM,
        BitsAndBytesConfig,
        TrainingArguments,
    )

    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.chat_template = GEMMA_CHAT_TEMPLATE

    quantization_config = None
    if use_4bit:
        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
        )
        logger.info("Using 4-bit NF4 quantization")

    device_map = "auto"
    if not torch.cuda.is_available():
        logger.warning("CUDA not available! Training will run on CPU (extremely slow).")
        device_map = "cpu"
        quantization_config = None
        use_4bit = False

    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        quantization_config=quantization_config,
        device_map=device_map,
        trust_remote_code=True,
        torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
    )
    model.config.use_cache = False
    model.config.pretraining_tp = 1

    logger.info(f"Model loaded: {model.config.model_type}")
    logger.info(f"Total params: {model.num_parameters():,}")

    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

    if use_4bit and quantization_config:
        model = prepare_model_for_kbit_training(model)

    peft_config = LoraConfig(**lora_config)
    model = get_peft_model(model, peft_config)
    model.print_trainable_parameters()

    max_seq_length = training_config.get("max_seq_length", 2048)

    def tokenize_function(examples):
        texts = [format_chat(sample, tokenizer) for sample in examples]

        result = tokenizer(
            texts,
            truncation=True,
            padding=False,
            max_length=max_seq_length,
        )

        result["labels"] = result["input_ids"].copy()
        result["length"] = [len(ids) for ids in result["input_ids"]]
        return result

    logger.info("Tokenizing datasets...")
    tokenized_train = train_dataset.map(
        tokenize_function,
        batched=True,
        remove_columns=train_dataset.column_names,
        desc="Tokenizing train",
    )
    tokenized_val = val_dataset.map(
        tokenize_function,
        batched=True,
        remove_columns=val_dataset.column_names,
        desc="Tokenizing validation",
    )

    logger.info(f"  Train tokenized: {len(tokenized_train)}")
    logger.info(f"  Val tokenized: {len(tokenized_val)}")
    logger.info(f"  Sample token length range: {min(tokenized_train['length'])} - {max(tokenized_train['length'])}")

    training_args_dict = {k: v for k, v in training_config.items()
                          if k not in ("max_seq_length", "_description")}

    training_args = TrainingArguments(
        output_dir=output_dir,
        **training_args_dict,
        disable_tqdm=False,
    )

    from trl import SFTTrainer
    from transformers import DataCollatorForLanguageModeling

    data_collator = DataCollatorForLanguageModeling(
        tokenizer=tokenizer,
        mlm=False,
    )

    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_train,
        eval_dataset=tokenized_val,
        tokenizer=tokenizer,
        max_seq_length=max_seq_length,
        dataset_text_field="input_ids",
        packing=training_config.get("packing", False),
        data_collator=data_collator,
    )

    logger.info("Starting training...")
    train_result = trainer.train()

    logger.info(f"Training completed. Loss: {train_result.training_loss:.4f}")
    logger.info(f"Global steps: {train_result.global_step}")

    logger.info("Saving final adapter...")
    adapter_path = OUTPUTS_DIR / "adapter_model"
    trainer.save_model(str(adapter_path))
    tokenizer.save_pretrained(str(adapter_path))
    logger.info(f"Adapter saved to {adapter_path}")

    training_results = {
        "global_step": train_result.global_step,
        "training_loss": train_result.training_loss,
        "metrics": train_result.metrics,
        "model": model_name,
        "lora_config": lora_config,
        "training_config": training_config,
    }
    with open(str(OUTPUTS_DIR / "training_results.json"), "w") as f:
        json.dump(training_results, f, indent=2, default=str)

    logger.info("=" * 60)
    logger.info("Training complete!")
    logger.info(f"Final loss: {train_result.training_loss:.4f}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
