#!/usr/bin/env python3
"""flow_thief.py — 心流窃贼追踪器"""

import argparse
import json
import os
import sys
from datetime import datetime, date, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------

DATA_DIR = Path.home() / ".flow_thief"
LOG_FILE = DATA_DIR / "log.json"
HEATMAP_FILE = DATA_DIR / "heatmap.png"

INTERRUPT_TYPES = {
    "1": ("social",   "📱 社交",   "朋友消息、社交媒体"),
    "2": ("notify",   "🔔 通知",   "邮件、App推送"),
    "3": ("self",     "🧠 自我切换", "走神、突然想刷东西"),
    "4": ("external", "🙋 外部请求", "同事/家人打扰"),
}

# Pixel chars for density (0 interrupts → 4+)
DENSITY_CHARS = ["⬜", "🟨", "🟧", "🟥"]


def ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_log() -> list[dict]:
    if not LOG_FILE.exists():
        return []
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_log(records: list[dict]):
    ensure_data_dir()
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def append_record(record: dict):
    records = load_log()
    records.append(record)
    save_log(records)


# ---------------------------------------------------------------------------
# log command
# ---------------------------------------------------------------------------

def cmd_log(_args):
    try:
        from rich.console import Console
        from rich.panel import Panel
        from rich.text import Text
        from rich import print as rprint
    except ImportError:
        print("请先安装依赖: pip install rich matplotlib")
        sys.exit(1)

    console = Console()
    now = datetime.now()

    console.print(Panel(
        f"[bold cyan]🕐 {now.strftime('%Y-%m-%d  %H:%M:%S')}[/bold cyan]",
        title="[bold magenta]心流窃贼 · 快速记录[/bold magenta]",
        border_style="magenta",
        padding=(0, 2),
    ))

    console.print("\n[bold]选择打断类型：[/bold]\n")
    for key, (_, label, desc) in INTERRUPT_TYPES.items():
        console.print(f"  [bold yellow]{key}[/bold yellow]  {label}  [dim]{desc}[/dim]")
    console.print()

    while True:
        choice = console.input("[bold]输入数字 (1-4)：[/bold] ").strip()
        if choice in INTERRUPT_TYPES:
            break
        console.print("[red]请输入 1、2、3 或 4[/red]")

    type_key, type_label, _ = INTERRUPT_TYPES[choice]
    note = console.input("[dim]备注（可直接回车跳过）：[/dim] ").strip()

    record = {
        "timestamp": now.isoformat(),
        "type": type_key,
        "type_label": type_label,
        "note": note or None,
    }
    append_record(record)

    msg = Text()
    msg.append("✅ 已记录  ", style="bold green")
    msg.append(type_label, style="bold")
    if note:
        msg.append(f"  — {note}", style="dim")

    console.print(Panel(msg, border_style="green", padding=(0, 2)))


# ---------------------------------------------------------------------------
# stats command
# ---------------------------------------------------------------------------

def cmd_stats(_args):
    try:
        from rich.console import Console
        from rich.panel import Panel
        from rich.table import Table
        from rich.progress import BarColumn, Progress, TextColumn
        from rich.text import Text
        from rich import box
    except ImportError:
        print("请先安装依赖: pip install rich matplotlib")
        sys.exit(1)

    console = Console()
    today_str = date.today().isoformat()
    records = [r for r in load_log() if r["timestamp"].startswith(today_str)]

    console.print(Panel(
        f"[bold cyan]{today_str}[/bold cyan]",
        title="[bold magenta]心流窃贼 · 今日统计[/bold magenta]",
        border_style="magenta",
        padding=(0, 2),
    ))

    total = len(records)
    if total == 0:
        console.print("\n[green]🎉 今日暂无打断记录，心流状态良好！[/green]\n")
        return

    console.print(f"\n[bold]今日总打断：[/bold][bold red]{total}[/bold red] 次\n")

    # Per-type counts
    type_counts: dict[str, int] = {}
    type_labels: dict[str, str] = {}
    for key, (tkey, label, _) in INTERRUPT_TYPES.items():
        type_counts[tkey] = sum(1 for r in records if r["type"] == tkey)
        type_labels[tkey] = label

    table = Table(box=box.ROUNDED, border_style="dim", padding=(0, 1))
    table.add_column("类型", style="bold", min_width=14)
    table.add_column("次数", justify="right", style="bold red", min_width=4)
    table.add_column("占比", min_width=6)
    table.add_column("", min_width=30)

    bar_chars = "█"
    max_count = max(type_counts.values()) or 1
    for tkey, count in type_counts.items():
        pct = count / total * 100
        bar_len = int(count / max_count * 25)
        bar = f"[cyan]{bar_chars * bar_len}[/cyan][dim]{bar_chars * (25 - bar_len)}[/dim]"
        table.add_row(type_labels[tkey], str(count), f"{pct:.0f}%", bar)

    console.print(table)

    # Peak hour
    hour_counts: dict[int, int] = {}
    for r in records:
        h = datetime.fromisoformat(r["timestamp"]).hour
        hour_counts[h] = hour_counts.get(h, 0) + 1

    if hour_counts:
        peak_h = max(hour_counts, key=lambda h: hour_counts[h])
        console.print(f"\n[bold]⚡ 最高危时段：[/bold][bold red]{peak_h:02d}:00–{peak_h:02d}:59[/bold red]  ({hour_counts[peak_h]} 次)")

    # 24-hour pixel strip
    console.print("\n[bold]24小时打断密度：[/bold]")
    hour_line = ""
    label_line = ""
    for h in range(24):
        cnt = hour_counts.get(h, 0)
        idx = min(cnt, len(DENSITY_CHARS) - 1)
        hour_line += DENSITY_CHARS[idx]
        label_line += f"{h:02d}"[1]  # take second digit for compact display

    console.print(hour_line)
    console.print("[dim]" + "".join(f"{h % 10}" for h in range(24)) + "[/dim]  (每格=1小时，颜色越深打断越多)")
    console.print(f"\n[dim]⬜=0  🟨=1  🟧=2  🟥=3+[/dim]\n")


# ---------------------------------------------------------------------------
# heatmap command
# ---------------------------------------------------------------------------

def _set_cjk_font():
    """Try to set a CJK-compatible font for matplotlib on macOS/Linux."""
    import matplotlib.font_manager as fm
    import matplotlib.pyplot as plt
    candidates = [
        "PingFang HK", "PingFang SC", "STHeiti", "Heiti TC",
        "Arial Unicode MS", "WenQuanYi Micro Hei", "Noto Sans CJK SC",
    ]
    available = {f.name for f in fm.fontManager.ttflist}
    for name in candidates:
        if name in available:
            plt.rcParams["font.sans-serif"] = [name] + plt.rcParams["font.sans-serif"]
            plt.rcParams["font.family"] = "sans-serif"
            plt.rcParams["axes.unicode_minus"] = False
            return
    # Fallback: suppress the warning silently
    import warnings
    warnings.filterwarnings("ignore", message="Glyph.*missing from font")


def cmd_heatmap(_args):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.colors as mcolors
        import numpy as np
    except ImportError:
        print("请先安装依赖: pip install rich matplotlib")
        sys.exit(1)

    try:
        from rich.console import Console
        console = Console()
    except ImportError:
        class _C:
            def print(self, *a, **kw): print(*a)
        console = _C()

    _set_cjk_font()
    records = load_log()

    today = date.today()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]  # oldest → newest
    day_strs = [d.isoformat() for d in days]

    # Build 7×24 matrix
    matrix = np.zeros((7, 24), dtype=int)
    for r in records:
        ts = datetime.fromisoformat(r["timestamp"])
        ds = ts.date().isoformat()
        if ds in day_strs:
            row = day_strs.index(ds)
            col = ts.hour
            matrix[row][col] += 1

    # Colormap: white → yellow → orange → red
    cmap = mcolors.LinearSegmentedColormap.from_list(
        "flow_thief",
        ["#ffffff", "#fff176", "#ff9800", "#d32f2f"],
    )

    fig, ax = plt.subplots(figsize=(14, 4.5))
    fig.patch.set_facecolor("#1a1a2e")
    ax.set_facecolor("#1a1a2e")

    im = ax.imshow(matrix, cmap=cmap, aspect="auto", vmin=0, vmax=max(matrix.max(), 1))

    # Annotate each cell
    for row in range(7):
        for col in range(24):
            val = matrix[row][col]
            text_color = "#1a1a2e" if val > 0 else "#555577"
            ax.text(col, row, str(val) if val > 0 else "·",
                    ha="center", va="center", fontsize=8,
                    color=text_color, fontweight="bold")

    # Axes
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}" for h in range(24)], color="#cccccc", fontsize=9)
    ax.set_yticks(range(7))
    ax.set_yticklabels(
        [d.strftime("%m/%d %a") for d in days],
        color="#cccccc", fontsize=9,
    )
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")

    for spine in ax.spines.values():
        spine.set_edgecolor("#444466")

    ax.tick_params(colors="#cccccc", length=0)

    # Grid lines
    ax.set_xticks(np.arange(-0.5, 24, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, 7, 1), minor=True)
    ax.grid(which="minor", color="#333355", linewidth=0.8)
    ax.tick_params(which="minor", bottom=False, left=False)

    # Colorbar
    cbar = fig.colorbar(im, ax=ax, fraction=0.015, pad=0.02)
    cbar.ax.yaxis.set_tick_params(color="#cccccc")
    plt.setp(cbar.ax.yaxis.get_ticklabels(), color="#cccccc", fontsize=8)
    cbar.set_label("打断次数", color="#cccccc", fontsize=9)

    # Title
    ax.set_title(
        "心流窃贼热力图",
        color="#e0e0ff", fontsize=15, fontweight="bold", pad=30,
        fontfamily="sans-serif",
    )

    plt.tight_layout()
    ensure_data_dir()
    fig.savefig(HEATMAP_FILE, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    console.print(f"\n[bold green]✅ 热力图已保存：[/bold green][cyan]{HEATMAP_FILE}[/cyan]\n")


# ---------------------------------------------------------------------------
# clear command
# ---------------------------------------------------------------------------

def cmd_clear(args):
    try:
        from rich.console import Console
        from rich.panel import Panel
        console = Console()
    except ImportError:
        class _C:
            def print(self, *a, **kw): print(*a)
        console = _C()

    if not args.confirm:
        console.print("[yellow]请加上 --confirm 参数确认清空：[/yellow]  python flow_thief.py clear --confirm")
        return

    today_str = date.today().isoformat()
    records = load_log()
    before = len(records)
    records = [r for r in records if not r["timestamp"].startswith(today_str)]
    save_log(records)
    removed = before - len(records)
    console.print(f"\n[bold green]✅ 已清空今日记录（{removed} 条）[/bold green]\n")


# ---------------------------------------------------------------------------
# CLI wiring
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        prog="flow_thief",
        description="心流窃贼 — 追踪你的注意力被谁偷走",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("log",     help="记录一次打断事件")
    sub.add_parser("stats",   help="查看今日统计")
    sub.add_parser("heatmap", help="生成近7天热力图")

    p_clear = sub.add_parser("clear", help="清空今日记录")
    p_clear.add_argument("--confirm", action="store_true", help="确认清空")

    args = parser.parse_args()
    {
        "log":     cmd_log,
        "stats":   cmd_stats,
        "heatmap": cmd_heatmap,
        "clear":   cmd_clear,
    }[args.command](args)


if __name__ == "__main__":
    main()
