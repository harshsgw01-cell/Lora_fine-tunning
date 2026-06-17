import json
import sys
import os
import logging
from pathlib import Path
from typing import Any
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"
CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"

GEMMA_CHAT_TEMPLATE = "{{ bos_token }}{% for message in messages %}{% if (message['role'] == 'user') != (loop.index0 % 2 == 0) %}{{ raise_exception('Conversation roles must alternate user/assistant/user/assistant/...') }}{% endif %}{% if message['role'] == 'user' %}{{ '<start_of_turn>user\n' + message['content'] | trim + '<end_of_turn>\n<start_of_turn>model\n' }}{% elif message['role'] == 'assistant' %}{{ message['content'] | trim + '<end_of_turn>\n' }}{% endif %}{% endfor %}}"


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    samples = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if line:
                try:
                    samples.append(json.loads(line))
                except json.JSONDecodeError as e:
                    logger.warning(f"Skipping line {i}: {e}")
    return samples


def analyze_token_lengths(
    samples: list[dict[str, Any]],
    tokenizer: Any,
    max_length: int = 2048,
) -> dict[str, Any]:
    lengths = []
    truncated_count = 0
    total = len(samples)

    for i, sample in enumerate(samples):
        messages = sample.get("messages", [])
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=False,
        )
        tokens = tokenizer.encode(text, truncation=False)
        length = len(tokens)
        lengths.append(length)
        if length > max_length:
            truncated_count += 1

        if (i + 1) % 1000 == 0:
            logger.info(f"  Analyzed {i+1}/{total}")

    lengths.sort()
    stats = {
        "total": total,
        "min_tokens": min(lengths) if lengths else 0,
        "max_tokens": max(lengths) if lengths else 0,
        "mean_tokens": round(sum(lengths) / len(lengths), 1) if lengths else 0,
        "median_tokens": lengths[len(lengths) // 2] if lengths else 0,
        "p90_tokens": lengths[int(len(lengths) * 0.9)] if lengths else 0,
        "p95_tokens": lengths[int(len(lengths) * 0.95)] if lengths else 0,
        "p99_tokens": lengths[int(len(lengths) * 0.99)] if lengths else 0,
        "truncated_at_{}".format(max_length): truncated_count,
        "truncation_rate": round(truncated_count / total * 100, 2) if total > 0 else 0,
    }

    return stats


def preprocess_dataset(
    samples: list[dict[str, Any]],
    tokenizer: Any,
    max_length: int = 2048,
    output_path: Path | None = None,
) -> list[dict[str, Any]]:
    processed = []

    for i, sample in enumerate(samples):
        messages = sample.get("messages", [])

        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=False,
        )

        tokenized = tokenizer(
            text,
            truncation=True,
            max_length=max_length,
            padding=False,
            return_tensors=None,
        )

        processed.append({
            "input_ids": tokenized["input_ids"],
            "attention_mask": tokenized.get("attention_mask", [1] * len(tokenized["input_ids"])),
            "labels": tokenized["input_ids"].copy(),
            "sample_id": sample.get("sample_id", f"sample_{i}"),
            "task_type": sample.get("task_type", "single_tool"),
            "tool_name": sample.get("tool_name", ""),
            "difficulty": sample.get("difficulty", "standard"),
        })

        if (i + 1) % 2000 == 0:
            logger.info(f"  Preprocessed {i+1}/{len(samples)}")

    if output_path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            for item in processed:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")

        logger.info(f"Saved {len(processed)} preprocessed samples to {output_path}")

    return processed


def format_chat_debug(tokenizer: Any):
    test_messages = [
        {"role": "user", "content": "Turn on the living room light"},
        {"role": "assistant", "content": '{"tool": "ha_call_service", "arguments": {"domain": "light", "service": "turn_on", "entity_id": "light.living_room"}}'},
    ]
    formatted = tokenizer.apply_chat_template(test_messages, tokenize=False, add_generation_prompt=False)
    tokens = tokenizer.encode(formatted)
    decoded = tokenizer.decode(tokens)

    logger.info("Chat Template Test:")
    logger.info(f"  Formatted text ({len(formatted)} chars):")
    logger.info(f"  {repr(formatted[:300])}...")
    logger.info(f"  Tokens: {len(tokens)}")
    logger.info(f"  Decoded matches: {formatted == decoded}")


def compute_statistics_report(
    train_stats: dict[str, Any],
    val_stats: dict[str, Any],
    test_stats: dict[str, Any],
) -> str:
    lines = []
    lines.append("# Gemma Training Data - Preprocessing Report")
    lines.append("")
    lines.append(f"Generated by `preprocess.py`")
    lines.append("")

    for name, stats in [("Train", train_stats), ("Validation", val_stats), ("Test", test_stats)]:
        lines.append(f"## {name} Dataset")
        lines.append("")
        lines.append(f"| Metric | Value |")
        lines.append(f"|--------|-------|")
        lines.append(f"| Samples | {stats['total']} |")
        lines.append(f"| Min tokens | {stats['min_tokens']} |")
        lines.append(f"| Max tokens | {stats['max_tokens']} |")
        lines.append(f"| Mean tokens | {stats['mean_tokens']} |")
        lines.append(f"| Median tokens | {stats['median_tokens']} |")
        lines.append(f"| P90 tokens | {stats['p90_tokens']} |")
        lines.append(f"| P95 tokens | {stats['p95_tokens']} |")
        lines.append(f"| P99 tokens | {stats['p99_tokens']} |")
        lines.append(f"| Truncated (2048) | {stats.get('truncated_at_2048', 'N/A')} ({stats.get('truncation_rate', 'N/A')}%) |")
        lines.append("")

    lines.append("## Recommendations")
    max_tokens = max(
        train_stats.get("p99_tokens", 0),
        val_stats.get("p99_tokens", 0),
        test_stats.get("p99_tokens", 0),
    )
    lines.append(f"- **Recommended max_seq_length**: at least {max_tokens + 64}")
    lines.append(f"- **Current max_seq_length**: 2048")
    if train_stats.get("truncation_rate", 0) > 5:
        lines.append("- ⚠️ High truncation rate detected! Increase max_seq_length.")
    else:
        lines.append("- ✅ Low truncation rate - current config is adequate.")
    lines.append("")

    lines.append("---")
    lines.append("**Report generated by preprocess.py**")
    return "\n".join(lines)


def main():
    max_seq_length = int(os.environ.get("MAX_SEQ_LENGTH", "2048"))
    model_name = os.environ.get("MODEL_NAME", "google/gemma-4-E2B")

    logger.info("=" * 60)
    logger.info("HA MCP Data Preprocessor")
    logger.info("=" * 60)
    logger.info(f"Model: {model_name}")
    logger.info(f"Max seq length: {max_seq_length}")

    logger.info("\nLoading datasets...")
    train = load_jsonl(DATA_DIR / "train.jsonl")
    val = load_jsonl(DATA_DIR / "validation.jsonl")
    test = load_jsonl(DATA_DIR / "test.jsonl")
    logger.info(f"  Train: {len(train)}, Val: {len(val)}, Test: {len(test)}")

    logger.info("\nLoading tokenizer...")
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    tokenizer.chat_template = GEMMA_CHAT_TEMPLATE

    logger.info(f"  Vocab size: {tokenizer.vocab_size}")
    logger.info(f"  Pad token: {tokenizer.pad_token}")
    logger.info(f"  EOS token: {tokenizer.eos_token}")

    logger.info("\nDebug chat template...")
    format_chat_debug(tokenizer)

    logger.info("\nAnalyzing token lengths (train)...")
    train_stats = analyze_token_lengths(train, tokenizer, max_seq_length)
    for k, v in train_stats.items():
        logger.info(f"  {k}: {v}")

    logger.info("\nAnalyzing token lengths (validation)...")
    val_stats = analyze_token_lengths(val, tokenizer, max_seq_length)
    for k, v in val_stats.items():
        logger.info(f"  {k}: {v}")

    logger.info("\nAnalyzing token lengths (test)...")
    test_stats = analyze_token_lengths(test, tokenizer, max_seq_length)
    for k, v in test_stats.items():
        logger.info(f"  {k}: {v}")

    logger.info("\nPreprocessing train dataset...")
    train_processed = preprocess_dataset(
        train, tokenizer, max_seq_length,
        OUTPUT_DIR / "preprocessed" / "train.jsonl",
    )

    logger.info("\nPreprocessing validation dataset...")
    val_processed = preprocess_dataset(
        val, tokenizer, max_seq_length,
        OUTPUT_DIR / "preprocessed" / "validation.jsonl",
    )

    logger.info("\nPreprocessing test dataset...")
    test_processed = preprocess_dataset(
        test, tokenizer, max_seq_length,
        OUTPUT_DIR / "preprocessed" / "test.jsonl",
    )

    report = compute_statistics_report(train_stats, val_stats, test_stats)
    report_path = OUTPUT_DIR / "tokenization_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    logger.info(f"\nReport saved: {report_path}")

    logger.info("\n" + "=" * 60)
    logger.info("Preprocessing complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
