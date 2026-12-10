import os
import shutil
import time
import torch
import numpy as np
from PIL import Image as PILImage
import folder_paths
from server import PromptServer
from aiohttp import web
from comfy.utils import common_upscale


# 历史累积目录（temp 下）：temp/wm_compare_hist/<批次>/
# 刻意存 temp —— ComfyUI 0.46 启停会 shutil.rmtree 整个 temp，
# 这批图就是"看完就丢"的对比缓存，不该占 output 的地方。
HIST_SUBDIR = "wm_compare_hist"


def _safe_batch(name):
    """批次名只留字母/数字/汉字/下划线/短横，防目录穿越；空则回落 default。"""
    s = "".join(ch for ch in str(name or "").strip() if ch.isalnum() or ch in "_-")
    return s[:40] or "default"


def _hist_dir(batch, create=False):
    d = os.path.join(folder_paths.get_temp_directory(), HIST_SUBDIR, _safe_batch(batch))
    if create:
        os.makedirs(d, exist_ok=True)
    return d


def _hist_files(folder):
    """按文件名字典序返回（文件名前缀是 5 位递增序号，字典序即时间序）。"""
    try:
        return sorted(f for f in os.listdir(folder) if f.lower().endswith(".png"))
    except OSError:
        return []


def _next_seq(folder):
    mx = 0
    for f in _hist_files(folder):
        head = f.split("_", 1)[0]
        if head.isdigit():
            mx = max(mx, int(head))
    return mx + 1


class WMImageCompare:
    """WindMix port of Flex-Pack's Flex Image Compare.

    Shows the incoming image batch in an interactive compare/slider/diff widget
    and lets the user save individual frames (or all) into the output folder.

    History mode: every run appends its frames to temp/wm_compare_hist/default/
    and the widget shows the WHOLE history, so "出图 → 改提示词 → 再出图" gives
    an automatic previous-vs-current comparison without saving anything. One
    frame = one thumbnail (a 9-image XY run appends 9, not 1).

    Branded WM_ instead of Flex_, lives under the 🖼️ 图像 (image) category.

    NOTE: deliberately does NOT inherit from ComfyUI's built-in PreviewImage.
    The aki-v3 node tree special-cases PreviewImage/SaveImage subclasses into the
    built-in "image" group; keeping this a plain custom node makes it show up
    under the WindMix extension alongside the other ⚡ WindMix nodes.
    """

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "images": ("IMAGE",),
                "filename_prefix": ("STRING", {"default": "wm_compare/comparison"}),
                # 历史累积：每次执行把图追加到 temp/wm_compare_hist/default/。
                # 计数单位是"张"，不是"次运行" —— batch 里有几张就存几张。
                # 上限保护：超了从最旧的开始删，避免 temp 无限长大。
                "history_max": ("INT", {"default": 20, "min": 1, "max": 100, "step": 1}),
            },
            "optional": {
                # 可选第二路：接到这里就能把两个独立来源的图（如两个 LoadImage）
                # 拼成一批做 A/B 对比；不接则行为与原来完全一致。
                "image_b": ("IMAGE",),
            },
            "hidden": {"prompt": "PROMPT", "extra_pnginfo": "EXTRA_PNGINFO"},
        }

    RETURN_TYPES = ()
    FUNCTION = "compare_images_preview"
    OUTPUT_NODE = True
    CATEGORY = "⚡ WindMix/🖼️ 图像"

    def compare_images_preview(self, images, filename_prefix="wm_compare/comparison",
                               history_max=20, image_b=None, prompt=None,
                               extra_pnginfo=None):
        # 可选第二路输入：两路尺寸不同时，把 B 等比缩放并居中裁切到 A 的尺寸，
        # 否则 torch.cat 会因 H/W 不一致直接报错。
        if image_b is not None:
            h, w = images.shape[1], images.shape[2]
            b = image_b
            if b.shape[1] != h or b.shape[2] != w:
                b = common_upscale(b.movedim(-1, 1), w, h, "lanczos", "center").movedim(1, -1)
            images = torch.cat([images, b], dim=0)

        # 历史累积：本次每张都落盘到 temp/wm_compare_hist/default/，序号 5 位递增，
        # 文件名形如 00007_153012_0.png（序号_时刻_批内第 i 张），字典序即时间序。
        # 固定单一批次目录 —— 不做"每次运行一组"，历史就是一条连续的图带。
        batch = "default"
        folder = _hist_dir(batch, create=True)
        seq = _next_seq(folder)
        ts = time.strftime("%H%M%S")
        for i in range(images.shape[0]):
            arr = (images[i].detach().cpu().numpy() * 255.0).clip(0, 255).astype(np.uint8)
            PILImage.fromarray(arr).save(os.path.join(folder, f"{seq:05d}_{ts}_{i}.png"))
            seq += 1

        # 上限保护：超了从最旧的删起（history_max 可在节点上改）
        try:
            limit = max(1, min(100, int(history_max)))
        except (TypeError, ValueError):
            limit = 20
        files = _hist_files(folder)
        if len(files) > limit:
            for old in files[: len(files) - limit]:
                try:
                    os.remove(os.path.join(folder, old))
                except OSError:
                    pass
            files = _hist_files(folder)

        # 返回整段历史（含本次），前端据此把"上一张 vs 当前张"自动配成 A/B
        hist = [{"filename": f, "subfolder": f"{HIST_SUBDIR}/{batch}", "type": "temp"} for f in files]
        return {"ui": {"bypassed_images": hist, "prefix": [filename_prefix],
                       "batch": [batch], "total": [len(hist)]}}


@PromptServer.instance.routes.post("/wm_compare/save")
async def wm_compare_save(request):
    post_data = await request.json()
    filename = post_data.get("filename")
    prefix = post_data.get("prefix", "wm_compare/comparison")
    # 历史图在 temp 的子目录里（wm_compare_hist/<批次>），复制时必须带上，
    # 否则找不到源文件。
    subfolder = str(post_data.get("subfolder", "") or "")

    temp_dir = os.path.abspath(folder_paths.get_temp_directory())
    src_path = os.path.join(temp_dir, os.path.basename(str(filename or "")))
    if subfolder:
        src_path = os.path.join(temp_dir, subfolder, os.path.basename(str(filename or "")))
    if os.path.commonpath((os.path.abspath(src_path), temp_dir)) != temp_dir:
        return web.json_response({"status": "error", "message": "Invalid path"}, status=403)

    if not os.path.exists(src_path):
        return web.json_response({"status": "error", "message": "File not found in temp"}, status=404)

    full_output_folder, file_prefix, counter, subfolder, _ = folder_paths.get_save_image_path(
        prefix, folder_paths.get_output_directory(), 1, 1
    )

    # Required trailing underscore so ComfyUI's scanner recognizes the file
    new_filename = f"{file_prefix}_{counter:05d}_.png"
    dst_path = os.path.join(full_output_folder, new_filename)

    os.makedirs(full_output_folder, exist_ok=True)
    shutil.copy2(src_path, dst_path)

    return web.json_response({"status": "success", "file": new_filename})


@PromptServer.instance.routes.post("/wm_compare/hist/delete")
async def wm_compare_hist_delete(request):
    """删掉历史里的一张（缩略图上的 ×）。只允许本批次目录内的 png。"""
    post_data = await request.json()
    batch = _safe_batch(post_data.get("batch"))
    name = os.path.basename(str(post_data.get("filename") or ""))
    if not name.lower().endswith(".png"):
        return web.json_response({"status": "error", "message": "Not a png"}, status=400)

    folder = _hist_dir(batch)
    path = os.path.join(folder, name)
    if os.path.commonpath((os.path.abspath(path), os.path.abspath(folder))) != os.path.abspath(folder):
        return web.json_response({"status": "error", "message": "Invalid path"}, status=403)

    try:
        os.remove(path)
    except FileNotFoundError:
        return web.json_response({"status": "ok", "deleted": False})
    except OSError as e:
        return web.json_response({"status": "error", "message": str(e)}, status=500)
    return web.json_response({"status": "ok", "deleted": True})


@PromptServer.instance.routes.post("/wm_compare/hist/clear")
async def wm_compare_hist_clear(request):
    """清空整个批次的历史（底部 Clear 按钮）。"""
    post_data = await request.json()
    batch = _safe_batch(post_data.get("batch"))
    folder = _hist_dir(batch)
    removed = 0
    for f in _hist_files(folder):
        try:
            os.remove(os.path.join(folder, f))
            removed += 1
        except OSError:
            pass
    return web.json_response({"status": "ok", "removed": removed, "batch": batch})


NODE_CLASS_MAPPINGS = {"WM Image Compare": WMImageCompare}
NODE_DISPLAY_NAME_MAPPINGS = {"WM Image Compare": "🖼️ 图像对比"}
