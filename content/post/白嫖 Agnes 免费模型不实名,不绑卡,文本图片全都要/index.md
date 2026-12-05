---
title: 白嫖 Agnes 免费模型:不实名,不绑卡,文本图片全都要
date: 2026-12-05
draft: false
tags:
    - 折腾
    - 白嫖
    - 大模型
    - agent
image: https://image.tinkerlog.dpdns.org/2026/12/2026-12-05-1740-cover.jpg
---

## 写在前面(人话:叠甲)

上一篇 openclaw 折腾记的结尾，我写的是"跟智谱的并发 1 和解"。那会儿试了一圈：硅基流动要实名、Groq 地区封锁、本地 4B 做不了 Agent，最后老老实实回到免费档排队列。

后来冲浪看到 Agnes，说是文本、图片、视频的 API 全免费。第一反应是又来一个——但这次不太一样：不要实名，不要信用卡，几个模型真的能免费用。用了两周，144M token，账单 0 元。

不过"全免费"这句话只说对了一半。三种模型的免费程度并不一样，这篇把坑先说清楚，再讲怎么接。

## 一、先拿到 Key

打开 [platform.agnes-ai.com](https://platform.agnes-ai.com)，支持 Google、GitHub 或邮箱注册，不要手机号，不要卡。登录后左侧「设置 → API 密钥」，创建一个，复制保存——Key 只完整显示一次。

这里有个坑：Agnes 有国际站和国内站两套。

| | 国际站 | 国内站 |
| --- | --- | --- |
| 注册 | platform.agnes-ai.com | platform.agnes-ai.cn |
| Base URL | `https://apihub.agnes-ai.com/v1` | `https://apihub.agnes-ai.cn/v1` |

两边的账号和 Key **不互通**。别拿国际站的 Key 去 `.cn` 的地址上试，报 401 的时候都不知道哪儿错了。我在国际站注册，就一直用国际站的地址；国内慢的话再单独注册一个 `.cn` 的号，重新创建 Key。

## 二、文本模型：真正省心的那个

接口完全兼容 OpenAI 的 Chat Completions，改两行就能跑：

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://apihub.agnes-ai.com/v1",
    api_key="你的APIKey",
)

resp = client.chat.completions.create(
    model="agnes-3.0-flash",
    messages=[{"role": "user", "content": "用三句话解释什么是 API"}],
)
print(resp.choices[0].message.content)
```

几个细节：

- `base_url` 结尾**不要带斜杠**。我之前的 Waline `serverURL` 就栽在结尾斜杠上，请求路径拼出双斜杠，某些 CDN 会把路径吃掉。这里同理。
- 模型名全小写。`agnes-3.0-flash` 是最新那个轻量快速的，也有 `agnes-2.5-flash`、`agnes-2.5-pro-alpha`，以控制台的模型列表为准。
- 上下文 1M，做长文档和 Agent 任务够用。流式输出照旧加 `stream=True`。

除了 OpenAI 格式，它还原生支持 Anthropic 那套：`/v1/messages` 端点，认证头是 `x-api-key`。也就是说 Claude Code 这类客户端也能直接改 base_url 接进来。

## 三、图片：顺手就能白嫖

同一个 Key，模型换成 `agnes-image-2.5-flash` 就能生成图片，文生图、图生图、局部编辑都支持。图片模型这批也是免费档，不用另外申请。

我后台的用量页里，"总图片张数"一直是 0——不是不能画，是我还没找到非画不可的场景。博客封面现在用脚本本地生成，比 AI 画的更可控。

## 四、视频：免费，但要看清是哪两个字

视频这块最容易被标题党带偏。官方文档里有两个模型：

| 模型 | 价格 |
| --- | --- |
| `agnes-video-2.5` | 720P $0.025/秒，收费 |
| `agnes-video-2.5-flash` | 刊例价 $0.025/秒，**天使用户体验价 $0/秒** |

免费的是 Flash 版。但官方措辞是"体验价"，不是永久免费——有第三方直接点破，Agnes 并没有发布永久免费保证，现在是把刊例价打折到 0 的促销，随时可能恢复。所以别拿它当长期依赖，趁免费多玩玩是真的。

视频接口也不是 Chat Completions，是 OpenAI Videos 兼容的异步接口：

```python
import time
import httpx

BASE = "https://apihub.agnes-ai.com/v1"
HEADERS = {"Authorization": "Bearer 你的APIKey"}

with httpx.Client(timeout=60) as c:
    task = c.post(BASE + "/videos", headers=HEADERS, json={
        "model": "agnes-video-2.5-flash",
        "prompt": "雨后的城市街道，霓虹灯倒映在地面，一辆银色跑车缓慢驶过，电影级运镜",
        "mode": "text",
        "seconds": "5",
        "size": "720P",
        "aspect_ratio": "16:9",
    }).json()

    video_id = task["video_id"]

    while True:
        r = c.get(
            "https://apihub.agnes-ai.com/agnesapi",
            params={"video_id": video_id, "model_name": "agnes-video-2.5-flash"},
            headers=HEADERS,
        ).json()
        if r["status"] == "completed":
            print(r["url"])
            break
        if r["status"] == "failed":
            print(r["error"])
            break
        time.sleep(2)
```

Flash 版固定 720P、4~12 秒，`size` 只能写字符串 `"720P"`，写成别的直接 400。返回里有 `internal_status` 和 `internal_progress` 两个字段，看名字像那么回事，其实是内部字段，永远可能是 pending 和 0——认准 `status` 和 `progress` 就行，这个坑不写清楚能让人白等半天。

排队时间看运气，免费档人多的时候慢，别以为卡死了，继续轮询。

## 五、几种"免费"不一样

用下来最大的感受是，别看到一个"免费"就当成同一回事：

- **文本、图片**：自研模型，宣称无限期免费，拿来做长期项目心里有底；
- **视频 Flash**：限时体验价，现在 $0/秒，哪天恢复刊例价完全合理；
- **免费档都有速率限制**：比如视频 Flash 免费档只有 2 RPM，批量跑要自己控速。

这跟我之前换域名、搬图床的感受是一样的——免费的东西不欠你什么，看清规则再用，就不容易被背刺。

## 最后

如果你是学生，或者只是想验证一个想法、又不想 monthly 账单吓自己一跳，Agnes 这套挺合适：一个 Key 打通文本、图片、视频，OpenAI 兼容等于零迁移成本。

但也别把"免费"当永久承诺。把文本当主力，图片当顺手，视频当福利——这个心态用起来最舒服。(太棒了,又水了一篇🥳

## 参考

- [Agnes AI 官方文档](https://www.agnes-ai.com/doc/overview)
- [Agnes Video 2.5 Flash 文档](https://www.agnes-ai.com/doc/agnes-video-25-flash)