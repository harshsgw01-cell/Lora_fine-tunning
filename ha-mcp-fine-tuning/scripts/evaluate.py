import json
import sys
import re
import logging
from pathlib import Path
from typing import Any
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.utils import load_tools

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUTS_DIR = Path(__file__).resolve().parent.parent / "outputs"
TOOLS_JSON_PATH = Path(__file__).resolve().parent.parent.parent / "ha-mcp" / "site" / "src" / "data" / "tools.json"


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    samples = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                samples.append(json.loads(line))
    return samples


def extract_json_from_output(text: str) -> dict | list | None:
    text = text.strip()
    if text.startswith("{"):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
    if text.startswith("["):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
    json_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1).strip())
        except json.JSONDecodeError:
            pass
    json_match = re.search(r"(\{.*\})", text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1).strip())
        except json.JSONDecodeError:
            pass
    json_match = re.search(r"(\[.*\])", text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1).strip())
        except json.JSONDecodeError:
            pass
    return None


def normalize_tool_name(name: str) -> str:
    return name.strip().lower()


def normalize_arguments(args: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in args.items() if not k.startswith("_") and k not in ("MandatoryBPS",)}


def single_tool_accuracy(predicted: dict, expected: dict) -> dict[str, Any]:
    pred_tool = normalize_tool_name(predicted.get("tool", ""))
    exp_tool = normalize_tool_name(expected.get("tool_name", ""))

    tool_correct = pred_tool == exp_tool or pred_tool == normalize_tool_name(expected.get("tool", pred_tool))
    if not tool_correct:
        tool_correct = pred_tool == normalize_tool_name(expected.get("tool_call", {}).get("name", ""))

    pred_args = normalize_arguments(predicted.get("arguments", {}))
    exp_tool_call = expected.get("expected_tool_call", {})
    exp_args = normalize_arguments(exp_tool_call.get("arguments", {}))

    if not exp_args:
        exp_args = normalize_arguments(expected.get("arguments", {}))

    key_params_correct = True
    for k in exp_args:
        if k in pred_args:
            if str(pred_args[k]) != str(exp_args[k]):
                key_params_correct = False
        else:
            key_params_correct = False

    exact_match = tool_correct and key_params_correct

    return {
        "tool_correct": tool_correct,
        "key_params_correct": key_params_correct,
        "exact_match": exact_match,
    }


def multi_tool_accuracy(predicted: list, expected: dict) -> dict[str, Any]:
    expected_workflow = expected.get("expected_workflow", [])
    if not expected_workflow:
        return {"workflow_correct": False, "steps_correct": 0, "total_steps": 0, "exact_match": False}

    steps_correct = 0
    total_steps = max(len(predicted), len(expected_workflow))

    for i, exp_step in enumerate(expected_workflow):
        if i < len(predicted):
            pred_step = predicted[i]
            pred_call = pred_step.get("tool_call", pred_step.get("tool", ""))
            exp_call = exp_step.get("tool_call", "")
            if normalize_tool_name(pred_call) == normalize_tool_name(exp_call):
                steps_correct += 1

    workflow_correct = steps_correct == len(expected_workflow) and len(predicted) == len(expected_workflow)
    exact_match = workflow_correct

    return {
        "workflow_correct": workflow_correct,
        "steps_correct": steps_correct,
        "total_steps": total_steps,
        "exact_match": exact_match,
    }


def is_malformed(output: str, task_type: str) -> bool:
    if not output or not output.strip():
        return True
    if task_type == "single_tool":
        parsed = extract_json_from_output(output)
        if not isinstance(parsed, dict):
            return True
        if "tool" not in parsed:
            return True
    elif task_type == "multi_tool":
        parsed = extract_json_from_output(output)
        if not isinstance(parsed, list):
            return True
        if len(parsed) == 0:
            return True
    return False


def evaluate_model(
    model,
    tokenizer,
    test_samples: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    device: str = "cuda",
    max_new_tokens: int = 512,
) -> dict[str, Any]:
    import torch

    results = []
    single_tool_results = []
    multi_tool_results = []
    per_tool_stats: dict[str, dict] = defaultdict(lambda: {"correct": 0, "total": 0})
    malformed_count = 0
    total = len(test_samples)

    for idx, sample in enumerate(test_samples):
        prompt = sample.get("formatted_prompt", "")
        task_type = sample.get("task_type", "single_tool")
        tool_name = sample.get("tool_name", "unknown")

        prompt_parts = prompt.split("<start_of_turn>model\n")
        if len(prompt_parts) > 1:
            input_text = prompt_parts[0] + "<start_of_turn>model\n"
        else:
            input_text = prompt

        inputs = tokenizer(input_text, return_tensors="pt", truncation=True, max_length=2048).to(device)

        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=0.1,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
            )

        generated = tokenizer.decode(outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True).strip()

        if is_malformed(generated, task_type):
            malformed_count += 1
            per_tool_stats[tool_name]["total"] += 1
            results.append({
                "sample_id": sample.get("sample_id", ""),
                "task_type": task_type,
                "tool_name": tool_name,
                "expected": sample["expected_response"],
                "predicted": generated,
                "malformed": True,
                "exact_match": False,
            })
            continue

        parsed = extract_json_from_output(generated)

        if task_type == "single_tool" and isinstance(parsed, dict):
            eval_result = single_tool_accuracy(parsed, sample)
            exact_match = eval_result["exact_match"]
            single_tool_results.append(eval_result)
            per_tool_stats[tool_name]["total"] += 1
            if exact_match:
                per_tool_stats[tool_name]["correct"] += 1

            results.append({
                "sample_id": sample.get("sample_id", ""),
                "task_type": task_type,
                "tool_name": tool_name,
                "expected": sample["expected_response"],
                "predicted": generated,
                "parsed": parsed,
                "exact_match": exact_match,
                "malformed": False,
                "tool_correct": eval_result["tool_correct"],
                "key_params_correct": eval_result["key_params_correct"],
            })

        elif task_type == "multi_tool" and isinstance(parsed, list):
            eval_result = multi_tool_accuracy(parsed, sample)
            exact_match = eval_result["exact_match"]
            multi_tool_results.append(eval_result)
            per_tool_stats[tool_name]["total"] += 1
            if exact_match:
                per_tool_stats[tool_name]["correct"] += 1

            results.append({
                "sample_id": sample.get("sample_id", ""),
                "task_type": task_type,
                "tool_name": tool_name,
                "expected": sample["expected_response"],
                "predicted": generated,
                "parsed": parsed,
                "exact_match": exact_match,
                "malformed": False,
                "steps_correct": eval_result["steps_correct"],
                "total_steps": eval_result["total_steps"],
            })

        else:
            malformed_count += 1
            per_tool_stats[tool_name]["total"] += 1
            results.append({
                "sample_id": sample.get("sample_id", ""),
                "task_type": task_type,
                "tool_name": tool_name,
                "expected": sample["expected_response"],
                "predicted": generated,
                "parsed": parsed,
                "malformed": True,
                "exact_match": False,
            })

        if (idx + 1) % 100 == 0:
            logger.info(f"  Evaluated {idx + 1}/{total}")

    single_correct = sum(1 for r in single_tool_results if r["exact_match"])
    single_total = len(single_tool_results)
    multi_correct = sum(1 for r in multi_tool_results if r["exact_match"])
    multi_total = len(multi_tool_results)
    single_accuracy = single_correct / single_total if single_total > 0 else 0
    multi_accuracy = multi_correct / multi_total if multi_total > 0 else 0
    overall_correct = single_correct + multi_correct
    overall_total = single_total + multi_total
    overall_accuracy = overall_correct / overall_total if overall_total > 0 else 0
    malformed_rate = malformed_count / total if total > 0 else 0

    tool_metrics = {}
    for tname, stats in sorted(per_tool_stats.items()):
        precision = stats["correct"] / stats["total"] if stats["total"] > 0 else 0
        tool_metrics[tname] = {
            "correct": stats["correct"],
            "total": stats["total"],
            "accuracy": round(precision, 4),
        }

    metrics = {
        "overall_accuracy": round(overall_accuracy, 4),
        "single_tool_accuracy": round(single_accuracy, 4),
        "multi_tool_accuracy": round(multi_accuracy, 4),
        "malformed_output_rate": round(malformed_rate, 4),
        "total_samples": total,
        "single_tool_samples": single_total,
        "multi_tool_samples": multi_total,
        "malformed_count": malformed_count,
        "single_tool_correct": single_correct,
        "multi_tool_correct": multi_correct,
        "per_tool_metrics": tool_metrics,
    }

    return metrics


def generate_report(metrics: dict[str, Any], output_dir: Path):
    report_lines = []
    report_lines.append("=" * 60)
    report_lines.append("HA MCP LoRA Fine-Tuning - Evaluation Report")
    report_lines.append("=" * 60)
    report_lines.append("")
    report_lines.append(f"Total samples evaluated: {metrics['total_samples']}")
    report_lines.append(f"Single-tool samples:      {metrics['single_tool_samples']}")
    report_lines.append(f"Multi-tool samples:       {metrics['multi_tool_samples']}")
    report_lines.append(f"Malformed outputs:        {metrics['malformed_count']} ({metrics['malformed_output_rate']*100:.2f}%)")
    report_lines.append("")
    report_lines.append("-" * 60)
    report_lines.append("ACCURACY METRICS")
    report_lines.append("-" * 60)
    report_lines.append(f"Overall accuracy:        {metrics['overall_accuracy']*100:.2f}%")
    report_lines.append(f"Single-tool accuracy:    {metrics['single_tool_accuracy']*100:.2f}%")
    report_lines.append(f"Multi-tool accuracy:     {metrics['multi_tool_accuracy']*100:.2f}%")
    report_lines.append("")
    report_lines.append("-" * 60)
    report_lines.append("PER-TOOL BREAKDOWN (top 20)")
    report_lines.append("-" * 60)
    tool_metrics = metrics.get("per_tool_metrics", {})
    sorted_tools = sorted(tool_metrics.items(), key=lambda x: x[1]["total"], reverse=True)
    report_lines.append(f"{'Tool Name':40s} {'Correct':>8s} {'Total':>6s} {'Accuracy':>10s}")
    report_lines.append("-" * 66)
    for tname, tmetrics in sorted_tools[:20]:
        report_lines.append(f"{tname:40s} {tmetrics['correct']:>8d} {tmetrics['total']:>6d} {tmetrics['accuracy']*100:>9.2f}%")
    report_lines.append("")

    report = "\n".join(report_lines)
    print(report)

    report_path = output_dir / "evaluation_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    logger.info(f"Report saved to {report_path}")

    with open(output_dir / "evaluation_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)


def main():
    import torch

    adapter_path = os.environ.get("ADAPTER_PATH", str(OUTPUTS_DIR / "adapter_model"))
    base_model_name = os.environ.get("BASE_MODEL", "google/gemma-4-2b-it")
    test_path = os.environ.get("TEST_PATH", str(DATA_DIR / "test.jsonl"))

    eval_output_dir = OUTPUTS_DIR / "evaluation_results"
    eval_output_dir.mkdir(parents=True, exist_ok=True)

    tools = load_tools(TOOLS_JSON_PATH)
    test_samples = load_jsonl(Path(test_path))
    logger.info(f"Loaded {len(test_samples)} test samples")

    logger.info(f"Loading base model: {base_model_name}")
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    tokenizer = AutoTokenizer.from_pretrained(base_model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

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

    logger.info("Loading LoRA adapter...")
    from peft import PeftModel
    model = PeftModel.from_pretrained(model, adapter_path)
    model.eval()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info(f"Using device: {device}")

    metrics = evaluate_model(
        model=model,
        tokenizer=tokenizer,
        test_samples=test_samples,
        tools=tools,
        device=device,
    )

    generate_report(metrics, eval_output_dir)
    logger.info("Evaluation complete!")


if __name__ == "__main__":
    import os
    main()
