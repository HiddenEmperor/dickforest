# 树洞回声 Java 论坛下载包说明

## 项目名称

树洞回声 Java 论坛

## 项目简介

这是一个基于原生 Java 的小型 Web 论坛项目，用于展示 Java 多线程、网络编程、HTTP 请求处理、Cookie 会话、文件上传和本地持久化等知识点。项目启动后可在浏览器中完成访问密钥验证、注册、登录、发帖、评论、上传图片、点赞和拉踩等操作。

## 运行方式

```bash
cd java_forum
./run.sh
```

浏览器访问：

```text
http://127.0.0.1:8088/gate
```

访问密钥：

```text
localpass123
```

管理员账号：

```text
admin / admin123
```

## 包内文件

- `src/`：Java 源代码。
- `run.sh`：编译和启动脚本。
- `README.md`：完整项目说明。
- `PACKAGE_DESCRIPTION.md`：下载包说明。
- `data/`：论坛序列化数据，可删除后重新生成。
- `uploads/`：上传图片和图片元数据，可删除后重新生成。
- `out/`：编译结果，可删除，运行脚本会重新生成。

## 核心实现点

- 使用 `HttpServer` 实现 HTTP 服务。
- 使用线程池处理并发访问。
- 使用 `synchronized` 保证数据读写安全。
- 使用 Cookie 保存访问和登录状态。
- 使用本地序列化文件保存论坛数据。
- 手写 `multipart/form-data` 解析逻辑实现图片上传。
- 使用 JavaScript 实现多图预览、图片放大和异步点赞。

## 提交建议

如果需要提交最小源码包，保留：

```text
src/
run.sh
README.md
PACKAGE_DESCRIPTION.md
```

如果需要提交带演示数据的完整包，额外保留：

```text
data/
uploads/
```

不必提交：

```text
out/
.sources
```
