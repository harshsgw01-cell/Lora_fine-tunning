import json
import sys
import os
from pathlib import Path
from typing import Any
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TOOLS_JSON_PATH = Path(__file__).resolve().parent.parent.parent / "ha-mcp" / "site" / "src" / "data" / "tools.json"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"


def load_tools() -> list[dict[str, Any]]:
    with open(TOOLS_JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    samples = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                samples.append(json.loads(line))
            except json.JSONDecodeError as e:
                samples.append({"__parse_error__": str(e), "__line__": i, "__raw__": line[:200]})
    return samples


def check_messages_format(sample: dict[str, Any]) -> list[str]:
    errors = []
    messages = sample.get("messages")
    if messages is None:
        errors.append("missing 'messages' field")
        return errors
    if not isinstance(messages, list):
        errors.append("'messages' is not a list")
        return errors
    if len(messages) == 0:
        errors.append("'messages' is empty")

    for i, msg in enumerate(messages):
        if not isinstance(msg, dict):
            errors.append(f"messages[{i}] is not a dict")
            continue
        if "role" not in msg:
            errors.append(f"messages[{i}] missing 'role'")
        if "content" not in msg:
            errors.append(f"messages[{i}] missing 'content'")
        else:
            if not isinstance(msg["content"], str) or not msg["content"].strip():
                errors.append(f"messages[{i}] 'content' is empty/not a string")
        if msg.get("role") not in ("user", "assistant", "system"):
            errors.append(f"messages[{i}] invalid role: {msg.get('role')}")

    if len(messages) >= 2:
        if messages[0].get("role") != "user":
            errors.append("first message should be 'user'")
        if messages[-1].get("role") != "assistant":
            errors.append("last message should be 'assistant'")

    return errors


def check_tool_call_format(response: str, task_type: str) -> list[str]:
    errors = []
    if not response or not response.strip():
        return ["empty response"]

    try:
        if task_type == "multi_tool":
            parsed = json.loads(response)
            if not isinstance(parsed, list):
                errors.append("multi_tool response should be a JSON array")
            elif len(parsed) == 0:
                errors.append("multi_tool response is empty array")
            else:
                for i, step in enumerate(parsed):
                    if not isinstance(step, dict):
                        errors.append(f"step[{i}] is not a dict")
                        continue
                    if "tool_call" not in step and "tool" not in step:
                        errors.append(f"step[{i}] missing 'tool_call' or 'tool'")
        else:
            parsed = json.loads(response)
            if not isinstance(parsed, dict):
                errors.append("single_tool response should be a JSON object")
            elif "tool" not in parsed:
                errors.append("response missing 'tool' field")
    except json.JSONDecodeError:
        errors.append("response is not valid JSON")

    return errors


def validate_dataset(
    samples: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    name: str = "",
) -> dict[str, Any]:
    tool_names = {t["name"] for t in tools}
    total = len(samples)
    valid = 0
    invalid = 0
    errors_found: list[dict[str, Any]] = []
    tool_counts: Counter = Counter()
    task_type_counts: Counter = Counter()
    difficulty_counts: Counter = Counter()
    malformed_responses = 0
    sequence_id_errors = 0

    tool_params: dict[str, set[str]] = {}
    for t in tools:
        props = t.get("inputSchema", {}).get("properties", {})
        req = set(t.get("inputSchema", {}).get("required", []))
        tool_params[t["name"]] = {
            "all": set(p for p in props if not p.startswith("_") and p != "MandatoryBPS"),
            "required": set(p for p in req if not p.startswith("_") and p != "MandatoryBPS"),
        }

    for idx, sample in enumerate(samples):
        if "__parse_error__" in sample:
            invalid += 1
            errors_found.append({
                "sample_index": idx,
                "type": "parse_error",
                "detail": sample["__parse_error__"],
                "line": sample.get("__line__", idx + 1),
            })
            continue

        sample_errors = []

        task_type = sample.get("task_type", "single_tool")
        tool_name = sample.get("tool_name", "")

        msg_errors = check_messages_format(sample)
        sample_errors.extend([f"msg:{e}" for e in msg_errors])

        if tool_name and tool_name not in tool_names:
            sample_errors.append(f"unknown tool: {tool_name}")
        elif tool_name:
            tool_counts[tool_name] += 1

        task_type_counts[task_type] += 1
        difficulty_counts.get(sample.get("difficulty", "unknown"))
        difficulty_counts[sample.get("difficulty", "unknown")] += 1

        messages = sample.get("messages", [])
        for msg in messages:
            if msg.get("role") == "assistant":
                content = msg.get("content", "")
                tc_errors = check_tool_call_format(content, task_type)
                if tc_errors:
                    malformed_responses += 1
                    sample_errors.extend([f"response:{e}" for e in tc_errors])

        expected = sample.get("expected_tool_call", {})
        if expected and tool_name:
            params = expected.get("arguments", {})
            tparams = tool_params.get(tool_name, {})
            if tparams:
                for rp in tparams["required"]:
                    if rp not in params:
                        sample_errors.append(f"missing required param '{rp}' for {tool_name}")
                for k in params:
                    if k not in tparams["all"]:
                        sample_errors.append(f"unknown param '{k}' for {tool_name}")

        workflow = sample.get("expected_workflow", [])
        if workflow:
            for i, step in enumerate(workflow):
                wf_tool = step.get("tool_call", "")
                if wf_tool and wf_tool not in tool_names:
                    sample_errors.append(f"workflow step {i}: unknown tool '{wf_tool}'")
                step_num = step.get("step", 0)
                if step_num != i + 1:
                    sequence_id_errors += 1
                    if sequence_id_errors <= 5:
                        sample_errors.append(f"workflow step numbering: expected {i+1}, got {step_num}")

        if sample_errors:
            invalid += 1
            errors_found.append({
                "sample_index": idx,
                "type": "validation",
                "sample_id": sample.get("sample_id", ""),
                "tool_name": tool_name,
                "errors": sample_errors[:5],
            })
        else:
            valid += 1

    total_unique_tools = len(tool_counts)
    missing_tools = tool_names - set(tool_counts.keys())

    all_tool_counts = {}
    for tname in sorted(tool_names):
        all_tool_counts[tname] = tool_counts.get(tname, 0)

    return {
        "dataset_name": name,
        "total": total,
        "valid": valid,
        "invalid": invalid,
        "error_rate": round(invalid / total * 100, 2) if total > 0 else 0,
        "malformed_responses": malformed_responses,
        "malformed_rate": round(malformed_responses / total * 100, 2) if total > 0 else 0,
        "sequence_id_errors": sequence_id_errors,
        "task_type_distribution": dict(task_type_counts),
        "difficulty_distribution": dict(difficulty_counts),
        "unique_tools_covered": total_unique_tools,
        "tools_with_zero_samples": len(missing_tools),
        "missing_tools": sorted(list(missing_tools))[:20],
        "tool_sample_counts": all_tool_counts,
        "error_samples": errors_found[:50],
        "total_errors": len(errors_found),
    }


def generate_report(reports: list[dict[str, Any]]) -> str:
    lines = []
    lines.append("# Dataset Validation Report")
    lines.append("")
    lines.append(f"Generated by `dataset_validator.py`")
    lines.append("")

    for report in reports:
        lines.append(f"## Dataset: {report['dataset_name']}")
        lines.append("")
        lines.append("### Summary")
        lines.append(f"- **Total samples**: {report['total']}")
        lines.append(f"- **Valid**: {report['valid']}")
        lines.append(f"- **Invalid**: {report['invalid']} ({report['error_rate']}%)")
        lines.append(f"- **Malformed responses**: {report['malformed_responses']} ({report['malformed_rate']}%)")
        lines.append(f"- **Sequence ID errors**: {report['sequence_id_errors']}")
        lines.append("")

        lines.append("### Task Type Distribution")
        for tt, count in sorted(report["task_type_distribution"].items()):
            pct = round(count / report["total"] * 100, 1) if report["total"] > 0 else 0
            lines.append(f"- **{tt}**: {count} ({pct}%)")
        lines.append("")

        lines.append("### Difficulty Distribution")
        for diff, count in sorted(report["difficulty_distribution"].items()):
            pct = round(count / report["total"] * 100, 1) if report["total"] > 0 else 0
            lines.append(f"- **{diff}**: {count} ({pct}%)")
        lines.append("")

        lines.append(f"### Tool Coverage")
        lines.append(f"- **Unique tools covered**: {report['unique_tools_covered']}")
        lines.append(f"- **Tools with zero samples**: {report['tools_with_zero_samples']}")
        if report["missing_tools"]:
            for mt in report["missing_tools"]:
                lines.append(f"  - ⚠️ {mt}")
        lines.append("")

        lines.append("### Per-Tool Sample Counts (Top 20 Most Frequent)")
        sorted_tools = sorted(report["tool_sample_counts"].items(), key=lambda x: -x[1])
        lines.append("| Tool | Samples |")
        lines.append("|------|---------|")
        for tname, count in sorted_tools[:20]:
            lines.append(f"| {tname} | {count} |")
        if len(sorted_tools) > 20:
            lines.append(f"| ... and {len(sorted_tools) - 20} more | |")
        lines.append("")

        lines.append("### Per-Tool Sample Counts (Bottom 10 Least Frequent)")
        for tname, count in sorted_tools[-10:]:
            lines.append(f"- **{tname}**: {count}")
        lines.append("")

        if report["error_samples"]:
            lines.append("### Validation Errors (First 20)")
            for err in report["error_samples"][:20]:
                if err["type"] == "parse_error":
                    lines.append(f"- Line {err.get('line', '?')}: Parse error - {err['detail'][:100]}")
                else:
                    e_list = "; ".join(err.get("errors", []))
                    lines.append(f"- {err.get('sample_id', '?')} ({err.get('tool_name', '?')}): {e_list}")
            lines.append("")

    lines.append("---")
    lines.append("**Report generated by dataset_validator.py**")
    return "\n".join(lines)


def main():
    tools = load_tools()
    print("=" * 60)
    print("HA MCP Dataset Validator")
    print("=" * 60)
    print(f"Loaded {len(tools)} tools from tools.json")

    dataset_files = [
        ("New Messages Format (train)", DATA_DIR / "train.jsonl"),
        ("New Messages Format (validation)", DATA_DIR / "validation.jsonl"),
        ("New Messages Format (test)", DATA_DIR / "test.jsonl"),
        ("Converted Messages (train)", DATA_DIR / "train_messages.jsonl"),
        ("Converted Messages (validation)", DATA_DIR / "validation_messages.jsonl"),
        ("Converted Messages (test)", DATA_DIR / "test_messages.jsonl"),
    ]

    reports = []
    for name, path in dataset_files:
        if not path.is_file():
            print(f"\n{name}: {path.name} - NOT FOUND (skipping)")
            continue
        print(f"\n{name}: {path.name}")
        samples = load_jsonl(path)
        print(f"  Loaded {len(samples)} samples")
        report = validate_dataset(samples, tools, name)
        reports.append(report)
        print(f"  Valid: {report['valid']}, Invalid: {report['invalid']} ({report['error_rate']}%)")
        print(f"  Tools covered: {report['unique_tools_covered']}/{len(tools)}")
        print(f"  Malformed responses: {report['malformed_responses']} ({report['malformed_rate']}%)")
        if report["error_samples"]:
            print(f"  First error: {report['error_samples'][0]}")

    report_md = generate_report(reports)
    report_path = OUTPUT_DIR / "dataset_report.md"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_md)
    print(f"\nReport saved: {report_path}")

    print("\nDone!")


if __name__ == "__main__":
    main()
