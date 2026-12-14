# ai-brief —— AI 简报归档站

`https://zengguoshun.github.io/ai-brief/`：每周一期的 AI 情报简报成稿原样发布，每期一页＋归档索引。
纯静态、零构建，GitHub Pages 走分支部署（main / 根目录），无 workflow 文件。

## 目录结构

```
index.html            归档索引（倒序列出各期：日期＋一句话概述＋条数）
issues/<YYYY-MM-DD>.html   每期成稿原样发布（定版视觉，勿手改内容）
issues/manifest.json  各期元数据（日期/概述/条数/覆盖窗口），索引区块由此生成
publish-brief.py      出刊发布脚本（复制→索引→commit+push 一条命令）
```

## 出刊发布（一条命令）

```
python publish-brief.py "<本期成稿.html>" --summary "一句话概述"
```

- 成稿 HTML 原样复制到 `issues/<YYYY-MM-DD>.html`（内容不动）；
- 日期/条数/覆盖窗口从成稿 `<title>`、hero 元信息自动识别，可用 `--date/--count` 覆盖；
- 索引 `index.html` 的 `<!-- ISSUE_LIST:START/END -->` 区块按 `issues/manifest.json` 重新生成（倒序）；
- 自动 `git add + commit + push origin main`，并打印本期链接：
  `https://zengguoshun.github.io/ai-brief/issues/<YYYY-MM-DD>.html`；
- 增量再发一次：把成稿日期往后推一期即可（同日期重跑覆盖该期）；
- `--no-push` 只落盘不推送；`--dry-run` 只打印动作。

**交付口径：每期出刊的交付消息必带本期链接**（周报流程与《AI 简报长版（当前默认）》模板已同步该条）。

## Pages 配置

Settings → Pages → Source = Deploy from a branch（`main` / `/`）。
提交推送后约 1 分钟生效，线上地址即 `https://zengguoshun.github.io/ai-brief/`。
