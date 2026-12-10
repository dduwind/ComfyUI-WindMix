# ComfyUI-WindMix

为 **Anima / Z-Image / Krea-2 / MOSS / Qwen2.1** 等新一代模型准备的一套效率节点。取向只有一条：**能用更少的节点解决的，就不让你多连一根线**。

**它干的六件事** —— 少节点出图（加载 / 采样 / 保存一条链）· XY 测试（LoRA、diffusion_models 换轴对比）· 提示词管理（分类存放、可视化编辑）· LoRA 画风配方（含强度 / 开关 / tag，跨工作流复用）· 批量提示词（一行一张）· 出图对比（多图并排，历史自动累积）。

## 核心功能

### 1. DiT效率加载器 —— 自动匹配 CLIP 与 VAE

覆盖 **Anima / Z-Image / Krea-2 / MOSS / Qwen2.1** 等新模型的加载，自动选择对应的 **CLIP 与 VAE**，不必再手工对照搭配。配套采样器与保存节点把「加载 → 采样 → 保存」收进同一条链路，少接一堆线，出图更快、更省显存。

<p align="center"><img src="example_workflows/images/dit-loader-sampler.png" alt="DiT 效率加载器 + 效率采样器连线" width="620"></p>

### 2. XY 工作流 —— LoRA / diffusion_models 直观对比

面向 Anima / Z-Image / Krea-2 / MOSS / Qwen2.1 的 XY 测试工作流，用于批量测试 **LoRA** 与 **diffusion_models** 的不同组合。XY 结果可直接接入 `🖼️ 图像对比`，多张结果并排展示，效果差异一眼就能看出；跑完一整轮 XY，每张都会累积进对比节点的历史，任挑两张都能对着看。

`📊 XY 输入: LoRA` 每一行 LoRA 都带一个 **tag 输入框**：选中 LoRA 时**自动填入触发词**，读的是 **LoRA Manager 的 metadata** —— 即 LoRA Manager 为每个 LoRA 生成的同名 `<LoRA名>.metadata.json`（取其 `civitai.trainedWords`），本插件不联网、只读这份文件。出图时该 tag **自动拼进正向提示词**，换轴对比不用再手工改提示词，每格都自带对应 LoRA 的触发词。

<p align="center"><img src="example_workflows/images/xy-workflow.png" alt="XY 图表 + XY 输入 LoRA / UNet 组合" width="620"></p>

### 3. 预设文本管理器 —— 提示词复用 + 批量出图

把平时收集的提示词存成预设，随取随用；节点工具栏勾上 **批量模式** 后，`text` 出口直接改吐「一行一批」的列表，靠 ComfyUI 官方的 list 展开机制**一个节点批量出图**，不用再串 `🎨 Prompt Groups`。

> **批量出图只需一个节点**
>
> 1. `🎨 预设文本` 工具栏勾选 **批量模式** —— 每个**启用且非空**的文本行出一张；勾了「随机」时抽中的 N 条正好 N 张。
> 2. `text` 口接下游即可（口名不变，仍是 `text`）。不勾批量模式时行为与旧版一致：整串拼成一段、只出一批。
> 3. 「可选输入」接了另一个开了批量的预设文本时，上游那几条排在本节点各行**之前、各自独立成批**（P1、P2、Q1、Q2、Q3），不会乘积式地重复（不是 上游条数 × 本节点行数 张）。
>
> `🎨 Prompt Groups` 节点保留，仍可用于「一段多行文本按分隔行/逐行切组」的场景；旧的「分隔符 `,\n---\n` + Prompt Groups separator」两步走法照常生效，只是不再必要。

节点内直接勾选文本行、开批量模式：

<p align="center"><img src="example_workflows/images/preset-text-panel.png" alt="预设文本节点：批量模式与文本行勾选" width="420"></p>

预设管理器按分类存放、卡片式浏览，几百条提示词也能快速定位：

<p align="center"><img src="example_workflows/images/preset-manager.png" alt="预设文本管理器：分类 + 卡片视图" width="760"></p>

### 4. LoRA 加载器 · 配方分组（Recipe Groups）

`🎛️ LoRA Stack` 不止是多 LoRA 堆叠——它支持把一组 LoRA 打包成一个**配方（Recipe）**，整体管理：

- **配方分组**：把常用搭配的多个 LoRA 收进一个命名组，组内可整体**启停**、整体**拖拽排序**，告别平铺长列表；
- **搜索即添加 / 浏览弹窗**：输入即搜，或用 `Add LoRA` 弹窗按文件夹挑模型，不用来回切下拉框；
- **强度比例条**：每个 LoRA 单独设 model 强度（clip 强度自动等同 model），配比一目了然；
- **tag 自动汇总**：每个 LoRA 的触发词（读本地 `<LoRA名>.metadata.json`，不联网）自动拼进正向提示词；
- **标准输出**：输出 ComfyUI 原生 `LORA_STACK` + 汇总 `tags`，无缝接效率 / 采样节点；
- **配方持久化**：整张表存在隐藏 `lora_data` JSON 里，随工作流一起保存，整组关闭即跳过。

配套 `🎛️ LoRA Loader (Model Only)` 仅把这套 LoRA 打到 `MODEL`（不动 CLIP），`📊 XY 输入: LoRA` 也复用同一套界面做换轴对比。

节点内的配方分组（整体启停、强度条、tag 汇总）：

<p align="center"><img src="example_workflows/images/lora-stack-panel.png" alt="LoRA Stack 配方分组" width="420"></p>

`Add LoRA` 弹窗按文件夹浏览，带缩略图与配方目录：

<p align="center"><img src="example_workflows/images/lora-browser.png" alt="Add LoRA 弹窗：文件夹浏览 + 配方目录" width="620"></p>

### 5. 图像对比 —— 出图对比 + 跨执行历史

`🖼️ 图像对比` 用来比"这张 vs 那张"：两块输入口（可选第二路），滑块分割 / 差值模式 / 缩放平移看差异。  
最有用的地方是**跨执行累积** —— 每次出图都会自动存进 `temp` 历史，**默认就把上一张拿来跟这一张比**，改提示词、换参数、跑 XY 都不用再手动拼图；攒到 `history_max`（默认 20 张）从最旧的开始丢，看够了点 `Clear Hist` 清掉。详细规则见「三、模块说明 → 7. 图像」里的小节。

<p align="center"><img src="example_workflows/images/image-compare.png" alt="图像对比：缩略图历史 + 并排对比" width="460"></p>

### 6. 执行计时胶囊 —— 一眼看到出图耗时

画布右下角的悬浮计时胶囊，从点队列那一刻起跳，出图完成定格，七段数码管实时显示 `分:秒:百分秒`。拖动即换位置，点开还有每次出图的耗时明细（当前 / 平均 / 最佳 + 单节点分段），不用再去翻日志。

<p align="center"><img src="example_workflows/images/timer-capsule.png" alt="执行计时胶囊" width="200"></p>

---

## 一、安装

### 方式 A：ComfyUI-Manager（推荐）

1. 打开 ComfyUI → 右侧 **Manager** → **Custom Nodes Manager**
2. 在搜索框粘贴 `https://github.com/dduwind/ComfyUI-WindMix`，点 **Install**  
   （或从菜单选 **Install via Git URL**，填入同一地址）
3. 重启 ComfyUI

### 方式 B：git clone

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/dduwind/ComfyUI-WindMix.git
```

### 方式 C：下载压缩包

从 Releases 或 Code → Download ZIP 下载后，解压到：

```
ComfyUI/
└── custom_nodes/
    └── ComfyUI-WindMix/      ← 本目录
```

然后**重启 ComfyUI**。

> **改了东西之后怎么生效**
>
> - 改 `web/` 下的前端 JS → 浏览器 **Ctrl+Shift+R** 硬刷即可
> - 改 `*.py`（含 `api.py`）→ 必须**重启 ComfyUI**，硬刷不生效

### 依赖

- 核心节点只依赖 ComfyUI 自带能力，**无需额外 pip 包**。
- `🚀 DiT 效率加载器` / `📊 XY 输入: UNet2` 处理 DiT 模型（Anima / Z-Image / Krea-2 / MOSS / Qwen2.1 等）时，需要 模型等加载后端已就绪。

---

## 二、节点总览

共 25 个节点，按 `⚡ WindMix` 下的子菜单归类。

| 分类               | 显示名                            | 类名                                 | 说明                                                               |
| ---------------- | ------------------------------ | ---------------------------------- | ---------------------------------------------------------------- |
| 📦 名称加载器         | 📦 Checkpoint Loader With Name | `WindMix_CheckpointLoaderWithName` | 按名字（文本框）而非下拉框加载 Checkpoint                                       |
| 📦 名称加载器         | 📦 UNET Loader With Name       | `WindMix_UNETLoaderWithName`       | 同上，加载 UNET                                                       |
| 🎛️ LoRA         | 🎛️ LoRA Stack                 | `WindMixLoraStack`                 | 多 LoRA 堆叠 + **配方分组**（整组启停/拖拽），输出标准 LORA_STACK 与 tag 汇总           |
| 🎛️ LoRA         | 🎛️ LoRA Loader (Model Only)   | `WindMixLoraLoaderModelOnly`       | 仅把配方里的 LoRA 打到 MODEL（不动 CLIP）                                    |
| 🚀 效率节点          | 🚀 XL 效率加载器                    | `⚡ Efficient Loader`               | 参考 efficiency 的加载流程重写，`⚡` 前缀与原版区分                                |
| 🚀 效率节点          | 🚀 效率采样器                       | `⚡ KSampler (Efficient)`           | —                                                                |
| 🚀 效率节点          | 🚀 效率采样器(高级)                   | `⚡ KSampler Adv. (Efficient)`      | —                                                                |
| 🚀 效率节点          | 🚀 DiT 效率加载器                   | `⚡ DiT Efficient Loader`           | 加载分离文件 DiT 模型（Anima / Z-Image / ZiB / Krea-2 / MOSS / Qwen2.1 等） |
| 🚀 效率节点          | 🚀 模型组合加载器                     | `⚡ Model Set Loader`               | 分别选 unet/clip/vae，一次输出 MODEL+CLIP+VAE，每槽支持 `[none]`              |
| 🎨 Prompt Studio | 🎨 合并文本                        | `⚡ Prompt Studio Merge Text`       | 最多 20 个动态 STRING 输入 + 可调分隔符                                      |
| 🎨 Prompt Studio | 🎨 预设文本                        | `WindMixPresetText`                | 可增删/拖拽/启停的多行文本，支持预设管理器；勾「批量模式」后 `text` 口按行拆批，一个节点批量出图            |
| 🎨 Prompt Studio | 🎨 Prompt Studio 双提示词输出        | `WMPromptOutput`                   | 参考 Studio-Suite 的 iframe 提示词编辑器，接口与前端已改写；改名以便与其原版共存              |
| 🎨 Prompt Studio | 🎨 Prompt Studio 正向输出          | `WMPromptPositiveOutput`           | 同上，只输出正向                                                         |
| 🎨 Prompt Studio | 🎨 Prompt Studio 反向输出          | `WMPromptNegativeOutput`           | 同上，只输出反向                                                         |
| 🎨 Prompt Studio | 🎨 Prompt Groups               | `WindMix_PromptGroups`             | 按分隔行切组、批量输出提示词                                                   |
| 🎨 Prompt Studio | 🎨 Wildcard Concat (Dynamic)   | `Wind_WildcardConcat_Dynamic`      | 动态通配符拼接（含 `/wildmix/` 路由）                                        |
| 📊 xy图表          | 📊 XY 图表                       | `⚡ XY Plot`                        | XY Plot 引擎，输出拼接网格图                                               |
| 📊 xy图表          | 📊 XY 输入: LoRA 图表              | `⚡ XY Input: LoRA Plot`            | LoRA 轴专用图表变体                                                     |
| 📊 xy图表          | 📊 XY 输入: LoRA                 | `WindMixLoraXY`                    | LoRA 轴（行 UI、配方分组、tag 自动填）                                        |
| 📊 xy图表          | 📊 XY 输入: UNet                 | `WindMixUNetXY`                    | UNet/DiT 轴（卡片行 UI + 文件夹浏览弹窗）                                     |
| 📊 xy图表          | 📊 XY 输入: UNet2                | `WindMixUNet2XY`                   | UNet/DiT 轴（外部 MODEL 对象接入，动态接口）                                   |
| 📊 xy图表          | 📊 XY 输入: Checkpoint           | `WindMixCkptXY`                    | 底模轴（与 UNet 同一套界面，数据源换 checkpoints）                               |
| 🖼️ 图像           | 🖼️ 分辨率                        | `WindMix_Resolution`               | 常用分辨率预设                                                          |
| 🖼️ 图像           | 🖼️ 图像对比                       | `WM Image Compare`                 | 出图对比：双路输入 + 跨执行历史累积（上一张 vs 当前张），单张/整批存到 output                   |
| 🖼️ 图像           | 🖼️ 保存图像                       | `⚡ 保存图像`                           | 改自 ZML 插件的保存图像节点，带 XY Plot 拼接输出 pin                              |

---

## 三、模块说明

### 1. 名称加载器（📦）

用文本框输入模型名（与文件名一致，不含扩展名）加载，方便在脚本 / 批处理中引用，不必每次从下拉框选。

### 2. 效率节点（🚀）

参考 [`efficiency-nodes-comfyui`](https://github.com/LucianoCirino/efficiency-nodes-comfyui) 的加载 / 采样流程重写（适配现在主流的 DiT 模型）：

- 单模型、SDXL、DiT 三类加载器 / 采样器。
- `🚀 DiT 效率加载器` 是 `📊 XY 输入: UNet` / `UNet2` 等 DiT 换轴功能的**前置依赖**。

### 3. 模型组合加载器（🚀）

分别指定 `unet / clip / vae` 三个槽位（每槽支持 `[none]`），委托原生 `UNETLoader` / `CLIPLoader` / `VAELoader` 一次性输出 `MODEL+CLIP+VAE`，支持 GGUF 与 dtype 选择。这套组合用 ComfyUI 原生子图也能做到 —— 这个节点胜在少连三根线。

### 4. Prompt Studio（🎨）

- **🎨 合并文本**：——最多 20 个 `forceInput` STRING 动态接口（接上自动追加下一个、断开自动清理），可调分隔符，输出「合并文本」(单值) 与「文本列表」(列表)。标点清理函数内联，自包含不依赖 ZML 插件。
- **🎨 Prompt Studio 输出**（双 / 正向 / 反向）：参考 Studio-Suite 的 iframe 提示词编辑器（接口、前端与命名已改写），用于可视化编辑复杂提示词，自带分组标签、历史、收藏、自动补全。
  > ⚠️ iframe 编辑器**禁止 `<script type="module">`**（会破坏 ComfyUI 的 combo 初始化）。翻译 / 自动补全等扩展必须用普通 `<script>`，并硬刷验证。
- **🎨 Prompt Groups**：按分隔行（separator 模式）或空行（line 模式）切分组，批量输出多组提示词；切换模式时对应参数自动显隐。`🎨 预设文本` 自带「批量模式」后，纯提示词批量已不需要它，留给别的工作流继续用。
- **🎨 Wildcard Concat (Dynamic)**：动态通配符拼接，含 `/wildmix/` 路由与 `wildcards/` 词库。

### 5. 预设系统（🎨 预设文本 + 预设管理器）

节点 `🎨 预设文本` 的数据由内置**预设管理器**维护（前端弹窗），支持：

- 大分类 / 小分类两级组织，拖拽排序、重命名、归类。
- 卡片增删、启停、拖拽排序；卡片可设**缩略图**（上传或拖拽，文件名按 `cn_<卡片名>_<短uuid>.jpg` 命名）。
- 文本行按**分隔符**拼接输出（默认分隔符字面量 `,\n---\n`，由 `execute` 转真实换行）。
- 工具栏 **批量模式** 开关：勾上后 `text` 口不再吐整串，而是按启用行逐行吐列表（`OUTPUT_IS_LIST`），一行一张；开关状态存在隐藏 `preset_text_data.batchEnabled`，随工作流存档，老存档默认关。
- 弹窗内含自动补全（共用 Danbooru 中文词库）。
- 视图状态（当前小分类 + 左栏展开集合）持久化到 `localStorage`，重开自动恢复。

数据文件：`presets/preset_text.json`

```json
{
  "folders": [ { "name": "摄影提示词", "parent": "" } ],
  "presets": [ { "id": "…", "name": "…", "content": "…", "folder": "…", "parent": "…", "image": "images/xxx.jpg" } ]
}
```

`parent=""` 表示大分类；导入 JSON 时若含 `folder` / `parent` 会自动补建缺失分类。

### 6. XY 网格（📊）

由 `⚡ XY Plot` 引擎驱动，配合各类「XY 输入」节点生成参数网格图：

- **📊 XY 输入: LoRA**（`WindMixLoraXY`）：WindMix 自有版本，行 UI 用 DOM 渲染（与 LoRA Stack 同一套界面），数据存隐藏字段 `lora_data`，支持 ⠿ 手柄拖动排序、配方分组、tag 自动填；产出 4 元组 `(名称, 模型强度, 1.0, tag)`，tag 自动拼入正提示词，默认第一格是「无 LoRA 基线」。XL 效率加载器和 DiT 效率加载器两条路都走得通。
- **📊 XY 输入: UNet**：按 UNet 模型换轴，带文件夹筛选 UI（根目录 `""` 语义 = 全部）。
- **📊 XY 输入: UNet2**：**外部 MODEL 对象**接入版——`model1..model20` 动态接口（接上 modelN 自动出现 modelN+1），可接单模型或**融合模型**（两个及以上模型经融合节点输出的对象，非本地文件）。
  - 须接 **🚀 DiT 效率加载器**（`is_dit=True`）。
  - 已对齐按名加载路径：融合模型自动继承 Loader 的 **LoRA** 与 **shift**（注入前先克隆模型，避免污染原始对象或在网格多格间叠加权重）。
  - ⚠️ 融合模型须与 Loader 同 family（同 CLIP/VAE 类型），否则编码 / 解码维度不匹配会畸形。

### 7. 图像（🖼️）

- **⏱ 执行计时胶囊（不是节点）**：页面一打开就浮在画布上，不用往工作流里放任何节点。拖到顶栏即停靠；记录每次运行总时长 + 逐节点耗时明细 + 最近 10 次历史，右键出菜单。数字用 `Font/DS-Digital-Bold.ttf` 七段字体，字体由 `/windmix/font/<file>` 路由提供（`api.py`）。
- **🖼️ 分辨率**：常用分辨率预设。
- **🖼️ 图像对比**：把出图结果摆在一起看差异。详见下方独立小节。

#### 🖼️ 图像对比 · 用法与行为

**两个输入口**：`images`（必接，接采样器的 `IMAGE`）+ `image_b`（可选，接第二个来源，比如另一个 `LoadImage`）。  
两路同时接时，若尺寸不一致，会把 B **等比缩放 + 居中裁切**到 A 的尺寸再拼成一批，所以两个不同分辨率的图也能直接比。  
看差异有三种方式：滑块分割（左右/上下可切）、`Toggle Diff` 差值模式、以及手动缩放平移。

**跨执行历史累积**（这节点的关键行为）：

- 每次执行都把这次出的图**追加**到 `temp/wm_compare_hist/`，前端显示的是**整段历史**，默认选「上一张」作 A、「当前张」作 B ——  
  `出图 → 改提示词 → 再出图`，切过去就是自动对比，不用另存也不用另接节点。
- **计数单位是「张」，不是「次运行」**：一次 XY 跑 9 组，历史里就多 9 格；`batch_size=4` 一次执行就多 4 格。
- 图为 PNG，文件名形如 `00007_153012_0.png`（序号_时刻_批内第几张），排在最前面的就是最旧的。
- **存 temp，重启即清空**：ComfyUI 启动/退出会清掉整个 `temp`，这批图就是"看完就丢"的缓存，不占 `output` 空间。
- **上限 `history_max`**：默认 **20**，可调 1–100；超了从最旧的那张开始删，防止缓存无限长大。

**清理与保存**：

- `×`（每张缩略图右下角）：只从历史里删这一张，不动 `output` 里已保存的图。
- `Clear Hist`（底部）：清空整段历史，**要点两下** —— 第一下变红色 `Sure?` 表示已上膛，3 秒内再点才真删。
- `💾`（单张）/ `Save All`（全部）：按 `filename_prefix`（默认 `wm_compare/comparison`）写进 `output/`，  
  文件名形如 `output/wm_compare/comparison_00001_.png`。存的是历史里那张 PNG 的副本，历史缓存本身不受影响。

**界面**：缩略图大小用底部滑块调（60–800px，`Ctrl+滚轮` 也行）；`Reset View` 回到自适应大小，  
`Flip Axis` 切横/竖分割，`Toggle Diff` 切差值模式；缩略图左下角标号是第几张（数字，超过 26 张也不会乱码）。

---

## 四、目录结构

```
ComfyUI-WindMix/
├── __init__.py                    # 节点注册入口（NODE_MODULES 循环导入 + WEB_DIRECTORY）
├── api.py                         # /windmix/* HTTP 路由（含计时胶囊字体 /windmix/font）
├── pyproject.toml                 # 版本号（ComfyUI-Manager 读取）
├── README.md
├── .gitignore
├── nodes/
│   ├── windmix_modelloaderwithname.py      # 📦 Checkpoint / UNET Loader With Name
│   ├── windmix_promptgroups.py             # 🎨 Prompt Groups
│   ├── wind_wildcardconcat_dynamic.py      # 🎨 Wildcard Concat
│   ├── wind_efficiency_nodes.py            # 🚀 效率 / DiT 加载采样器
│   ├── wind_utils.py                       # 工具函数库：模型/VAE/LoRA 加载与缓存、tensor 转换、日志着色
│   ├── windmix_lora_nodes.py               # 🎛️ LoRA Stack / Loader
│   ├── windmix_model_set_loader.py         # 🚀 模型组合加载器
│   ├── windmix_merge_text.py               # 🎨 合并文本
│   ├── windmix_preset_text.py              # 🎨 预设文本
│   ├── windmix_resolution.py               # 🖼️ 分辨率
│   ├── windmix_image_compare.py            # 🖼️ 图像对比
│   ├── windmix_xy_inputs.py                # 📊 XY 输入: LoRA / UNet / UNet2 / Checkpoint
│   ├── windmix_xy_plot_nodes.py            # 📊 XY 图表 + LoRA 图表
│   ├── windmix_adv_encode.py               # 底层库：提示词加权编码（不注册节点）
│   └── node_settings.json                  # 各节点的模型缓存数量配置
├── web/                           # 前端扩展 —— ⚠️ 只有「必须进主页面」的代码放这里
│   ├── windmix_*.js               # 各节点前端（每个节点模块配套一个 .js）
│   └── js/
│       ├── prompt_studio/         # 旧 Prompt Studio 弹窗的桥接层
│       │   ├── prompt_studio_nodes.js        # 给三个 🎨 节点加「打开」按钮
│       │   ├── legacy_iframe_controller.js   # 全屏 iframe 弹窗本体
│       │   └── windmix_autocomplete.js       # 伸进 iframe DOM 的补全引擎
│       └── preset_autocomplete/   # 🎨 预设文本 / 预设管理器的补全（与上面无关）
│           ├── windmix_preset_ac.js          # 挂载器 + danbooru 中文词库
│           ├── autocomplete.js               # TextAreaAutoComplete 引擎
│           ├── autocomplete.css              # 主页面下拉样式
│           └── utils.js
├── prompt_studio/                 # Prompt Studio 后端包（起步于 Studio-Suite，已改写）
│   ├── nodes.py                   # Prompt Studio 三个输出节点
│   ├── api.py                     # WM_* 路由
│   ├── model_info.py
│   ├── web_static/                # iframe 那个页面的 html/css/js/img/styles
│   ├── web_bundle/                # main.entry.js（旧页面主程序，内含第二份 Vue）
│   └── storage/                   # 词库（进库）+ 运行时数据（已 gitignore）
├── presets/                       # 预设管理器数据
├── wildcards/                     # 通配符词库
├── Font/                          # 计时胶囊用的 DS-Digital 七段数字字体
└── example_workflows/             # 示例工作流
```

---

## 五、常见问题

1. **XY 换轴前先确认线路**：`📊 XY 输入: UNet` / `UNet2` 必须接 `🚀 DiT 效率加载器` 的 MODEL 输出；融合模型还必须与该加载器同 family（同 CLIP / VAE 类型），否则编码 / 解码维度不匹配，出图被拉花。典型报错 `mat1 and mat2 shapes cannot be multiplied` 基本就是这一条。
2. **改了代码怎么才生效**：只动前端（`web/*.js`）的，刷新页面就够；稳妥起见用 `Ctrl+F5`，或 F12 → Network 勾上 `Disable cache`（硬刷快捷键被别的软件占用时用这个）。只要碰了 `*.py`、`api.py` 或新增了 HTTP 路由，**必须重启 ComfyUI**，刷页面没用 —— 症状就是"改了但界面毫无变化"。
3. **模型预览图不显示**：把同名图片放在模型旁边（`xxx.safetensors` ↔ `xxx.png` 或 `xxx.preview.png`），就会出现在预览浮窗；没有同名图就不显示。本插件不读其他管理器的预览缓存，所以"别处能看到 preview、这里没有"是正常的。

---

## 六、来源

有些节点参考了大佬的思路，有些是借鉴并改进了界面、持久化、路由、参数语义等。

| 上游项目                                                                                                  | 相关部分                                                |
| ----------------------------------------------------------------------------------------------------- | --------------------------------------------------- |
| [efficiency-nodes-comfyui](https://github.com/LucianoCirino/efficiency-nodes-comfyui)（Luciano Cirino） | 🚀 效率节点、📊 XY Plot：参考并改进，适配现在主流 DiT 模型              |
| ComfyUI-Studio-Suite                                                                                  | 🎨 Prompt Studio 的**起步参照**（iframe 编辑器 + 节点 + 路由的形态） |
| [sd-webui-prompt-all-in-one](https://github.com/Physton/sd-webui-prompt-all-in-one)（Physton）          | Prompt Studio iframe 的编辑器前端与词库体系的**参考**             |
| ComfyUI-ZML-Image                                                                                     | 🎨 合并文本（思路参考，代码自包含）                                 |
| ComfyUI-FRED-Nodes_v2                                                                                 | 📦 名称加载器、🎨 Wildcard Concat（参考其参数形态，实现自包含）          |

参考或沿用其代码的部分，版权归原作者，遵循各上游项目的原始许可；**分发或商用前请自行确认上游许可条款**。

---

## 七、许可

本仓库自身的组织代码以 **MIT** 授权（见 `LICENSE`，如未附则视为待定）；  
参考或沿用上游思路 / 代码的部分，版权归原作者，遵循其原始许可。
