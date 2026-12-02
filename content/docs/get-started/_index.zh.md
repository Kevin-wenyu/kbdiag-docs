---
title: "第一次检查"
description: "构建、连接、巡检，并沿规范命令深钻。"
weight: 30
---

## 1. 准备与安装 {#install}

准备 KES V8R6 或 V9 实例。使用源码 go.mod 要求的 Go 版本构建，将静态二进制复制到数据库主机。ARM 主机改用 GOARCH=arm64。

```bash
git clone https://github.com/Kevin-wenyu/kbdiag.git
cd kbdiag
GOOS=linux GOARCH=amd64 CGO_ENABLED=0 go build -trimpath -o kbdiag ./cmd/kbdiag
scp kbdiag kingbase@db-host:~/kbdiag
```
在主机使用获准的 OS 账号，运行 `chmod +x ~/kbdiag`，再用 `~/kbdiag --version` 确认安装版本。

## 2. 连接 {#connection}

默认参数为 `--host /tmp`、`-p 54321`、`-d test`、`-U system`，socket 为 `/tmp/.s.KINGBASE.54321`。TCP 使用 `--host <hostname>`。密码来自 PGPASSWORD 或 ~/.pgpass，不要写进示例和共享输出。`--timeout` 限制单次查询，`--total-timeout` 限制包含连接在内的整个执行。

使用已获准的监控账号。`sys_monitor` 能解除普通账号不可见的字段；权限不足会明确报告，不会默认为空。TCP 连接不能提供数据库主机本地文件系统测量。

## 3. 执行 {#run-check}

```bash
~/kbdiag status
~/kbdiag check --html ./patrol.html
echo $?
~/kbdiag session
~/kbdiag lock --tree
~/kbdiag sql top
```
HTML 报告复用同一次采集事实，默认不含原始 SQL，以 0600 权限原子写入，分享前请审阅。报告以简化的命令/结论首行或 `[OVERVIEW]` 开始，随后是证据与 `[NEXT]`；具体布局随命令而异。输出指南提供明确标注的结构示意与保留的真实采集。

## 4. 读退出码 {#exit-codes}

| 代码 | 含义 |
|---|---|
| 0 | 已采集作用域内 OK |
| 1 | WARN：需要核查 finding |
| 2 | FAIL：可见证据中的紧急问题 |
| 3 | UNKNOWN：必要证据缺失或遮蔽 |
| 64 | 命令或参数错误 |
| 69 | 无法连接 |

执行后立即读取 `$?`。WARN/FAIL 可与覆盖缺口并存，二者都要看；退出码为 1 或 2 时，作用域与权限缺口仍然有效。

## 5. 深钻 {#next-check}

阻塞链用 `lock --tree`，再查 `session <pid>`；等待分布用 `session waits`；累计负载用 `sql top`，再查 `sql show --id=<int64>`。`object table [name]`、`vacuum`、`freeze` 检查选定数据库，其他库用 `-d` 切换。

[读懂输出]({{< relref "/docs/get-started/reading-results" >}}) · [全部 17 张实战卡]({{< relref "/docs/reference" >}})
