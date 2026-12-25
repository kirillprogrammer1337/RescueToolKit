import ctypes
import csv
import hashlib
import importlib.util
import io
import json
import os
import platform
import re
import secrets
import shutil
import string
import subprocess
import sys
import threading
import time
import tkinter as tk
import traceback
import webbrowser
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

try:
    import psutil
except ImportError:
    psutil = None


APP_NAME = "RescueToolKit"
VERSION = "2027 Release"
NY_BANNER = "С Новым 2027 годом! Пусть в 2027-м ни один вирус, BSOD или битый загрузчик не сорвут эфир."

I18N = {
    "RU": {
        "scan": "Скан",
        "stop": "Стоп",
        "temps": "Темп.",
        "kill": "Убить PID",
        "ports": "Порты",
        "autorun": "Автозапуск",
        "zip": "Триаж ZIP",
        "json": "JSON",
        "topmost": "Поверх окон",
        "autofix": "Auto-Fix All",
        "load_mods": "Моды",
        "tab_procs": "Процессы",
        "tab_rat": "RAT",
        "tab_auto": "Авто/WMI",
        "tab_reg": "Реестр",
        "tab_recent": "48ч",
        "tab_net": "Сеть",
        "tab_svc": "Службы",
        "tab_tasks": "Задачи",
        "tab_pol": "Политики",
        "tab_temp": "Темп.",
        "tab_sys": "Инфо",
        "tab_sum": "Сводка",
        "tab_viewer": "HEX",
        "tab_hosts": "hosts",
        "tab_rescue": "Восстановление",
        "tab_clicker": "Кликер",
    },
    "EN": {
        "scan": "Scan",
        "stop": "Stop",
        "temps": "Temps",
        "kill": "Kill PID",
        "ports": "Sockets",
        "autorun": "Autorun",
        "zip": "Triage ZIP",
        "json": "JSON",
        "topmost": "Topmost",
        "autofix": "Auto-Fix All",
        "load_mods": "Mods",
        "tab_procs": "Processes",
        "tab_rat": "RAT",
        "tab_auto": "Auto/WMI",
        "tab_reg": "Registry",
        "tab_recent": "48h",
        "tab_net": "Network",
        "tab_svc": "Services",
        "tab_tasks": "Tasks",
        "tab_pol": "Policies",
        "tab_temp": "Temps",
        "tab_sys": "SysInfo",
        "tab_sum": "Summary",
        "tab_viewer": "HEX",
        "tab_hosts": "hosts",
        "tab_rescue": "Recovery",
        "tab_clicker": "Clicker",
    },
}

DARK_PALETTE = {
    "bg": "#0b0f14",
    "panel": "#121821",
    "card": "#17202c",
    "border": "#263244",
    "fg": "#e6edf3",
    "muted": "#8b9bb0",
    "accent": "#22d3ee",
    "accent_bg": "#153243",
    "ok_bg": "#102a1f",
    "ok_fg": "#6ee7b7",
    "warn_bg": "#2e2110",
    "warn_fg": "#fdba74",
    "crit_bg": "#331419",
    "crit_fg": "#fda4af",
    "hij_bg": "#312b10",
    "hij_fg": "#fde047",
}

LIGHT_PALETTE = {
    "bg": "#f3f6f9",
    "panel": "#ffffff",
    "card": "#e9eff5",
    "border": "#cbd5e1",
    "fg": "#0f172a",
    "muted": "#475569",
    "accent": "#0f766e",
    "accent_bg": "#ccfbf1",
    "ok_bg": "#dcfce7",
    "ok_fg": "#14532d",
    "warn_bg": "#ffedd5",
    "warn_fg": "#7c2d12",
    "crit_bg": "#fee2e2",
    "crit_fg": "#7f1d1d",
    "hij_bg": "#fef9c3",
    "hij_fg": "#713f12",
}

KERNEL_PIDS = {0, 4}
KERNEL_NAMES = {
    "system idle process", "system", "registry", "secure system", "memory compression",
}
SYSTEM_NAMES = {
    "svchost.exe", "csrss.exe", "lsass.exe", "explorer.exe", "taskmgr.exe",
    "wininit.exe", "winlogon.exe", "services.exe", "smss.exe", "logonui.exe",
}
USER_APP_NAMES = {
    "chrome.exe", "msedge.exe", "firefox.exe", "discord.exe", "telegram.exe",
    "steam.exe", "code.exe", "obs64.exe", "vlc.exe", "spotify.exe",
}
SUSPICIOUS_PATHS = (
    "\\temp\\", "\\appdata\\local\\temp\\", "\\users\\public\\", "\\recycle.bin\\",
)
SUSPICIOUS_CMD_TOKENS = (
    "-enc", "encodedcommand", "frombase64string",
    "invoke-webrequest", "downloadstring", "iex ",
)
SCRIPT_EXTS = {".exe", ".dll", ".bat", ".cmd", ".vbs", ".vbe", ".js", ".ps1", ".scr", ".hta"}
PROXY_DLLS = ("version.dll", "dxgi.dll", "dinput8.dll", "winmm.dll", "dbghelp.dll", "uxtheme.dll")

SAFE_WMI_FILTERS = {"scm event log filter"}
SAFE_WMI_CONSUMERS = {"nteventlogeventconsumer"}

POLICY_SPECS = [
    ("Диспетчер задач (HKCU)", "USER", r"Software\Microsoft\Windows\CurrentVersion\Policies\System", "DisableTaskMgr"),
    ("Диспетчер задач (HKLM)", "SOFTWARE", r"Microsoft\Windows\CurrentVersion\Policies\System", "DisableTaskMgr"),
    ("Блокировка экрана (HKCU)", "USER", r"Software\Microsoft\Windows\CurrentVersion\Policies\System", "DisableLockWorkstation"),
    ("Выход из системы (HKCU)", "USER", r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer", "NoLogoff"),
    ("CMD (HKCU)", "USER", r"Software\Policies\Microsoft\Windows\System", "DisableCMD"),
    ("Редактор реестра (HKCU)", "USER", r"Software\Microsoft\Windows\CurrentVersion\Policies\System", "DisableRegistryTools"),
]

EXAMPLE_MOD_CODE = '''"""Example mod for RescueToolKit."""


def register_mod(app):
    app.log("[MOD] example_mod.py loaded")


def run(app):
    app.log("[MOD] example_mod.py executed")
'''


def fmt_num(n: int) -> str:
    if n < 10_000:
        return str(n)
    units = ("", "K", "M", "B", "T", "Qa", "Qi")
    val = float(n)
    idx = 0
    while val >= 1000.0 and idx < len(units) - 1:
        val /= 1000.0
        idx += 1
    if idx == len(units) - 1 and val >= 1000.0:
        return f"{n:.3e}"
    return f"{val:.2f}{units[idx]}"


def decode_console_bytes(raw: bytes) -> str:
    if not raw:
        return ""
    for enc in ("cp866", "utf-8", "cp1251"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("cp866", errors="replace")


def is_admin() -> bool:
    if os.name != "nt":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin(extra_args: list[str] | None = None) -> bool:
    if os.name != "nt":
        return False
    try:
        if getattr(sys, "frozen", False):
            exe = sys.executable
            params = list(sys.argv[1:]) + (extra_args or [])
        else:
            exe = sys.executable
            script = str(Path(__file__).resolve())
            params = [script] + list(sys.argv[1:]) + (extra_args or [])
        joined = subprocess.list2cmdline(params)
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, joined, None, 1)
        return rc > 32
    except Exception:
        return False


def run_cmd(args: list[str], timeout: int = 12) -> tuple[int, str]:
    try:
        res = subprocess.run(
            args,
            capture_output=True,
            timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        out = decode_console_bytes(res.stdout or b"") + decode_console_bytes(res.stderr or b"")
        return res.returncode, out
    except subprocess.TimeoutExpired:
        return 124, f"TIMEOUT ({timeout}s)"
    except Exception as exc:
        return 1, str(exc)


def get_base_dir() -> Path:
    preferred = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
    try:
        preferred.mkdir(parents=True, exist_ok=True)
        probe = preferred / ".rt_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return preferred
    except Exception:
        fallback = Path(os.environ.get("TEMP", ".")) / APP_NAME
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


def write_crash_log(exc: BaseException) -> Path:
    path = get_base_dir() / "crash.log"
    try:
        tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        with path.open("a", encoding="utf-8") as f:
            f.write(f"\n=== {datetime.now().isoformat()} ===\n{tb}\n")
    except Exception:
        pass
    return path


def maybe_relaunch_masked() -> bool:
    if not getattr(sys, "frozen", False):
        return False
    if "--masked" in sys.argv or "--no-mask" in sys.argv or "--elevated" in sys.argv:
        return False
    try:
        src = Path(sys.executable).resolve()
        mask_dir = Path(os.environ.get("TEMP", str(src.parent))) / "rt_runtime"
        if src.parent.resolve() == mask_dir.resolve():
            return False
        mask_dir.mkdir(parents=True, exist_ok=True)
        dst = mask_dir / f"rt_{secrets.token_hex(4)}.exe"
        shutil.copy2(src, dst)
        subprocess.Popen(
            [str(dst), "--masked", f"--origin={src}"],
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        return True
    except Exception:
        return False


def get_origin_exe() -> Path | None:
    for arg in sys.argv[1:]:
        if arg.startswith("--origin="):
            p = Path(arg.split("=", 1)[1].strip('"'))
            if p.exists():
                return p
    if getattr(sys, "frozen", False):
        p = Path(sys.executable)
        return p if p.exists() else None
    return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    try:
        with path.open("rb") as f:
            while chunk := f.read(1024 * 256):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def is_winre() -> bool:
    if os.name != "nt":
        return False
    if os.environ.get("SystemRoot", r"X:\Windows").lower().startswith("x:\\"):
        return True
    rc, out = run_cmd(["reg", "query", r"HKLM\SYSTEM\CurrentControlSet\Control\MiniNT"], timeout=4)
    return rc == 0 and "MiniNT" in out


def detect_windows_and_hive() -> tuple[str, str]:
    current = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    found: list[Path] = []
    if os.name == "nt":
        for ch in string.ascii_uppercase:
            p = Path(f"{ch}:\\Windows")
            try:
                if (p / "System32" / "config" / "SOFTWARE").exists():
                    found.append(p)
            except OSError:
                continue
    chosen = next((p for p in found if str(p).lower() != "x:\\windows"), current)
    drive = chosen.drive or "C:"
    users_dir = Path(drive + "\\") / "Users"
    hive = ""
    if users_dir.exists():
        try:
            for prof in users_dir.iterdir():
                if prof.name.lower() in {"public", "default", "default user", "all users"}:
                    continue
                ntuser = prof / "NTUSER.DAT"
                if ntuser.exists():
                    hive = str(ntuser)
                    break
        except OSError:
            pass
    return str(chosen), hive


def parse_reg_values(output: str) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    types = ("REG_SZ", "REG_EXPAND_SZ", "REG_MULTI_SZ", "REG_DWORD", "REG_QWORD", "REG_BINARY")
    for raw in output.splitlines():
        line = raw.strip()
        if not line or line.startswith(("HKEY_", "ERROR")):
            continue
        for rt in types:
            m = re.match(rf"^(.+?)\s+{rt}\s+(.*)$", line)
            if m:
                rows.append((m.group(1).strip(), rt, m.group(2).strip()))
                break
    return rows


def reg_query_val(key: str, name: str) -> str | None:
    rc, out = run_cmd(["reg", "query", key, "/v", name], timeout=5)
    if rc != 0:
        return None
    for k, _, v in parse_reg_values(out):
        if k.lower() == name.lower():
            return v
    return None


def reg_backup(key: str, out_dir: Path, label: str) -> Path | None:
    out_dir.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", label)
    dst = out_dir / f"{safe}_{datetime.now().strftime('%H%M%S')}.reg"
    rc, _ = run_cmd(["reg", "export", key, str(dst), "/y"], timeout=8)
    return dst if rc == 0 and dst.exists() else None


def reg_delete_val(key: str, name: str, backup_dir: Path | None = None) -> bool:
    if backup_dir:
        reg_backup(key, backup_dir, f"{key}_{name}")
    rc, _ = run_cmd(["reg", "delete", key, "/v", name, "/f"], timeout=6)
    return rc == 0


def normalize_regedit_key(key_path: str) -> str:
    s = (key_path or "").strip()
    s = s.replace("OFFLINE_SW_RT", "SOFTWARE")
    s = s.replace("OFFLINE_SYS_RT", "SYSTEM")
    s = s.replace("OFFLINE_USR_RT", "Software")
    s = s.replace("HKLM\\", "HKEY_LOCAL_MACHINE\\").replace("HKCU\\", "HKEY_CURRENT_USER\\")
    return s


def open_regedit_at(key_path: str) -> tuple[bool, str]:
    if os.name != "nt":
        return False, "regedit доступен только в Windows."
    norm = normalize_regedit_key(key_path)
    if not norm.upper().startswith(("HKEY_", "HKLM\\", "HKCU\\")):
        return False, f"Нет ветки реестра: {key_path}"
    last_key = norm if norm.lower().startswith("computer\\") else f"Computer\\{norm}"
    nav_key = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Applets\Regedit"
    run_cmd(["reg", "add", nav_key, "/v", "LastKey", "/t", "REG_SZ", "/d", last_key, "/f"], timeout=5)
    try:
        subprocess.Popen(["regedit.exe"])
        return True, last_key
    except Exception as exc:
        return False, str(exc)


def extract_exe_path(cmd_val: str) -> Path | None:
    s = (cmd_val or "").strip()
    if not s:
        return None
    m = re.match(r'^"([^"]+\.exe)"', s, re.IGNORECASE)
    cand = m.group(1) if m else s.split(" ")[0].strip('"')
    if cand.lower().endswith(".exe"):
        p = Path(cand)
        return p if p.exists() else None
    return None


def check_sig(path: Path) -> str:
    if os.name != "nt" or not path.exists():
        return "N/A"
    esc = str(path).replace("'", "''")
    rc, out = run_cmd(
        ["powershell", "-NoProfile", "-Command", f"(Get-AuthenticodeSignature -LiteralPath '{esc}').Status"],
        timeout=5,
    )
    return out.strip() if rc == 0 and out.strip() else "Unknown"


def is_protected_win_dir(folder: Path, win_dir: str) -> bool:
    try:
        norm_f = os.path.normcase(str(folder.resolve()))
    except Exception:
        norm_f = os.path.normcase(str(folder))
    root = Path(win_dir or r"C:\Windows")
    protected = {
        os.path.normcase(str(root)),
        os.path.normcase(str(root / "System32")),
        os.path.normcase(str(root / "SysWOW64")),
        os.path.normcase(str(root / "WinSxS")),
        os.path.normcase(r"c:\windows"),
        os.path.normcase(r"c:\windows\system32"),
        os.path.normcase(r"c:\windows\syswow64"),
    }
    return any(norm_f == p or norm_f.startswith(p + "\\") for p in protected)


def find_proxy_dlls(exe_path: Path, cache: dict[str, list[str]], win_dir: str) -> list[str]:
    if not exe_path.exists():
        return []
    parent = exe_path.parent
    if is_protected_win_dir(parent, win_dir):
        return []
    key = os.path.normcase(str(parent))
    if key in cache:
        return cache[key]
    hits = []
    try:
        for dll in PROXY_DLLS:
            if (parent / dll).exists():
                hits.append(dll)
    except OSError:
        pass
    cache[key] = hits
    return hits


class OfflineHives:
    def __init__(self, enabled: bool, win_dir: str, user_hive: str, log_fn) -> None:
        self.enabled = enabled
        self.win_dir = win_dir
        self.user_hive = user_hive
        self.log_fn = log_fn
        self.sw_loaded = False
        self.sys_loaded = False
        self.usr_loaded = False
        self.sw_key = r"HKLM\OFFLINE_SW_RT"
        self.sys_key = r"HKLM\OFFLINE_SYS_RT"
        self.usr_key = r"HKLM\OFFLINE_USR_RT"

    def __enter__(self):
        if not self.enabled:
            return self
        cfg = Path(self.win_dir) / "System32" / "config"
        for name, attr, key in (("SOFTWARE", "sw_loaded", self.sw_key), ("SYSTEM", "sys_loaded", self.sys_key)):
            hf = cfg / name
            if hf.exists():
                run_cmd(["reg", "unload", key], timeout=6)
                rc, out = run_cmd(["reg", "load", key, str(hf)], timeout=10)
                setattr(self, attr, rc == 0)
                self.log_fn(f"[HIVE] {name}: {'OK' if rc == 0 else out.strip()}")
        if self.user_hive and Path(self.user_hive).exists():
            run_cmd(["reg", "unload", self.usr_key], timeout=6)
            rc, out = run_cmd(["reg", "load", self.usr_key, self.user_hive], timeout=10)
            self.usr_loaded = rc == 0
            self.log_fn(f"[HIVE] NTUSER.DAT: {'OK' if rc == 0 else out.strip()}")
        return self

    def __exit__(self, *_):
        for flag, key in ((self.usr_loaded, self.usr_key), (self.sys_loaded, self.sys_key), (self.sw_loaded, self.sw_key)):
            if flag:
                run_cmd(["reg", "unload", key], timeout=6)


def read_ifeo(sw_prefix: str) -> dict[str, str]:
    res: dict[str, str] = {}
    base = rf"{sw_prefix}\Microsoft\Windows NT\CurrentVersion\Image File Execution Options"
    rc, out = run_cmd(["reg", "query", base, "/s"], timeout=8)
    if rc != 0:
        return res
    cur = ""
    for raw in out.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.lower().startswith(base.lower() + "\\"):
            cur = s.rsplit("\\", 1)[-1].lower()
        elif cur and "debugger" in s.lower():
            for name, _, val in parse_reg_values(s):
                if name.lower() == "debugger" and val:
                    res[cur] = val
    return res


def read_winlogon(sw_prefix: str) -> list[tuple[str, str, str]]:
    out = []
    path = rf"{sw_prefix}\Microsoft\Windows NT\CurrentVersion\Winlogon"
    for name, expected in (("Shell", "explorer.exe"), ("Userinit", "userinit.exe")):
        val = reg_query_val(path, name)
        if val and (expected not in val.lower() or "," in val.strip().rstrip(",")):
            out.append((name, val, f"Ожидалось ~{expected}"))
    val = reg_query_val(path, "Notify")
    if val:
        out.append(("Notify", val, "Winlogon\\Notify"))
    appinit = reg_query_val(rf"{sw_prefix}\Microsoft\Windows NT\CurrentVersion\Windows", "AppInit_DLLs")
    if appinit:
        out.append(("AppInit_DLLs", appinit, "Инжект DLL"))
    return out


def scan_rat_devices(sw_prefix: str) -> list[tuple[str, str, str, str, str]]:
    rows = []
    for label, key in (("КАМЕРА", "webcam"), ("МИКРОФОН", "microphone")):
        for mode, sub in (("Desktop", "NonPackaged"), ("UWP", "")):
            base = rf"{sw_prefix}\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\{key}"
            if sub:
                base = rf"{base}\{sub}"
            rc, out = run_cmd(["reg", "query", base, "/s"], timeout=5)
            if rc != 0 or not out.strip():
                continue
            cur = start = stop = ""

            def flush():
                if not cur:
                    return
                app = cur.rsplit("\\", 1)[-1].replace("#", "\\")
                if stop.strip().lower() in ("0", "0x0", "0x0000000000000000"):
                    rows.append(("red", label, f"АКТИВНО ({mode})", app, cur))
                elif start:
                    rows.append(("orange", label, f"Недавно ({mode})", app, cur))

            for raw in out.splitlines():
                line = raw.strip()
                if not line:
                    continue
                if line.upper().startswith(("HKEY_", "HKLM\\", "HKCU\\")):
                    flush()
                    cur = line
                    start = stop = ""
                else:
                    for name, _, val in parse_reg_values(line):
                        low = name.lower()
                        if low == "lastusedtimestart":
                            start = val
                        elif low == "lastusedtimestop":
                            stop = val
            flush()
    return rows


def scan_startup_folders(win_dir: str, user_hive: str) -> list[tuple[str, str, str, str, str]]:
    rows = []
    drive = Path(win_dir).drive or "C:"
    roots = [Path(drive + "\\") / "ProgramData" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"]
    if user_hive:
        roots.append(Path(user_hive).parent / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup")
    for folder in roots:
        if not folder.exists():
            continue
        try:
            for item in folder.iterdir():
                low = str(item).lower()
                tag = "red" if any(p in low for p in SUSPICIOUS_PATHS) or item.suffix.lower() in (".vbs", ".bat", ".cmd", ".ps1") else "orange"
                rows.append((tag, "Startup", item.name, str(item), str(folder)))
        except OSError:
            continue
    return rows


def scan_services(sys_prefix: str) -> list[tuple[str, str, str, str, str]]:
    rows = []
    for cs in ("CurrentControlSet", "ControlSet001"):
        base = rf"{sys_prefix}\{cs}\Services"
        rc, out = run_cmd(["reg", "query", base, "/s"], timeout=10)
        if rc != 0:
            continue
        cur = ""
        for raw in out.splitlines():
            s = raw.strip()
            if not s:
                continue
            if s.lower().startswith(base.lower() + "\\"):
                cur = s.rsplit("\\", 1)[-1]
            elif cur and "imagepath" in s.lower():
                for name, _, val in parse_reg_values(s):
                    if name.lower() == "imagepath":
                        low = val.lower()
                        if any(p in low for p in SUSPICIOUS_PATHS) or ("powershell" in low and "-enc" in low):
                            rows.append(("red", "Служба (риск)", cur, val, rf"{base}\{cur}"))
                            if len(rows) >= 100:
                                return rows
        if rows:
            break
    return rows


def scan_wmi() -> list[tuple[str, str, str, str, str]]:
    if os.name != "nt":
        return []
    ps = (
        "Get-CimInstance -Namespace root\\subscription -ClassName __EventFilter -ErrorAction SilentlyContinue|"
        "ForEach-Object{\"WMI_FILTER|$($_.Name)|$($_.Query)\"};"
        "Get-CimInstance -Namespace root\\subscription -ClassName CommandLineEventConsumer -ErrorAction SilentlyContinue|"
        "ForEach-Object{\"WMI_CMD|$($_.Name)|$($_.CommandLineTemplate)\"};"
        "Get-CimInstance -Namespace root\\subscription -ClassName NTEventLogEventConsumer -ErrorAction SilentlyContinue|"
        "ForEach-Object{\"WMI_EVT|$($_.Name)|$($_.EventType)\"}"
    )
    rc, out = run_cmd(["powershell", "-NoProfile", "-Command", ps], timeout=6)
    rows = []
    if rc == 0:
        for line in out.splitlines():
            parts = line.strip().split("|", 2)
            if len(parts) == 3:
                kind, name, detail = parts
                low_n = name.strip().lower()
                if low_n in SAFE_WMI_FILTERS or low_n in SAFE_WMI_CONSUMERS or kind == "WMI_EVT":
                    rows.append(("green", f"{kind} (SAFE)", name, detail, "root\\subscription"))
                else:
                    rows.append(("red", kind, name, detail, "root\\subscription"))
    return rows


def scan_recent(win_dir: str, hours: int = 48, limit: int = 180) -> list[tuple[str, str, str, str]]:
    cutoff = datetime.now() - timedelta(hours=hours)
    drive = Path(win_dir).drive or "C:"
    roots = [Path(drive + "\\") / "Users" / "Public", Path(win_dir) / "Temp"]
    rows = []
    for root in roots:
        if not root.exists():
            continue
        depth0 = len(root.parts)
        for cur, dirs, files in os.walk(root):
            if len(Path(cur).parts) - depth0 > 2:
                dirs[:] = []
                continue
            for fn in files:
                fp = Path(cur) / fn
                if fp.suffix.lower() not in SCRIPT_EXTS:
                    continue
                try:
                    st = fp.stat()
                    dt = datetime.fromtimestamp(st.st_mtime)
                    if dt >= cutoff:
                        tag = "red" if fp.suffix.lower() in {".vbs", ".ps1", ".bat", ".hta"} else "orange"
                        rows.append((tag, dt.strftime("%Y-%m-%d %H:%M"), f"{st.st_size // 1024} KB", str(fp)))
                        if len(rows) >= limit:
                            return rows
                except OSError:
                    continue
    return rows


def read_temps() -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    if psutil and hasattr(psutil, "sensors_temperatures"):
        try:
            for chip, entries in (psutil.sensors_temperatures() or {}).items():
                for idx, item in enumerate(entries):
                    val = f"{item.current:.1f} °C" if item.current is not None else "н/д"
                    rows.append((f"psutil:{chip}", item.label or f"sensor_{idx}", val))
        except Exception:
            pass
    ps = (
        "$nsList=@('root\\LibreHardwareMonitor','root\\OpenHardwareMonitor','root\\wmi');"
        "foreach($ns in $nsList){try{"
        "if($ns -eq 'root\\wmi'){"
        "Get-CimInstance -Namespace $ns -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction Stop|"
        "ForEach-Object{$c=[math]::Round(($_.CurrentTemperature/10.0)-273.15,1);\"$ns|ThermalZone|$($_.InstanceName)|$c °C\"}"
        "}else{"
        "Get-CimInstance -Namespace $ns -ClassName Sensor -ErrorAction Stop|"
        "Where-Object{$_.SensorType -eq 'Temperature'}|"
        "ForEach-Object{$v=[math]::Round([double]$_.Value,1);\"$ns|$($_.HardwareName)|$($_.Name)|$v °C\"}"
        "}}catch{}}"
    )
    rc, out = run_cmd(["powershell", "-NoProfile", "-Command", ps], timeout=6)
    if rc == 0:
        for line in out.splitlines():
            p = line.strip().split("|")
            if len(p) == 4:
                rows.append((p[0], f"{p[1]} — {p[2]}", p[3]))
    if not rows:
        rows.append(("Статус", "Температура недоступна", "В WinRE / без WMI-датчиков может отсутствовать"))
    return rows


def classify_proc(pid: int, name: str, exe: str, cmd: str, sys_dirs: tuple[str, ...], ifeo: dict, winlogon: list, dll_cache: dict, win_dir: str):
    low_n = (name or "").lower()
    low_e = os.path.normcase(exe or "")
    low_c = (cmd or "").lower()
    in_sys = bool(low_e and any(low_e.startswith(d) for d in sys_dirs))

    if pid in KERNEL_PIDS or low_n in KERNEL_NAMES:
        return ("green", "ЯДРО / СИСТЕМА", "Белый список ядра Windows", "НЕТ", "-")
    if low_n in ifeo:
        return ("yellow", "ПОДМЕНА (IFEO)", f"Перехват: {ifeo[low_n]}", "ДА", ifeo[low_n])
    if low_n == "explorer.exe" and any(k in {"Shell", "Userinit"} for k, _, _ in winlogon):
        return ("yellow", "ПОДМЕНА (WINLOGON)", "Изменён Shell/Userinit", "ДА", "Winlogon")
    if low_n in SYSTEM_NAMES and low_e and not in_sys:
        return ("yellow", "ПОДМЕНА (ПУТЬ)", "Системное имя вне Windows", "ДА", exe)
    if exe and not is_protected_win_dir(Path(exe).parent, win_dir):
        dlls = find_proxy_dlls(Path(exe), dll_cache, win_dir)
        if dlls:
            return ("yellow", "DLL HIJACK?", f"Рядом: {', '.join(dlls)}", "ДА", ", ".join(dlls))
    if any(p in low_e for p in SUSPICIOUS_PATHS):
        return ("red", "КРИТИЧНО/РИСК", "Запуск из Temp/Public/Корзины", "НЕТ", "-")
    if any(t in low_c for t in SUSPICIOUS_CMD_TOKENS):
        return ("red", "КРИТИЧНО/РИСК", "Подозрительные аргументы CMD", "НЕТ", "-")
    if in_sys:
        return ("green", "СИСТЕМНЫЙ", "Штатный каталог Windows", "НЕТ", "-")
    if low_n in USER_APP_NAMES and low_e:
        return ("green", "ПОЛЬЗОВАТЕЛЬ", "Известное приложение", "НЕТ", "-")
    if not low_e:
        return ("orange", "ПОДОЗРИТЕЛЬНО", "Нет доступа к пути", "НЕТ", "-")
    return ("orange", "ПОДОЗРИТЕЛЬНО", "Сторонний процесс", "НЕТ", "-")


class RescueApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.is_winre_mode = is_winre()
        self.is_admin_mode = is_admin()
        self.dark_theme = True
        self.lang = "RU"
        win_dir, hive = detect_windows_and_hive()

        priv_tag = "ADMIN" if self.is_admin_mode else "USER"
        mode_tag = "MASKED" if "--masked" in sys.argv else "DIRECT"
        self.title(f"{APP_NAME} {VERSION} ({priv_tag} / {'WinRE' if self.is_winre_mode else 'Live'} / {mode_tag})")

        sw = max(1024, self.winfo_screenwidth())
        sh = max(680, self.winfo_screenheight())
        win_w = min(1320, int(sw * 0.86))
        win_h = min(800, int(sh * 0.82))
        self.geometry(f"{win_w}x{win_h}")
        self.minsize(1024, 640)

        self.base_dir = get_base_dir()
        self.backup_dir = self.base_dir / "nedohackers_backup"
        self.legacy_backup_dir = self.base_dir / "backups"
        self.mods_dir = self.base_dir / "mods"
        self.quarantine_dir = self.base_dir / "quarantine"
        self.manifest_file = self.quarantine_dir / "manifest.json"
        self.state_file = self.base_dir / "state.json"

        self._ensure_mods_dir()

        self.win_var = tk.StringVar(value=win_dir)
        self.hive_var = tk.StringVar(value=hive)
        self.filter_var = tk.StringVar(value="ALL")
        self.search_var = tk.StringVar(value="")
        self.net_search_var = tk.StringVar(value="")
        self.svc_search_var = tk.StringVar(value="")
        self.topmost_var = tk.BooleanVar(value=False)
        self.console_ctx_var = tk.StringVar(value="SYSTEM" if self.is_admin_mode else "USER")

        self.all_procs: list[tuple[str, tuple]] = []
        self.all_nets: list[tuple] = []
        self.all_svcs: list[tuple] = []
        self.rat_rows: list[tuple[str, str, str, str, str]] = []
        self.temps_cache: list[tuple[str, str, str]] = []
        self.auto_targets: dict[str, tuple[str, str, str]] = {}
        self.reg_targets: dict[str, tuple[str, str]] = {}
        self.pol_targets: dict[str, tuple[str, str, str]] = {}
        self.scan_stop = threading.Event()
        self.scan_lock = threading.Lock()
        self.tasks_loaded = False
        self.nets_loaded = False
        self.svcs_loaded = False

        self.cmd_history: list[str] = []
        self.cmd_hist_idx = 0

        self.points = 0
        self.level = 1
        self.upgrade_cost = 10
        self.autoclickers = 0
        self.auto_cost = 100
        self.clicks = 0
        self.achievements: list[str] = []
        self._load_state()

        self._build_ui()
        self._apply_theme()
        self.refresh_backups_list()
        self.log(f"[REL] {APP_NAME} {VERSION} | {priv_tag} | {win_w}x{win_h}")
        self.after(200, self.refresh_all)
        self.after(1000, self._tick)

    def kill_selected(self) -> None:
        self._kill(True)

    def _tr(self, key: str) -> str:
        return I18N.get(self.lang, I18N["RU"]).get(key, key)

    def _ensure_mods_dir(self) -> None:
        try:
            self.mods_dir.mkdir(parents=True, exist_ok=True)
            example = self.mods_dir / "example_mod.py"
            if not example.exists() and not any(self.mods_dir.glob("*.py")):
                example.write_text(EXAMPLE_MOD_CODE, encoding="utf-8")
        except Exception:
            pass

    def load_mods(self) -> None:
        self._ensure_mods_dir()
        loaded = 0
        for mod_file in sorted(self.mods_dir.glob("*.py")):
            if mod_file.name.startswith("_"):
                continue
            try:
                spec = importlib.util.spec_from_file_location(f"rt_mod_{mod_file.stem}", str(mod_file))
                if not spec or not spec.loader:
                    continue
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                if hasattr(mod, "register_mod"):
                    mod.register_mod(self)
                if hasattr(mod, "run"):
                    mod.run(self)
                loaded += 1
            except Exception as exc:
                self.log(f"[MOD ERR] {mod_file.name}: {exc}")
        self.log(f"[MODS] Загружено модулей: {loaded}")

    def toggle_lang(self) -> None:
        self.lang = "EN" if self.lang == "RU" else "RU"
        self.lang_btn.config(text=self.lang)
        for btn, key in self.i18n_btns:
            btn.config(text=self._tr(key))
        tab_keys = (
            "tab_procs", "tab_rat", "tab_auto", "tab_reg", "tab_recent",
            "tab_net", "tab_svc", "tab_tasks", "tab_pol", "tab_temp",
            "tab_sys", "tab_sum", "tab_viewer", "tab_hosts", "tab_rescue", "tab_clicker",
        )
        for idx, key in enumerate(tab_keys):
            if idx < len(self.nb.tabs()):
                self.nb.tab(idx, text=self._tr(key))

    def toggle_topmost(self) -> None:
        try:
            self.attributes("-topmost", bool(self.topmost_var.get()))
        except Exception:
            pass

    def _palette(self) -> dict[str, str]:
        return DARK_PALETTE if self.dark_theme else LIGHT_PALETTE

    def _apply_theme(self) -> None:
        p = self._palette()
        self.configure(bg=p["bg"])
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(".", background=p["bg"], foreground=p["fg"], bordercolor=p["border"], fieldbackground=p["card"], font=("Segoe UI", 8))
        style.configure("TFrame", background=p["bg"])
        style.configure("TLabelframe", background=p["panel"], foreground=p["accent"], bordercolor=p["border"])
        style.configure("TLabelframe.Label", background=p["panel"], foreground=p["accent"], font=("Segoe UI", 8, "bold"))
        style.configure("TLabel", background=p["bg"], foreground=p["fg"], font=("Segoe UI", 8))
        style.configure("TCheckbutton", background=p["bg"], foreground=p["fg"], font=("Segoe UI", 8))
        style.configure("TButton", background=p["card"], foreground=p["fg"], bordercolor=p["border"], padding=(5, 2), font=("Segoe UI", 8))
        style.map("TButton", background=[("active", p["accent_bg"])], foreground=[("active", p["accent"])])
        style.configure("TEntry", fieldbackground=p["card"], foreground=p["fg"], insertcolor=p["accent"])
        style.configure("TCombobox", fieldbackground=p["card"], foreground=p["fg"], arrowcolor=p["accent"])
        style.configure("TNotebook", background=p["bg"], bordercolor=p["border"])
        style.configure("TNotebook.Tab", background=p["card"], foreground=p["muted"], padding=(6, 2), font=("Segoe UI", 8))
        style.map("TNotebook.Tab", background=[("selected", p["accent_bg"])], foreground=[("selected", p["accent"])])
        style.configure("Treeview", background=p["panel"], foreground=p["fg"], fieldbackground=p["panel"], bordercolor=p["border"], rowheight=20, font=("Segoe UI", 8))
        style.configure("Treeview.Heading", background=p["card"], foreground=p["accent"], relief="flat", font=("Segoe UI", 8, "bold"))
        style.map("Treeview", background=[("selected", p["accent_bg"])], foreground=[("selected", p["fg"])])
        style.configure("Horizontal.TProgressbar", troughcolor=p["card"], background=p["accent"], bordercolor=p["border"])

        for box in (self.summary_box, self.viewer_box, self.hosts_box, self.sysinfo_box, self.log_box):
            box.configure(bg=p["panel"], fg=p["fg"], insertbackground=p["accent"], highlightbackground=p["border"])
        self.ent_cmd.configure(bg=p["card"], fg=p["fg"], insertbackground=p["accent"])
        self.ny_lbl.configure(background=p["bg"], foreground=p["accent"])

        for tr in (self.proc_tree, self.rat_tree, self.auto_tree, self.reg_tree, self.recent_tree, self.net_tree):
            tr.tag_configure("green", background=p["ok_bg"], foreground=p["ok_fg"])
            tr.tag_configure("orange", background=p["warn_bg"], foreground=p["warn_fg"])
            tr.tag_configure("red", background=p["crit_bg"], foreground=p["crit_fg"])
            tr.tag_configure("yellow", background=p["hij_bg"], foreground=p["hij_fg"])

    def toggle_theme(self) -> None:
        self.dark_theme = not self.dark_theme
        self.theme_btn.config(text="Dark" if self.dark_theme else "Light")
        self._apply_theme()

    def _load_state(self) -> None:
        try:
            if self.state_file.exists():
                d = json.loads(self.state_file.read_text(encoding="utf-8"))
                self.points = int(d.get("points", 0))
                self.level = max(1, int(d.get("level", 1)))
                self.upgrade_cost = max(10, int(d.get("upgrade_cost", 10)))
                self.autoclickers = int(d.get("autoclickers", 0))
                self.auto_cost = max(100, int(d.get("auto_cost", 100)))
                self.clicks = int(d.get("clicks", 0))
                self.achievements = list(d.get("achievements", []))
        except Exception:
            pass

    def _save_state(self) -> None:
        try:
            self.state_file.write_text(json.dumps({
                "points": self.points, "level": self.level, "upgrade_cost": self.upgrade_cost,
                "autoclickers": self.autoclickers, "auto_cost": self.auto_cost,
                "clicks": self.clicks, "achievements": self.achievements,
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _power(self) -> int:
        return 2 ** self.level

    def _ach(self, title: str, bonus: int = 500) -> None:
        if title not in self.achievements:
            self.achievements.append(title)
            self.points += bonus
            self.log(f"[ACHIEVEMENT] {title} (+{bonus})")
            self._save_state()

    def _tick(self) -> None:
        if self.autoclickers > 0:
            self.points += self.autoclickers * max(1, self._power() // 2)
            self._refresh_clicker()
        if psutil:
            try:
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent
                self.cpu_bar["value"] = cpu
                self.ram_bar["value"] = ram
                self.meter_lbl.config(text=f"CPU {cpu:.0f}% | RAM {ram:.0f}%")
            except Exception:
                pass
        self.after(1000, self._tick)

    def _build_ui(self) -> None:
        self.i18n_btns: list[tuple[ttk.Button, str]] = []

        ny_bar = ttk.Frame(self, padding=(6, 2, 6, 0))
        ny_bar.pack(fill=tk.X)
        self.ny_lbl = ttk.Label(ny_bar, text=f"🎄 {NY_BANNER}", font=("Segoe UI", 8, "bold"))
        self.ny_lbl.pack(side=tk.LEFT)

        self.lang_btn = ttk.Button(ny_bar, text="RU", width=4, command=self.toggle_lang)
        self.lang_btn.pack(side=tk.RIGHT, padx=(3, 0))
        self.theme_btn = ttk.Button(ny_bar, text="Dark", width=6, command=self.toggle_theme)
        self.theme_btn.pack(side=tk.RIGHT, padx=(3, 0))

        top_chk = ttk.Checkbutton(ny_bar, text=self._tr("topmost"), variable=self.topmost_var, command=self.toggle_topmost)
        top_chk.pack(side=tk.RIGHT, padx=(0, 6))
        self.i18n_btns.append((top_chk, "topmost"))

        priv_color = "#6ee7b7" if self.is_admin_mode else "#fdba74"
        priv_text = "ADMIN" if self.is_admin_mode else "USER"
        ttk.Label(ny_bar, text=priv_text, foreground=priv_color, font=("Segoe UI", 8, "bold")).pack(side=tk.RIGHT, padx=(0, 6))
        if not self.is_admin_mode and os.name == "nt":
            ttk.Button(ny_bar, text="UAC", width=5, command=self.elevate_self).pack(side=tk.RIGHT, padx=(0, 3))

        meters = ttk.Frame(self, padding=(6, 2, 6, 0))
        meters.pack(fill=tk.X)
        ttk.Label(meters, text="CPU").pack(side=tk.LEFT, padx=(0, 3))
        self.cpu_bar = ttk.Progressbar(meters, length=90, maximum=100)
        self.cpu_bar.pack(side=tk.LEFT, padx=(0, 6))
        ttk.Label(meters, text="RAM").pack(side=tk.LEFT, padx=(0, 3))
        self.ram_bar = ttk.Progressbar(meters, length=90, maximum=100)
        self.ram_bar.pack(side=tk.LEFT, padx=(0, 6))
        self.meter_lbl = ttk.Label(meters, text="CPU --% | RAM --%")
        self.meter_lbl.pack(side=tk.LEFT)

        mods_btn = ttk.Button(meters, text=self._tr("load_mods"), command=self.load_mods)
        mods_btn.pack(side=tk.RIGHT)
        self.i18n_btns.append((mods_btn, "load_mods"))

        bar = ttk.Frame(self, padding=(6, 2, 6, 1))
        bar.pack(fill=tk.X)
        for text, cmd in (
            ("CMD", self.launch_cmd),
            ("PS", self.launch_ps),
            ("Exp", self.launch_explorer),
            ("regedit", self.open_regedit_current),
        ):
            ttk.Button(bar, text=text, command=cmd).pack(side=tk.LEFT, padx=(0, 3))

        ttk.Label(bar, text="Win:").pack(side=tk.LEFT, padx=(4, 0))
        ttk.Entry(bar, textvariable=self.win_var, width=10).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="...", width=2, command=self.pick_win).pack(side=tk.LEFT, padx=(0, 4))

        ttk.Label(bar, text="Hive:").pack(side=tk.LEFT)
        ttk.Entry(bar, textvariable=self.hive_var, width=18).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="...", width=2, command=self.pick_hive).pack(side=tk.LEFT, padx=(0, 4))

        ttk.Button(bar, text="Auto", command=self.auto_find).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(bar, text="Snap", command=self.create_snapshot).pack(side=tk.LEFT)

        top = ttk.Frame(self, padding=(6, 2, 6, 4))
        top.pack(fill=tk.X)
        for key, cmd in (
            ("scan", self.refresh_all),
            ("stop", self.scan_stop.set),
            ("temps", self.refresh_temps),
            ("kill", lambda: self._kill(False)),
            ("ports", self.show_sockets),
            ("autorun", self.remove_autorun),
            ("zip", self.export_triage_zip),
            ("json", self.export_json),
        ):
            btn = ttk.Button(top, text=self._tr(key), command=cmd)
            btn.pack(side=tk.LEFT, padx=(0, 3))
            self.i18n_btns.append((btn, key))

        cb = ttk.Combobox(top, textvariable=self.filter_var, values=("ALL", "YELLOW", "RED_ORANGE", "GREEN"), width=10, state="readonly")
        cb.pack(side=tk.LEFT, padx=(3, 4))
        cb.bind("<<ComboboxSelected>>", lambda _e: self._render_procs())

        ent = ttk.Entry(top, textvariable=self.search_var, width=16)
        ent.pack(side=tk.LEFT, padx=(0, 4))
        ent.bind("<KeyRelease>", lambda _e: self._render_procs())

        self.status_lbl = ttk.Label(top, text="")
        self.status_lbl.pack(side=tk.RIGHT)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 4))
        self.nb.bind("<<NotebookTabChanged>>", self._on_tab)

        self.proc_tree = self._tree(("pid", "name", "status", "hijack", "hijack_src", "parent", "reason", "cmd", "exe"), (55, 130, 120, 60, 165, 65, 150, 165, 160))
        self.nb.add(self.proc_tree.master, text=self._tr("tab_procs"))

        self.rat_tree = self._tree(("device", "state", "app", "reg_key"), (100, 180, 360, 460))
        self.nb.add(self.rat_tree.master, text=self._tr("tab_rat"))

        self.auto_tree = self._tree(("source", "name", "value", "key_path"), (170, 150, 360, 420))
        self.nb.add(self.auto_tree.master, text=self._tr("tab_auto"))

        self.reg_tree = self._tree(("kind", "name", "type", "value", "key_path"), (110, 170, 95, 300, 400))
        self.nb.add(self.reg_tree.master, text=self._tr("tab_reg"))

        self.recent_tree = self._tree(("modified", "size", "path"), (140, 85, 860))
        self.nb.add(self.recent_tree.master, text=self._tr("tab_recent"))

        net_tab = ttk.Frame(self.nb, padding=4)
        self.nb.add(net_tab, text=self._tr("tab_net"))
        self._build_net(net_tab)

        svc_tab = ttk.Frame(self.nb, padding=4)
        self.nb.add(svc_tab, text=self._tr("tab_svc"))
        self._build_services(svc_tab)

        self.task_tree = self._tree(("task", "status", "action"), (320, 100, 680))
        self.nb.add(self.task_tree.master, text=self._tr("tab_tasks"))

        self.pol_tree = self._tree(("policy", "hive", "value", "state"), (340, 120, 100, 300))
        self.nb.add(self.pol_tree.master, text=self._tr("tab_pol"))

        self.temp_tree = self._tree(("source", "sensor", "value"), (240, 520, 180))
        self.nb.add(self.temp_tree.master, text=self._tr("tab_temp"))

        sys_tab = ttk.Frame(self.nb, padding=6)
        self.nb.add(sys_tab, text=self._tr("tab_sys"))
        self._build_sysinfo(sys_tab)

        sum_tab = ttk.Frame(self.nb, padding=6)
        self.nb.add(sum_tab, text=self._tr("tab_sum"))
        self.summary_box = scrolledtext.ScrolledText(sum_tab, font=("Consolas", 9))
        self.summary_box.pack(fill=tk.BOTH, expand=True)

        viewer_tab = ttk.Frame(self.nb, padding=6)
        self.nb.add(viewer_tab, text=self._tr("tab_viewer"))
        self._build_viewer(viewer_tab)

        hosts_tab = ttk.Frame(self.nb, padding=6)
        self.nb.add(hosts_tab, text=self._tr("tab_hosts"))
        self._build_hosts(hosts_tab)

        rescue_tab = ttk.Frame(self.nb, padding=8)
        self.nb.add(rescue_tab, text=self._tr("tab_rescue"))
        self._build_rescue(rescue_tab)

        clicker_tab = ttk.Frame(self.nb, padding=10)
        self.nb.add(clicker_tab, text=self._tr("tab_clicker"))
        self._build_clicker(clicker_tab)

        console = ttk.LabelFrame(self, text="CMD / PowerShell (USER / SYSTEM)", padding=4)
        console.pack(fill=tk.X, padx=6, pady=(0, 4))

        ctx_cb = ttk.Combobox(console, textvariable=self.console_ctx_var, values=("USER", "SYSTEM"), width=8, state="readonly")
        ctx_cb.pack(side=tk.LEFT, padx=(0, 4))

        self.cmd_var = tk.StringVar()
        self.ent_cmd = tk.Entry(console, textvariable=self.cmd_var, relief=tk.FLAT, font=("Consolas", 9))
        self.ent_cmd.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4), ipady=2)
        self.ent_cmd.bind("<Return>", lambda _e: self.run_inline("cmd"))
        self.ent_cmd.bind("<Up>", self._hist_up)
        self.ent_cmd.bind("<Down>", self._hist_down)

        ttk.Button(console, text="CMD", command=lambda: self.run_inline("cmd")).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(console, text="PS", command=lambda: self.run_inline("ps")).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(console, text="SYS CMD", command=self.launch_system_cmd).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(console, text="whoami", command=self.show_whoami).pack(side=tk.LEFT)

        self.log_box = scrolledtext.ScrolledText(self, height=4, state=tk.DISABLED, font=("Consolas", 8))
        self.log_box.pack(fill=tk.X, padx=6, pady=(0, 6))

        self._bind_menus()

    def _hist_up(self, _e) -> None:
        if self.cmd_history and self.cmd_hist_idx > 0:
            self.cmd_hist_idx -= 1
            self.cmd_var.set(self.cmd_history[self.cmd_hist_idx])

    def _hist_down(self, _e) -> None:
        if self.cmd_history and self.cmd_hist_idx < len(self.cmd_history) - 1:
            self.cmd_hist_idx += 1
            self.cmd_var.set(self.cmd_history[self.cmd_hist_idx])
        else:
            self.cmd_hist_idx = len(self.cmd_history)
            self.cmd_var.set("")

    def _build_net(self, parent: ttk.Frame) -> None:
        top = ttk.Frame(parent)
        top.pack(fill=tk.X, pady=(0, 4))
        ttk.Button(top, text="Refresh", command=self._start_load_nets).pack(side=tk.LEFT, padx=(0, 4))
        ent = ttk.Entry(top, textvariable=self.net_search_var, width=28)
        ent.pack(side=tk.LEFT, padx=(0, 4))
        ent.bind("<KeyRelease>", lambda _e: self._render_nets())
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True)
        self.net_tree = ttk.Treeview(frame, columns=("proto", "local", "remote", "state", "pid", "proc"), show="headings", selectmode="extended")
        for col, w in (("proto", 70), ("local", 210), ("remote", 210), ("state", 120), ("pid", 70), ("proc", 210)):
            self.net_tree.heading(col, text=col.upper())
            self.net_tree.column(col, width=w, anchor=tk.W)
        sb = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.net_tree.yview)
        self.net_tree.configure(yscrollcommand=sb.set)
        self.net_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_services(self, parent: ttk.Frame) -> None:
        top = ttk.Frame(parent)
        top.pack(fill=tk.X, pady=(0, 4))
        ttk.Button(top, text="Refresh", command=self._start_load_svcs).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(top, text="Start", command=lambda: self._ctl_service("start")).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(top, text="Stop", command=lambda: self._ctl_service("stop")).pack(side=tk.LEFT, padx=(0, 4))
        ent = ttk.Entry(top, textvariable=self.svc_search_var, width=28)
        ent.pack(side=tk.LEFT)
        ent.bind("<KeyRelease>", lambda _e: self._render_svcs())
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True)
        self.svc_tree = ttk.Treeview(frame, columns=("name", "display", "state"), show="headings", selectmode="browse")
        for col, w in (("name", 220), ("display", 460), ("state", 140)):
            self.svc_tree.heading(col, text=col.upper())
            self.svc_tree.column(col, width=w, anchor=tk.W)
        sb = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.svc_tree.yview)
        self.svc_tree.configure(yscrollcommand=sb.set)
        self.svc_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_sysinfo(self, parent: ttk.Frame) -> None:
        top = ttk.Frame(parent)
        top.pack(fill=tk.X, pady=(0, 4))
        ttk.Button(top, text="Refresh", command=self.refresh_sysinfo).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(top, text="Copy", command=self.copy_sysinfo).pack(side=tk.LEFT)
        self.sysinfo_box = scrolledtext.ScrolledText(parent, font=("Consolas", 9))
        self.sysinfo_box.pack(fill=tk.BOTH, expand=True)

    def refresh_sysinfo(self) -> None:
        origin = get_origin_exe()
        boot = "n/a"
        disk_info = []
        if psutil:
            try:
                boot = datetime.fromtimestamp(psutil.boot_time()).strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                pass
            for part in psutil.disk_partitions(all=False):
                try:
                    u = psutil.disk_usage(part.mountpoint)
                    disk_info.append(f"  {part.device} ({part.fstype}): {u.used // (1024**3)}/{u.total // (1024**3)} GB ({u.percent}%)")
                except Exception:
                    continue
        lines = [
            NY_BANNER,
            f"App: {APP_NAME} {VERSION}",
            f"OS: {platform.platform()}",
            f"Context: {'ADMIN' if self.is_admin_mode else 'USER'} | WinRE: {self.is_winre_mode}",
            f"Boot: {boot}",
            f"Origin EXE: {origin or 'script'}",
            f"SHA-256: {sha256_file(origin) if origin else 'n/a'}",
            "Disks:",
            *(disk_info or ["  n/a"]),
        ]
        self.sysinfo_box.delete("1.0", tk.END)
        self.sysinfo_box.insert("1.0", "\n".join(lines))

    def copy_sysinfo(self) -> None:
        txt = self.sysinfo_box.get("1.0", tk.END).strip()
        if txt:
            self.clipboard_clear()
            self.clipboard_append(txt)
            self.log("[COPY] SysInfo copied")

    def _start_load_nets(self) -> None:
        threading.Thread(target=self._load_nets, daemon=True).start()

    def _load_nets(self) -> None:
        rows = []
        name_map = {}
        if psutil:
            for p in psutil.process_iter(["pid", "name"]):
                try:
                    name_map[p.info["pid"]] = p.info.get("name") or ""
                except Exception:
                    continue
            try:
                for c in psutil.net_connections(kind="inet")[:600]:
                    laddr = f"{c.laddr.ip}:{c.laddr.port}" if c.laddr else "-"
                    raddr = f"{c.raddr.ip}:{c.raddr.port}" if c.raddr else "-"
                    tag = "red" if c.raddr and c.status == "ESTABLISHED" else "green"
                    rows.append((tag, ("TCP" if c.type == 1 else "UDP", laddr, raddr, c.status, str(c.pid or ""), name_map.get(c.pid, ""))))
            except Exception:
                pass
        if not rows:
            _, out = run_cmd(["netstat", "-ano"], timeout=8)
            for ln in out.splitlines():
                m = re.match(r"^\s*(TCP|UDP)\s+(\S+)\s+(\S+)\s+(\S+)?\s*(\d+)\s*$", ln, re.IGNORECASE)
                if m:
                    pid = int(m.group(5))
                    rows.append(("orange", (m.group(1).upper(), m.group(2), m.group(3), m.group(4) or "-", str(pid), name_map.get(pid, ""))))
        self.all_nets = rows
        self.after(0, self._render_nets)

    def _render_nets(self) -> None:
        q = self.net_search_var.get().strip().lower()
        self.net_tree.delete(*self.net_tree.get_children())
        for tag, vals in self.all_nets:
            if q and q not in " ".join(vals).lower():
                continue
            self.net_tree.insert("", tk.END, values=vals, tags=(tag,))

    def _start_load_svcs(self) -> None:
        threading.Thread(target=self._load_svcs, daemon=True).start()

    def _load_svcs(self) -> None:
        rows = []
        if os.name == "nt":
            ps = "Get-Service | Select-Object Name,DisplayName,Status | ForEach-Object{\"$($_.Name)|$($_.DisplayName)|$($_.Status)\"}"
            rc, out = run_cmd(["powershell", "-NoProfile", "-Command", ps], timeout=10)
            if rc == 0:
                for ln in out.splitlines():
                    p = ln.strip().split("|", 2)
                    if len(p) == 3:
                        rows.append((p[0], p[1], p[2]))
        self.all_svcs = rows
        self.after(0, self._render_svcs)

    def _render_svcs(self) -> None:
        q = self.svc_search_var.get().strip().lower()
        self.svc_tree.delete(*self.svc_tree.get_children())
        for vals in self.all_svcs:
            if q and q not in " ".join(vals).lower():
                continue
            self.svc_tree.insert("", tk.END, values=vals)

    def _ctl_service(self, action: str) -> None:
        sel = self.svc_tree.selection()
        if not sel:
            return
        name = self.svc_tree.item(sel[0], "values")[0]
        if not self.is_admin_mode:
            messagebox.showwarning("ADMIN", "Service control requires Administrator rights.")
            return
        rc, out = run_cmd(["sc.exe", action, name], timeout=15)
        self.log(f"[SVC {action.upper()} {name} rc={rc}] {out.strip()}")
        self._start_load_svcs()

    def elevate_self(self) -> None:
        if messagebox.askyesno("UAC", "Relaunch as Administrator?"):
            if relaunch_as_admin(["--elevated"]):
                self.destroy()
            else:
                messagebox.showwarning("UAC", "Elevation failed.")

    def show_whoami(self) -> None:
        rc, out = run_cmd(["whoami", "/user"], timeout=5)
        self.log(f"[WHOAMI rc={rc}] {out.strip()}")
        messagebox.showinfo("Context", f"Admin: {self.is_admin_mode}\n{out.strip()}")

    def _run_as_system_cmd(self, cmd_line: str) -> tuple[bool, str]:
        if os.name != "nt":
            return False, "SYSTEM is Windows-only."
        if not self.is_admin_mode:
            return False, "Administrator rights required."

        psexec = shutil.which("PsExec.exe") or shutil.which("psexec64.exe")
        if not psexec:
            cand = self.base_dir / "PsExec.exe"
            if cand.exists():
                psexec = str(cand)
        if psexec:
            rc, out = run_cmd([psexec, "-accepteula", "-s", "-i", "cmd.exe", "/c", cmd_line], timeout=25)
            return rc == 0, out.strip() or f"PsExec rc={rc}"

        task_name = f"RT_SYS_{secrets.token_hex(4)}"
        inner = f"cmd.exe /c {cmd_line}"
        rc1, out1 = run_cmd([
            "schtasks", "/create", "/tn", task_name, "/tr", inner,
            "/ru", "SYSTEM", "/sc", "once", "/st", "00:00", "/rl", "HIGHEST", "/f",
        ], timeout=10)
        if rc1 != 0:
            return False, f"schtasks create: {out1.strip()}"
        rc2, out2 = run_cmd(["schtasks", "/run", "/tn", task_name], timeout=10)
        time.sleep(0.5)
        run_cmd(["schtasks", "/delete", "/tn", task_name, "/f"], timeout=8)
        return rc2 == 0, out2.strip() or f"Task {task_name} launched as SYSTEM"

    def launch_system_cmd(self) -> None:
        if not self.is_admin_mode:
            if messagebox.askyesno("ADMIN", "Relaunch as Administrator for SYSTEM CMD?"):
                self.elevate_self()
            return
        ok, info = self._run_as_system_cmd("start cmd.exe")
        self.log(f"[SYSTEM CMD] {'OK' if ok else 'ERR'}: {info}")
        if not ok:
            messagebox.showwarning("SYSTEM CMD", info)

    def _tree(self, cols, widths) -> ttk.Treeview:
        frame = ttk.Frame(self.nb)
        tr = ttk.Treeview(frame, columns=cols, show="headings", selectmode="extended")
        for c, w in zip(cols, widths):
            tr.heading(c, text=c.upper())
            tr.column(c, width=w, anchor=tk.W)
        sb = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tr.yview)
        tr.configure(yscrollcommand=sb.set)
        tr.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        return tr

    def _bind_menus(self) -> None:
        self.proc_menu = tk.Menu(self, tearoff=0)
        self.proc_menu.add_command(label="Open folder", command=self.open_proc_folder)
        self.proc_menu.add_command(label="HEX view", command=self.open_proc_hex)
        self.proc_menu.add_command(label="SHA-256 + VirusTotal", command=self.check_proc_vt)
        self.proc_menu.add_command(label="Authenticode", command=self.check_proc_sig)
        self.proc_menu.add_command(label="Children", command=self.show_children)
        self.proc_menu.add_command(label="Sockets", command=self.show_sockets)
        self.proc_menu.add_separator()
        self.proc_menu.add_command(label="Quarantine EXE", command=self.quarantine_proc)
        self.proc_menu.add_command(label="Terminate", command=lambda: self._kill(False))
        self.proc_menu.add_command(label="Kill", command=lambda: self._kill(True))
        self.proc_tree.bind("<Button-3>", lambda e: self._popup(e, self.proc_tree, self.proc_menu))

        self.auto_menu = tk.Menu(self, tearoff=0)
        self.auto_menu.add_command(label="Remove (backup)", command=self.remove_autorun)
        self.auto_menu.add_command(label="Open in regedit", command=self.open_regedit_auto)
        self.auto_menu.add_command(label="Quarantine EXE", command=self.quarantine_autorun)
        self.auto_menu.add_command(label="Copy value", command=self.copy_autorun)
        self.auto_tree.bind("<Button-3>", lambda e: self._popup(e, self.auto_tree, self.auto_menu))

        self.reg_menu = tk.Menu(self, tearoff=0)
        self.reg_menu.add_command(label="Delete (backup)", command=self.delete_reg)
        self.reg_menu.add_command(label="Open in regedit", command=self.open_regedit_reg)
        self.reg_tree.bind("<Button-3>", lambda e: self._popup(e, self.reg_tree, self.reg_menu))

    def _popup(self, event, tree: ttk.Treeview, menu: tk.Menu) -> None:
        iid = tree.identify_row(event.y)
        if iid:
            tree.selection_set(iid)
            menu.tk_popup(event.x_root, event.y_root)

    def _build_viewer(self, parent: ttk.Frame) -> None:
        top = ttk.Frame(parent)
        top.pack(fill=tk.X, pady=(0, 4))
        self.viewer_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.viewer_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ttk.Button(top, text="Open", command=self.pick_viewer).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(top, text="Text", command=lambda: self.load_viewer(False)).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(top, text="HEX", command=lambda: self.load_viewer(True)).pack(side=tk.LEFT)
        self.viewer_box = scrolledtext.ScrolledText(parent, font=("Consolas", 8))
        self.viewer_box.pack(fill=tk.BOTH, expand=True)

    def _build_hosts(self, parent: ttk.Frame) -> None:
        top = ttk.Frame(parent)
        top.pack(fill=tk.X, pady=(0, 4))
        ttk.Button(top, text="Load hosts", command=self.load_hosts).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(top, text="Backup & reset", command=self.reset_hosts).pack(side=tk.LEFT)
        self.hosts_box = scrolledtext.ScrolledText(parent, font=("Consolas", 8))
        self.hosts_box.pack(fill=tk.BOTH, expand=True)

    def _build_rescue(self, parent: ttk.Frame) -> None:
        autofix_btn = ttk.Button(parent, text=self._tr("autofix"), command=self.auto_fix_all)
        autofix_btn.pack(anchor=tk.W, pady=(0, 6))
        self.i18n_btns.append((autofix_btn, "autofix"))

        grid = ttk.Frame(parent)
        grid.pack(anchor=tk.W, pady=(0, 8))
        actions = [
            ("WinRE diag", self.diag_winre),
            ("Flush DNS + proxy off", self.rescue_dns),
            ("Restore LogonUI (SFC)", self.rescue_sfc),
            ("Disk check (chkdsk)", self.rescue_chkdsk),
            ("Unhide (-h -s)", self.rescue_unhide),
            ("SafeBoot ON", lambda: self._bcd_safe(True)),
            ("SafeBoot OFF", lambda: self._bcd_safe(False)),
            ("Rebuild boot", self.rescue_bcdboot),
            ("Unlock policies", self.unlock_policies),
            ("Delete reg value", self.delete_reg),
            ("Restore Winlogon", self.rescue_winlogon),
            ("Restore quarantine", self.restore_quarantine),
            ("Backup user", self.backup_user),
        ]
        for i, (lbl, cmd) in enumerate(actions):
            ttk.Button(grid, text=lbl, width=26, command=cmd).grid(row=i // 4, column=i % 4, padx=3, pady=3)

        bk_frame = ttk.LabelFrame(parent, text="nedohackers_backup", padding=6)
        bk_frame.pack(fill=tk.BOTH, expand=True)
        bk_top = ttk.Frame(bk_frame)
        bk_top.pack(fill=tk.X, pady=(0, 4))
        ttk.Button(bk_top, text="Refresh", command=self.refresh_backups_list).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(bk_top, text="Import .reg", command=self.restore_selected_backup).pack(side=tk.LEFT)

        self.backup_tree = ttk.Treeview(bk_frame, columns=("file", "size", "modified", "path"), show="headings", selectmode="browse")
        for col, w in (("file", 240), ("size", 85), ("modified", 145), ("path", 520)):
            self.backup_tree.heading(col, text=col.upper())
            self.backup_tree.column(col, width=w, anchor=tk.W)
        sb = ttk.Scrollbar(bk_frame, orient=tk.VERTICAL, command=self.backup_tree.yview)
        self.backup_tree.configure(yscrollcommand=sb.set)
        self.backup_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

    def refresh_backups_list(self) -> None:
        if not hasattr(self, "backup_tree"):
            return
        self.backup_tree.delete(*self.backup_tree.get_children())
        roots = [self.backup_dir]
        if self.legacy_backup_dir.exists():
            roots.append(self.legacy_backup_dir)
        files: list[Path] = []
        for r in roots:
            if r.exists():
                files.extend(r.rglob("*.reg"))
                files.extend(r.glob("hosts*.bak"))
        for fp in sorted(files, key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True)[:200]:
            try:
                st = fp.stat()
                self.backup_tree.insert("", tk.END, values=(fp.name, f"{st.st_size // 1024} KB", datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M"), str(fp)))
            except OSError:
                continue

    def restore_selected_backup(self) -> None:
        sel = self.backup_tree.selection()
        if not sel:
            return
        fp = Path(self.backup_tree.item(sel[0], "values")[3])
        if not fp.exists():
            return
        if fp.suffix.lower() == ".reg":
            if messagebox.askyesno("Rollback", f"Import {fp.name} into registry?"):
                rc, out = run_cmd(["reg", "import", str(fp)], timeout=12)
                self.log(f"[ROLLBACK REG rc={rc}] {fp.name}: {out.strip()}")
                self.refresh_all()
        elif "hosts" in fp.name.lower():
            hp = self._hosts_path()
            if messagebox.askyesno("Rollback", f"Restore hosts from {fp.name}?"):
                shutil.copy2(fp, hp)
                self.log(f"[ROLLBACK HOSTS] {fp.name} -> {hp}")
                self.load_hosts()

    def auto_fix_all(self) -> None:
        if not messagebox.askyesno("Auto-Fix All", "Unlock policies, restore Shell/Userinit, reset hosts, flush DNS?"):
            return
        for _, h_kind, sub, val_n in POLICY_SPECS:
            key = rf"{'HKEY_CURRENT_USER' if h_kind == 'USER' else 'HKEY_LOCAL_MACHINE\SOFTWARE'}\{sub}"
            reg_delete_val(key, val_n, self.backup_dir)
        self.rescue_winlogon()
        hp = self._hosts_path()
        if hp.exists():
            shutil.copy2(hp, self.backup_dir / f"hosts_{datetime.now().strftime('%H%M%S')}.bak")
            hp.write_text("127.0.0.1       localhost\n::1             localhost\n", encoding="utf-8")
        self.rescue_dns()
        self.refresh_backups_list()
        self.refresh_all()
        self.log("[AUTO-FIX ALL] Completed")

    def _build_clicker(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="2027 CLICKER (x2 сила / x10 цена)", font=("Segoe UI", 11, "bold")).pack(anchor=tk.W)
        self.clicker_lbl = ttk.Label(parent, text="", font=("Segoe UI", 9))
        self.clicker_lbl.pack(anchor=tk.W, pady=6)
        ttk.Button(parent, text="CLICK", command=self.do_click).pack(anchor=tk.W, pady=(0, 4))
        self.up_btn = ttk.Button(parent, text="", command=self.buy_up)
        self.up_btn.pack(anchor=tk.W, pady=(0, 4))
        self.auto_btn = ttk.Button(parent, text="", command=self.buy_auto)
        self.auto_btn.pack(anchor=tk.W, pady=(0, 4))
        ttk.Button(parent, text="Bonus 2027", command=self.claim_ny_bonus).pack(anchor=tk.W, pady=(0, 8))
        self.ach_lbl = ttk.Label(parent, text="", justify=tk.LEFT)
        self.ach_lbl.pack(anchor=tk.W)
        self._refresh_clicker()

    def _refresh_clicker(self) -> None:
        self.clicker_lbl.config(
            text=f"Pts: {fmt_num(self.points)} | Lv: {self.level} | +{fmt_num(self._power())}/click | Auto: {self.autoclickers} | Clicks: {self.clicks}"
        )
        self.up_btn.config(text=f"Upgrade x2 ({fmt_num(self.upgrade_cost)})")
        self.auto_btn.config(text=f"Autoclicker ({fmt_num(self.auto_cost)})")
        self.ach_lbl.config(text="Achievements: " + (", ".join(self.achievements) if self.achievements else "none"))

    def do_click(self) -> None:
        self.clicks += 1
        self.points += self._power()
        if self.clicks >= 10:
            self._ach("First 10")
        self._save_state()
        self._refresh_clicker()

    def buy_up(self) -> None:
        if self.points < self.upgrade_cost:
            messagebox.showinfo("Info", f"Need {fmt_num(self.upgrade_cost)}")
            return
        self.points -= self.upgrade_cost
        self.level += 1
        self.upgrade_cost *= 10
        self._ach("Power 2027")
        self._save_state()
        self._refresh_clicker()

    def buy_auto(self) -> None:
        if self.points < self.auto_cost:
            messagebox.showinfo("Info", f"Need {fmt_num(self.auto_cost)}")
            return
        self.points -= self.auto_cost
        self.autoclickers += 1
        self.auto_cost *= 10
        self._save_state()
        self._refresh_clicker()

    def claim_ny_bonus(self) -> None:
        self._ach("NY 2027 Raid", 2027)
        self._refresh_clicker()
        messagebox.showinfo("2027", NY_BANNER)

    def _on_tab(self, _e) -> None:
        if not self.nb.tabs():
            return
        idx = self.nb.index(self.nb.select())
        if idx == 7 and not self.tasks_loaded:
            self.tasks_loaded = True
            threading.Thread(target=self._load_tasks, daemon=True).start()
        elif idx == 5 and not self.nets_loaded:
            self.nets_loaded = True
            self._start_load_nets()
        elif idx == 6 and not self.svcs_loaded:
            self.svcs_loaded = True
            self._start_load_svcs()
        elif idx == 10 and not self.sysinfo_box.get("1.0", tk.END).strip():
            self.refresh_sysinfo()
        elif idx == 14:
            self.refresh_backups_list()

    def _load_tasks(self) -> None:
        rows = []
        rc, out = run_cmd(["schtasks", "/query", "/fo", "CSV", "/v"], timeout=12)
        if rc == 0 and out.strip():
            for r in csv.DictReader(io.StringIO(out)):
                name = r.get("TaskName") or r.get("Имя задачи") or ""
                if name:
                    rows.append((name, r.get("Status") or r.get("Состояние") or "", r.get("Task To Run") or r.get("Задача для выполнения") or ""))
        self.after(0, lambda: [self.task_tree.delete(*self.task_tree.get_children()), [self.task_tree.insert("", tk.END, values=x) for x in rows[:350]]])

    def log(self, msg: str) -> None:
        self.log_box.config(state=tk.NORMAL)
        self.log_box.insert(tk.END, msg.rstrip() + "\n")
        self.log_box.see(tk.END)
        self.log_box.config(state=tk.DISABLED)

    def auto_find(self) -> None:
        w, h = detect_windows_and_hive()
        self.win_var.set(w)
        self.hive_var.set(h)
        self.log(f"[AUTO] Windows={w} | NTUSER.DAT={h or 'none'}")
        self.refresh_all()

    def pick_win(self) -> None:
        d = filedialog.askdirectory(initialdir=self.win_var.get() or "C:\\")
        if d:
            self.win_var.set(d)

    def pick_hive(self) -> None:
        f = filedialog.askopenfilename(filetypes=[("Registry hive", "*.*")])
        if f:
            self.hive_var.set(f)

    def launch_cmd(self) -> None:
        subprocess.Popen(["cmd.exe"], creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0)

    def launch_ps(self) -> None:
        subprocess.Popen(["powershell.exe", "-NoExit"], creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0)

    def launch_explorer(self) -> None:
        t = Path(self.win_var.get()) / "explorer.exe" if self.is_winre_mode else Path("explorer.exe")
        try:
            subprocess.Popen([str(t)])
        except Exception as exc:
            self.log(f"[ERR] explorer: {exc}")

    def open_regedit_current(self) -> None:
        if not self.nb.tabs():
            return
        idx = self.nb.index(self.nb.select())
        if idx == 2:
            self.open_regedit_auto()
        elif idx == 3:
            self.open_regedit_reg()
        else:
            ok, info = open_regedit_at(r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Run")
            self.log(f"[REGEDIT] {'OK' if ok else 'ERR'}: {info}")

    def open_regedit_auto(self) -> None:
        sel = self.auto_tree.selection()
        if not sel:
            return
        key = self.auto_tree.item(sel[0], "values")[3]
        if "OFFLINE_" in key.upper():
            self.clipboard_clear()
            self.clipboard_append(normalize_regedit_key(key))
            messagebox.showinfo("regedit", f"Offline hive path copied:\n{key}")
            return
        ok, info = open_regedit_at(key)
        self.log(f"[REGEDIT] {'OK' if ok else 'ERR'}: {info}")

    def open_regedit_reg(self) -> None:
        sel = self.reg_tree.selection()
        if not sel:
            return
        key = self.reg_tree.item(sel[0], "values")[4]
        ok, info = open_regedit_at(key)
        self.log(f"[REGEDIT] {'OK' if ok else 'ERR'}: {info}")

    def copy_autorun(self) -> None:
        sel = self.auto_tree.selection()
        if sel:
            val = self.auto_tree.item(sel[0], "values")[2]
            self.clipboard_clear()
            self.clipboard_append(val)
            self.log(f"[COPY] {val}")

    def quarantine_autorun(self) -> None:
        sel = self.auto_tree.selection()
        if not sel:
            return
        exe = extract_exe_path(self.auto_tree.item(sel[0], "values")[2])
        if exe and messagebox.askyesno("Quarantine", f"Move to quarantine:\n{exe}?"):
            self._to_quarantine(exe)

    def remove_autorun(self) -> None:
        sel = self.auto_tree.selection()
        if not sel or not messagebox.askyesno("Autorun", f"Remove selected ({len(sel)}) with backup?"):
            return
        removed = 0
        for iid in sel:
            target = self.auto_targets.get(iid)
            if not target:
                continue
            kind, key, name = target
            if kind == "reg" and reg_delete_val(key, name, self.backup_dir):
                removed += 1
                self.log(f"[AUTO DEL] {key} -> {name}")
            elif kind == "file":
                fp = Path(key)
                if fp.exists():
                    self.backup_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(fp, self.backup_dir / f"startup_{datetime.now().strftime('%H%M%S')}_{fp.name}")
                    fp.unlink(missing_ok=True)
                    removed += 1
                    self.log(f"[AUTO DEL FILE] {fp}")
        if removed:
            self._ach("Autorun Cleaner")
        self.refresh_backups_list()
        messagebox.showinfo("Done", f"Removed: {removed}")
        self.refresh_all()

    def run_inline(self, mode: str) -> None:
        line = self.cmd_var.get().strip()
        if not line:
            return
        self.cmd_history.append(line)
        self.cmd_hist_idx = len(self.cmd_history)
        self.cmd_var.set("")
        ctx = self.console_ctx_var.get()
        if ctx == "SYSTEM":
            wrapped = line if mode == "cmd" else f'powershell -NoProfile -Command "{line.replace(chr(34), chr(92)+chr(34))}"'
            ok, out = self._run_as_system_cmd(wrapped)
            self.log(f"[SYSTEM {mode.upper()} ok={ok}] {line}\n{out}")
            return
        args = ["cmd.exe", "/c", line] if mode == "cmd" else ["powershell.exe", "-NoProfile", "-Command", line]
        rc, out = run_cmd(args, timeout=25)
        self.log(f"[{ctx} {mode.upper()} rc={rc}] {line}\n{out.strip()}")

    def create_snapshot(self) -> None:
        snap = self.backup_dir / f"snap_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        snap.mkdir(parents=True, exist_ok=True)
        for key, lbl in (
            (r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "hklm_run"),
            (r"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run", "hkcu_run"),
            (r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon", "winlogon"),
        ):
            reg_backup(key, snap, lbl)
        hp = self._hosts_path()
        if hp.exists():
            shutil.copy2(hp, snap / "hosts.bak")
        self.refresh_backups_list()
        self.log(f"[SNAPSHOT] {snap}")
        messagebox.showinfo("Snapshot", f"Saved:\n{snap}")

    def refresh_temps(self) -> None:
        threading.Thread(target=lambda: self.after(0, lambda: self._render_temps(read_temps())), daemon=True).start()

    def _render_temps(self, rows) -> None:
        self.temps_cache = rows
        self.temp_tree.delete(*self.temp_tree.get_children())
        for r in rows:
            self.temp_tree.insert("", tk.END, values=r)

    def refresh_all(self) -> None:
        if not self.scan_lock.acquire(blocking=False):
            return
        self.scan_stop.clear()
        self.status_lbl.config(text="Scanning...")
        threading.Thread(target=self._scan_safe, daemon=True).start()

    def _scan_safe(self) -> None:
        try:
            self._scan()
        except Exception as exc:
            lp = write_crash_log(exc)
            self.after(0, lambda m=str(exc), p=str(lp): self.log(f"[SCAN ERR] {m} (log: {p})"))
        finally:
            self.scan_lock.release()

    def _scan(self) -> None:
        t0 = time.perf_counter()
        win_dir = self.win_var.get().strip() or r"C:\Windows"
        hive = self.hive_var.get().strip()
        sys_dirs = tuple(os.path.normcase(str(Path(win_dir) / s)) for s in ("System32", "SysWOW64", "WinSxS"))
        dll_cache: dict[str, list[str]] = {}

        cur_drive = (Path(os.environ.get("SystemRoot", r"C:\Windows")).drive or "C:").upper()
        win_drive = (Path(win_dir).drive or "C:").upper()
        offline = self.is_winre_mode or (win_drive != cur_drive and (Path(win_dir) / "System32" / "config" / "SOFTWARE").exists())

        procs, autoruns, auto_t, reg_rows, reg_t, pols, pol_t, rat = [], [], {}, [], {}, [], {}, []
        with OfflineHives(offline, win_dir, hive, lambda m: self.after(0, lambda msg=m: self.log(msg))) as h:
            sw = h.sw_key if h.sw_loaded else r"HKEY_LOCAL_MACHINE\SOFTWARE"
            sys_k = h.sys_key if h.sys_loaded else r"HKEY_LOCAL_MACHINE\SYSTEM"
            usr = h.usr_key if h.usr_loaded else "HKEY_CURRENT_USER"

            ifeo = read_ifeo(sw)
            winlogon = read_winlogon(sw)
            rat = scan_rat_devices(sw)

            if psutil and not self.scan_stop.is_set():
                for p in psutil.process_iter(["pid", "ppid", "name", "exe", "cmdline"]):
                    if self.scan_stop.is_set():
                        break
                    try:
                        info = p.info
                        pid = int(info["pid"])
                        name = info.get("name") or ""
                        exe = info.get("exe") or ""
                        cmd = " ".join(info.get("cmdline") or [])
                        tag, st, rsn, hj, hj_src = classify_proc(pid, name, exe, cmd, sys_dirs, ifeo, winlogon, dll_cache, win_dir)
                        procs.append((tag, (pid, name, st, hj, hj_src, str(info.get("ppid")), rsn, cmd, exe)))
                    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
                        continue

            idx = 0
            for key, lbl in (
                (rf"{usr}\Software\Microsoft\Windows\CurrentVersion\Run", "HKCU Run"),
                (rf"{usr}\Software\Microsoft\Windows\CurrentVersion\RunOnce", "HKCU RunOnce"),
                (rf"{sw}\Microsoft\Windows\CurrentVersion\Run", "HKLM Run"),
                (rf"{sw}\Microsoft\Windows\CurrentVersion\RunOnce", "HKLM RunOnce"),
            ):
                rc, out = run_cmd(["reg", "query", key], timeout=5)
                if rc == 0:
                    for name, _, val in parse_reg_values(out):
                        exe_c = val.strip().strip('"').split(" ")[0]
                        missing = exe_c.lower().endswith(".exe") and ":" in exe_c and not Path(exe_c).exists()
                        tag = "yellow" if missing else ("red" if any(t in val.lower() for t in SUSPICIOUS_PATHS) else "green")
                        iid = f"a_{idx}"; idx += 1
                        autoruns.append((tag, iid, (f"{lbl} (ghost)" if missing else lbl, name, val, key)))
                        auto_t[iid] = ("reg", key, name)

            for name, val, note in winlogon:
                iid = f"a_{idx}"; idx += 1
                autoruns.append(("yellow", iid, ("Winlogon", name, val, note)))
            for exe_n, dbg in ifeo.items():
                iid = f"a_{idx}"; idx += 1
                autoruns.append(("yellow", iid, ("IFEO", exe_n, dbg, rf"{sw}\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\{exe_n}")))
            for tag, src, name, path, folder in scan_startup_folders(win_dir, hive):
                iid = f"a_{idx}"; idx += 1
                autoruns.append((tag, iid, (src, name, path, folder)))
                auto_t[iid] = ("file", path, name)
            for row in scan_services(sys_k) + scan_wmi():
                iid = f"a_{idx}"; idx += 1
                autoruns.append((row[0], iid, row[1:]))

            r_idx = 0
            for kind, key in (
                ("Run", rf"{usr}\Software\Microsoft\Windows\CurrentVersion\Run"),
                ("Run", rf"{sw}\Microsoft\Windows\CurrentVersion\Run"),
                ("CMD AutoRun", rf"{usr}\Software\Microsoft\Command Processor"),
                ("Policies", rf"{usr}\Software\Microsoft\Windows\CurrentVersion\Policies\System"),
                ("Policies", rf"{usr}\Software\Microsoft\Windows\CurrentVersion\Policies\Explorer"),
            ):
                rc, out = run_cmd(["reg", "query", key], timeout=5)
                if rc == 0:
                    for name, rt, val in parse_reg_values(out):
                        if kind == "Policies" and val == "0x0":
                            continue
                        tag = "red" if any(p in val.lower() for p in SUSPICIOUS_PATHS) else ("yellow" if kind == "CMD AutoRun" else "orange")
                        iid = f"r_{r_idx}"; r_idx += 1
                        reg_rows.append((tag, iid, (kind, name, rt, val, key)))
                        reg_t[iid] = (key, name)

            for i, (title, h_kind, sub, val_n) in enumerate(POLICY_SPECS):
                full = rf"{usr if h_kind == 'USER' else sw}\{sub}"
                val = reg_query_val(full, val_n)
                blocked = val is not None and val != "0x0"
                iid = f"p_{i}"
                pols.append((iid, (title, h_kind, str(val), "BLOCKED" if blocked else "OK")))
                pol_t[iid] = (full, val_n, title)

        recent = scan_recent(win_dir, hours=48)
        temps = self.temps_cache or read_temps()
        dt = time.perf_counter() - t0
        self.after(0, lambda: self._apply(procs, rat, autoruns, auto_t, reg_rows, reg_t, recent, pols, pol_t, temps, offline, dt))

    def _apply(self, procs, rat, autoruns, auto_t, reg_rows, reg_t, recent, pols, pol_t, temps, offline, dt) -> None:
        self.all_procs, self.rat_rows, self.temps_cache = procs, rat, temps
        self.auto_targets, self.reg_targets, self.pol_targets = auto_t, reg_t, pol_t

        for tree, items in ((self.rat_tree, rat), (self.recent_tree, recent), (self.temp_tree, temps)):
            tree.delete(*tree.get_children())
            for r in items:
                if tree is self.temp_tree:
                    tree.insert("", tk.END, values=r)
                else:
                    tree.insert("", tk.END, values=r[1:], tags=(r[0],))

        self.auto_tree.delete(*self.auto_tree.get_children())
        for tag, iid, vals in autoruns:
            self.auto_tree.insert("", tk.END, iid=iid, values=vals, tags=(tag,))
        self.reg_tree.delete(*self.reg_tree.get_children())
        for tag, iid, vals in reg_rows:
            self.reg_tree.insert("", tk.END, iid=iid, values=vals, tags=(tag,))
        self.pol_tree.delete(*self.pol_tree.get_children())
        for iid, vals in pols:
            self.pol_tree.insert("", tk.END, iid=iid, values=vals)

        self._render_procs()
        active_rat = [r for r in rat if r[0] == "red"]
        hijacks = [r for t, r in procs if t == "yellow"]
        risks = [r for t, r in procs if t == "red"]
        lines = [
            NY_BANNER,
            f"Time: {datetime.now().isoformat(timespec='seconds')} | Priv: {'ADMIN' if self.is_admin_mode else 'USER'} | Mode: {'WinRE' if offline else 'Live'}",
            f"Procs: {len(procs)} | Hijacks: {len(hijacks)} | Risks: {len(risks)} | RAT active: {len(active_rat)}",
            "",
        ] + [f"[{r[2]}] PID {r[0]} {r[1]} — {r[6]}" for r in (hijacks + risks)[:15]]
        self.summary_box.delete("1.0", tk.END)
        self.summary_box.insert("1.0", "\n".join(lines))
        self.log(f"[SCAN {dt:.2f}s] procs={len(procs)} | hijacks={len(hijacks)} | RAT={len(active_rat)}")

    def _render_procs(self) -> None:
        mode = self.filter_var.get()
        needle = self.search_var.get().strip().lower()
        self.proc_tree.delete(*self.proc_tree.get_children())
        shown = 0
        for tag, vals in self.all_procs:
            if mode == "YELLOW" and tag != "yellow":
                continue
            if mode == "RED_ORANGE" and tag not in ("red", "orange"):
                continue
            if mode == "GREEN" and tag != "green":
                continue
            if needle and needle not in " ".join(str(x) for x in vals).lower():
                continue
            self.proc_tree.insert("", tk.END, values=vals, tags=(tag,))
            shown += 1
        cpu = f"{psutil.cpu_percent(interval=None):.0f}%" if psutil else "n/a"
        ram = f"{psutil.virtual_memory().percent:.0f}%" if psutil else "n/a"
        hj = sum(1 for t, _ in self.all_procs if t == "yellow")
        priv = "ADMIN" if self.is_admin_mode else "USER"
        self.status_lbl.config(text=f"{priv} | CPU {cpu} RAM {ram} | {shown}/{len(self.all_procs)} | Hijacks: {hj}")

    def _sel_proc(self) -> tuple[int | None, str]:
        sel = self.proc_tree.selection()
        if not sel:
            return None, ""
        v = self.proc_tree.item(sel[0], "values")
        return int(v[0]), v[8] if len(v) > 8 else ""

    def open_proc_folder(self) -> None:
        _, exe = self._sel_proc()
        if exe and Path(exe).parent.exists() and os.name == "nt":
            subprocess.Popen(["explorer.exe", str(Path(exe).parent)])

    def open_proc_hex(self) -> None:
        _, exe = self._sel_proc()
        if exe:
            self.viewer_var.set(exe)
            self.load_viewer(True)

    def check_proc_vt(self) -> None:
        _, exe = self._sel_proc()
        if exe and Path(exe).exists():
            h = sha256_file(Path(exe))
            self.clipboard_clear()
            self.clipboard_append(h)
            if messagebox.askyesno("VirusTotal", f"SHA-256 copied:\n{h}\nOpen?"):
                webbrowser.open(f"https://www.virustotal.com/gui/file/{h}")

    def check_proc_sig(self) -> None:
        _, exe = self._sel_proc()
        if exe and Path(exe).exists():
            messagebox.showinfo("Signature", f"{exe}\n{check_sig(Path(exe))}")

    def show_children(self) -> None:
        pid, _ = self._sel_proc()
        if pid and psutil:
            try:
                kids = psutil.Process(pid).children(recursive=True)
                messagebox.showinfo("Children", "\n".join(f"{c.name()} ({c.pid})" for c in kids[:50]) or "None")
            except Exception as exc:
                messagebox.showwarning("Access", str(exc))

    def show_sockets(self) -> None:
        pid, _ = self._sel_proc()
        if not pid:
            return
        lines = []
        if psutil:
            try:
                conns = psutil.Process(pid).net_connections(kind="inet")
                lines = [f"{c.type.name} {c.status}: {c.laddr} -> {c.raddr}" for c in conns[:30]]
            except Exception:
                pass
        if not lines:
            _, out = run_cmd(["netstat", "-ano"], timeout=6)
            lines = [ln.strip() for ln in out.splitlines() if re.search(rf"\s+{pid}\s*$", ln)][:30]
        messagebox.showinfo(f"PID {pid}", "\n".join(lines) or "No sockets / access denied")

    def _kill(self, force: bool) -> None:
        if not psutil:
            return
        sel = self.proc_tree.selection()
        if not sel or not messagebox.askyesno("Processes", f"{'Kill' if force else 'Terminate'} ({len(sel)})?"):
            return
        for iid in sel:
            pid = int(self.proc_tree.item(iid, "values")[0])
            try:
                p = psutil.Process(pid)
                p.kill() if force else p.terminate()
                self.log(f"[{'KILL' if force else 'TERM'}] PID {pid}")
            except Exception as exc:
                self.log(f"[ERR] {pid}: {exc}")
        self.refresh_all()

    def _to_quarantine(self, p: Path) -> None:
        self.quarantine_dir.mkdir(parents=True, exist_ok=True)
        q_name = f"{datetime.now().strftime('%H%M%S')}_{p.name}.quarantine"
        shutil.move(str(p), str(self.quarantine_dir / q_name))
        manifest = json.loads(self.manifest_file.read_text(encoding="utf-8")) if self.manifest_file.exists() else []
        manifest.append({"file": q_name, "orig": str(p), "ts": datetime.now().isoformat()})
        self.manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        self.log(f"[QUARANTINE] {p}")

    def quarantine_proc(self) -> None:
        _, exe = self._sel_proc()
        if exe and Path(exe).exists() and messagebox.askyesno("Quarantine", f"Move to quarantine:\n{exe}?"):
            self._to_quarantine(Path(exe))

    def restore_quarantine(self) -> None:
        if not self.manifest_file.exists():
            return
        manifest = json.loads(self.manifest_file.read_text(encoding="utf-8"))
        if not manifest:
            return
        last = manifest.pop()
        src = self.quarantine_dir / last["file"]
        dst = Path(last["orig"])
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
            self.manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            self.log(f"[RESTORE] {dst}")

    def pick_viewer(self) -> None:
        f = filedialog.askopenfilename()
        if f:
            self.viewer_var.set(f)
            self.load_viewer(False)

    def load_viewer(self, hex_mode: bool) -> None:
        p = Path(self.viewer_var.get().strip())
        if not p.is_file():
            return
        data = p.read_bytes()[:65536]
        if hex_mode:
            txt = "\n".join(
                f"{off:08X}  {' '.join(f'{b:02X}' for b in data[off:off+16]):<47}  {''.join(chr(b) if 32<=b<127 else '.' for b in data[off:off+16])}"
                for off in range(0, len(data), 16)
            )
        else:
            txt = data.decode("utf-8", errors="replace")
        self.viewer_box.delete("1.0", tk.END)
        self.viewer_box.insert("1.0", txt)

    def _hosts_path(self) -> Path:
        return Path(self.win_var.get().strip() or r"C:\Windows") / "System32" / "drivers" / "etc" / "hosts"

    def load_hosts(self) -> None:
        hp = self._hosts_path()
        if hp.exists():
            self.hosts_box.delete("1.0", tk.END)
            self.hosts_box.insert("1.0", hp.read_text(encoding="utf-8", errors="replace"))

    def reset_hosts(self) -> None:
        hp = self._hosts_path()
        if hp.exists() and messagebox.askyesno("hosts", "Backup & reset hosts?"):
            self.backup_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(hp, self.backup_dir / f"hosts_{datetime.now().strftime('%H%M%S')}.bak")
            hp.write_text("127.0.0.1       localhost\n::1             localhost\n", encoding="utf-8")
            self.load_hosts()
            self.refresh_backups_list()

    def unlock_policies(self) -> None:
        removed = sum(1 for iid in self.pol_tree.selection() if (t := self.pol_targets.get(iid)) and reg_delete_val(t[0], t[1], self.backup_dir))
        self.refresh_backups_list()
        messagebox.showinfo("Done", f"Unlocked: {removed}")
        self.refresh_all()

    def delete_reg(self) -> None:
        sel = self.reg_tree.selection()
        if sel and messagebox.askyesno("Registry", f"Delete ({len(sel)}) with backup?"):
            removed = sum(1 for iid in sel if (t := self.reg_targets.get(iid)) and reg_delete_val(t[0], t[1], self.backup_dir))
            self.refresh_backups_list()
            messagebox.showinfo("Done", f"Deleted: {removed}")
            self.refresh_all()

    def diag_winre(self) -> None:
        _, o1 = run_cmd(["cmd.exe", "/c", "wmic logicaldisk get name,volumename,filesystem"], timeout=8)
        _, o2 = run_cmd(["bcdedit", "/enum", "{current}"], timeout=8)
        self.log(f"[DIAG]\n{o1.strip()}\n{o2.strip()}")

    def rescue_dns(self) -> None:
        _, o = run_cmd(["ipconfig", "/flushdns"], timeout=8)
        run_cmd(["reg", "add", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings", "/v", "ProxyEnable", "/t", "REG_DWORD", "/d", "0", "/f"])
        self.log(f"[DNS] {o.strip()}")

    def rescue_sfc(self) -> None:
        win = Path(self.win_var.get().strip() or r"C:\Windows")
        target = win / "System32" / "LogonUI.exe"
        args = ["sfc", f"/OFFBOOTDIR={win.drive}\\", f"/OFFWINDIR={win}", "/scanfile=" + str(target)] if self.is_winre_mode else ["sfc", "/scanfile=" + str(target)]
        _, o = run_cmd(args, timeout=120)
        self.log(f"[SFC] {o.strip()}")

    def rescue_chkdsk(self) -> None:
        drv = Path(self.win_var.get().strip() or r"C:\Windows").drive or "C:"
        _, o = run_cmd(["chkdsk", drv, "/scan"], timeout=120)
        self.log(f"[CHKDSK] {o.strip()}")

    def rescue_unhide(self) -> None:
        d = filedialog.askdirectory(initialdir=self.win_var.get() or "C:\\")
        if d:
            _, o = run_cmd(["attrib", "-h", "-s", "/s", "/d", str(Path(d) / "*.*")], timeout=60)
            self.log(f"[ATTRIB] {o.strip()}")

    def _bcd_safe(self, enable: bool) -> None:
        args = ["bcdedit", "/set", "{current}", "safeboot", "network"] if enable else ["bcdedit", "/deletevalue", "{current}", "safeboot"]
        _, o = run_cmd(args, timeout=8)
        self.log(f"[SAFEBOOT] {o.strip()}")

    def rescue_bcdboot(self) -> None:
        _, o = run_cmd(["bcdboot", self.win_var.get().strip() or r"C:\Windows"], timeout=20)
        self.log(f"[BCDBOOT] {o.strip()}")

    def rescue_winlogon(self) -> None:
        win = Path(self.win_var.get().strip() or r"C:\Windows")
        key = r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon"
        reg_backup(key, self.backup_dir, "winlogon")
        run_cmd(["reg", "add", key, "/v", "Shell", "/t", "REG_SZ", "/d", "explorer.exe", "/f"])
        run_cmd(["reg", "add", key, "/v", "Userinit", "/t", "REG_SZ", "/d", str(win / "System32" / "userinit.exe") + ",", "/f"])
        self.refresh_backups_list()
        self.log("[WINLOGON] Restored")

    def backup_user(self) -> None:
        hive = self.hive_var.get().strip()
        dst = filedialog.askdirectory(initialdir=str(self.base_dir))
        if hive and dst:
            prof = Path(hive).parent
            out = Path(dst) / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            for f in ("Desktop", "Documents", "Downloads"):
                if (prof / f).exists():
                    shutil.copytree(prof / f, out / f, dirs_exist_ok=True)
            self.log(f"[BACKUP] {out}")

    def _payload(self) -> dict:
        origin = get_origin_exe()
        return {
            "app": APP_NAME,
            "version": VERSION,
            "greeting": NY_BANNER,
            "is_admin": self.is_admin_mode,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "winre": self.is_winre_mode,
            "origin_exe": str(origin) if origin else None,
            "origin_sha256": sha256_file(origin) if origin else "",
            "summary": self.summary_box.get("1.0", tk.END).strip(),
            "rat": [{"tag": r[0], "dev": r[1], "state": r[2], "app": r[3], "key": r[4]} for r in self.rat_rows],
            "processes": [{"tag": t, "pid": r[0], "name": r[1], "status": r[2], "exe": r[8]} for t, r in self.all_procs],
            "sockets_count": len(self.all_nets),
            "services_count": len(self.all_svcs),
        }

    def export_triage_zip(self) -> None:
        bundles = self.base_dir / "bundles"
        bundles.mkdir(parents=True, exist_ok=True)
        zpath = bundles / f"triage_2027_rel_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
        payload = self._payload()
        with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("greeting_2027.txt", NY_BANNER + "\n")
            zf.writestr("summary.txt", self.summary_box.get("1.0", tk.END).strip())
            zf.writestr("sysinfo.txt", self.sysinfo_box.get("1.0", tk.END).strip())
            zf.writestr("report.json", json.dumps(payload, ensure_ascii=False, indent=2))
            zf.writestr("SHA256.txt", f"{payload['origin_exe']}\n{payload['origin_sha256']}\n")
            zf.writestr("session.log", self.log_box.get("1.0", tk.END).strip())
            if self.manifest_file.exists():
                zf.write(self.manifest_file, "quarantine_manifest.json")
        self.log(f"[TRIAGE ZIP] {zpath}")
        messagebox.showinfo("Triage ZIP", f"Ready:\n{zpath}")

    def export_json(self) -> None:
        fname = self.base_dir / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        fname.write_text(json.dumps(self._payload(), ensure_ascii=False, indent=2), encoding="utf-8")
        self.log(f"[JSON] {fname}")


if __name__ == "__main__":
    if maybe_relaunch_masked():
        sys.exit(0)
    try:
        RescueApp().mainloop()
    except Exception as exc:
        lp = write_crash_log(exc)
        print(f"Fatal error ({lp}): {exc}", file=sys.stderr)
