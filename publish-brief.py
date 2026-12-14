# -*- coding: utf-8 -*-
"""
publish-brief.py —— AI 简报出刊一条命令发布脚本（ai-brief 仓库）

用法（在仓库根目录执行）：
    python publish-brief.py "<本期成稿.html>" --summary "一句话概述"
    python publish-brief.py "<本期成稿.html>"            # 概述自动取前 3 条标题
    python publish-brief.py "<本期成稿.html>" --no-push   # 只落盘 + 更新索引，不推送

做什么：
    1. 把成稿原样复制到 issues/<YYYY-MM-DD>.html（内容不动）；
    2. 写入/更新 issues/manifest.json（日期、概述、条数、覆盖窗口）；
    3. 重新生成 index.html 里 <!-- ISSUE_LIST:START/END --> 区块（倒序）；
    4. git add + commit + push origin main，输出本期链接。

约定：
    - 链接口径 https://zengguoshun.github.io/ai-brief/issues/<YYYY-MM-DD>.html；
    - commit 身份用仓库本地配置（zengguoshun <zengguoshun@users.noreply.github.com>）；
    - 概述只描述、不改写成稿内容；成稿 HTML 一律原样发布。
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ISSUES_DIR = ROOT / "issues"
MANIFEST = ISSUES_DIR / "manifest.json"
INDEX = ROOT / "index.html"
START = "<!-- ISSUE_LIST:START -->"
END = "<!-- ISSUE_LIST:END -->"
SITE = "https://zengguoshun.github.io/ai-brief"


def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def strip_tags(html: str) -> str:
    return re.sub(r"<[^>]+>", "", html).strip()


def parse_issue(html: str, src: Path, cli_date, cli_summary, cli_count):
    """从成稿 HTML 里取日期/覆盖窗口/条数/概述，CLI 参数优先。"""
    date = cli_date
    if not date:
        m = re.search(r"<title>\s*AI 简报\s*[·:]\s*(\d{4}-\d{2}-\d{2})", html)
        if m:
            date = m.group(1)
    if not date:
        m = re.search(r"(\d{4}-\d{2}-\d{2})", src.stem)
        if m:
            date = m.group(1)
    if not date or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        sys.exit("无法确定出刊日期：请用 --date YYYY-MM-DD 指定")

    coverage = ""
    m = re.search(r'<span class="hero-meta-item">\s*覆盖\s*([^<]+?)\s*</span>', html)
    if m:
        coverage = f"覆盖 {m.group(1)}".replace("覆盖 覆盖", "覆盖")

    count = cli_count
    if count is None:
        m = re.search(r'<span class="hero-meta-item">\s*(\d+)\s*Items?\s*</span>', html)
        if m:
            count = int(m.group(1))
    if count is None:
        count = len(re.findall(r'<h3 class="item-title"', html))
    if count == 0:
        sys.exit("未识别到条目（class=\"item-title\"）：请用 --count 指定条数")

    summary = cli_summary
    if not summary:
        titles = [strip_tags(t) for t in re.findall(r'<h3 class="item-title"(?:[^>]*)>(.*?)</h3>', html, re.S)]
        titles = [t for t in titles if t and t != "简讯"]
        if titles:
            head = "、".join(titles[:3])
            summary = f"{head}等 {count} 条" if len(titles) > 3 or count > 3 else "、".join(titles)
        else:
            summary = f"本期 {count} 条情报"
    return date, summary, count, coverage


def load_manifest() -> list:
    if MANIFEST.exists():
        return json.loads(read_text(MANIFEST))
    return []


def save_manifest(rows: list):
    rows.sort(key=lambda r: r["date"], reverse=True)
    MANIFEST.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def render_rows(rows: list) -> str:
    out = []
    for r in sorted(rows, key=lambda x: x["date"], reverse=True):
        meta = r.get("coverage") or f"共 {r['count']} 条"
        out.append(
            "        <a class=\"row\" href=\"issues/{date}.html\">\n"
            "          <span class=\"row-date\">{date}</span>\n"
            "          <span class=\"row-main\">\n"
            "            <span class=\"row-title\">{summary}</span>\n"
            "            <span class=\"row-meta\">{meta}</span>\n"
            "          </span>\n"
            "          <span class=\"row-count\">{count} Items</span>\n"
            "          <span class=\"row-arrow\">→</span>\n"
            "        </a>".format(date=r["date"], summary=r["summary"], meta=meta, count=r["count"])
        )
    return "\n".join(out)


def update_index(rows: list):
    html = read_text(INDEX)
    if START not in html or END not in html:
        sys.exit("index.html 缺少 ISSUE_LIST 标记区块")
    head, rest = html.split(START, 1)
    _, tail = rest.split(END, 1)
    block = f"\n{render_rows(rows)}\n        "
    INDEX.write_text(head + START + block + END + tail, encoding="utf-8")


def git(*args, check=True):
    exe = shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
    res = subprocess.run([exe, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if check and res.returncode != 0:
        sys.exit(f"git {' '.join(args)} 失败：\n{res.stderr.strip()}")
    return res


def main():
    ap = argparse.ArgumentParser(description="发布一期 AI 简报到 ai-brief 仓库")
    ap.add_argument("html", help="本期成稿 HTML 路径（原样发布，不改内容）")
    ap.add_argument("--date", help="出刊日期 YYYY-MM-DD（默认从 <title>/文件名识别）")
    ap.add_argument("--summary", help="一句话概述（默认取前 3 条标题自动生成）")
    ap.add_argument("--count", type=int, help="条数（默认自动识别）")
    ap.add_argument("--no-push", action="store_true", help="只落盘并更新索引，不 commit/push")
    ap.add_argument("--dry-run", action="store_true", help="只打印将要发生的动作")
    args = ap.parse_args()

    src = Path(args.html).resolve()
    if not src.is_file():
        sys.exit(f"找不到成稿 HTML：{src}")
    html = read_text(src)
    if "<!DOCTYPE html>" not in html[:200] or "<meta charset" not in html[:400]:
        sys.exit("成稿 HTML 缺 doctype / meta charset，不发布（请用定版成稿）")

    date, summary, count, coverage = parse_issue(html, src, args.date, args.summary, args.count)
    target = ISSUES_DIR / f"{date}.html"
    url = f"{SITE}/issues/{date}.html"

    print(f"出刊日期：{date}")
    print(f"一句话概述：{summary}")
    print(f"条数：{count}" + (f" · {coverage}" if coverage else ""))
    print(f"目标文件：issues/{target.name}")
    print(f"本期链接：{url}")
    if args.dry_run:
        print("[dry-run] 未复制、未提交")
        return

    ISSUES_DIR.mkdir(exist_ok=True)
    shutil.copyfile(src, target)

    rows = [r for r in load_manifest() if r["date"] != date]
    rows.append({"date": date, "summary": summary, "count": count, "coverage": coverage})
    save_manifest(rows)
    update_index(rows)

    if args.no_push:
        print("已落盘并更新索引（--no-push，未提交推送）")
        return

    git("add", "-A")
    status = git("status", "--porcelain").stdout.strip()
    if not status:
        print("无变更可提交；索引与成稿已是最新")
        return
    git("commit", "-m", f"发布 {date} 期：{summary}")
    push = git("push", "-u", "origin", "main", check=False)
    if push.returncode != 0:
        sys.exit(f"push 失败：\n{push.stderr.strip()}")
    print(f"已推送。本期链接：{url}")


if __name__ == "__main__":
    main()
