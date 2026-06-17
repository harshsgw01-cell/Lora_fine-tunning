import json
import random
import hashlib
from pathlib import Path
from typing import Any

TOOLS_CACHE: list[dict[str, Any]] | None = None


def load_tools(tools_path: str | Path) -> list[dict[str, Any]]:
    global TOOLS_CACHE
    if TOOLS_CACHE is not None:
        return TOOLS_CACHE
    p = Path(tools_path)
    with open(p, "r", encoding="utf-8") as f:
        TOOLS_CACHE = json.load(f)
    return TOOLS_CACHE


def get_tool_by_name(tools: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    for t in tools:
        if t["name"] == name:
            return t
    return None


def get_tools_by_tag(tools: list[dict[str, Any]], tag: str) -> list[dict[str, Any]]:
    return [t for t in tools if tag in t.get("tags", [])]


def get_tool_groups(tools: list[dict[str, Any]]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for t in tools:
        for tag in t.get("tags", []):
            groups.setdefault(tag, []).append(t["name"])
    return groups


ENTITY_PREFIXES = [
    "light", "switch", "sensor", "binary_sensor", "climate",
    "cover", "lock", "fan", "media_player", "vacuum",
    "alarm_control_panel", "camera", "scene", "script", "automation",
    "input_boolean", "input_number", "input_select", "input_text",
    "timer", "counter", "group", "zone", "person", "sun",
    "weather", "calendar", "todo",
]

AREA_NAMES = [
    "living_room", "bedroom", "kitchen", "bathroom", "garage",
    "office", "dining_room", "hallway", "garden", "basement",
    "guest_room", "laundry_room", "study", "patio", "entrance",
    "nursery", "gym", "library", "mudroom", "pantry",
]

HUMAN_AREA_NAMES = {
    "living_room": "living room",
    "bedroom": "bedroom",
    "kitchen": "kitchen",
    "bathroom": "bathroom",
    "garage": "garage",
    "office": "office",
    "dining_room": "dining room",
    "hallway": "hallway",
    "garden": "garden",
    "basement": "basement",
    "guest_room": "guest room",
    "laundry_room": "laundry room",
    "study": "study",
    "patio": "patio",
    "entrance": "entrance",
    "nursery": "nursery",
    "gym": "gym",
    "library": "library",
    "mudroom": "mudroom",
    "pantry": "pantry",
}


def random_entity_id(prefix: str | None = None) -> str:
    prefix = prefix or random.choice(ENTITY_PREFIXES)
    name = random.choice([
        "main", "kitchen", "bedroom", "living_room", "hallway",
        "desk", "floor_lamp", "ceiling", "accent", "strip",
        "porch", "patio", "garage", "basement", "closet",
        "nursery", "office", "bathroom", "dining", "entryway",
    ])
    suffix = random.randint(1, 9)
    return f"{prefix}.{name}_{suffix}"


def random_area() -> str:
    return random.choice(AREA_NAMES)


def random_human_area() -> str:
    return random.choice(list(HUMAN_AREA_NAMES.values()))


def generate_entity_id_for_tool(tool_name: str) -> str | list[str] | None:
    domain_map = {
        "light": "light",
        "switch": "switch",
        "sensor": "sensor",
        "binary_sensor": "binary_sensor",
        "lock": "lock",
        "cover": "cover",
        "fan": "fan",
        "climate": "climate",
        "media_player": "media_player",
        "vacuum": "vacuum",
        "alarm_control_panel": "alarm_control_panel",
        "camera": "camera",
        "calendar": "calendar",
        "todo": "todo",
        "scene": "scene",
        "automation": "automation",
        "script": "script",
        "group": "group",
        "zone": "zone",
        "person": "person",
    }
    for ha_type, prefix in domain_map.items():
        if ha_type in tool_name.lower():
            return random_entity_id(prefix)
    if "state" in tool_name or "entity" in tool_name or "search" in tool_name:
        return random_entity_id()
    return None


def extract_param_schema(tool: dict[str, Any]) -> dict[str, Any]:
    schema = tool.get("inputSchema", {})
    properties = schema.get("properties", {})
    required = schema.get("required", [])
    return {"properties": properties, "required": required}


def is_read_only(tool: dict[str, Any]) -> bool:
    return tool.get("annotations", {}).get("readOnlyHint", False)


def is_idempotent(tool: dict[str, Any]) -> bool:
    return tool.get("annotations", {}).get("idempotentHint", False)


def param_type(param_schema: dict[str, Any]) -> str:
    raw = param_schema.get("type", "str")
    if "int" in raw or "Int" in raw:
        return "int"
    if "bool" in raw or "Bool" in raw:
        return "bool"
    if "float" in raw or "Float" in raw:
        return "float"
    if "list" in raw or "List" in raw or "array" in raw or "Array" in raw:
        return "list"
    if "dict" in raw or "Dict" in raw or "object" in raw:
        return "dict"
    if "Any" in raw or "any" in raw:
        return "any"
    return "str"


def generate_param_value(param_name: str, param_schema: dict[str, Any]) -> Any:
    ptype = param_type(param_schema)
    default = param_schema.get("default")

    if param_name in ("entity_id",):
        return random_entity_id()
    if param_name in ("area_id", "floor_id"):
        return random_area()
    if param_name in ("name", "title"):
        return f"{random.choice(['Main', 'Kitchen', 'Bedroom', 'Office', 'Living Room', 'Guest'])} {random.choice(['Light', 'Switch', 'Sensor', 'Device', 'Area', 'Zone', 'Automation', 'Scene'])}"
    if param_name in ("icon",):
        return f"mdi:{random.choice(['lightbulb', 'power', 'fan', 'lock', 'home', 'weather-sunny', 'bell', 'camera'])}"
    if "url" in param_name or "path" in param_name or "file" in param_name:
        if "dashboard" in param_name.lower():
            return f"lovelace-{random.randint(1, 9)}"
        return f"/config/{random.choice(['automations', 'scripts', 'scenes', 'customize'])}.yaml"
    if "color" in param_name:
        return random.choice(["red", "blue", "green", "white", "warm_white", "rgb(255,100,50)"])
    if "brightness" in param_name:
        return random.randint(50, 255)
    if "temperature" in param_name:
        return random.randint(18, 28)
    if "percentage" in param_name or "position" in param_name:
        return random.randint(0, 100)
    if "enabled" in param_name or "active" in param_name:
        return random.choice([True, False])
    if "mode" in param_name:
        return random.choice(["auto", "manual", "schedule", "eco", "comfort"])
    if "limit" in param_name or "max" in param_name or "size" in param_name:
        return random.randint(5, 50)
    if "offset" in param_name:
        return 0
    if "wait" in param_name:
        return random.choice([True, False])

    if ptype == "int":
        return random.randint(1, 100)
    if ptype == "bool":
        return random.choice([True, False])
    if ptype == "float":
        return round(random.uniform(0.5, 99.5), 1)
    if ptype == "list":
        return []
    if ptype == "dict":
        return {}
    if default is not None:
        return default
    return f"{param_name}_value"


def generate_entity_id_param(tool: dict[str, Any]) -> str | None:
    props = tool.get("inputSchema", {}).get("properties", {})
    for pname in props:
        if "entity_id" in pname:
            return random_entity_id()
    return None


def param_description(param_name: str, param_schema: dict[str, Any]) -> str:
    raw_type = param_schema.get("type", "str")
    desc_parts = []
    if param_schema.get("required"):
        desc_parts.append("required")
    desc_parts.append(f"type: {param_type(param_schema)}")
    default = param_schema.get("default")
    if default is not None:
        desc_parts.append(f"default: {default}")
    description = param_schema.get("description", "")
    if description:
        desc_parts.append(description)
    return " | ".join(desc_parts)


def format_tool_call(tool_name: str, params: dict[str, Any]) -> str:
    params_str = json.dumps(params, ensure_ascii=False)
    return f'{{"tool": "{tool_name}", "arguments": {params_str}}}'


def format_multi_tool_output(steps: list[dict[str, Any]]) -> str:
    calls = []
    for i, step in enumerate(steps):
        calls.append({
            "step": i + 1,
            "tool_call": step["tool"],
            "arguments": step.get("arguments", {})
        })
    return str(calls)


def build_sample_id(tool_name: str, variant: str, idx: int) -> str:
    raw = f"{tool_name}_{variant}_{idx}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def validate_tool_params(tool: dict[str, Any], params: dict[str, Any]) -> list[str]:
    schema = tool.get("inputSchema", {})
    required = schema.get("required", [])
    props = schema.get("properties", {})
    errors = []
    for r in required:
        if r not in params or params[r] is None or params[r] == "":
            if r in ("MandatoryBPS", "__name"):
                continue
            errors.append(f"Missing required param: {r}")
    for k in params:
        if k not in props:
            errors.append(f"Unknown param: {k}")
    return errors


def prompt_template_standard() -> str:
    return """<start_of_turn>user\n{instruction}\n<end_of_turn>\n<start_of_turn>model\n{response}<end_of_turn>"""


def prompt_template_system() -> str:
    return """<start_of_turn>user\n{system_message}\n\n{instruction}\n<end_of_turn>\n<start_of_turn>model\n{response}<end_of_turn>"""


SYSTEM_MESSAGE_SINGLE = "You are a Home Assistant automation assistant. Respond with only the tool call JSON."
SYSTEM_MESSAGE_MULTI = "You are a Home Assistant automation assistant. Respond with the sequence of tool calls as a JSON array."


def is_lighting_domain(tool_name: str) -> bool:
    return any(kw in tool_name for kw in ["light", "switch", "brightness", "color"])


def is_climate_domain(tool_name: str) -> bool:
    return any(kw in tool_name for kw in ["climate", "temperature", "thermostat"])


def is_security_domain(tool_name: str) -> bool:
    return any(kw in tool_name for kw in ["lock", "alarm", "camera", "door"])
