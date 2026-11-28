"""Sync agent-workspace ke setiap harness (Claude Code, Codex).

Repo ini adalah sumber utama. File instruksi di harness boleh diedit langsung: kalau isinya berbeda
dari AGENTS.md di repo, sync selalu menanyakan overwrite atau skip.

Repo berisi katalog skill dan MCP. Setiap harness punya daftarnya sendiri di enabled.json,
dan hanya yang tercantum di sana yang terpasang. Harness yang belum tercantum dilewati.

Pemakaian:
    aw                  # sync semua harness yang sudah di-init
    aw --dry-run        # tampilkan rencana tanpa mengubah apa pun
    aw --target claude  # satu harness saja
    aw --only skills    # instructions | skills | mcp
    aw list             # matriks katalog x harness
    aw init <harness>   # pilih skill/MCP harness (interaktif), catat, lalu pasang
    aw init <harness> --skills a,b --mcp x   # tanpa prompt (untuk agent/script)
    aw enable <nama>... [--target h]   # aktifkan, lalu sync
    aw disable <nama>.. [--target h]   # nonaktifkan, lalu sync (skill dicabut)

Komputer baru (aw belum ada di PATH):
    python scripts/sync.py setup       # .env, aw ke PATH (Windows/Mac/Linux), lalu sync

Tidak ada backup. Skill yang dicabut langsung dihapus karena sumbernya ada di repo.
Bentrok (pilih overwrite atau skip):
  - file instruksi harness sudah ada dan isinya berbeda dari AGENTS.md di repo;
  - skill dengan nama sama sudah ada di harness tetapi bukan buatan sync (tanpa penanda).
Di terminal ditanya per bentrok; untuk agent/script pakai --on-conflict overwrite|skip. Tanpa keduanya: skip.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path.home()
SKILL_MARKER_FILE = ".agent-workspace"

def load_targets() -> dict:
    """Baca targets.json. Path diawali ~ diperluas ke home. Nilai 'mcp' memilih driver MCP."""
    raw = json.loads((ROOT / "targets.json").read_text(encoding="utf-8-sig"))
    targets = {}
    for name, cfg in raw.items():
        targets[name] = {
            "cli": cfg["cli"],
            "instructions": Path(cfg["instructions"]).expanduser(),
            "skills": Path(cfg["skills"]).expanduser(),
            "mcp": cfg.get("mcp"),
        }
    return targets


TARGETS = load_targets()

DRY_RUN = False
ON_CONFLICT: str | None = None  # --on-conflict overwrite|skip; None = tanya di terminal, skip bila tidak bisa


def should_overwrite(label: str, path: Path, reason: str) -> bool:
    """Bentrok di harness. True = timpa dengan versi repo, False = lewati (default aman)."""
    if ON_CONFLICT == "overwrite":
        log(f"{label}: {path} {reason}, ditimpa (--on-conflict overwrite)")
        return True
    choice = "s"
    if ON_CONFLICT is None and not DRY_RUN and sys.stdin.isatty():
        try:
            choice = input(f"{label}: {path} {reason}. "
                           f"[o]verwrite / [s]kip (default s): ").strip().lower() or "s"
        except EOFError:
            choice = "s"
    if choice in ("o", "overwrite"):
        return True
    hint = " (saat sync nyata akan ditanya)" if DRY_RUN and ON_CONFLICT is None else ""
    print(f"{label}: {path} {reason}, dilewati{hint}. "
          f"Untuk menimpa: --on-conflict overwrite.", file=sys.stderr)
    return False


ENABLED_OVERRIDE: dict | None = None  # dipakai saat dry-run enable/disable agar file tidak berubah


def load_enabled_all() -> dict:
    """Baca enabled.json: per harness, daftar skill dan MCP yang boleh terpasang.

    Bentuk: {"claude": {"skills": [...], "mcp": [...]}, "codex": {...}}.
    Harness yang tidak tercantum dianggap belum di-init dan dilewati oleh sync.
    """
    if ENABLED_OVERRIDE is not None:
        return ENABLED_OVERRIDE
    path = ROOT / "enabled.json"
    if not path.exists():
        sys.exit("enabled.json tidak ada. Buat dengan isi {} lalu jalankan: aw init <harness>")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    return {t: {"skills": list(v.get("skills", [])), "mcp": list(v.get("mcp", []))} for t, v in data.items()}


def enabled_for(name: str) -> dict:
    return load_enabled_all().get(name, {"skills": [], "mcp": []})


def save_enabled(data: dict) -> None:
    (ROOT / "enabled.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def log(msg: str) -> None:
    print(("[dry-run] " if DRY_RUN else "") + msg)


# ---------- instructions ----------

def sync_instructions(name: str, target: dict) -> None:
    """File instruksi harness boleh diedit langsung. Kalau belum ada, dibuat dari AGENTS.md.
    Kalau sudah ada dan isinya berbeda dari AGENTS.md repo, selalu ditanya overwrite/skip."""
    src = ROOT / "AGENTS.md"
    dest: Path = target["instructions"]
    content = src.read_text(encoding="utf-8-sig")

    if dest.exists():
        current = dest.read_text(encoding="utf-8-sig")
        if current.replace("\r\n", "\n") == content.replace("\r\n", "\n"):
            log(f"[{name}] instructions: sama dengan repo, skip")
            return
        if not should_overwrite(f"[{name}] instructions", dest, "sudah ada dan berbeda dari AGENTS.md di repo"):
            return
    log(f"[{name}] instructions -> {dest}")
    if not DRY_RUN:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "w", encoding="utf-8", newline="") as f:  # tanpa konversi LF -> CRLF
            f.write(content)


# ---------- skills ----------

def discover_skills() -> dict[str, Path]:
    """Cari skill di skills/<kategori>/<skill>/SKILL.md (juga skills/<skill>/SKILL.md).

    Kategori hanya untuk pengorganisasian di repo. Harness hanya membaca satu level,
    jadi hasilnya diratakan: nama skill = nama foldernya, dan harus unik lintas kategori.
    """
    found: dict[str, Path] = {}
    for entry in sorted((ROOT / "skills").iterdir()):
        if not entry.is_dir():
            continue
        candidates = [entry] if (entry / "SKILL.md").exists() else sorted(
            p for p in entry.iterdir() if p.is_dir() and (p / "SKILL.md").exists()
        )
        for skill_dir in candidates:
            if skill_dir.name in found:
                sys.exit(f"Nama skill ganda '{skill_dir.name}': {found[skill_dir.name]} dan {skill_dir}")
            found[skill_dir.name] = skill_dir
    return found


def sync_skills(name: str, target: dict) -> None:
    skills_dest: Path = target["skills"]
    skills_src_map = discover_skills()
    wanted = enabled_for(name)["skills"]
    for missing in sorted(set(wanted) - set(skills_src_map)):
        print(f"[{name}] skill '{missing}' ada di enabled.json tetapi tidak ada di katalog, diabaikan", file=sys.stderr)
    repo_skills = set(wanted) & set(skills_src_map)  # hanya yang aktif yang dipasang

    for skill in sorted(repo_skills):
        dest = skills_dest / skill
        if dest.exists():
            if not (dest / SKILL_MARKER_FILE).exists() and not should_overwrite(
                    f"[{name}] skill {skill}", dest, "sudah ada dan bukan buatan sync"):
                continue
            if not DRY_RUN:
                shutil.rmtree(dest)
        log(f"[{name}] skill {skill} -> {dest}")
        if not DRY_RUN:
            shutil.copytree(skills_src_map[skill], dest)
            (dest / SKILL_MARKER_FILE).write_text(
                "Dikelola oleh agent-workspace. Edit di repo, bukan di sini.\n", encoding="utf-8"
            )

    # Cabut skill yang dulu dipasang oleh sync tetapi sekarang tidak aktif (atau sudah dihapus dari repo).
    if skills_dest.exists():
        for p in skills_dest.iterdir():
            if p.is_dir() and (p / SKILL_MARKER_FILE).exists() and p.name not in repo_skills:
                alasan = "dinonaktifkan" if p.name in skills_src_map else "sudah tidak ada di repo"
                log(f"[{name}] skill {p.name} {alasan}, dihapus dari harness")
                if not DRY_RUN:
                    shutil.rmtree(p)


# ---------- mcp ----------

def load_env() -> dict:
    env = dict(os.environ)
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env


def expand(value, env: dict):
    if isinstance(value, str):
        def repl(m):
            key = m.group(1)
            if key not in env:
                raise KeyError(f"variabel ${{{key}}} belum diisi di .env")
            return env[key]
        return re.sub(r"\$\{(\w+)\}", repl, value)
    if isinstance(value, list):
        return [expand(v, env) for v in value]
    if isinstance(value, dict):
        return {k: expand(v, env) for k, v in value.items()}
    return value


def run(cmd: list[str], check: bool = True) -> None:
    shown = " ".join(cmd)
    log(f"  $ {shown}")
    if DRY_RUN:
        return
    result = subprocess.run(cmd, capture_output=True, text=True)
    if check and result.returncode != 0:
        print(f"  GAGAL: {result.stderr.strip() or result.stdout.strip()}", file=sys.stderr)


MCP_DRIVERS = ("claude", "codex", "opencode")  # cara memasang MCP; tambahkan cabang di sync_mcp untuk driver baru


def opencode_config_path(target: dict) -> Path:
    """File config OpenCode ada di folder yang sama dengan AGENTS.md-nya. JSONC dipakai kalau sudah ada."""
    folder = target["instructions"].parent
    jsonc = folder / "opencode.jsonc"
    return jsonc if jsonc.exists() else folder / "opencode.json"


def sync_mcp_opencode(name: str, path: Path, resolved: dict) -> None:
    """OpenCode tidak punya CLI 'mcp add' yang sintaksnya terdokumentasi stabil (quoting di Windows
    tidak jelas), tapi mendukung config file opencode.json/.jsonc (lihat opencode.ai/docs/mcp-servers).
    Driver ini menulis langsung ke situ, bukan lewat CLI."""
    text = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    try:
        data = json.loads(text) if text.strip() else {}
    except json.JSONDecodeError:
        print(f"[{name}] mcp: {path} tidak bisa diparse sebagai JSON (mis. berisi komentar/trailing "
              f"comma khas JSONC), dilewati. Tambahkan server manual di file itu.", file=sys.stderr)
        return

    data.setdefault("$schema", "https://opencode.ai/config.json")
    servers = data.setdefault("mcp", {}).setdefault("servers", {})

    for server, cfg in resolved.items():
        if "url" in cfg:
            entry = {"type": "remote", "url": cfg["url"]}
            if cfg.get("headers"):
                entry["headers"] = cfg["headers"]
                entry["oauth"] = False  # headers berarti auth lewat API key, bukan OAuth
        else:
            entry = {"type": "local", "command": [cfg["command"], *cfg.get("args", [])]}
            if cfg.get("env"):
                entry["environment"] = cfg["env"]
        log(f"[{name}] mcp {server} -> {path}")
        servers[server] = entry

    if not DRY_RUN:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sync_mcp(name: str, target: dict) -> None:
    catalog = json.loads((ROOT / "mcp" / "servers.json").read_text(encoding="utf-8-sig")).get("servers", {})
    wanted = enabled_for(name)["mcp"]
    for missing in sorted(set(wanted) - set(catalog)):
        print(f"[{name}] mcp '{missing}' ada di enabled.json tetapi tidak ada di mcp/servers.json, diabaikan", file=sys.stderr)
    servers = {k: v for k, v in catalog.items() if k in wanted}
    if not servers:
        log(f"[{name}] mcp: tidak ada server aktif, skip")
        return
    driver = target.get("mcp")
    if driver not in MCP_DRIVERS:
        log(f"[{name}] mcp: driver '{driver}' tidak dikenal (tersedia: {', '.join(MCP_DRIVERS)}), skip")
        return
    cli = shutil.which(target["cli"])
    if not cli:
        log(f"[{name}] mcp: CLI '{target['cli']}' tidak ditemukan, skip")
        return

    env = load_env()
    resolved = {}
    for server, raw in servers.items():
        if raw.get("targets") and name not in raw["targets"]:
            continue
        try:
            resolved[server] = expand({k: v for k, v in raw.items() if k != "targets"}, env)
        except KeyError as e:
            print(f"[{name}] mcp {server}: {e}, skip", file=sys.stderr)

    if driver == "opencode":
        sync_mcp_opencode(name, opencode_config_path(target), resolved)
        return

    for server, cfg in resolved.items():
        log(f"[{name}] mcp {server}")

        if driver == "claude":
            run([cli, "mcp", "remove", "-s", "user", server], check=False)
            if "url" in cfg:
                spec = {"type": cfg.get("type", "http"), "url": cfg["url"]}
                if cfg.get("headers"):
                    spec["headers"] = cfg["headers"]
            else:
                spec = {"type": "stdio", "command": cfg["command"],
                        "args": cfg.get("args", []), "env": cfg.get("env", {})}
            run([cli, "mcp", "add-json", "-s", "user", server, json.dumps(spec)])

        elif driver == "codex":
            run([cli, "mcp", "remove", server], check=False)
            if "url" in cfg:
                cmd = [cli, "mcp", "add", server, "--url", cfg["url"]]
                if cfg.get("bearer_token_env_var"):
                    cmd += ["--bearer-token-env-var", cfg["bearer_token_env_var"]]
            else:
                cmd = [cli, "mcp", "add", server]
                for k, v in cfg.get("env", {}).items():
                    cmd += ["--env", f"{k}={v}"]
                cmd += ["--", cfg["command"], *cfg.get("args", [])]
            run(cmd)


# ---------- main ----------

STEPS = {"instructions": sync_instructions, "skills": sync_skills, "mcp": sync_mcp}


def run_sync(targets: list[str], steps: list[str]) -> None:
    inited = load_enabled_all()
    for name in targets:
        target = TARGETS[name]
        if name not in inited:
            log(f"[{name}] belum di-init (tidak ada di enabled.json), skip. Jalankan: aw init {name}")
            continue
        if not target["instructions"].parent.exists():
            log(f"[{name}] folder {target['instructions'].parent} tidak ada (harness belum terpasang?), skip")
            continue
        for step in steps:
            STEPS[step](name, target)

    print("Selesai." if not DRY_RUN else "\nDry-run selesai, tidak ada yang diubah.")


def mcp_catalog() -> dict:
    return json.loads((ROOT / "mcp" / "servers.json").read_text(encoding="utf-8-sig")).get("servers", {})


def _mark(items: list[str], name: str, inited: bool) -> str:
    return f"{('✓' if name in items else '·') if inited else '-':^9}"


def cmd_list(targets: list[str]) -> None:
    """Matriks katalog x harness. ✓ = aktif, · = tidak aktif, - = harness belum di-init."""
    enabled = load_enabled_all()
    skills = discover_skills()
    catalog = mcp_catalog()
    width = max([len(n) for n in [*skills, *catalog]] or [10])
    header = " " * (width + 4) + "".join(f"{t:^9}" for t in targets)
    print("✓ aktif   · tidak aktif   - harness belum di-init\n")

    print("SKILL")
    print(header)
    by_cat: dict[str, list[str]] = {}
    for skill, path in skills.items():
        cat = path.parent.name if path.parent != ROOT / "skills" else "umum"
        by_cat.setdefault(cat, []).append(skill)
    for cat in sorted(by_cat):
        print(f"  [{cat}]")
        for skill in sorted(by_cat[cat]):
            marks = "".join(_mark(enabled.get(t, {}).get("skills", []), skill, t in enabled) for t in targets)
            print(f"    {skill:<{width}}{marks}")

    print("\nMCP")
    print(header)
    if not catalog:
        print("    (katalog kosong)")
    for server in sorted(catalog):
        marks = "".join(_mark(enabled.get(t, {}).get("mcp", []), server, t in enabled) for t in targets)
        print(f"    {server:<{width}}{marks}")


def cmd_toggle(on: bool, names: list[str], targets: list[str], steps: list[str]) -> None:
    global ENABLED_OVERRIDE
    if not names:
        sys.exit("Sebutkan nama skill atau MCP. Lihat daftar dengan: aw list")
    enabled = load_enabled_all()
    for t in targets:
        if t not in enabled:
            sys.exit(f"Harness '{t}' belum di-init. Jalankan: aw init {t}")
    skills, servers = discover_skills(), mcp_catalog()
    for n in names:
        kinds = [k for k, c in (("skills", skills), ("mcp", servers)) if n in c]
        if not kinds:
            sys.exit(f"'{n}' tidak ada di katalog skill maupun MCP. Lihat: aw list")
        for kind in kinds:
            for t in targets:
                items = enabled[t][kind]
                if on and n not in items:
                    items.append(n)
                if not on and n in items:
                    items.remove(n)
            if not on and kind == "mcp":
                print(f"Catatan: MCP '{n}' tidak otomatis dicopot dari harness. Hapus manual dengan "
                      f"`claude mcp remove -s user {n}`, `codex mcp remove {n}`, atau untuk OpenCode "
                      f"hapus entrinya dari mcp.servers di ~/.config/opencode/opencode.json(c).")
    if DRY_RUN:
        ENABLED_OVERRIDE = enabled
    else:
        save_enabled(enabled)
    run_sync(targets, [s for s in steps if s in ("skills", "mcp")])


def _split(value: str | None) -> list[str]:
    if value is not None and value.strip().lower() in ("none", "-"):  # "" dibuang oleh PowerShell 5.1
        return []
    return [x.strip() for x in (value or "").split(",") if x.strip()]


NON_INTERACTIVE_MSG = ("Tidak ada input interaktif. Pakai flag: --skills a,b dan/atau --mcp x "
                       "('none' = tidak ada).")


def _ask_choice(title: str, options: list[str]) -> list[str]:
    if not options:
        print(f"\n{title}: katalog kosong, dilewati.")
        return []
    print(f"\n{title} yang ikut untuk harness ini:")
    for i, o in enumerate(options, 1):
        print(f"  {i:>2}. {o}")
    try:
        raw = input("Pilih nomor dipisah koma, 'a' = semua, kosong = tidak ada: ").strip().lower()
    except EOFError:
        sys.exit(NON_INTERACTIVE_MSG)
    if raw == "a":
        return list(options)
    chosen = []
    for part in _split(raw):
        if not part.isdigit() or not 1 <= int(part) <= len(options):
            sys.exit(f"Pilihan '{part}' tidak valid.")
        chosen.append(options[int(part) - 1])
    return chosen


def cmd_init(names: list[str], skills_arg: str | None, mcp_arg: str | None, force: bool) -> None:
    """Hubungkan harness: catat pilihan skill/MCP-nya di enabled.json, lalu pasang."""
    global ENABLED_OVERRIDE
    if len(names) != 1 or names[0] not in TARGETS:
        sys.exit(f"Sebutkan satu harness dari targets.json: {', '.join(TARGETS)}")
    harness = names[0]
    enabled = load_enabled_all()
    if harness in enabled and not force:
        sys.exit(f"'{harness}' sudah di-init. Ubah dengan: enable/disable <nama> --target {harness} "
                 f"(atau edit enabled.json), atau ulangi dengan --force.")
    skills, servers = sorted(discover_skills()), sorted(mcp_catalog())

    if skills_arg is None and mcp_arg is None:
        if not sys.stdin.isatty():
            sys.exit(NON_INTERACTIVE_MSG)
        chosen_s, chosen_m = _ask_choice("Skill", skills), _ask_choice("MCP", servers)
    else:
        chosen_s, chosen_m = _split(skills_arg), _split(mcp_arg)
        for label, chosen, catalog in (("skill", chosen_s, skills), ("MCP", chosen_m, servers)):
            unknown = sorted(set(chosen) - set(catalog))
            if unknown:
                sys.exit(f"{label} tidak ada di katalog: {', '.join(unknown)}. Lihat: aw list")

    enabled[harness] = {"skills": chosen_s, "mcp": chosen_m}
    print(f"Init '{harness}': skill = {chosen_s or '(tidak ada)'}, mcp = {chosen_m or '(tidak ada)'}")
    if DRY_RUN:
        ENABLED_OVERRIDE = enabled
    else:
        save_enabled(enabled)
    run_sync([harness], list(STEPS))


# ---------- setup (komputer baru) ----------

BIN_DIR = ROOT / "bin"
RC_MARKER = "# agent-workspace: perintah aw"


def setup_env_file() -> None:
    env, example = ROOT / ".env", ROOT / ".env.example"
    if env.exists():
        log("setup: .env sudah ada, skip")
        return
    if not example.exists():
        log("setup: .env.example tidak ada, skip")
        return
    log("setup: .env dibuat dari .env.example")
    if not DRY_RUN:
        shutil.copyfile(example, env)


def add_to_windows_path(directory: Path, reg_key: str = "Environment") -> bool:
    """Tambahkan directory ke PATH user (registry HKCU). Idempoten. True kalau perlu ditambahkan."""
    import winreg

    access = winreg.KEY_READ | winreg.KEY_WRITE
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, reg_key, 0, access) as key:
        try:
            current, kind = winreg.QueryValueEx(key, "Path")
        except FileNotFoundError:
            current, kind = "", winreg.REG_EXPAND_SZ
        parts = [p for p in current.split(";") if p]

        def norm(p: str) -> str:
            return os.path.normcase(os.path.normpath(os.path.expandvars(p)))

        if any(norm(p) == norm(str(directory)) for p in parts):
            return False
        if not DRY_RUN:
            winreg.SetValueEx(key, "Path", 0, kind, ";".join(parts + [str(directory)]))
    if not DRY_RUN and reg_key == "Environment":
        try:  # beri tahu Windows agar terminal baru membaca PATH yang baru
            import ctypes
            ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 0x0002, 5000, None)
        except Exception:
            pass
    return True


def posix_rc_file() -> Path:
    return HOME / (".zshrc" if os.environ.get("SHELL", "").endswith("zsh") else ".bashrc")


def add_to_posix_path(directory: Path, rc: Path) -> bool:
    """Tambahkan baris export PATH ke file rc shell. Idempoten. True kalau perlu ditambahkan."""
    text = rc.read_text(encoding="utf-8") if rc.exists() else ""
    if str(directory) in text:
        return False
    if not DRY_RUN:
        with rc.open("a", encoding="utf-8") as f:
            if text and not text.endswith("\n"):
                f.write("\n")
            f.write(f'export PATH="$PATH:{directory}"  {RC_MARKER}\n')
    return True


def cmd_setup(targets: list[str], steps: list[str]) -> None:
    """Siapkan komputer baru: .env, perintah aw di PATH, lalu sync."""
    setup_env_file()
    if os.name == "nt":
        changed = add_to_windows_path(BIN_DIR)
        log(f"setup: {BIN_DIR} " + ("ditambahkan ke PATH user" if changed else "sudah ada di PATH user, skip"))
    else:
        aw = BIN_DIR / "aw"
        if not DRY_RUN:
            aw.chmod(aw.stat().st_mode | 0o111)
        log(f"setup: {aw} dibuat executable")
        rc = posix_rc_file()
        changed = add_to_posix_path(BIN_DIR, rc)
        log(f"setup: {BIN_DIR} " + (f"ditambahkan ke PATH lewat {rc}" if changed else f"sudah ada di {rc}, skip"))
    if changed and not DRY_RUN:
        print("Buka terminal baru agar perintah 'aw' dikenali.")
    print()
    run_sync(targets, steps)


def fix_console_encoding() -> None:
    """Beberapa terminal Windows (mis. Git Bash dengan pipe) memakai cp1252 yang tidak bisa mencetak ✓ dan ·."""
    for stream in (sys.stdout, sys.stderr):
        try:
            "✓·".encode(stream.encoding or "ascii")
        except (UnicodeEncodeError, LookupError):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main() -> None:
    global DRY_RUN, ON_CONFLICT
    fix_console_encoding()
    parser = argparse.ArgumentParser(prog="aw", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", default="sync",
                        choices=["sync", "list", "init", "enable", "disable", "setup"],
                        help="sync (default), list, init, enable, disable, setup")
    parser.add_argument("names", nargs="*", help="nama skill/MCP (enable/disable) atau nama harness (init)")
    parser.add_argument("--skills", help="init: skill yang ikut, dipisah koma ('none' = tidak ada)")
    parser.add_argument("--mcp", help="init: MCP yang ikut, dipisah koma ('none' = tidak ada)")
    parser.add_argument("--force", action="store_true", help="init: timpa pilihan harness yang sudah ada")
    parser.add_argument("--target", choices=list(TARGETS), action="append",
                        help="target harness (bisa diulang). Default: semua")
    parser.add_argument("--only", choices=list(STEPS), action="append",
                        help="bagian yang di-sync (bisa diulang). Default: semua")
    parser.add_argument("--dry-run", action="store_true", help="tampilkan rencana tanpa mengubah apa pun")
    parser.add_argument("--on-conflict", choices=["overwrite", "skip"],
                        help="bentrok di harness (instruksi berbeda dari repo, skill bukan buatan sync): timpa atau lewati. "
                             "Default: tanya di terminal, lewati bila tidak ada terminal")
    args = parser.parse_args()
    DRY_RUN = args.dry_run
    ON_CONFLICT = args.on_conflict
    targets = args.target or list(TARGETS)
    steps = args.only or list(STEPS)

    if args.command == "list":
        cmd_list(targets)
    elif args.command == "init":
        cmd_init(args.names, args.skills, args.mcp, args.force)
    elif args.command == "setup":
        cmd_setup(targets, steps)
    elif args.command in ("enable", "disable"):
        cmd_toggle(args.command == "enable", args.names, targets, steps)
    else:
        run_sync(targets, steps)


if __name__ == "__main__":
    main()
