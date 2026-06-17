import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TOOLS_JSON_PATH = Path(__file__).resolve().parent.parent.parent / "ha-mcp" / "site" / "src" / "data" / "tools.json"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"


def parse_annotated_type(type_str: str) -> dict[str, Any]:
    if not type_str:
        return {"type": "str", "nullable": False, "description": "", "default": None}

    type_str = type_str.strip()

    description = ""
    default = None

    if type_str.startswith("Annotated["):
        inner = type_str[len("Annotated["):]
        depth = 1
        i = 0
        while i < len(inner) and depth > 0:
            if inner[i] == "[":
                depth += 1
            elif inner[i] == "]":
                depth -= 1
            i += 1
        remaining = inner[i:].strip()

        field_match = re.search(
            r'Field\s*\(\s*(?:description\s*=\s*"((?:[^"\\]|\\.)*)"\s*)?,?\s*(?:default\s*=\s*([^)]+))?\s*\)',
            remaining,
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
                        if "." in default_str:
                            default = float(default_str)
                        else:
                            default = int(default_str)
                    except ValueError:
                        default = default_str.strip('"\'')
    else:
        base_type = type_str

    base_type_match = re.match(r"Annotated\[(.+?),", type_str)
    if base_type_match:
        base_type = base_type_match.group(1).strip()
    else:
        base_type = type_str

    nullable = "| None" in base_type or "None" in base_type
    base_type_clean = base_type.replace("| None", "").strip()

    if base_type_clean.startswith("Literal["):
        literals_match = re.findall(r"'([^']*)'", base_type_clean)
        simplified = "Literal"
    elif base_type_clean.startswith("list[") or base_type_clean.startswith("List["):
        simplified = "list"
    elif base_type_clean.startswith("dict[") or base_type_clean.startswith("Dict["):
        simplified = "dict"
    elif base_type_clean == "str":
        simplified = "str"
    elif base_type_clean == "bool":
        simplified = "bool"
    elif base_type_clean == "int":
        simplified = "int"
    elif base_type_clean == "float":
        simplified = "float"
    elif base_type_clean == "Any":
        simplified = "any"
    else:
        simplified = base_type_clean

    if "|" in base_type_clean and simplified == base_type_clean:
        parts = [p.strip() for p in base_type_clean.split("|")]
        simplified = parts[0]

    return {
        "type": simplified,
        "nullable": nullable,
        "description": description.strip(),
        "default": default,
    }


def extract_tools() -> list[dict[str, Any]]:
    with open(TOOLS_JSON_PATH, "r", encoding="utf-8") as f:
        raw_tools = json.load(f)

    inventory = []
    tool_categories: dict[str, list[str]] = {}

    for t in raw_tools:
        name = t.get("name", "")
        title = t.get("title", "")
        description = t.get("description", "").split("\n\n")[0] if t.get("description") else ""
        tags = t.get("tags", [])
        annotations = t.get("annotations", {})
        source_file = t.get("source_file", "")

        category = tags[0] if tags else "Uncategorized"

        schema = t.get("inputSchema", {})
        properties = schema.get("properties", {})
        required_params = schema.get("required", [])

        parameters = {}
        for pname, pschema in properties.items():
            if pname.startswith("_") or pname == "MandatoryBPS":
                continue

            type_str = pschema.get("type", "str")
            parsed = parse_annotated_type(type_str)

            parameters[pname] = {
                "type": parsed["type"],
                "nullable": parsed["nullable"],
                "required": pname in required_params,
                "description": parsed["description"] or pschema.get("description", ""),
                "default": pschema.get("default", parsed["default"]),
            }

        example_input = {}
        for pname, pinfo in parameters.items():
            if pinfo["required"]:
                example_input[pname] = _generate_example(pname, pinfo)

        is_readonly = annotations.get("readOnlyHint", False)
        is_idempotent = annotations.get("idempotentHint", False)

        tool_entry = {
            "tool_name": name,
            "title": title,
            "description": description[:200] + "..." if len(description or "") > 200 else (description or ""),
            "category": category,
            "tags": tags,
            "read_only": is_readonly,
            "idempotent": is_idempotent,
            "source_file": source_file,
            "parameter_count": len(parameters),
            "required_parameter_count": len(required_params),
            "parameters": parameters,
            "required_parameters": [p for p in required_params if not p.startswith("_") and p != "MandatoryBPS"],
            "example_input": example_input,
        }
        inventory.append(tool_entry)

        if category not in tool_categories:
            tool_categories[category] = []
        tool_categories[category].append(name)

    return inventory, tool_categories


def _generate_example(pname: str, pinfo: dict[str, Any]) -> Any:
    ptype = pinfo.get("type", "str")
    if ptype == "str":
        return f"<{pname}>"
    elif ptype == "int":
        return 0
    elif ptype == "float":
        return 0.0
    elif ptype == "bool":
        return True
    elif ptype == "list":
        return []
    elif ptype == "dict":
        return {}
    elif ptype == "Literal":
        return "<valid_literal>"
    else:
        return f"<{pname}>"


def generate_report(inventory: list[dict[str, Any]], categories: dict[str, list[str]]) -> str:
    lines = []
    lines.append("# HA MCP Tools Inventory Report")
    lines.append("")
    lines.append(f"**Total tools**: {len(inventory)}")
    lines.append(f"**Total categories**: {len(categories)}")
    lines.append("")

    total_params = sum(t["parameter_count"] for t in inventory)
    total_required = sum(t["required_parameter_count"] for t in inventory)
    lines.append(f"**Total parameters**: {total_params}")
    lines.append(f"**Total required parameters**: {total_required}")
    lines.append("")

    lines.append("## Category Breakdown")
    for cat, tools in sorted(categories.items()):
        lines.append(f"- **{cat}**: {len(tools)} tools")
    lines.append("")

    lines.append("## Tool List")
    lines.append("")
    for t in inventory:
        lines.append(f"### {t['tool_name']}")
        lines.append(f"- **Title**: {t['title']}")
        lines.append(f"- **Category**: {t['category']}")
        lines.append(f"- **Read-only**: {t['read_only']}")
        lines.append(f"- **Parameters**: {t['parameter_count']} ({t['required_parameter_count']} required)")
        lines.append(f"- **Description**: {t['description'][:150]}")
        if t["parameters"]:
            lines.append("  | Parameter | Type | Required | Default | Description |")
            lines.append("  |-----------|------|----------|---------|-------------|")
            for pname, pinfo in t["parameters"].items():
                nullable = " | None" if pinfo["nullable"] else ""
                ptype = f"{pinfo['type']}{nullable}"
                req = "Yes" if pinfo["required"] else "No"
                default = str(pinfo["default"]) if pinfo["default"] is not None else "-"
                desc = pinfo["description"][:80].replace("|", "/")
                lines.append(f"  | {pname} | {ptype} | {req} | {default} | {desc} |")
        lines.append("")

    lines.append("## Tools With Missing Descriptions")
    missing_desc = [t for t in inventory if not t["description"].strip()]
    if missing_desc:
        for t in missing_desc:
            lines.append(f"- {t['tool_name']}")
    else:
        lines.append("All tools have descriptions.")
    lines.append("")

    lines.append("## Parameter Statistics")
    param_counts = sorted([t["parameter_count"] for t in inventory], reverse=True)
    lines.append(f"- Most params: {param_counts[0]} ({inventory[inventory.index(max(inventory, key=lambda x: x['parameter_count']))]['tool_name']})")
    lines.append(f"- Least params: {param_counts[-1]}")
    avg_params = sum(param_counts) / len(param_counts) if param_counts else 0
    lines.append(f"- Average params per tool: {avg_params:.1f}")
    lines.append("")

    lines.append("**Report generated by extract_tools.py**")
    return "\n".join(lines)


def main():
    print("=" * 60)
    print("HA MCP Tool Extraction System")
    print("=" * 60)

    inventory, categories = extract_tools()

    output_path = OUTPUT_DIR / "tools_inventory.json"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(inventory, f, indent=2, ensure_ascii=False)
    print(f"\nInventory saved: {output_path}")
    print(f"  Tools: {len(inventory)}")
    print(f"  Categories: {len(categories)}")

    report = generate_report(inventory, categories)
    report_path = OUTPUT_DIR / "tools_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"Report saved: {report_path}")

    print("\nCategory Summary:")
    for cat, tools in sorted(categories.items()):
        print(f"  {cat}: {len(tools)} tools")

    print("\nDone!")


if __name__ == "__main__":
    main()
