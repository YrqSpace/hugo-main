# Tinker Log

> 一个用 Hugo 搭建、由 GitHub Actions 全自动构建发布的个人博客，
> 附带一页实时服务状态看板——不依赖后端，也不需要服务器。

[![Build and Deploy](https://github.com/YrqSpace/hugo-main/actions/workflows/deploy.yml/badge.svg)](https://github.com/YrqSpace/hugo-main/actions/workflows/deploy.yml)
[![Hugo](https://img.shields.io/badge/Hugo-0.131.0-extended-blue)](https://gohugo.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

博客地址：https://tinky.eu.cc

---

## 这是一个什么仓库

这是博客的**源码仓库**。它本身不直接提供网页访问——每次代码更新后，
GitHub Actions 会把 Hugo 构建出的静态文件推送到另一个仓库
`YrqSpace/YrqSpace.github.io`，由 GitHub Pages 对外提供服务。

之所以拆成两个仓库，是为了让"源码"和"发布产物"彻底分开：源码这边可以随意
提交、改写、回退，发布仓库永远只保留构建好的干净站点，不掺杂 Hugo 模板、
脚本和配置文件。

这个仓库里除了常规的博客内容，还有两样稍微特别的东西：

- 一个 `/status/` 服务状态页，能实时显示各服务是否正常运行，并画出 90 天可用格子；
- 一套自动采样机制，用定时任务把每天的服务状态写回仓库，日积月累形成真实历史。

##  charakter 特性一览

- **全自动发布**：push 到 `main` 或 `master` 即触发构建，无需手动上传
- **搜索索引**：构建后用 Pagefind 生成本地搜索，不依赖第三方搜索服务
- **状态看板**：当前状态从公开接口实时读取，历史格子由仓库内 JSON 驱动
- **一键反馈**：状态页上的按钮直接打开 new issue，自动填写复现时间与浏览器信息
- **零后端**：整站是纯静态文件，唯一的"动态"部分来自浏览器读取 JSON
- **部署可观测**：每一步都写进 Actions 日志，构建失败会停在校验环节

## 快速开始

### 环境要求

- Hugo **extended** 0.131.0（普通版不行，Stack 主题需要 SCSS 编译）
- Git
- Go 和 Node.js（仅构建搜索索引时需要；本地预览文章可跳过）

### 克隆与预览

克隆时必须带上子模块，否则主题目录是空的：

```bash
git clone --recurse-submodules https://github.com/YrqSpace/hugo-main.git
cd hugo-main
hugo server -D
```

然后打开 http://localhost:1313/ 。`-D` 参数会把草稿也一起渲染出来，
方便在文章还没写完时预览。

如果克隆时忘了加 `--recurse-submodules`，补一条命令也能救回来：

```bash
git submodule update --init --recursive
```

### Windows 批处理脚本

仓库根目录放了两个 `.bat` 脚本，双击即可运行：

- `上传.bat`：把本地改动推到 GitHub，触发自动部署
- `本地预览搜索.bat`：本地构建并生成 Pagefind 搜索索引，用于验证搜索功能

### 重要习惯：先 pull，再改

**每次本地动手之前，先运行 `git pull`。**

原因在"部署机制"那一节会详说：定时任务会以一个机器人的身份往 `main`
分支写状态记录，你的本地副本如果不及时同步，push 时就会收到
`Updates were rejected because the remote contains work that you do not have locally`。
遇到这个报错不用慌，执行 `git pull --rebase` 再 `git push` 即可。

## 项目结构

```text
hugo-main/
├── content/
│   ├── post/                        # 文章
│   └── status.md                    # 服务状态页（/widget 组合）
├── layouts/
│   └── shortcodes/
│       ├── status.html              # 状态卡片：当前状态 + 90 天格子
│       └── feedback.html            # 反馈卡片：跳转新建 Issue
├── static/
│   ├── uptime-history.json          # 状态历史，由 Actions 每日写入
│   └── CNAME                        # 自定义域名
├── data/
│   └── icons.yaml                   # 侧边栏图标定义（含自定义图标）
├── assets/                          # 图片与样式覆盖
├── themes/
│   └── hugo-theme-stack/            # 主题，以 submodule 引入
├── .github/
│   └── workflows/
│       └── deploy.yml               # 构建、部署、状态记录
├── hugo.yaml                        # 站点配置
├── pagefind.yml                     # 搜索索引配置
├── record_uptime.py                 # 状态采样脚本
├── 上传.bat                         # Windows：推送改动
└── 本地预览搜索.bat                  # Windows：本地构建 + 搜索
```

## 部署机制

整条链路可以用一张图看清：

```mermaid
flowchart LR
    A[源码仓库 hugo-main] -->|push / 定时 / 手动| B[GitHub Actions]
    B --> C[record_uptime.py<br/>采样写入 JSON]
    C --> D[hugo --gc<br/>构建静态站点]
    D --> E[Pagefind<br/>生成搜索索引]
    E --> F[校验产物]
    F --> G[推送到发布仓库<br/>YrqSpace.github.io]
    G --> H[GitHub Pages<br/>对外提供服务]
    H --> I[IndexNow<br/>提交 sitemap]
```

### 触发方式

workflow 有三种触发方式：

1. **push** 到 `main` 或 `master` 分支
2. **schedule** 定时任务，每天 UTC 4:00 和 16:00（北京时间 12:00 和 00:00）
3. **workflow_dispatch** 手动触发，在 Actions 页面点 Run workflow 即可

定时任务的意义不只是"定期发布"，更主要是定期记录服务状态——它会在构建之前
先跑一遍采样脚本。

### 一次运行的六个阶段

1. **采样**：请求状态页公开接口，把当天各服务的状态写入
   `static/uptime-history.json`。同一天采样两次，只要有一次异常，当天就记为异常。
2. **提交**：以 `github-actions[bot]` 身份把 JSON 的变更提交回 `main` 分支。
3. **构建**：`hugo --gc` 生成 `public/` 目录。
4. **搜索索引**：Pagefind 扫描 `public/`，输出 `public/pagefind/`。
5. **校验**：确认 `index.html`、`pagefind.js`、`CNAME` 都存在，创建 `.nojekyll`，
   缺任何一项就直接失败，不会推一个坏掉的站点上去。
6. **发布与通知**：通过 deploy key 推送到发布仓库的 `master`，等待 60 秒让
   Pages 生效，再向 IndexNow 提交 sitemap。

校验那一步是刻意加的——静态站构建失败时经常只是静默地产出空目录，
与其等访问者发现白屏，不如在 CI 阶段就拦住。

### 关于并发

部署流程设置了 `concurrency.group: pages-deploy` 且 `cancel-in-progress: true`。
如果短时间内连续 push 多次（比如先推状态记录、又推文章），前一个还没跑完的
构建会被自动取消，避免两个流程同时往发布仓库写造成冲突。

## 服务状态页

`/status/` 这一页由两个 shortcode 拼成：`{{< status >}}` 是状态卡片，
`{{< feedback >}}` 是反馈入口。

### 数据来源

页面打开时会并行请求三个地址：

- 状态页的 `components.json`：读取每个服务的当前状态
- 状态页的 `summary.json`：读取整体状态
- 本站的 `/uptime-history.json`：读取历史记录

前两个是 Instatus 提供的公开端点，无需 key、无需登录；第三个是本站静态文件，
由 Actions 每天写入。三者都在浏览器里读取，没有任何后端参与。

### 反馈入口

状态页底部的"一键提交反馈"链接指向本仓库的 new issue 页面，并在 URL 里带上
预填内容：标题是站名，正文包含问题描述、复现步骤两段空白模板，以及自动生成的
复现时间（UTC+8）、当前页面地址、浏览器 UA 和屏幕分辨率。

访客需要登录 GitHub 才能提交，这是用 GitHub Issues 当反馈系统的固有门槛。
仓库里还配置了一个 Issue 模板，供别人从 GitHub 页面手动新建反馈时套用。

## 配置与密钥

需要在仓库 Settings → Secrets and variables → Actions 中配置：

| 名称 | 用途 | 是否必需 |
| --- | --- | --- |
| `PAGES_DEPLOY_KEY` | 发布仓库的 deploy key 私钥，需勾选 Allow write access | 必需 |
| `INDEXNOW_KEY` | IndexNow 提交用的 key | 可选，未配置时用仓库内公开文件 |

deploy key 的作用域只有 `YrqSpace/YrqSpace.github.io` 这一个仓库，
即使泄露也影响不到源码仓库。README 和源码里都不应出现任何密钥的实际内容。

## 常见问题

**为什么本地预览正常，push 后页面没变化？**
先看 Actions 是否跑完；再看是不是浏览器缓存，Ctrl+F5 强制刷新。
`uptime-history.json` 带 `no-store` 读取，其他静态文件仍可能被缓存。

**为什么 push 被拒绝，提示 fetch first？**
定时任务往 main 推了新提交，本地落后了。执行 `git pull --rebase` 后重新 push。

**为什么主题目录是空的？**
克隆时没带子模块。执行 `git submodule update --init --recursive`。

**为什么有的格子是灰的？**
那天还没有采样记录。历史从功能上线之日起积累，无法补录。

**本地构建报错说找不到图标？**
Stack 主题的菜单图标名必须在 `data/icons.yaml` 中存在。
自定义图标要复制一份完整的 icons.yaml 到项目根目录再追加，不要只写两条。

## 写在最后

这个博客从 Hugo 配置到部署脚本都是自己一点点搭起来的：
静态文件解决托管，Actions 解决发布，公开接口加定时采样解决状态展示，
Issues 解决反馈。没有数据库，没有服务器，每月成本为零。

如果你在某个地方卡住了，先翻翻上面的 FAQ——大概率是踩过一遍的坑。

## 许可证

本项目采用 MIT 许可证，详见 [LICENSE](LICENSE)。
博客文章内容另有署名约定，转载请注明出处。
