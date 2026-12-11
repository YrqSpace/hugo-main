---
title: 二级侧边栏
date: 2026-12-11 13:16:23
draft: true
tags:
    - Hugo
    - 侧边栏
    - 二级菜单
    - CSS
image: https://image.tinkerlog.dpdns.org/2026/12/2026-12-11-1316-cover.jpg
---

博客左边那条竖排菜单，最近越来越挤。开往、主页、归档、搜索、关于，再加上我后加的友情链接和服务状态，一屏快放不下了。就想做个二级菜单：把「友链」和「状态」收进一个叫「更多」的父项里，点一下，一级整排往左滑走，二级从右边滑进来占住原来的位置。听起来是个小事，结果做了一整个晚上。

## 菜单条目到底从哪来

先搞清楚要改哪。Stack 主题的竖排菜单有两个来源：`hugo.yaml` 里的 `menu.main`，还有每个页面 front matter 里的 `menu` 字段。开往那条本来就在 `hugo.yaml`；友情链接在 `content/page/links/index.md`，状态页在 `content/status.md`，这两页是从自己的 front matter 里冒出来的。Hugo 会把两处的条目合并成同一个菜单，所以不用挪来挪去，在哪配都能进这条列表。

父子关系靠 `identifier` 和 `parent`。父项起个名字，子项用 `parent` 指回去：

```yaml
- identifier: more
  name: 更多
  weight: 5
  params:
    icon: dots
- identifier: status
  parent: more
  name: 服务状态
  url: /status/
  weight: 2
  params:
    icon: graph
```

友链页那边不用写 `url`，在它自己的 front matter 里加 `parent: more` 就够了。

## 图标又双不显示

`graph`、`dots` 这俩名字是我随手编的，Stack 不认。它不是按名字猜图标，而是拿这个名字去 `data/icons.yaml` 里查，查到才输出 SVG，查不到就静默不显示——页面不报错，就是光秃秃没图标，很容易以为自己哪里写错了。

修法是把主题自带的 `themes/hugo-theme-stack/data/icons.yaml` **整个复制**到项目根目录的 `data/icons.yaml`，再在末尾追加。这里有个坑：不能图省事新建一个空文件只写两条，那样会把 home、search 这些自带图标全覆盖掉，侧边栏其他图标会一起消失。我那两个 SVG 是 Tabler 的图标站上找的，`dots` 就是三个点，`graph` 是折线图，都是 `stroke="currentColor"`，这样深色模式下不会看不清。

## 放错地方的白忙活

改了菜单配置，本地构建，菜单没反应。查了半天，发现是文件放错了位置。

我这套是老版 Stack（路径是 `layouts/partials/` 那一套），侧边栏覆盖文件必须放在：

```
layouts/partials/sidebar/left.html
```

我第一次建在了 `layouts/sidebar/left.html`——少了 `partials` 一层。用 `Test-Path` 一查就露馅了：

```
Test-Path layouts\partials\sidebar\left.html
False
```

后来把文件挪过去，`Move-Item` 又报找不到路径，因为我挪的那个源文件其实早就在别的地方了。这种事就是纯浪费时间，记下来：老版 Stack，覆盖文件中间一定有 `partials`。

顺带一个命令坑：在博客目录敲 `hugo` 会报"无法将项识别为 cmdlet"，因为 Windows PowerShell 默认不从当前目录加载程序。得敲 `.\hugo`。

## 动画和字体，返工最狠的一段

菜单结构通了之后，才开始真正的折磨。

我想要的效果是点一次父项，一级向左滑出、二级从右滑入，占同一个位置，再点「返回」滑回去。核心思路是用 CSS 把两层页面叠在同一个格子里，靠 `transform` 平移切换，viewport 的高度自动等于最高那一层，这样两层条目数不一样也不会跳高。道理不难，落到 CSS 上全是细节。

接下来就是一轮一轮的返工。先是字体小到要拿放大镜看，于是调 `font-size`；调完间距又不对，条目挤成一坨；再改，「更多」两个字被挤成竖着换行，成了「更 / 多 / 了」，退回一级项的宽度才正常。友链图标不知道什么时候没了，展开没有过渡动画，看着像页面卡死；补了动画，没展开的时候那块区域又留着一截空白；把空白去掉，展开出来的东西也跟着没了。

有一阵我在控制台里查半天，只看到这样的输出：

```
viewport grid 0 hidden
0 '主页' top 0 h 0
1 '关于' top 0 h 0
```

高度全是 0。后来把祖先链打出来才看清结构：`DIV.ns-root < LI.ns-nav < OL.menu < ASIDE.sidebar left-sidebar sticky < DIV.container main-container flex < BODY`——是父容器把高度卡住了，不是菜单本身的问题。一级菜单的样式没问题，乱的全在二级那几层。

这段来回改了大概十几版，中间好几版越改越乱，按钮东一块西一块。最后定下来的那版把 `.ns-viewport` 设成相对定位自动高度，`.ns-page` 绝对定位叠放，靠 `data-page` 和 `is-current` 控制平移，匿名返回按钮单独放在二级页顶部。改完又专门把字体和间距对着原版菜单校了一遍，才算跟原来的风格对上。

> 我艹，修了半年（终于修好了。

嗯对,就这样

886