# 树洞回声 Java 论坛

`树洞回声` 是一个用原生 Java 实现的小型 Web 论坛。项目不依赖 Spring、Tomcat 或第三方 Web 框架，核心网络服务基于 JDK 自带的 `com.sun.net.httpserver.HttpServer`，适合用于展示 Java 网络编程、多线程处理、会话管理、文件持久化和基础 Web 交互。

## 功能概览

- 访问密钥保护：进入论坛前需要输入访问密钥。
- 用户系统：支持注册、登录、退出，并使用 Cookie 保存登录状态。
- 论坛首页：支持按分类浏览帖子、查看最近回复和主题统计。
- 发帖与评论：支持发布主题、发表评论，标题为必填项。
- 图片功能：支持多图片上传、粘贴图片上传、图片预览、左右切换和点击放大。
- 点赞与拉踩：帖子和评论均支持点赞/拉踩，使用异步请求更新，不刷新页面。
- 数据持久化：用户、帖子、评论、投票数据保存到本地序列化文件。
- 图片归档：上传图片按帖子/评论和日期整理目录，并生成 `metadata.txt` 记录文字信息。

## 技术点

- `HttpServer`：监听 HTTP 请求并分发路由。
- `Executors.newFixedThreadPool(12)`：用线程池并发处理多个用户请求。
- `synchronized`：保护共享数据仓库，避免并发写入冲突。
- `Cookie`：保存访问密钥状态、登录用户和 CSRF token。
- `ObjectInputStream` / `ObjectOutputStream`：实现本地文件持久化。
- `multipart/form-data`：手写解析文件上传请求。
- HTML/CSS/JavaScript：实现论坛页面、多图预览、图片弹窗和异步点赞。

## 运行环境

- JDK 21 或更高版本。
- Linux、WSL、macOS 均可运行。
- Windows 可在 PowerShell/Git Bash/WSL 中运行，推荐使用 WSL。

检查 Java 环境：

```bash
java -version
javac -version
```

## 启动方式

进入项目目录：

```bash
cd java_forum
```

启动服务：

```bash
./run.sh
```

默认访问地址：

```text
http://127.0.0.1:8088/gate
```

默认访问密钥：

```text
localpass123
```

默认管理员账号：

```text
用户名：admin
密码：admin123
```

## 自定义端口和密钥

可以通过环境变量修改端口和访问密钥：

```bash
PORT=8090 ACCESS_KEY=localpass123 ./run.sh
```

## 目录结构

```text
java_forum/
  README.md
  PACKAGE_DESCRIPTION.md
  run.sh
  src/dickforest/
    DickForestServer.java
    ForumStore.java
    Models.java
    Renderer.java
    Web.java
  data/
    forum.ser
  uploads/
    posts/
    comments/
    _incoming/
    _orphaned/
```

主要文件说明：

- `DickForestServer.java`：程序入口、HTTP 路由、登录注册、发帖评论、投票接口。
- `ForumStore.java`：线程安全的数据仓库、序列化保存、图片目录整理。
- `Models.java`：用户、帖子、评论等数据模型。
- `Renderer.java`：HTML 页面渲染、CSS 样式和前端交互脚本。
- `Web.java`：表单解析、Cookie、响应输出、文件上传解析等工具方法。
- `run.sh`：编译并启动 Java 服务。

## 数据和图片

论坛数据保存在：

```text
data/forum.ser
```

图片保存在：

```text
uploads/
```

图片会自动整理为类似结构：

```text
uploads/posts/2026-05-20-post-2/01.png
uploads/posts/2026-05-20-post-2/metadata.txt
uploads/comments/2026-05-20-post-2/comment-1/01.png
uploads/comments/2026-05-20-post-2/comment-1/metadata.txt
```

`metadata.txt` 会记录帖子或评论的作者、时间、标题和正文，便于检查图片和文字内容的对应关系。

## 打包提交建议

建议提交以下内容：

```text
README.md
PACKAGE_DESCRIPTION.md
run.sh
src/
```

如果希望提交演示数据，可以同时保留：

```text
data/
uploads/
```

如果希望老师从空白状态测试，可以删除：

```text
data/forum.ser
uploads/
out/
.sources
```

启动脚本会自动重新编译 `src/`，因此 `out/` 不是必须提交内容。

## 注意事项

- 当前项目用于课程作业和本地演示，不建议直接暴露到公网。
- 访问密钥、账号密码和 Cookie 机制是教学级实现，不等同于生产级安全体系。
- 文件上传已限制为图片类型选择，但仍属于简化实现，公网部署前需要增加文件大小限制、MIME 校验和反恶意上传处理。
