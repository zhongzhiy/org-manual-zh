# Org 9.8 官方手册中文版

本项目基于上游 GNU Org mode `bugfix` 分支（Org 9.8）的 [`doc/org-manual.org`](doc/org-manual.org) 源码翻译而成，使用本机 Emacs（`ox-texinfo`）与 GNU Texinfo（`makeinfo --html`）编译生成分页 HTML 站点（保留官方 `https://orgmode.org/manual/` 的全部 424 个页面文件名与链接结构）。

## 目录结构

- `doc/org-manual.org`：完整中文版 Org 手册源码（由 `chunks/zh/*.org` 拼装）
- `doc/org-manual.upstream.org` / `doc/org-manual.en.org`：上游原文及预处理后英文本
- `doc/glossary.md`：术语表与排版规范
- `chunks/en/`、`chunks/zh/`：分块英/中源码及 `chunks/manifest.json`
- `scripts/`：预处理、校验、编译、HTML 后处理与全站验证脚本
- `assets/`：本地化样式表 `manual.css` 与站内搜索脚本 `search.js`
- `site/`：编译后的完整分页 HTML 静态站点（含 `.nojekyll` 与 `search-index.json`）

## 本地预览与重新编译

```bash
# 本地启动预览服务器（访问 http://localhost:8000）
make serve

# 从 chunks/zh/ 重新拼装、校验并编译全部 HTML
make build
```

## 发布到 GitHub Pages（待手动执行）

仓库已配置 `.github/workflows/deploy-pages.yml`（推送到 `main` 分支后自动部署 `site/`）。准备好发布时执行以下命令即可：

```bash
# 1. 创建公开仓库并推送 main 分支
gh repo create org-manual-zh --public --source=. --remote=origin --push

# 2. 开启 GitHub Pages（使用 GitHub Actions 工作流构建部署）
gh api -X POST repos/zhongzhiy/org-manual-zh/pages -f build_type=workflow

# 3. 查看部署状态
gh run watch
```

部署完成后站点地址为：`https://zhongzhiy.github.io/org-manual-zh/`
