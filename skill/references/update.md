# 修改已有文档

先用 `kb cat --code <DOC_CODE> --for-edit` 读取最新可编辑原文（用于修改前确认：优先返回编辑态和原始 HTML，也可能返回已发布版本/Markdown，但逻辑上都是最新的），从返回的正文中选取唯一的连续文本。用 `--code` 或 `--name <repo/path>` 指定一个目标。

```bash
./scripts/kb_execute.py "kb edit --code 2031630406710923264 --old-string '<h2>草稿</h2>' --new-string '<h2>定稿</h2>'"
```

默认只替换唯一匹配。遇到 `string_not_found` 时重新读取正文并核对文本与空白。遇到 `string_not_unique` 时扩大原片段以定位目标。仅在需要替换所有匹配时追加 `--replace-all true`。原片段必须非空，新旧内容必须不同。纯空白（空格、换行）是合法原片段；新内容可以是空串，用于删除。保留原文的 CRLF 和空白，避免手动归一化后失配。

参数值以 `-` 开头时使用等号绑定，例如：

```text
kb edit --code DOC_12345 --old-string=0 --new-string=-1
kb edit --code DOC_12345 --old-string="  " --new-string=" "
kb edit --code DOC_12345 --old-string="待删除片段" --new-string=""
```

编辑会提交发布，不是只保存草稿；正文与索引可能异步就绪。目前没有自动合并并发编辑的保证，对同一文档按顺序读取、编辑和核对，不要并行提交多个替换。

多行内容可将完整命令保存为 UTF-8 文件，通过 `--command-file` 提交。检查执行结果，再用 `kb cat` 核对改动。如果刚编辑完仍读到旧内容或提示处理中，等待约 10 秒后复读；先检查编辑结果中的 `replacement_count`，避免重复提交。创建文档见 [write.md](./write.md)。
