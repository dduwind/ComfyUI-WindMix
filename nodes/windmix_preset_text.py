# ComfyUI-WindMix — 预设文本节点
#
# 功能说明：
#   * 每行文本带独立的「标题」(title) 与「内容」(content)，而不是单一文本框。
#   * 预设文本管理器是独立的宽屏双栏页面（见 web/windmix_preset_manager.js），
#     目录由用户自建，预设可带预览图并压图落盘到插件目录。
#   * 全部数据通过隐藏控件 preset_text_data(JSON) 在前后端之间传递。
#
# 输出口只有一个 text，它是 list 输出口（参考「合并文本」「Prompt Groups」那套 list 展开约定）：
#   未开「批量模式」—— 吐单元素列表 [整串]。ComfyUI 对接普通输入口时会把长度 1 的列表拆回标量，
#                        下游照常跑一次，出图和以前一模一样。
#   开启「批量模式」—— 吐 [第1行, 第2行, ...]，由 ComfyUI 官方 list 机制展开，一个启用的文本行一张。
#                        随机抽 N 条时正好 N 批。
#                        「可选输入」若接的是另一个开了批量的预设文本，它吐的那几条排在本节点各行
#                        之前、各自独立成批（P1、P2、Q1、Q2、Q3），不做乘积式的重复。
#   全空兜底 —— 列表至少留一个元素（[""]），否则下游按 list 展开会执行 0 次，表现为「点了队列没出图」。
# 开关状态写在 preset_text_data 的 batchEnabled 字段里（由前端 DOM 界面维护），随工作流一起存档。
#
# 隐藏控件数据结构（v2：支持节点内文件夹）：
# {
#   "folders": [ {"id": str, "name": str, "entries": [ {"id","enabled","title","content"}, ... ]}, ... ],
#   "rootEntries": [ {"id": str, "enabled": bool, "title": str, "content": str}, ... ],
#   "separator": ",\\n---\\n",
#   "randomEnabled": false,
#   "randomCount": 1,
#   "batchEnabled": false
# }
# 文件夹仅用于前端组织，输出时 rootEntries 与所有文件夹内的启用行都参与拼接。
# （execute 同时兼容旧结构：直接 {"entries": [...]}。）

import json
import random


def _scalar(v, default=None):
    """INPUT_IS_LIST=True 之后，框架把本节点的每个入参都包成列表送进来，这里拆回标量。
    「可选输入」不走这个函数——它要的就是上游那一整个批次列表。"""
    if isinstance(v, (list, tuple)):
        return v[0] if v else default
    return v


class WindMixPresetText:
    """⚡ 预设文本：可增删/拖拽/启停的多个文本行，按分隔符拼接成一个字符串。
    开「批量模式」后同一个 text 口改吐按行的批次列表，一行出一张。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                # 节点文本数据（JSON）。放 required 段，ComfyUI 才会自动建 widget 并序列化进 prompt、
                # 传入 execute；前端 onNodeCreated 会把它整体隐藏（数据由 DOM widget 维护，不暴露给用户）。
                # 注意：hidden 段里的自定义输入（非 UNIQUE_ID/EXTRA_PNGINFO 系统 token）前端不会建 widget，
                # 会导致 execute 收不到该参数。
                "preset_text_data": ("STRING", {"default": "{}", "multiline": True}),
            },
            "optional": {
                # 可选外部文本输入，连接到此节点后追加到结果末尾
                "可选输入": ("STRING", {"forceInput": True, "default": ""}),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
                "extra_pnginfo": "EXTRA_PNGINFO",
            },
        }

    CATEGORY = "⚡ WindMix/🎨 Prompt Studio"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text",)
    # 声明成 list 输出口：开「批量模式」时按行展开成多批；不开时长度为 1，框架会拆回标量给下游。
    OUTPUT_IS_LIST = (True,)
    # 同样声明 INPUT_IS_LIST：上游也是批量列表时，本节点只跑一次、一次拿到整个列表，
    # 才能自己决定怎么并批。不声明的话框架会按上游元素数把本节点重复执行 N 遍，
    # 本节点那些文本行就被吐 N 次（用户看到的就是「前面的每一条都带上后面全部行」）。
    INPUT_IS_LIST = True
    FUNCTION = "execute"
    DESCRIPTION = "多个文本行按分隔符拼成一个字符串；开「批量模式」后按行拆批，一个启用的文本行出一张。"

    @classmethod
    def IS_CHANGED(cls, preset_text_data="", **kwargs):
        # INPUT_IS_LIST 下入参是列表，先拆回字符串再算指纹
        preset_text_data = _scalar(preset_text_data, "{}")
        # 仅「随机选择」模式返回 nan 强制每次重算，保证随机结果每次执行都变化；
        # 非随机模式返回数据指纹，让 ComfyUI 缓存正常生效——否则即使用户没开随机，
        # 每次出图也会强制重算本节点并使整条下游缓存失效。
        try:
            data = json.loads(preset_text_data) if isinstance(preset_text_data, str) else preset_text_data
        except (json.JSONDecodeError, TypeError):
            data = {}
        if isinstance(data, dict) and data.get("randomEnabled"):
            return float("nan")
        if isinstance(preset_text_data, str):
            return preset_text_data
        try:
            return json.dumps(data, ensure_ascii=False, sort_keys=True)
        except (TypeError, ValueError):
            return float("nan")

    def execute(self, preset_text_data, unique_id=None, extra_pnginfo=None, 可选输入=None):
        # INPUT_IS_LIST 下入参是列表，先拆回标量（可选输入除外，见下面）
        preset_text_data = _scalar(preset_text_data, "{}")
        try:
            data = json.loads(preset_text_data) if isinstance(preset_text_data, str) else preset_text_data
        except (json.JSONDecodeError, TypeError):
            data = {}

        if not isinstance(data, dict):
            data = {}

        # 顶层顺序：优先按 items 有序序列（entry/folder 可交错，顺序即输出顺序）；
        # 无 items 时兼容旧结构（rootEntries 在前 + folders 在后）。
        # 文件夹只是前端组织方式，输出时所有启用行都参与拼接，
        # 文件夹整体启用开关(enabled=false)跳过整个文件夹。
        items = data.get("items")
        entries = []
        if isinstance(items, list) and items:
            for it in items:
                if not isinstance(it, dict):
                    continue
                if it.get("kind") == "folder":
                    if it.get("enabled", True) and isinstance(it.get("entries"), list):
                        entries.extend(it["entries"])
                elif it.get("kind") == "entry":
                    entries.append(it)
        else:
            if isinstance(data.get("rootEntries"), list):
                entries.extend(data["rootEntries"])
            elif isinstance(data.get("entries"), list):
                # 旧结构兜底（仅有扁平 entries 数组）
                entries = data["entries"]
            if isinstance(data.get("folders"), list):
                for f in data["folders"]:
                    if isinstance(f, dict) and f.get("enabled", True) and isinstance(f.get("entries"), list):
                        entries.extend(f["entries"])
        if not isinstance(entries, list):
            entries = []

        # 收集启用且内容非空的文本行
        enabled_parts = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            if not entry.get("enabled", False):
                continue
            content = entry.get("content", "")
            if content is None:
                content = ""
            content = str(content)
            if content.strip():
                enabled_parts.append(content)

        # 随机选择
        random_enabled = data.get("randomEnabled", False)
        try:
            random_count = max(1, min(int(data.get("randomCount", 1)), len(enabled_parts)))
        except (ValueError, TypeError):
            random_count = 1

        if random_enabled and enabled_parts:
            try:
                final_parts = random.sample(enabled_parts, random_count)
            except ValueError:
                final_parts = enabled_parts
        else:
            final_parts = enabled_parts

        # 外部「可选输入」：因为声明了 INPUT_IS_LIST，它进来就是列表——上游开了批量时列表里
        # 是各批次，没接线时压根不传（走默认 None）。统一规整成去掉空白的字符串列表。
        externals_raw = 可选输入 if isinstance(可选输入, (list, tuple)) else [可选输入]
        externals = [str(t).strip() for t in externals_raw if t is not None and str(t).strip()]

        # 处理分隔符中的换行符（前端写入的是字面量 \\n）
        separator = data.get("separator", ",\\n---\\n")
        if not isinstance(separator, str):
            separator = ",\\n---\\n"
        processed_sep = separator.replace("\\n", "\n")

        if data.get("batchEnabled"):
            # 开「批量模式」：上游那几条排前面、本节点的文本行排后面，各自独立成批，
            # 谁也不重复谁（不这样就会变成 上游条数 × 本节点行数 张图）。
            batches = externals + final_parts
            if not batches:
                # 空列表会让下游按 list 展开时执行 0 次，表现为「点了队列却没出图」
                batches = [""]
        else:
            # 没开：外部输入追加到末尾、整串拼成一段，只出一批（与旧行为一致）。
            # 输出口声明成了 list，所以即便只有一批也要包成长度 1 的列表；
            # 长度为 1 对下游等价于原来的单值，出图张数和以前一样。
            batches = [processed_sep.join(final_parts + externals)]

        return (batches,)


NODE_CLASS_MAPPINGS = {
    "WindMixPresetText": WindMixPresetText,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "WindMixPresetText": "🎨 预设文本",
}
