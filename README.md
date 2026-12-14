# ComfyUI MOSS Vocab Adapter

> 为 [ComfyUI-Danbooru-Anima-Prompt](https://github.com/Zove-try/ComfyUI-Danbooru-Anima-Prompt) 接管词库后端，解锁 **33.5 万条全量词条 + 中文检索 + CHIP 插入**。
> 全部本地完成，不联网、不调用云端 API。

---

## ⚠️ 这是增强层，不是独立插件

**本插件没有任何自己的节点和界面。** 它依赖上游插件提供节点与 UI，然后接管其后端的词库检索接口。

- 只装本插件 → **界面上什么都不会出现**
- 正确顺序 → 先装上游拿到界面，再装本插件替换词库后端

| 组件 | 提供什么 |
|---|---|
| `ComfyUI-Danbooru-Anima-Prompt`（上游，必装） | 节点、提示词面板、芯片 UI |
| 本插件（增强层） | 33.5 万词库、中文检索、CHIP 模式、分级过滤 |

## 界面预览

| 分类浏览 | 中文检索 + CHIP 插入 |
|---|---|
| ![分类浏览](assets/vocab_ui_category.png) | ![中文检索](assets/vocab_ui_search.png) |

左：按语义分类浏览 —— 分类树只放通用词（默认 post_count≥500），角色词与画家名只走搜索，R18 词带 🈲 且默认隐藏
右：全量检索 —— 中文搜索命中英文 tag，点结果直接插入提示词芯片

## 安装（四步，顺序不能换）

**1. 安装上游插件**

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/Zove-try/ComfyUI-Danbooru-Anima-Prompt.git
```

也可以在 ComfyUI Manager 里搜索 `Danbooru Anima Prompt` 安装。

**2. 安装本插件**

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/anne121380/ComfyUI-MOSS-Anima-Vocab-Adapter.git
```

**3. 下载词库数据（必须）**

词库 13.34 MB，因体积原因不随仓库分发：

1. 打开 [Releases 页面](https://github.com/anne121380/ComfyUI-MOSS-Anima-Vocab-Adapter/releases/latest)
2. 下载 [`vocab_data.zip`](https://github.com/anne121380/ComfyUI-MOSS-Anima-Vocab-Adapter/releases/latest)（约 8 MB）
3. 解压，把 `data/` 放进本插件根目录

最终结构：

```
ComfyUI-MOSS-Anima-Vocab-Adapter/
├── __init__.py
├── engine.py
├── data/
│   ├── ffdkj_v2026-11-01.csv    ← 必须有
│   └── snapshot.json
├── web/
└── README.md
```

**4. 重启 ComfyUI**

启动日志出现下面这行即成功：

```
[MOSS Anima vocabulary adapter] t171-20261214a 335756 tags; browsable 53591; classified 30966 ...
```

> 缺 `data/` 时插件会明确报错提示下载 Release，不会静默失败。

## 特性

| 特性 | 说明 |
|---|---|
| **33.5 万条全量词条** | ffdkj Danbooru 中英词表快照，完全离线 |
| **中文检索** | 简繁通用；空格/下划线归一化；中文命中即返回英文 tag |
| **CHIP 模式** | 检索结果一键插入提示词 |
| **两种检索方式** | `category` 按语义分类浏览 / `precise` 精确前缀匹配 |
| **黑名单式过滤** | 默认隐藏 R18（只排除命中敏感词法与来源标记的词），不再有「仅 Safe」白名单 |
| **合并上游社区词表** | 自动合并上游 5 万条社区词表，去重并保留来源 |

## 数据与口径

词库不是「33.5 万条全部人工分好类」。面板和 README 都按下面三层口径报数，**分母不同，不要混着看**：

| 口径 | 分母 | 分布 |
|---|---|---|
| 全库 | 335,756 | 可浏览已分类 **9.2%** · 动漫角色（仅搜索）**31.4%** · 画家/作品/元信息（仅搜索）**52.7%** · 待映射 **6.7%** |
| 可浏览 | 53,591 | 已分类 **57.8%** · 待映射 **42.2%** |
| 分类树实际展示（`post_count ≥ 500`） | 13,708 | 已分类 **84.4%** · 待映射 **15.6%** |

怎么读这三行：

- **角色与画家/作品/元信息不进分类浏览**，只保留搜索。搜 `blue_archive`、某个画师名照样能搜到（搜索始终扫全库 33.5 万条）。
- **分类浏览有热度门槛**：默认只显示 `post_count ≥ 500` 且名字不超过 64 字符的词，过滤极低频废词和超长组合词；排序固定按 `post_count` 降序。
- **待映射 2.26 万条**是通用词里还没归类的部分，其中前 3,000 条覆盖了 94.8% 的帖子量，正在按热度分批补齐。

### 安全过滤是黑名单，不是白名单

- 命中敏感词法或来源 `nsfw=1` 的词打 🈲 徽标，**默认隐藏**；
- 未命中的词**不代表人工审核为安全**——它只是「没有被现有规则命中」；
- 旧客户端发 `scope=safe` / `scope=pending` 会被自动折叠成 `all + hide_nsfw=true`，不会掉回 699 条白名单。

### 输出时省 Token

库内 tag 一律保留下划线（CHIP、索引、去重都用原始形式），只在**输出的 `text` 字段**做转换，默认开启：

| 开关 | 默认 | 说明 |
|---|---|---|
| 下划线 → 空格 | 开 | 只替换左右都是字母/数字的下划线：`1girl`→`1girl`、`blue_archive`→`blue archive`；颜文字豁免 |
| 括号转义 | 关 | 开启后 `mika_(blue_archive)` → `mika_\(blue_archive\)`，适配需要转义的编码器 |

### 起手式（Starter）

高频骨架词单列一级分类，排在「全部」之后，共 161 条，分四组：人数与主体 / 画质与美学 / 景别与构图 / 相机与身位。库里没有的 SD 风格常用词（`masterpiece`、`best_quality` 等）会合成虚拟词条，保证能检索、能插入。

## 接口

| 路径 | 用途 |
|---|---|
| `GET /moss_vocab/status` | 词库构建号与统计 |
| `POST /moss_vocab/search` | 检索（支持 scope/source/mode/分页） |
| `GET /moss_vocab/groups` / `subgroups` / `tags` | 分类浏览 |
| `GET /moss_vocab/random` | 随机词 |
| `POST /moss_vocab/clear_cache` | 清缓存 |

## 许可证

- **本插件代码：GPL-3.0**（见 `LICENSE`）。上游为 GPL-3.0，本插件与其构成组合作品，故采用同一协议。
- **词表数据**：[ffdkj/Danbooru_Tag-Chinese-English-Translation-Table](https://github.com/ffdkj/ffdkj-Danbooru_Tag-Chinese-English-Translation-Table)，**MIT**，快照 `v2026-11-01`，335,670 行，SHA256 校验。
- **分类数据**：[Mexes/danbooru-tag-taxonomy](https://huggingface.co/datasets/Mexes/danbooru-tag-taxonomy)，**CC BY 4.0**，快照 `2026-10-02`，112,570 行。随 `vocab_data.zip` 分发，按 CC BY 4.0 要求保留署名致谢；其中 Danbooru 标签名/别名/post_count 归 Danbooru 所有。
- **上游插件**：[Zove-try/ComfyUI-Danbooru-Anima-Prompt](https://github.com/Zove-try/ComfyUI-Danbooru-Anima-Prompt)，GPL-3.0。

---

# English

**Takes over the vocabulary backend of [ComfyUI-Danbooru-Anima-Prompt](https://github.com/Zove-try/ComfyUI-Danbooru-Anima-Prompt): 335k local tags, Chinese search, CHIP insert. Fully offline.**

## This is an add-on, not a standalone plugin

It registers **no nodes and no UI of its own**. It requires the upstream plugin for the node and prompt panel, then replaces its vocabulary backend.

- Installing only this plugin → **nothing appears in the UI**
- Correct order → upstream for the interface, then this plugin for the vocabulary

## Install (4 steps, in order)

1. Install upstream: `git clone https://github.com/Zove-try/ComfyUI-Danbooru-Anima-Prompt.git` into `custom_nodes` (or via ComfyUI Manager)
2. Clone this repo into `custom_nodes`: `git clone https://github.com/anne121380/ComfyUI-MOSS-Anima-Vocab-Adapter.git`
3. **Download [`vocab_data.zip`](https://github.com/anne121380/ComfyUI-MOSS-Anima-Vocab-Adapter/releases/latest) from Releases** (~8 MB) and extract `data/` into this plugin's root
4. Restart ComfyUI

You should see in the startup log:

```
[MOSS Anima vocabulary adapter] t171-20261214a 335756 tags; browsable 53591; classified 30966 ...
```

## Features

- 335,670 bundled tags, fully offline (no API calls)
- Chinese ↔ English fuzzy search, space/underscore normalized
- CHIP mode: insert results directly into the prompt
- `category` / `precise` search; blacklist filtering (R18 hidden by default, no Safe-only whitelist)
- Merges the upstream 50k community vocabulary (deduplicated, provenance kept)

## License

- **This plugin: GPL-3.0** (see `LICENSE`) — same as upstream, since it forms a combined work with it
- **Tag data: MIT** — [ffdkj](https://github.com/ffdkj/ffdkj-Danbooru_Tag-Chinese-English-Translation-Table), snapshot `v2026-11-01`
- **Taxonomy data: CC BY 4.0** — [Mexes/danbooru-tag-taxonomy](https://huggingface.co/datasets/Mexes/danbooru-tag-taxonomy), snapshot `2026-10-02`, 112,570 rows. Redistributed in `vocab_data.zip` with this attribution as required by CC BY 4.0; Danbooru tag names, aliases and post counts remain attributed to Danbooru.
- **Upstream plugin: GPL-3.0** — [Zove-try](https://github.com/Zove-try/ComfyUI-Danbooru-Anima-Prompt)
