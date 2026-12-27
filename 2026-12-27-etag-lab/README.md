# ETag Lab · 模型目录的条件请求

一个客户端反复查询虚构模型的输出上限。首次请求拿到 JSON 和 ETag。再次请求时，客户端用 If-None-Match 带回标签。若内容没变，服务端返回 304，客户端继续使用自己的副本。更新上限后，旧标签失效。

## 运行

在本目录执行以下命令。仅用 Python 3.11+ 标准库，在 Python 3.12.16 上验证。无需模型、密钥或外部服务。

```sh
python etag_lab.py
python -m unittest -v
```

默认入口在本机随机端口启动临时 HTTP 服务，完成三次 GET 后关闭。实测结果如下。

| 场景 | HTTP 状态 | 响应体字节 | 客户端读到的 max_output |
| --- | ---: | ---: | ---: |
| 首次读取 | 200 | 43 | 512 |
| 带标签复查 | 304 | 0 | 512 |
| 内容已更新 | 200 | 44 | 1024 |

也可以运行 `python etag_lab.py --serve 0`，复制打印的本机地址，用浏览器开发者工具查看响应头。此模式固定提供 512 的版本，按 Ctrl+C 退出。要明确控制条件请求，可将下面的 URL 换成打印的地址，将 TAG 换成首次响应的标签值（不含双引号）。

```sh
curl -i URL
curl -i -H 'If-None-Match: "TAG"' URL
```

## 面试追问

**1. 为什么 304 没有正文，客户端仍能显示 512？**

客户端保留了上一次 200 的 JSON。304 确认缓存副本仍可使用。没有本地副本时应重新发起无条件请求。这里的 private 限制共享缓存，no-cache 要求每次复用前验证。

**2. 为什么弱标签也能命中？**

GET 和 HEAD 的 If-None-Match 使用弱比较。只要引号内的标签相同，W/ 前缀不会阻止命中。列表中的任一匹配即可，星号匹配存在的资源。标签自身可能带逗号，不能直接按逗号切割。

**3. 能否靠 304 降低数据库负载？**

本例对序列化后的字节计算 SHA-256，复查仍要取得内容。若生成数据很贵，可在写入时维护能反映完整响应变化的版本号，并考虑语言、内容编码和访问权限等维度。

## 适用范围与来源

7 项测试覆盖首次读取、弱标签与列表、错误和过期标签、内容变化、HEAD、缺失资源及命令行演示。仅测本机 HTTP 的响应体，不计请求头、响应头、连接或 TLS 成本。未测试代理、浏览器缓存策略、并发或真实推理服务。仅实现 GET 和 HEAD 的条件读取子集，无法解析的标签按未命中处理。

灵感来自 [Pallets Werkzeug](https://github.com/pallets/werkzeug/tree/48d43973bb934b4dd918a071f88c59deea84fdf0) 的 [HTTP 实体标签处理](https://github.com/pallets/werkzeug/blob/48d43973bb934b4dd918a071f88c59deea84fdf0/src/werkzeug/http.py)。参见[上游 BSD-3-Clause 许可证](https://github.com/pallets/werkzeug/blob/48d43973bb934b4dd918a071f88c59deea84fdf0/LICENSE.txt)和 [RFC 9110 §13.1.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.2)。AI 辅助独立实现及测试，未复制上游代码或素材。
