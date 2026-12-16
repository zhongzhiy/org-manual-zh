# Org 9.8 官方手册中译术语表与翻译规范

## 一、核心术语对照表

| 英文术语 | 中文译法 | 备注 / 保留说明 |
| --- | --- | --- |
| Org mode | Org 模式 / Org | 行文中可交替使用 `Org 模式` 或 `Org` |
| GNU Emacs | GNU Emacs | 保留英文不译 |
| Outline / Outline mode | 大纲 / 大纲模式 | |
| Headline / Heading | 标题 | |
| Subtree | 子树 | |
| Visibility cycling | 可见性循环 / 折叠循环 | |
| Drawer | 抽屉 | |
| Property / Property drawer | 属性 / 属性抽屉 | 如 `PROPERTIES` 抽屉保留关键字 |
| Special property | 特殊属性 | |
| Column view | 列视图 | |
| Plain list | 普通列表 | |
| Description list | 描述列表 | |
| Checkbox | 复选框 | |
| Tag / Tag inheritance | 标签 / 标签继承 | |
| Tag hierarchy / Tag group | 标签层级 / 标签组 | |
| TODO item / TODO keyword | 待办事项 / TODO 关键字 | `TODO`、`DONE` 等关键字保持英文大写 |
| Priority | 优先级 | |
| Progress logging | 进度记录 | |
| Timestamp | 时间戳 | |
| Active / Inactive timestamp | 活动时间戳 / 非活动时间戳 | |
| Deadline / Scheduled | 截止时间（DEADLINE）/ 计划时间（SCHEDULED） | 关键字 `DEADLINE`、`SCHEDULED` 保留英文 |
| Clocking / Clock table | 计时 / 计时表 | |
| Effort estimate | 工作量预估 | `Effort` 属性名保留英文 |
| Sparse tree | 稀疏树 | |
| Agenda / Agenda view | 议程 / 议程视图 | |
| Agenda dispatcher | 议程调度器 | |
| Capture / Capture template | 捕获 / 捕获模板 | |
| Refile | 归类（Refile） | 首次出现可标注英文 |
| Archive | 归档 | |
| Attachment | 附件 | |
| Hyperlink / Internal link | 超链接 / 内部链接 | |
| Radio target | 广播目标 | |
| Target / Dedicated target | 目标 / 专用目标 | |
| Footnote | 脚注 | |
| Table / Spreadsheet | 表格 / 电子表格 | |
| Column group | 列组 | |
| Markup | 标记语法 | |
| Emphasis | 强调格式 | |
| Verbatim | 原样文本（Verbatim） | |
| Exporting / Export backend | 导出 / 导出后端 | |
| Export dispatcher | 导出调度器 | |
| Publishing | 发布 | |
| Citation / Citation processor | 引文 / 引文处理器 | |
| Bibliography | 参考文献 | |
| Source code block / Babel | 代码块 / Babel | |
| Header argument | 头参数 | |
| Tangling | 代码提取（Tangling） | 可注英文以便对照 |
| Weaving | 编织（Weaving） | |
| Noweb reference | Noweb 引用 | |
| Dynamic block | 动态块 | |
| Macro | 宏 | |
| In-buffer settings | 缓冲区内设置 | |
| Buffer | 缓冲区 | |
| Point | 光标位置（Point） | |
| Region | 选区（Region） | |
| Minibuffer | 迷你缓冲区 | |
| Major mode / Minor mode | 主模式 / 次模式 | |
| Hook | 钩子（Hook） | |
| Face | 样式（Face） | |
| Prefix argument | 前缀参数 | 如 `C-u` |
| Formula / TBLFM | 公式 / TBLFM | `TBLFM` 保留英文 |
| Property API / Mapping API | 属性 API / 映射 API | |

---

## 二、严格结构与格式规范（必读）

1. **完整忠实翻译，严禁删节或概括**：
   - 必须逐段、逐条列表、逐条脚注完整翻译所有正文、标题（`* ` / `** ` / `*** ` / `**** `）、`:DESCRIPTION:` 属性值、链接描述文字 `[desc]`、以及表格中的英文说明文本。
   - **禁止**使用“略”“同上”“等等”或自行合并、跳过段落。

2. **绝对禁止修改的结构与指令**：
   - `:PROPERTIES:` 抽屉中**只翻译 `:DESCRIPTION:` 的值**；其余所有属性（`:ALT_TITLE:`、`:CUSTOM_ID:`、`:INDEX:`、`:APPENDIX:`、`:UNNUMBERED:`、`:copying:`、`:EFFORT:`、`:COLUMNS:`、`:Owner_ALL:` 等）**必须逐字原样保留**，不得修改、重排或删除！
   - 所有索引与 Texinfo 指令行（`#+cindex:`、`#+findex:`、`#+vindex:`、`#+kindex:`、`#+pindex:`、`#+texinfo:`、`#+attr_texinfo:`、`#+include:`、`#+setupfile:`、`#+export_file_name:`、`#+texinfo_dir_*:`、`#+startup:`、`#+options:`、`#+name:`、`#+tblfm:`、`#+header:`）**必须逐字原样保留**，不要翻译其中的索引词！
   - 所有块起止符（`#+begin_src`、`#+end_src`、`#+begin_example`、`#+end_example`、`#+begin_quote`、`#+end_quote`、`#+begin_verse`、`#+end_verse`、`#+begin_center`、`#+end_center`）必须原样保留。
   - 所有代码块（`#+begin_src`）、示例块（`#+begin_example`）和固定宽度块（`: ` 开头行）内的代码、命令、Org 语法示例保持原样（仅注释若确有必要可译，建议代码/示例块整体保留原样以确保语法示例准确）。
   - 所有宏调用（`{{{kbd(...)}}}`、`{{{var(...)}}}`、`{{{version}}}`、`{{{name}}}`、`{{{keyword(...)}}}` 等）**必须原样保留**（仅 `{{{cite(...)}}}` 若为英文书名可保持或微调，建议保持原样）。
   - 所有链接目标（`[[#sec-...]]`、`[[https://...]]`、`[[info:...]]`、`[[file:...]]`）和脚注标记（`[fn:1]`..`[fn:56]`）**必须原样保留**；若链接带 `[描述]`，翻译描述文字，例如 `[[#sec-export-settings][导出设置]]`、`[[https://orgmode.org][Org 官网]]`。
   - 所有 Emacs 命令、函数名、变量名、包名、键盘快捷键、Org 关键字（如 `~org-agenda~`、`=TODO=`、`=SCHEDULED=`、`=#+TITLE:=`）保持英文代码原样。

3. **行内标记与中文排版间距（极重要！）**：
   - 本项目的 Emacs 编译脚本已扩展支持**中文全角标点**（`、。，：；！？（）【】《》「」『』“”‘’—`）紧邻 `~code~`、`=verbatim=`、`*bold*`、`/italic/`，但**刻意不匹配中文汉字**以免误伤路径 `/` 或下划线 `_`。
   - 因此，当 `~...~`、`=...=`、`*...*`、`/.../`、`+...+`、`_..._` 出现在**中文汉字**前后时，**必须在标记符号外侧加一个半角空格**！
     - 正确：`在 ~org-mode~ 中使用 =.org= 文件`、`按 {{{kbd(C-c C-c)}}} 键`、`（参见 ~org-agenda~）`、`使用 ~foo~、~bar~。`
     - 错误：`在~org-mode~中使用=.org=文件`（会导致 Emacs `ox-texinfo` 无法解析 `~` 和 `=`，把原始波浪号和等号泄露到网页里！）
   - 注意：`*bold*` 和 `/italic/` 内部首尾也不能有空格（如 `*粗体*` 对，`* 粗体 *` 错）。
   - 保持适当行宽换行或单行段落均可，避免在翻译时把原本紧接标点的强调标记弄断。

4. **特殊法律声明章节**：
   - `* GNU Free Documentation License`：标题译为 `* GNU 自由文档许可证`，`:DESCRIPTION:` 译为 `本文档的许可协议。`，保留 `:APPENDIX: t` 与 `:ALT_TITLE: GNU Free Documentation License`，在 `#+include: fdl.org` 前可加一句中文提示，并保留 `#+include: fdl.org` 原样。
   - `* Copying`：首句译为 `本手册适用于 Org {{{version}}} 版本。`，保留 FSF 版权行与英文 GFDL 授权声明块（`#+begin_quote`..`#+end_quote`）原文，以符合 FSF 文档许可要求。
