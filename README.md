# Dickforest / 树洞回声

这个仓库包含两个论坛实现：

- Python 版论坛：当前服务器运行版本，入口为 `server.py`。
- Java 版论坛：课程作业版本，位于 `java_forum/`，使用原生 Java HTTP 服务、多线程和本地持久化实现。

## Python 版

本地或服务器启动脚本：

```bash
./run.sh
```

服务器上该脚本用于控制 `linyiqi-web.service`：

```bash
./run.sh start
./run.sh stop
./run.sh restart
./run.sh status
./run.sh logs
```

## Java 版

进入 Java 项目：

```bash
cd java_forum
./run.sh
```

默认地址：

```text
http://127.0.0.1:8088/gate
```

默认访问密钥：

```text
localpass123
```

更多说明见 [java_forum/README.md](java_forum/README.md)。

## 不提交的运行数据

以下内容属于本地或服务器运行数据，不应提交到仓库：

- `.local/`
- `tls/`
- `forum.db`
- `uploads/`
- `java_forum/data/`
- `java_forum/uploads/`
- `java_forum/out/`
