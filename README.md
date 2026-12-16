# Org 9.8 官方手册中文版

本项目基于上游 GNU Org mode `bugfix` 分支（Org 9.8）的 [`doc/org-manual.org`](doc/org-manual.org) 源码完整翻译而成，使用本机 Emacs（`ox-texinfo`）与 GNU Texinfo（`makeinfo --html`）编译生成分页 HTML 站点与 A4 PDF 手册。本手册由 gemini neon 翻译。

- **在线阅读（GitHub Pages）**：https://zhongzhiy.github.io/org-manual-zh/
- **PDF 下载**：[仓库文件 `pdf/org-manual-zh-9.8.pdf`](pdf/org-manual-zh-9.8.pdf) · [GitHub Releases 最新版](https://github.com/zhongzhiy/org-manual-zh/releases/latest/download/org-manual-zh-9.8.pdf)
- **官方英文分页原站**：https://orgmode.org/manual/（保留全部 424 个页面文件名与链接结构）

## 目录结构

- `doc/org-manual.org`：完整中文版 Org 手册源码（由 `chunks/zh/*.org` 拼装）
- `doc/org-manual.upstream.org` / `doc/org-manual.en.org`：上游原文及预处理后英文本
- `doc/glossary.md`：术语表与排版规范
- `chunks/en/`、`chunks/zh/`：分块英/中源码及 `chunks/manifest.json`
- `scripts/`：预处理、校验、HTML/PDF 编译、后处理与全站验证脚本
- `assets/`：网页样式 `manual.css`、搜索脚本 `search.js` 与 PDF 样式 `pdf.css`
- `site/`：编译后的完整分页 HTML 静态站点（含 `.nojekyll` 与 `search-index.json`）
- `pdf/`：编译后的 A4 中文 PDF 手册（含完整书签目录）

## 本地预览与重新编译

```bash
# 本地启动预览服务器（访问 http://localhost:8000）
make serve

# 重新拼装、校验并编译全部网页
make build

# 重新生成中文 PDF 手册（需本机 Chromium 与 PyMuPDF）
make pdf
```
