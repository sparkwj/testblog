# testblog

一个使用 Python 标准库和 SQLite 实现的轻量 Web 博客，支持写文章、文章列表、详情、编辑和删除。

## 运行

需要 Python 3.10 或更高版本，无需安装第三方依赖。

```bash
python3 -m testblog
```

然后打开 http://127.0.0.1:8000 。

可以指定端口和数据库文件：

```bash
python3 -m testblog --port 8080 --db myblog.db
```

## 测试

```bash
python3 -m unittest discover -s tests -t . -v
```

## 说明

服务默认只绑定 `127.0.0.1`，没有登录系统，请勿暴露到公网。
