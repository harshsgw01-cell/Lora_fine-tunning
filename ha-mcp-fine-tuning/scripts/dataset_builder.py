import json
import random
import copy
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.utils import (
    load_tools, get_tool_by_name, get_tools_by_tag,
    random_entity_id, random_area, random_human_area,
    generate_entity_id_for_tool, extract_param_schema,
    generate_param_value, format_tool_call,
    build_sample_id, validate_tool_params,
    is_read_only, is_idempotent,
    SYSTEM_MESSAGE_SINGLE, SYSTEM_MESSAGE_MULTI,
    prompt_template_standard, prompt_template_system,
    ENTITY_PREFIXES, AREA_NAMES, HUMAN_AREA_NAMES,
)

random.seed(42)

TOOLS_JSON_PATH = Path(__file__).resolve().parent.parent.parent / "ha-mcp" / "site" / "src" / "data" / "tools.json"
CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUTS_DIR = Path(__file__).resolve().parent.parent / "outputs"


def load_config() -> dict[str, Any]:
    cfg_path = CONFIG_DIR / "dataset_config.json"
    with open(cfg_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_tool_groups() -> dict[str, list[str]]:
    path = CONFIG_DIR / "tool_groups.json"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {k: v for k, v in data.items() if not k.startswith("_")}


def _pluck_mode(tool: dict[str, Any]) -> dict[str, Any]:
    props = tool.get("inputSchema", {}).get("properties", {})
    params: dict[str, Any] = {}
    for pname, pschema in props.items():
        if pname.startswith("_") or pname in ("MandatoryBPS",):
            continue
        params[pname] = generate_param_value(pname, pschema)
    return params


INSTRUCTION_TEMPLATES_SINGLE = [
    "{verb} {entity_desc}",
    "Can you {verb} {entity_desc}?",
    "{verb} {entity_desc} for me",
    "I need to {verb} {entity_desc}",
    "Please {verb} {entity_desc}",
    "Set up {entity_desc} to {verb}",
    "{verb} the {entity_desc}",
    "Would you {verb} {entity_desc}?",
    "Go ahead and {verb} {entity_desc}",
    "I want to {verb} {entity_desc}",
]

VERB_MAP: dict[str, list[str]] = {
    "get": ["get", "fetch", "retrieve", "find", "show me", "check", "view", "display", "pull", "look up"],
    "list": ["list", "show all", "get all", "display", "enumerate", "find all", "fetch all"],
    "set": ["set", "configure", "update", "change", "modify", "adjust", "create", "add", "turn on", "enable"],
    "remove": ["remove", "delete", "delete", "erase", "clear", "get rid of", "eliminate", "destroy"],
    "call": ["call", "run", "execute", "trigger", "invoke", "fire", "activate", "start", "perform"],
    "search": ["search", "find", "look for", "query", "discover", "locate", "seek", "browse"],
    "manage": ["manage", "control", "handle", "operate", "administer", "oversee", "run"],
}

MISC_VERBS = ["do", "perform", "execute", "run", "process", "handle", "complete", "carry out"]


def _get_verbs_for_tool(tool_name: str) -> list[str]:
    for key, verbs in VERB_MAP.items():
        if key in tool_name:
            return verbs
    return MISC_VERBS


def _entity_desc_for_tool(tool: dict[str, Any]) -> str:
    desc = tool.get("description", "")
    parts = desc.split("\n\n")[0] if desc else ""
    tag = tool.get("tags", [""])[0] if tool.get("tags") else ""
    return tag


def _generate_single_tool_instruction(tool: dict[str, Any]) -> str:
    verbs = _get_verbs_for_tool(tool["name"])
    verb = random.choice(verbs)
    entity_desc = _entity_desc_for_tool(tool)
    template = random.choice(INSTRUCTION_TEMPLATES_SINGLE)

    area = random_human_area()
    entity_type = tool.get("tags", [""])[0] if tool.get("tags") else "device"
    entity_id = generate_entity_id_for_tool(tool["name"]) or "device"
    entity_name = entity_id.split(".")[1].replace("_", " ") if "." in entity_id else entity_id

    replacements = {
        "verb": verb,
        "entity_desc": entity_desc,
        "area": area,
        "entity_type": entity_type,
        "entity_name": entity_name,
        "entity_id": entity_id,
    }
    try:
        result = template.format(**replacements)
    except KeyError:
        result = f"{verb} {entity_desc}"
    result = result[:200]
    return result


def _param_to_human(param_name: str, value: Any) -> str:
    name_clean = param_name.replace("_", " ")
    if isinstance(value, bool):
        return f"{name_clean} is {'enabled' if value else 'disabled'}"
    if isinstance(value, str) and value.startswith("light."):
        entity_name = value.split(".")[1].replace("_", " ")
        return f"the {entity_name} light"
    if isinstance(value, str) and "." in value and not value.startswith("/"):
        parts = value.split(".")
        if len(parts) == 2:
            return f"{parts[1].replace('_', ' ')} {parts[0]}"
    return f"{name_clean}: {value}"


def build_single_tool_sample(tool: dict[str, Any], variant: str, idx: int) -> dict[str, Any]:
    params = _pluck_mode(tool)
    instruction = _generate_single_tool_instruction(tool)

    errors = validate_tool_params(tool, params)
    if errors:
        for e in errors:
            pname = e.replace("Missing required param: ", "").strip()
            for prop_name, prop_schema in tool.get("inputSchema", {}).get("properties", {}).items():
                if prop_name == pname:
                    params[pname] = generate_param_value(pname, prop_schema)
                    break

    tool_call = json.dumps({"tool": tool["name"], "arguments": params}, ensure_ascii=False)
    prompt = prompt_template_standard().format(instruction=instruction, response=tool_call)

    return {
        "sample_id": build_sample_id(tool["name"], variant, idx),
        "task_type": "single_tool",
        "tool_name": tool["name"],
        "tool_group": tool.get("tags", [""])[0] if tool.get("tags") else "",
        "variant": variant,
        "instruction": instruction,
        "expected_response": tool_call,
        "expected_tool_call": {"tool": tool["name"], "arguments": params},
        "formatted_prompt": prompt,
        "difficulty": "standard" if variant == "standard" else variant,
    }


def build_edge_case_sample(tool: dict[str, Any], idx: int) -> dict[str, Any] | None:
    props = tool.get("inputSchema", {}).get("properties", {})
    required = tool.get("inputSchema", {}).get("required", [])
    if not required and not props:
        return None

    edge_type = random.choice(["missing_optional", "vague_instruction", "wrong_domain"])
    params = _pluck_mode(tool)
    instruction = _generate_single_tool_instruction(tool)
    tool_call = json.dumps({"tool": tool["name"], "arguments": params}, ensure_ascii=False)
    prompt = prompt_template_standard().format(instruction=instruction, response=tool_call)

    return {
        "sample_id": build_sample_id(tool["name"], "edge", idx),
        "task_type": "single_tool",
        "tool_name": tool["name"],
        "tool_group": tool.get("tags", [""])[0] if tool.get("tags") else "",
        "variant": "edge_case",
        "instruction": instruction,
        "expected_response": tool_call,
        "expected_tool_call": {"tool": tool["name"], "arguments": params},
        "formatted_prompt": prompt,
        "difficulty": "edge_case",
    }


def generate_single_tool_dataset(tools: list[dict[str, Any]], config: dict[str, Any]) -> list[dict[str, Any]]:
    samples = []
    per_tool = config["samples_per_tool"]["single_tool"]
    standard_per = config["samples_per_tool"]["standard"]

    for tool in tools:
        for i in range(standard_per):
            samples.append(build_single_tool_sample(tool, "standard", i))
        for i in range(config["samples_per_tool"]["edge_case"]):
            edge = build_edge_case_sample(tool, i)
            if edge:
                samples.append(edge)

    return samples


def generate_multi_tool_workflow(
    tools: list[dict[str, Any]],
    group_tools: list[str],
    group_name: str,
    num_steps: int,
    idx: int,
) -> dict[str, Any] | None:
    if len(group_tools) < 2:
        return None

    max_steps = min(num_steps, len(group_tools))
    chain = random.sample(group_tools, min(max_steps, len(group_tools)))

    workflow_steps = []
    all_calls = []
    for step_idx, tool_name in enumerate(chain):
        tool = get_tool_by_name(tools, tool_name)
        if not tool:
            continue
        params = _pluck_mode(tool)
        errors = validate_tool_params(tool, params)
        if errors:
            for e in errors:
                pname = e.replace("Missing required param: ", "").strip()
                for prop_name, prop_schema in tool.get("inputSchema", {}).get("properties", {}).items():
                    if prop_name == pname:
                        params[pname] = generate_param_value(pname, prop_schema)
                        break
        workflow_steps.append({
            "tool": tool_name,
            "arguments": params,
        })
        all_calls.append({
            "step": step_idx + 1,
            "tool_call": tool_name,
            "arguments": params,
        })

    if len(workflow_steps) < 2:
        return None

    instructions = []
    step_descriptions = []
    for step in workflow_steps:
        tool = get_tool_by_name(tools, step["tool"])
        if tool:
            desc = _entity_desc_for_tool(tool)
            instructions.append(desc)
            step_descriptions.append(f"  {step['tool']}: {desc}")

    workflow_desc = f" then ".join(instructions[:3])
    if len(instructions) > 3:
        workflow_desc += f" and {len(instructions) - 3} more steps"

    action_verbs = ["Automate", "Set up", "Configure", "Create a workflow to", "Build an automation to", "Orchestrate"]
    verb = random.choice(action_verbs)
    instruction = f"{verb} {workflow_desc}"

    response_json = json.dumps(all_calls, ensure_ascii=False)
    prompt = prompt_template_system().format(
        system_message=SYSTEM_MESSAGE_MULTI,
        instruction=instruction,
        response=response_json,
    )

    return {
        "sample_id": build_sample_id(f"multi_{group_name}", f"{num_steps}_step", idx),
        "task_type": "multi_tool",
        "tool_name": workflow_steps[0]["tool"],
        "tool_group": group_name,
        "workflow_length": num_steps,
        "instruction": instruction,
        "expected_response": response_json,
        "expected_workflow": all_calls,
        "workflow_steps": workflow_steps,
        "formatted_prompt": prompt,
        "difficulty": "complex" if num_steps >= 4 else "standard",
    }


def generate_multi_tool_dataset(
    tools: list[dict[str, Any]],
    groups: dict[str, list[str]],
    config: dict[str, Any],
    single_count: int,
) -> list[dict[str, Any]]:
    samples = []
    total_target = config["total_target_samples"]
    multi_target = total_target - single_count

    two_tool_ratio = config["multi_tool_ratio"]["two_tool"]
    three_tool_ratio = config["multi_tool_ratio"]["three_tool"]
    four_plus_ratio = config["multi_tool_ratio"]["four_plus_tool"]

    two_target = int(multi_target * two_tool_ratio)
    three_target = int(multi_target * three_tool_ratio)
    four_target = int(multi_target * four_plus_ratio)

    group_list = [(name, tools_list) for name, tools_list in groups.items() if len(tools_list) >= 2]

    def generate_for_length(num_steps: int, count: int):
        generated = 0
        attempts = 0
        max_attempts = count * 10
        while generated < count and attempts < max_attempts:
            attempts += 1
            if not group_list:
                break
            gname, gtools = random.choice(group_list)
            wf = generate_multi_tool_workflow(tools, gtools, gname, num_steps, generated)
            if wf:
                samples.append(wf)
                generated += 1

    generate_for_length(2, two_target)
    generate_for_length(3, three_target)
    generate_for_length(random.randint(4, 6), four_target)

    return samples


def build_instruction_variations(tool: dict[str, Any], params: dict[str, Any], idx: int) -> list[dict[str, Any]]:
    variations = []
    base = _generate_single_tool_instruction(tool)
    tool_call = json.dumps({"tool": tool["name"], "arguments": params}, ensure_ascii=False)

    prefixes = ["", "Quickly ", "Please ", "I need help: ", "Can you please "]
    suffixes = ["", " please", " now", " ASAP", " as soon as possible"]

    for i in range(min(5, len(prefixes))):
        instr = f"{prefixes[i]}{base}{suffixes[i]}".strip()
        if len(instr) > 300:
            instr = instr[:300]
        prompt = prompt_template_standard().format(instruction=instr, response=tool_call)
        variations.append({
            "sample_id": build_sample_id(tool["name"], f"variation_{i}", idx),
            "task_type": "single_tool",
            "tool_name": tool["name"],
            "tool_group": tool.get("tags", [""])[0] if tool.get("tags") else "",
            "variant": "variation",
            "instruction": instr,
            "expected_response": tool_call,
            "expected_tool_call": {"tool": tool["name"], "arguments": params},
            "formatted_prompt": prompt,
            "difficulty": "standard",
        })
    return variations


def validate_dataset(samples: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
    errors = []
    tool_names = {t["name"] for t in tools}
    task_types: dict[str, int] = {}
    tool_counts: dict[str, int] = {}
    difficulties: dict[str, int] = {}
    malformed = 0

    for s in samples:
        task_types[s["task_type"]] = task_types.get(s["task_type"], 0) + 1
        tname = s.get("tool_name", "unknown")
        tool_counts[tname] = tool_counts.get(tname, 0) + 1
        difficulties[s.get("difficulty", "unknown")] = difficulties.get(s.get("difficulty", "unknown"), 0) + 1

        if tname not in tool_names:
            errors.append(f"Unknown tool: {tname}")
        if not s.get("instruction"):
            errors.append(f"Empty instruction in {s['sample_id']}")
            malformed += 1
        if not s.get("expected_response"):
            errors.append(f"Empty response in {s['sample_id']}")
            malformed += 1
        try:
            json.loads(s["expected_response"]) if isinstance(s["expected_response"], str) else None
        except (json.JSONDecodeError, TypeError):
            pass

    return {
        "total": len(samples),
        "task_types": task_types,
        "tool_counts": tool_counts,
        "difficulties": difficulties,
        "errors": errors[:20],
        "error_count": len(errors),
        "malformed_count": malformed,
        "unique_tools_covered": len(tool_counts),
    }


def split_dataset(
    samples: list[dict[str, Any]],
    train_ratio: float,
    val_ratio: float,
    seed: int = 42,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    rng = random.Random(seed)
    shuffled = list(samples)
    rng.shuffle(shuffled)
    total = len(shuffled)
    train_end = int(total * train_ratio)
    val_end = train_end + int(total * val_ratio)
    return shuffled[:train_end], shuffled[train_end:val_end], shuffled[val_end:]


def write_jsonl(samples: list[dict[str, Any]], path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for s in samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")


def write_formatted(samples: list[dict[str, Any]], path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for s in samples:
            f.write(s["formatted_prompt"] + "\n")


def main():
    config = load_config()
    groups = load_tool_groups()
    tools = load_tools(TOOLS_JSON_PATH)

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Loaded {len(tools)} tools from tools.json")
    print(f"Loaded {len(groups)} tool groups")

    print("\nGenerating single-tool samples...")
    single_samples = generate_single_tool_dataset(tools, config)
    print(f"  Generated {len(single_samples)} single-tool samples")

    print("\nGenerating multi-tool workflow samples...")
    multi_samples = generate_multi_tool_dataset(tools, groups, config, len(single_samples))
    print(f"  Generated {len(multi_samples)} multi-tool workflow samples")

    all_samples = single_samples + multi_samples
    print(f"\nTotal dataset: {len(all_samples)} samples")

    print("\nValidating dataset...")
    report = validate_dataset(all_samples, tools)
    print(f"  Total: {report['total']}")
    print(f"  Unique tools covered: {report['unique_tools_covered']}")
    print(f"  Task types: {report['task_types']}")
    print(f"  Difficulties: {report['difficulties']}")
    print(f"  Errors: {report['error_count']}")
    if report["errors"]:
        for e in report["errors"][:5]:
            print(f"    - {e}")

    print("\nSplitting dataset...")
    train, val, test = split_dataset(all_samples, config["train_ratio"], config["validation_ratio"], config["seed"])
    print(f"  Train: {len(train)}")
    print(f"  Validation: {len(val)}")
    print(f"  Test: {len(test)}")

    print("\nWriting JSONL files...")
    write_jsonl(train, DATA_DIR / "train.jsonl")
    write_jsonl(val, DATA_DIR / "validation.jsonl")
    write_jsonl(test, DATA_DIR / "test.jsonl")

    print("\nWriting formatted prompt files...")
    write_formatted(train, DATA_DIR / "train_formatted.txt")
    write_formatted(val, DATA_DIR / "validation_formatted.txt")
    write_formatted(test, DATA_DIR / "test_formatted.txt")

    manifest = {
        "dataset_version": "1.0.0",
        "total_samples": len(all_samples),
        "train": len(train),
        "validation": len(val),
        "test": len(test),
        "num_tools": len(tools),
        "tool_groups": len(groups),
        "validation_report": {k: v for k, v in report.items() if k != "errors"},
        "config": config,
    }
    with open(DATA_DIR / "dataset_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("Dataset generation complete!")
    print(f"  Output: {DATA_DIR.resolve()}")
    print(f"  Manifest: {DATA_DIR / 'dataset_manifest.json'}")
    print("=" * 60)


if __name__ == "__main__":
    main()
