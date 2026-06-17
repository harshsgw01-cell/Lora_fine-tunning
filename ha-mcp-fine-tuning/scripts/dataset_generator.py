import json
import random
import sys
import copy
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.utils import (
    load_tools, get_tool_by_name,
    random_entity_id, random_area, random_human_area,
    generate_entity_id_for_tool, extract_param_schema,
    generate_param_value, format_tool_call,
    build_sample_id, validate_tool_params,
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


def parse_annotated_type(type_str: str) -> dict[str, Any]:
    if not type_str:
        return {"type": "str", "nullable": False, "description": "", "default": None}
    type_str = type_str.strip()

    description = ""
    default = None

    if type_str.startswith("Annotated["):
        field_match = __import__("re").search(
            r'Field\s*\(\s*(?:description\s*=\s*"((?:[^"\\]|\\.)*)"\s*)?,?\s*(?:default\s*=\s*([^)]+))?\s*\)',
            type_str,
        )
        if field_match:
            description = field_match.group(1) or ""
            default_str = field_match.group(2)
            if default_str:
                default_str = default_str.strip()
                if default_str == "None":
                    default = None
                elif default_str == "True":
                    default = True
                elif default_str == "False":
                    default = False
                else:
                    try:
                        default = float(default_str) if "." in default_str else int(default_str)
                    except ValueError:
                        default = default_str.strip("\"'")

    import re
    base_type_match = re.match(r"Annotated\[(.+?),", type_str)
    base_type = base_type_match.group(1).strip() if base_type_match else type_str

    nullable = "| None" in base_type
    base_type_clean = base_type.replace("| None", "").strip()

    if base_type_clean.startswith("Literal["):
        simplified = "Literal"
    elif any(base_type_clean.startswith(p) for p in ["list[", "List[", "array", "Array"]):
        simplified = "list"
    elif any(base_type_clean.startswith(p) for p in ["dict[", "Dict[", "object"]):
        simplified = "dict"
    elif base_type_clean in ("str", "bool", "int", "float", "Any"):
        simplified = base_type_clean
    elif "|" in base_type_clean:
        simplified = base_type_clean.split("|")[0].strip()
    else:
        simplified = base_type_clean

    return {
        "type": simplified,
        "nullable": nullable,
        "description": description.strip(),
        "default": default,
    }


def get_tool_params(tool: dict[str, Any]) -> dict[str, dict[str, Any]]:
    props = tool.get("inputSchema", {}).get("properties", {})
    required = tool.get("inputSchema", {}).get("required", [])
    params = {}
    for pname, pschema in props.items():
        if pname.startswith("_") or pname == "MandatoryBPS":
            continue
        parsed = parse_annotated_type(pschema.get("type", "str"))
        params[pname] = {
            "type": parsed["type"],
            "nullable": parsed["nullable"],
            "required": pname in required,
            "description": parsed["description"] or "",
            "default": pschema.get("default", parsed["default"]),
        }
    return params


VERB_MAP = {
    "get": ["get", "fetch", "retrieve", "find", "show me", "check", "view", "display", "pull", "look up"],
    "list": ["list", "show all", "get all", "display", "enumerate", "find all", "fetch all"],
    "set": ["set", "configure", "update", "change", "modify", "adjust", "create", "add", "turn on", "enable"],
    "remove": ["remove", "delete", "erase", "clear", "get rid of", "eliminate", "destroy"],
    "call": ["call", "run", "execute", "trigger", "invoke", "fire", "activate", "start", "perform"],
    "search": ["search", "find", "look for", "query", "discover", "locate", "seek", "browse"],
    "manage": ["manage", "control", "handle", "operate", "administer", "oversee", "run"],
}
MISC_VERBS = ["do", "perform", "execute", "run", "process", "handle", "complete", "carry out"]

SINGLE_INSTRUCTION_TEMPLATES = [
    "{verb} {entity_desc}",
    "Can you {verb} {entity_desc}?",
    "{verb} {entity_desc} for me",
    "I need to {verb} {entity_desc}",
    "Please {verb} {entity_desc}",
    "{verb} the {entity_desc}",
    "Would you {verb} {entity_desc}?",
    "Go ahead and {verb} {entity_desc}",
    "I want to {verb} {entity_desc}",
    "Could you please {verb} {entity_desc}",
    "I'd like to {verb} {entity_desc}",
    "{verb} the {entity_type} in the {area}",
    "Can you {verb} the {entity_name}?",
    "Please {verb} the {entity_name} in the {area}",
    "I need the {entity_type} {verb}ed in the {area}",
]

MULTI_ACTION_VERBS = ["Automate", "Set up", "Configure", "Create a workflow to", "Build an automation to", "Orchestrate", "Implement", "Create a routine for"]


def _get_verbs_for_tool(tool_name: str) -> list[str]:
    for key, verbs in VERB_MAP.items():
        if key in tool_name:
            return verbs
    return MISC_VERBS


def _get_entity_desc(tool: dict[str, Any]) -> str:
    return tool.get("tags", [""])[0] if tool.get("tags") else tool.get("name", "")


def _generate_single_instruction(tool: dict[str, Any], include_context: bool = False) -> str:
    verbs = _get_verbs_for_tool(tool["name"])
    verb = random.choice(verbs)
    entity_desc = _get_entity_desc(tool)
    template = random.choice(SINGLE_INSTRUCTION_TEMPLATES)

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
    return result[:250]


def _generate_param_values(tool: dict[str, Any]) -> dict[str, Any]:
    props = tool.get("inputSchema", {}).get("properties", {})
    params = {}
    for pname, pschema in props.items():
        if pname.startswith("_") or pname == "MandatoryBPS":
            continue
        params[pname] = generate_param_value(pname, pschema)
    return params


def build_single_tool_messages(tool: dict[str, Any], params: dict[str, Any]) -> tuple[str, str]:
    instruction = _generate_single_instruction(tool)
    tool_call_json = json.dumps({"tool": tool["name"], "arguments": params}, ensure_ascii=False)
    return instruction, tool_call_json


def build_multi_tool_messages(tools_list: list[dict[str, Any]], steps: list[tuple[str, dict[str, Any]]]) -> tuple[str, str]:
    instructions = []
    for tool_name, _ in steps:
        tool = get_tool_by_name(tools_list, tool_name)
        if tool:
            instructions.append(_get_entity_desc(tool))

    workflow_desc = " then ".join(instructions[:3])
    if len(instructions) > 3:
        workflow_desc += f" and {len(instructions) - 3} more steps"

    verb = random.choice(MULTI_ACTION_VERBS)
    instruction = f"{verb} {workflow_desc}"

    all_calls = []
    for i, (tool_name, args) in enumerate(steps):
        all_calls.append({"step": i + 1, "tool_call": tool_name, "arguments": args})

    response = json.dumps(all_calls, ensure_ascii=False)
    return instruction, response


def make_sample(messages: list[dict[str, str]], metadata: dict[str, Any]) -> dict[str, Any]:
    return {"messages": messages, **metadata}


def generate_single_tool_samples(tools: list[dict[str, Any]], config: dict[str, Any]) -> list[dict[str, Any]]:
    samples = []
    standard_per = config["samples_per_tool"]["standard"]
    edge_per = config["samples_per_tool"]["edge_case"]

    for tool in tools:
        for i in range(standard_per):
            params = _generate_param_values(tool)
            errors = validate_tool_params(tool, params)
            if errors:
                for e in errors:
                    pname = e.replace("Missing required param: ", "").strip()
                    props = tool.get("inputSchema", {}).get("properties", {})
                    if pname in props:
                        params[pname] = generate_param_value(pname, props[pname])

            instruction, response = build_single_tool_messages(tool, params)
            samples.append(make_sample(
                messages=[
                    {"role": "user", "content": instruction},
                    {"role": "assistant", "content": response},
                ],
                metadata={
                    "sample_id": build_sample_id(tool["name"], "standard", i),
                    "task_type": "single_tool",
                    "tool_name": tool["name"],
                    "tool_group": tool.get("tags", [""])[0] if tool.get("tags") else "",
                    "variant": "standard",
                    "expected_tool_call": {"tool": tool["name"], "arguments": params},
                    "difficulty": "standard",
                }
            ))

        for i in range(edge_per):
            params = _generate_param_values(tool)
            instruction, response = build_single_tool_messages(tool, params)
            edge_type = random.choice(["missing_optional", "vague_instruction", "wrong_domain"])
            samples.append(make_sample(
                messages=[
                    {"role": "user", "content": f"({edge_type}) {instruction}"},
                    {"role": "assistant", "content": response},
                ],
                metadata={
                    "sample_id": build_sample_id(tool["name"], "edge", i),
                    "task_type": "single_tool",
                    "tool_name": tool["name"],
                    "tool_group": tool.get("tags", [""])[0] if tool.get("tags") else "",
                    "variant": "edge_case",
                    "expected_tool_call": {"tool": tool["name"], "arguments": params},
                    "difficulty": "edge_case",
                }
            ))

    return samples


def generate_multi_tool_samples(tools: list[dict[str, Any]], groups: dict[str, list[str]], config: dict[str, Any], single_count: int) -> list[dict[str, Any]]:
    samples = []
    total_target = config["total_target_samples"]
    multi_target = total_target - single_count

    if multi_target <= 0:
        return samples

    two_target = int(multi_target * config["multi_tool_ratio"]["two_tool"])
    three_target = int(multi_target * config["multi_tool_ratio"]["three_tool"])
    four_target = int(multi_target * config["multi_tool_ratio"]["four_plus_tool"])

    group_list = [(name, tl) for name, tl in groups.items() if len(tl) >= 2]

    def generate_for_length(num_steps: int, count: int):
        generated = 0
        attempts = 0
        max_attempts = max(count * 10, 100)
        while generated < count and attempts < max_attempts:
            attempts += 1
            if not group_list:
                break
            gname, gtools = random.choice(group_list)
            max_steps = min(num_steps, len(gtools))
            if max_steps < 2:
                continue
            chain = random.sample(gtools, min(max_steps, len(gtools)))
            if len(chain) < 2:
                continue

            steps = []
            for tool_name in chain:
                tool = get_tool_by_name(tools, tool_name)
                if not tool:
                    continue
                params = _generate_param_values(tool)
                errors = validate_tool_params(tool, params)
                if errors:
                    for e in errors:
                        pname = e.replace("Missing required param: ", "").strip()
                        props = tool.get("inputSchema", {}).get("properties", {})
                        if pname in props:
                            params[pname] = generate_param_value(pname, props[pname])
                steps.append((tool_name, params))

            if len(steps) < 2:
                continue

            instruction, response = build_multi_tool_messages(tools, steps)
            all_calls = [{"step": i + 1, "tool_call": tn, "arguments": a} for i, (tn, a) in enumerate(steps)]

            samples.append(make_sample(
                messages=[
                    {"role": "user", "content": instruction},
                    {"role": "assistant", "content": response},
                ],
                metadata={
                    "sample_id": build_sample_id(f"multi_{gname}", f"{num_steps}_step", generated),
                    "task_type": "multi_tool",
                    "tool_name": steps[0][0],
                    "tool_group": gname,
                    "workflow_length": num_steps,
                    "expected_workflow": all_calls,
                    "difficulty": "complex" if num_steps >= 4 else "standard",
                }
            ))
            generated += 1

    generate_for_length(2, two_target)
    generate_for_length(3, three_target)
    generate_for_length(random.randint(4, 6), four_target)

    return samples


def write_jsonl(samples: list[dict[str, Any]], path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for s in samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")


def convert_existing_to_messages(existing_path: Path, output_path: Path):
    with open(existing_path, "r", encoding="utf-8") as f:
        samples = [json.loads(line) for line in f if line.strip()]

    converted = []
    for s in samples:
        formatted = s.get("formatted_prompt", "")
        parts = formatted.split("<start_of_turn>user\n")
        if len(parts) > 1:
            user_part = parts[1].split("<end_of_turn>")[0].strip()
        else:
            user_part = s.get("instruction", "")

        parts = formatted.split("<start_of_turn>model\n")
        if len(parts) > 1:
            assistant_part = parts[1].split("<end_of_turn>")[0].strip()
        else:
            assistant_part = s.get("expected_response", "")

        messages = [
            {"role": "user", "content": user_part},
            {"role": "assistant", "content": assistant_part},
        ]

        metadata = {k: v for k, v in s.items() if k != "formatted_prompt"}
        converted.append({"messages": messages, **metadata})

    write_jsonl(converted, output_path)
    return len(converted)


def main():
    config = load_config()
    groups = load_tool_groups()
    tools = load_tools(TOOLS_JSON_PATH)

    print("=" * 60)
    print("HA MCP Dataset Generator")
    print("=" * 60)
    print(f"Loaded {len(tools)} tools, {len(groups)} tool groups")

    print("\n1. Generating single-tool samples...")
    single_samples = generate_single_tool_samples(tools, config)
    print(f"   Generated {len(single_samples)} single-tool samples")

    print("\n2. Generating multi-tool samples...")
    multi_samples = generate_multi_tool_samples(tools, groups, config, len(single_samples))
    print(f"   Generated {len(multi_samples)} multi-tool samples")

    all_samples = single_samples + multi_samples
    print(f"\n   Total: {len(all_samples)} samples")

    rng = random.Random(config["seed"])
    rng.shuffle(all_samples)

    total = len(all_samples)
    train_end = int(total * config["train_ratio"])
    val_end = train_end + int(total * config["validation_ratio"])
    train = all_samples[:train_end]
    val = all_samples[train_end:val_end]
    test = all_samples[val_end:]

    print(f"\n3. Saving splits...")
    write_jsonl(train, DATA_DIR / "train.jsonl")
    write_jsonl(val, DATA_DIR / "validation.jsonl")
    write_jsonl(test, DATA_DIR / "test.jsonl")
    print(f"   Train: {len(train)}, Validation: {len(val)}, Test: {len(test)}")

    print("\n4. Converting existing dataset to messages format (ha-mcp-fine-tuning/data/*_messages.jsonl)...")
    train_conv = convert_existing_to_messages(DATA_DIR / "train.jsonl", DATA_DIR / "train_messages.jsonl")
    val_conv = convert_existing_to_messages(DATA_DIR / "validation.jsonl", DATA_DIR / "validation_messages.jsonl")
    test_conv = convert_existing_to_messages(DATA_DIR / "test.jsonl", DATA_DIR / "test_messages.jsonl")
    print(f"   Converted: {train_conv} train, {val_conv} val, {test_conv} test")

    manifest = {
        "dataset_version": "2.0.0",
        "format": "messages",
        "total_samples": len(all_samples),
        "train": len(train),
        "validation": len(val),
        "test": len(test),
        "num_tools": len(tools),
        "tool_groups": len(groups),
        "task_types": {
            "single_tool": len(single_samples),
            "multi_tool": len(multi_samples),
        },
        "config": config,
    }
    manifest_path = DATA_DIR / "dataset_manifest_v2.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"\n5. Manifest saved: {manifest_path}")
    print("=" * 60)
    print("Dataset generation complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
