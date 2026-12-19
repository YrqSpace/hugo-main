---
title: 用cloudflare搭建邮件反馈系统
date: 2026-12-19
tags:
    - Cloudflare
    - 自建博客
    - 邮件反馈
    - Hugo
    - 免费
    - 零服务器
    - 教程
image: https://image.tinkerlog.dpdns.org/2026/12/2026-12-19-1652-cover.jpg
---

> 做这个呢主要是因为博客没有反馈的一个地方，然后就做了一个[反馈页](https://tink.kz.ci/%E8%81%94%E7%B3%BB%E6%88%91/)

### 这个时候可能就有人要问:

* 为啥不直接贴一个邮件链接到博客，非要整一个这样的反馈页呢？

咱就是折腾主义好吧，开干！

## 先捋一下原理

就是一条链：

```
联系页表单 → 这个 Worker → Cloudflare Send Email → 你的邮箱
```

你填的称呼、邮箱、内容，被 Worker 接住，包装成一封邮件，丢给 Cloudflare 的 **Send Email** 服务，发到 `help@tkbox.eu.cc`，再由 **Email Routing** 转发到你真实的收件箱。全程都在 Cloudflare 上跑，**不碰服务器**，不自己搭 SMTP，注册个域名就能玩。

为啥要 Email Routing？因为 Send Email 得有个"发件域名"——我用 `tkbox.eu.cc` 开了 Email Routing，`help@` 这个地址就当收件口，转发目标填你真实邮箱。这样发件、收件都在同一个 Cloudflare 账号里搞定，不用碰任何服务器。


## 前置条件（就两条）

1. 你的域名在 Cloudflare 上开启了 **Email Routing(电子邮件路由)**，`help@` 转发到你真实邮箱
2. Worker 跟域名在**同一个 Cloudflare 账号**（Send Email 要求发件域名和 Worker 同账号）

这两条搞定就能开工。

## 部署：网页粘贴版（最省事，不用装任何东西）

1. 打开 [dash.cloudflare.com](https://dash.cloudflare.com) → **Workers & Pages** → **Create** → 起名 `tink-mail` → Deploy
2. 点 **Edit code**，把 `worker.js` 整个粘进去 → Deploy
3. **Settings → Bindings → Add → Send Email**：
   - Variable name：`SEND_EMAIL`
   - Destination：`help@tkbox.eu.cc`
4. 记下 Worker 地址，也可绑定自己的域名

worker.js：
```js
// 依赖：给 Worker 绑一个 Send Email 绑定（变量名 SEND_EMAIL，目标是你自己的域名邮箱）
// 收件箱由 Cloudflare Email Routing 转发到你的真实邮箱
// 注意：发件域名 tkbox.eu.cc 必须与 Worker 同账号且开启 Email Routing

import { EmailMessage } from "cloudflare:email";

const ALLOWED_ORIGINS = [
  "https://tink.kz.ci",          // 主站（Cloudflare Pages）
  "https://yrqspace.github.io", // 备用站（GitHub Pages）
  "http://localhost:1313",      // 本地 hugo server 调试
];

const FROM = "noreply@tkbox.eu.cc";
const TO = "help@tkbox.eu.cc";

// ---- 工具 ----
function utf8b64(s) {
  const bytes = new TextEncoder().encode(s);
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) {
    bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  }
  return btoa(bin);
}

// 手搓 RFC 5322 MIME（纯文本），免掉 mimetext 依赖——Dashboard 里直接粘贴也能跑
function makeMime(from, to, subject, text, replyTo) {
  const lines = [
    "From: " + from,
    "To: " + to,
    "Subject: =?UTF-8?B?" + utf8b64(subject) + "?=",
    "MIME-Version: 1.0",
    "Content-Type: text/plain; charset=UTF-8",
    "Content-Transfer-Encoding: base64",
  ];
  if (replyTo) lines.push("Reply-To: " + replyTo);
  lines.push("");
  lines.push(utf8b64(text).replace(/(.{76})/g, "$1\r\n"));
  return lines.join("\r\n");
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const allowed = origin === "" || ALLOWED_ORIGINS.includes(origin);
    const base = {
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Vary": "Origin",
      ...(allowed && origin ? { "Access-Control-Allow-Origin": origin } : {}),
    };
    const json = (obj, status = 200) =>
      new Response(JSON.stringify(obj), {
        status,
        headers: { ...base, "Content-Type": "application/json" },
      });

    // CORS 预检
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: base });
    if (request.method !== "POST") return json({ ok: false, error: "Method not allowed" }, 405);
    if (!allowed) return json({ ok: false, error: "Forbidden" }, 403);

    let d;
    try {
      d = await request.json();
    } catch {
      return json({ ok: false, error: "Bad request" }, 400);
    }

    // 限长 + 去空白
    const name = String(d.name ?? "").trim().slice(0, 100);
    const email = String(d.email ?? "").trim().slice(0, 200);
    const msg = String(d.message ?? "").trim().slice(0, 5000);

    // honeypot：机器人填了隐藏字段 website 就假装成功，不实际发信
    if (String(d.website ?? "") !== "") return json({ ok: true });

    if (!name || !msg) return json({ ok: false, error: "称呼和内容不能为空" }, 400);
    if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      return json({ ok: false, error: "邮箱格式不对" }, 400);
    }

    const subject = "[博客反馈] " + name + "：" + msg.slice(0, 30) + (msg.length > 30 ? "…" : "");
    const text =
      "称呼：" + name + "\n" +
      "邮箱：" + (email || "（没留）") + "\n\n" +
      msg + "\n\n（来自 tink.kz.ci 联系页）";

    const raw = makeMime(FROM, TO, subject, text, email || null);
    try {
      await env.SEND_EMAIL.send(new EmailMessage(FROM, TO, raw));
      return json({ ok: true });
    } catch (e) {
      console.log("SEND_EMAIL error:", e);
      return json({ ok: false, error: "发送失败，请稍后再试", detail: String((e && (e.message || e)) || e) }, 502);
    }
  },
};
```



## Worker 原理

`worker.js` 不到一百行，但有几个点我觉得值得说：

- **CORS 白名单**：`ALLOWED_ORIGINS` 只放行主站、备用站和本地调试，别的来源请求直接 403——防止别人拿你的接口发垃圾信。
- **Honeypot 蜜罐**：表单里埋了个隐藏字段 `website`，正常人不填，机器人一填就"假装成功"返回 `ok: true`，但不实际发信——垃圾机器人直接被骗走，一封不浪费。
- **限长 + 校验**：称呼 100、邮箱 200、内容 5000 字封顶，邮箱格式不对、称呼内容为空直接拒。
- **手搓 MIME**：邮件是纯文本 + base64，手搓的 RFC 5322 格式，**一个依赖都不用**，所以能在 Dashboard 里直接粘贴跑——不用装 mimetext 那些。


## 前端对接

Worker 部署好，把地址填进联系页脚本开头：

worker.js：
```js
var WORKER_URL = "域名(带https://)";
```

注意要带全 `https://` 协议头，不然请求会怪怪的。

我这台绑了自定义域名，实际地址是 `https://email.tink.kz.ci`——你要是也想绑个自己的子域名（比如 `email.你的域名`），在 Cloudflare Worker 添加自定义域就行

## 测试（冒烟）

```bash
curl -X POST 域名(带https://) \
  -H "Content-Type: application/json" \
  -H "Origin: https://tink.kz.ci" \
  -d '{"name":"测试","email":"a@b.com","message":"冒烟测试"}'
```

返回 `{"ok":true}`，你真实邮箱收到一封"冒烟测试"的转发信，就全通了。

## 免费额度

Workers 免费档每天 **10 万请求**，个人博客联系页绰绰有余，一分钱不花。这就是"零服务器"的底气——整个东西都在 Cloudflare 免费档里跑。

## 写完了

从表单到收信，全程 Cloudflare，没租一台服务器，没注册一个第三方服务。你要也想给博客搞个反馈页，照着上面走一遍就行，大概10分钟搞定，没手不行 ( :

