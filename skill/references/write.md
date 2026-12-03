# KB 新建与结构操作

从这个技能执行命令时，把下面的 `kb ...` 命令字符串整体传给 `./scripts/kb_execute.py`，例如：`./scripts/kb_execute.py "kb write --name repo/path.md --content '<h1>Title</h1>'"`。如果正文 HTML 很长或包含复杂转义，优先把完整命令写入本地 UTF-8 文本文件，再通过 `--command-file` 发送。

当你需要新建文档、新建目录、移动内容、删除内容或发布内容时，读这个文件。

## 工作流

1. 先确认仓库、路径和目标对象。
2. 涉及已有文档时，先读当前内容再决定操作。
3. 选择能满足需求的最小变更。
4. 删除、移动、发布都按“用户明确要求才执行”处理。

## 共享规则

- `kb write` 只负责新建，不负责覆盖，创建后会提交发布；正文和搜索索引可能异步就绪。`kb edit` 同样自动提交发布，不需要再调用 `publish`。
- 通过 `kb write` 写入的正文必须是 HTML。
- 用户要求 `.pdf`、`.xlsx`、`.docx` 等不可直接编辑格式时，先读取原内容作参考，再创建语义等价的 `.md`，正文用 HTML 表达；只有工具明确支持原格式编辑时，才直接改原文件。
- 如果目标可能已存在，先用读取类命令确认。
- 如果目标不唯一，不要猜，先确认。

## 命令卡片

### `kb write`

应用启用强制会话目录策略时，新文档会写入当前会话目录的直接子级。后续读取或分享使用响应中的实际路径或 code。若返回 `missing_thread_context`，检查 HTTP 会话头的透传；若返回 `workspace_folder_unresolved`，检查会话与目录的映射。

- 常用写法：
  - `kb write --name <repo/path.md> --content '<html...>'`
  - `kb write --repo-code <code> --path <path.md> --content '<html...>'`
- 使用要求：
  - 只在确认目标文档不存在时使用。
  - 直接写 HTML，不要先写 Markdown 再转换。
  - 表格类内容使用 HTML 表格标签。
  - `--status` 已移除，`draft` 和显式 `publish` 值都会被拒绝；不支持只保存草稿。
  - 父目录可自动补建，空库也可嵌套写入。以后续读取所用的返回 code、实际路径为准；应用会话策略可能重定向目标，必须保留 `msg`。
- 示例：

```text
kb write --name team-workspace/reports/q1-summary.md --content '<h1>Q1 Summary</h1><table><thead><tr><th>Region</th><th>Amount</th></tr></thead><tbody><tr><td>CN</td><td>120</td></tr></tbody></table>'
```

### `kb mkdir`

用于按需创建目录。

- 常用写法：
  - `kb mkdir <repo/dir/>`
  - `kb mkdir --repo-code <code> --path <dir/>`
- 常用参数：
  - `-p` / `--parents true|false`：默认 true，自动补建父目录；显式 false 时父目录必须已存在，否则失败且不补建。
  - `--exist-ok true|false`：默认 true。
- 示例：

```text
kb mkdir --repo-code TEAM_DOCS --path reports/2026/ --parents
```
### kb cp

用于复制知识库对象到目标位置。只有用户明确要求“复制/拷贝”时才使用。

- 常用写法：
    - `kb cp --from <repo/src.md> --to <repo/dst.md>`
    - `kb cp --doc-code <DOC_CODE> --to <repo/dst.md>`
    - `kb cp --from <repo/src_dir/> --to <repo/dst_dir/> --recursive true`
- 常用参数：
    - `--from <repo/path>`：按知识库路径指定复制源
    - `--doc-code <DOC_CODE>`：按元素编码指定复制源
    - `--to <repo/path>`：目标路径，必填
    - `--recursive true|false`：复制目录时是否连同子内容一起复制；默认 false
- 行为语义：
    - 复制不会删除或移动源对象。
    - 目标路径中的父目录不存在时，会自动补建目录。
    - 复制普通对象成功后，目标对象通常会生成新的 code。
    - 返回结果里的 type 目前是 element 或 directory。
- 限制与冲突策略：
    - 必须二选一提供 `--from` 或 `--doc-code`，不能同时传，也不能都不传。
    - 目录复制建议显式传 --recursive true。

示例：

```text
kb cp --doc-code DOC_12345 --to team-workspace/reports/q1-summary-copy.md

kb cp --from team-workspace/project-a/ --to archive/project-a/ --recursive true

```

### `kb mv`

用于移动或重命名文档、目录。只有用户明确要求时才使用。

- 常用写法：
  - `kb mv --from <src> --to <dst>`
  - `kb mv --doc-code <code> --to <dst>`
- 使用要求：
  - 执行前确认源和目标。
  - 不要把 `mv` 当成“修改内容”的替代品。
  - 不允许把目录移入自身或后代。跨库移动复用知识库的权限、密级、准入及索引迁移能力，可能因目标规则拒绝；成功不保证索引立刻可检索。
  - 返回 `partial: true` 时并非全部完成：检查 `moved`、`movedCodes`、`skippedCount`、`retainedRootCodes`、`newPath` 与 `requestedPath`，保留 `msg`。`createdDirectories` 表示补建的目录。
  - 失败也可能留下已建目录或已完成的变更。读取 `errorDetails` 中的实际状态并查询源/目标，再报告和决定后续操作，不要盲目重试整条移动。
- 示例：

```text
kb mv --doc-code DOC_12345 --to team-workspace/archive/q1-summary.md
```

### `kb rm`

用于删除文档或空目录。只有用户明确要求时才使用。

- 常用写法：
  - `kb rm <repo/path.md>`
  - `kb rm --doc-code <code>`
- 使用要求：
  - 删除是高风险操作，必须确认目标无误。
  - 不要把“清理一下”“整理一下”自动理解成删除。
- 示例：

```text
kb rm --doc-code DOC_12345
```

### `kb publish`

用于发布文档，使内容生效。只有用户明确要求发布时才使用。

- 常用写法：
  - `kb publish --doc-code <code>`
  - `kb publish --name <repo/path.md>`
- 使用要求：
  - 不要额外重复发布已经由 `write` / `edit` 提交的内容；这两个命令并非草稿操作。
  - 如果前面的写入或修改失败，先重新确认状态，再决定是否发布。
- 示例：

```text
kb publish --doc-code DOC_12345
```

## 不在本文件覆盖的内容

- 查找仓库和读取文档
- 精确文本替换

读取类操作看 [read.md](./read.md)，精确修改看 [update.md](./update.md)。
