import sys
import os
import subprocess
import json
import platform
from pathlib import Path
from datetime import datetime


REQUIRED_PACKAGES = {
    "torch": "2.4.0",
    "transformers": "4.44.0",
    "accelerate": "0.33.0",
    "datasets": "2.20.0",
    "peft": "0.12.0",
    "bitsandbytes": "0.43.0",
    "trl": "0.9.0",
    "scikit-learn": "1.5.0",
    "matplotlib": "3.9.0",
    "sentencepiece": "0.2.0",
    "protobuf": "5.27.0",
    "tensorboard": "2.17.0",
    "einops": "0.8.0",
    "huggingface_hub": "0.24.0",
}

OPTIONAL_PACKAGES = {
    "deepspeed": "0.14.0",
    "optimum": "1.21.0",
}

ENV_VARS = {
    "MODEL_NAME": {"default": "google/gemma-4-E2B", "required": False},
    "USE_4BIT": {"default": "true", "required": False},
    "OUTPUT_DIR": {"default": None, "required": False},
    "HF_TOKEN": {"default": None, "required": False},
    "WANDB_API_KEY": {"default": None, "required": False},
}


def check_python():
    info = {
        "version": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "architecture": platform.architecture()[0],
    }
    major, minor, patch = sys.version_info[:3]
    info["valid"] = (major == 3 and minor >= 10)
    info["status"] = "PASS" if info["valid"] else "FAIL"
    return info


def check_pip():
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "--version"],
            capture_output=True, text=True, timeout=10
        )
        return {"status": "PASS", "version": result.stdout.strip()}
    except Exception as e:
        return {"status": "FAIL", "error": str(e)}


def check_packages():
    results = {}
    for pkg, min_version in REQUIRED_PACKAGES.items():
        try:
            mod = __import__(pkg.replace("-", "_").replace(".", ""))
            ver = getattr(mod, "__version__", "unknown")
            installed = True
        except (ImportError, ModuleNotFoundError):
            try:
                import importlib.metadata as ilm
                ver = ilm.version(pkg)
                installed = True
            except Exception:
                ver = "not installed"
                installed = False

        results[pkg] = {
            "installed": installed,
            "version": ver,
            "required": min_version,
            "status": "PASS" if installed else "FAIL",
        }

    for pkg, min_version in OPTIONAL_PACKAGES.items():
        try:
            import importlib.metadata as ilm
            ver = ilm.version(pkg)
            installed = True
        except Exception:
            ver = "not installed"
            installed = False
        results[pkg] = {
            "installed": installed,
            "version": ver,
            "required": min_version,
            "status": "INFO" if installed else "INFO",
        }

    return results


def check_gpu():
    info = {
        "cuda_available": False,
        "cuda_version": None,
        "device_count": 0,
        "devices": [],
        "status": "FAIL",
    }
    try:
        import torch
        info["cuda_available"] = torch.cuda.is_available()
        info["cuda_version"] = torch.version.cuda if hasattr(torch, "version") and hasattr(torch.version, "cuda") else None
        if info["cuda_available"]:
            info["device_count"] = torch.cuda.device_count()
            for i in range(info["device_count"]):
                props = torch.cuda.get_device_properties(i)
                info["devices"].append({
                    "name": props.name,
                    "total_memory_gb": round(props.total_mem / 1e9, 2),
                    "compute_capability": f"{props.major}.{props.minor}",
                })
            info["status"] = "PASS"
        else:
            info["status"] = "FAIL"
            info["message"] = "CUDA not available. Training will run on CPU (very slow)."
    except ImportError:
        info["status"] = "FAIL"
        info["message"] = "PyTorch not installed. Cannot check GPU."
    return info


def check_hf_access():
    info = {
        "hub_available": False,
        "logged_in": False,
        "model_access": False,
        "token_configured": False,
        "status": "FAIL",
    }
    model_name = os.environ.get("MODEL_NAME", "google/gemma-4-E2B")
    token = os.environ.get("HF_TOKEN", None)

    if token:
        info["token_configured"] = True

    try:
        from huggingface_hub import HfApi, login
        info["hub_available"] = True
        try:
            api = HfApi()
            if token:
                api.set_access_token(token)
                info["logged_in"] = True
            else:
                whoami = api.whoami()
                info["logged_in"] = True
        except Exception:
            info["logged_in"] = False

        if info["hub_available"]:
            try:
                model_info = api.model_info(model_name)
                info["model_access"] = True
                info["model_info"] = {
                    "id": model_info.id,
                    "private": model_info.private,
                    "downloads": model_info.downloads if hasattr(model_info, "downloads") else "unknown",
                }
            except Exception as e:
                info["model_access"] = False
                info["model_error"] = str(e)
    except ImportError:
        info["status"] = "FAIL"
        info["message"] = "huggingface_hub not installed."

    if info["hub_available"] and info["logged_in"] and info["model_access"]:
        info["status"] = "PASS"
    elif info["hub_available"] and not info["logged_in"]:
        info["status"] = "WARN"
    return info


def check_disk_space():
    try:
        import shutil
        total, used, free = shutil.disk_usage(".")
        return {
            "total_gb": round(total / 1e9, 2),
            "used_gb": round(used / 1e9, 2),
            "free_gb": round(free / 1e9, 2),
            "status": "PASS" if free > 10e9 else "FAIL",
        }
    except Exception:
        return {"status": "FAIL", "message": "Could not check disk space"}


def check_env_vars():
    results = {}
    for var, config in ENV_VARS.items():
        value = os.environ.get(var, None)
        if value:
            results[var] = {
                "set": True,
                "value": value if var not in ("HF_TOKEN", "WANDB_API_KEY") else "***",
                "status": "PASS",
            }
        elif config["default"]:
            results[var] = {
                "set": False,
                "default": config["default"],
                "status": "INFO",
            }
        else:
            results[var] = {
                "set": False,
                "default": None,
                "status": "WARN" if config["required"] else "INFO",
            }
    return results


def check_project_structure():
    base = Path(__file__).resolve().parent
    required_dirs = ["config", "data", "scripts", "outputs"]
    required_files = [
        "config/lora_config.json",
        "config/training_config.json",
        "config/dataset_config.json",
        "config/tool_groups.json",
        "scripts/utils.py",
        "scripts/dataset_builder.py",
        "scripts/train_lora.py",
        "scripts/evaluate.py",
        "scripts/export_model.py",
    ]
    results = {}
    for d in required_dirs:
        p = base / d
        results[f"dir:{d}"] = {"exists": p.is_dir(), "status": "PASS" if p.is_dir() else "FAIL"}
    for f in required_files:
        p = base / f
        results[f"file:{f}"] = {"exists": p.is_file(), "status": "PASS" if p.is_file() else "FAIL"}

    tools_json = base.parent / "ha-mcp" / "site" / "src" / "data" / "tools.json"
    results["file:ha-mcp/site/src/data/tools.json"] = {
        "exists": tools_json.is_file(),
        "status": "PASS" if tools_json.is_file() else "FAIL",
    }
    return results


def check_data():
    base = Path(__file__).resolve().parent
    data_files = ["train.jsonl", "validation.jsonl", "test.jsonl"]
    results = {}
    for f in data_files:
        p = base / "data" / f
        if p.is_file():
            line_count = sum(1 for _ in open(p, "r", encoding="utf-8"))
            results[f"data/{f}"] = {"exists": True, "lines": line_count, "status": "PASS"}
        else:
            results[f"data/{f}"] = {"exists": False, "status": "FAIL"}

    manifest = base / "data" / "dataset_manifest.json"
    if manifest.is_file():
        try:
            m = json.load(open(manifest, "r", encoding="utf-8"))
            results["data/dataset_manifest.json"] = {
                "exists": True,
                "total_samples": m.get("total_samples", "unknown"),
                "tools_covered": m.get("validation_report", {}).get("unique_tools_covered", "unknown"),
                "status": "PASS",
            }
        except Exception:
            results["data/dataset_manifest.json"] = {"exists": True, "valid": False, "status": "WARN"}
    else:
        results["data/dataset_manifest.json"] = {"exists": False, "status": "FAIL"}

    return results


def generate_report():
    report = {
        "timestamp": datetime.now().isoformat(),
        "system": platform.platform(),
        "hostname": platform.node(),
    }

    checks = {}
    checks["python"] = check_python()
    checks["pip"] = check_pip()
    checks["packages"] = check_packages()
    checks["gpu"] = check_gpu()
    checks["disk_space"] = check_disk_space()
    checks["environment_variables"] = check_env_vars()
    checks["hf_access"] = check_hf_access()
    checks["project_structure"] = check_project_structure()
    checks["data"] = check_data()

    report["checks"] = checks

    overall_pass = True
    summary_counts = {"PASS": 0, "FAIL": 0, "WARN": 0, "INFO": 0}

    def count_status(value):
        if isinstance(value, dict) and "status" in value:
            summary_counts[value["status"]] = summary_counts.get(value["status"], 0) + 1
            if value["status"] == "FAIL":
                nonlocal overall_pass
                overall_pass = False
        return value

    for category, check in checks.items():
        if isinstance(check, dict):
            if "status" in check:
                count_status(check)
            else:
                for k, v in check.items():
                    count_status(v)

    report["summary"] = {
        "overall_pass": overall_pass,
        "counts": summary_counts,
        "conclusion": (
            "SYSTEM READY" if overall_pass
            else "SYSTEM NOT READY - See failures above"
        ),
    }

    return report


def print_report(report):
    RED = "\033[91m" if os.name != "nt" else ""
    GREEN = "\033[92m" if os.name != "nt" else ""
    YELLOW = "\033[93m" if os.name != "nt" else ""
    CYAN = "\033[96m" if os.name != "nt" else ""
    RESET = "\033[0m" if os.name != "nt" else ""
    BOLD = "\033[1m" if os.name != "nt" else ""

    def color(s, c):
        return f"{c}{s}{RESET}" if c else s

    print("=" * 72)
    print(color(" HA MCP LoRA Fine-Tuning - Environment Setup Check", CYAN))
    print(f" Timestamp: {report['timestamp']}")
    print(f" System: {report['system']}")
    print("=" * 72)

    checks = report["checks"]

    print(f"\n{color('>>> Python', BOLD)}")
    py = checks["python"]
    print(f"  {color(py['status'], GREEN if py['status']=='PASS' else RED)} Version: {py['version'].split()[0]}")
    print(f"  Executable: {py['executable']}")

    print(f"\n{color('>>> GPU', BOLD)}")
    gpu = checks["gpu"]
    if gpu["status"] == "PASS":
        print(f"  {color('PASS', GREEN)} CUDA {gpu['cuda_version']} available")
        for d in gpu["devices"]:
            print(f"    {d['name']} - {d['total_memory_gb']} GB VRAM (CC {d['compute_capability']})")
    else:
        print(f"  {color(gpu['status'], RED)} {gpu.get('message', 'No GPU detected')}")

    print(f"\n{color('>>> Packages', BOLD)}")
    for pkg, info in checks["packages"].items():
        if info["status"] == "PASS":
            print(f"  {color('PASS', GREEN)} {pkg} == {info['version']}")
        elif info["status"] == "FAIL":
            print(f"  {color('FAIL', RED)} {pkg} (required: >= {info['required']})")
        else:
            print(f"  {color('INFO', YELLOW)} {pkg} == {info.get('version', 'not installed')} (optional)")

    print(f"\n{color('>>> Environment Variables', BOLD)}")
    for var, info in checks["environment_variables"].items():
        if info["status"] == "PASS":
            print(f"  {color('PASS', GREEN)} {var} = {info['value']}")
        elif info["status"] == "WARN":
            print(f"  {color('WARN', YELLOW)} {var} - not set (recommended)")
        else:
            print(f"  {color('INFO', CYAN)} {var} - not set (using default: {info.get('default', 'N/A')})")

    print(f"\n{color('>>> Hugging Face Access', BOLD)}")
    hf = checks["hf_access"]
    if hf["status"] == "PASS":
        print(f"  {color('PASS', GREEN)} Authenticated - model access confirmed for {os.environ.get('MODEL_NAME', 'google/gemma-4-E2B')}")
    elif hf["status"] == "WARN":
        print(f"  {color('WARN', YELLOW)} huggingface_hub available but not logged in")
    else:
        print(f"  {color('FAIL', RED)} {hf.get('message', 'HF access not available')}")

    print(f"\n{color('>>> Project Structure', BOLD)}")
    struct = checks["project_structure"]
    all_pass = True
    for name, info in struct.items():
        icon = color("OK", GREEN) if info["status"] == "PASS" else color("MISSING", RED)
        print(f"  [{icon}] {name.replace('file:', '').replace('dir:', '')}")
        if info["status"] != "PASS":
            all_pass = False
    if all_pass:
        print(f"  {color('All project files present.', GREEN)}")

    print(f"\n{color('>>> Data', BOLD)}")
    for name, info in checks["data"].items():
        if info["status"] == "PASS":
            extra = f" ({info.get('lines', '?')} lines)" if "lines" in info else ""
            covered = f" - {info.get('tools_covered', '?')} tools" if "tools_covered" in info else ""
            print(f"  {color('OK', GREEN)} {name}{extra}{covered}")
        else:
            print(f"  {color('MISSING', RED)} {name}")

    print(f"\n{color('>>> Disk Space', BOLD)}")
    ds = checks["disk_space"]
    if ds["status"] == "PASS":
        print(f"  {color('PASS', GREEN)} {ds['free_gb']} GB free")
    else:
        print(f"  {color('WARN', YELLOW)} {ds['free_gb']} GB free (may be tight for model storage)")

    print()
    print("=" * 72)
    summary = report["summary"]
    if summary["overall_pass"]:
        print(f" {color(summary['conclusion'], GREEN)}")
    else:
        print(f" {color(summary['conclusion'], RED)}")
    counts = summary["counts"]
    print(f" {counts.get('PASS', 0)} passed, {counts.get('FAIL', 0)} failed, {counts.get('WARN', 0)} warnings")
    print("=" * 72)
    print()

    if not summary["overall_pass"]:
        print("Quick fixes:")
        print("  1. pip install -r requirements.txt")
        print("  2. Set HF_TOKEN environment variable")
        print("  3. Ensure a CUDA-capable GPU is available")
        print("  4. Accept Gemma license: https://huggingface.co/google/gemma-4-E2B")

    return report


def save_report(report, path=None):
    if path is None:
        path = Path(__file__).resolve().parent / "outputs" / "setup_check_report.json"
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nReport saved to: {path}")


def main():
    report = generate_report()
    print_report(report)
    save_report(report)
    return 0 if report["summary"]["overall_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
