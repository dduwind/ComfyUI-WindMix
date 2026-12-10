# ComfyUI-WindMix — a curated bundle of nodes the user actually uses,
# collected from various third-party ComfyUI plugins so the originals can
# be uninstalled.
#
# Checkpoint / UNET loaders by name (ported from an external name-loader plugin):
#   - WindMix_CheckpointLoaderWithName  (windmix_modelloaderwithname.py)
#   - WindMix_UNETLoaderWithName        (windmix_modelloaderwithname.py)
#   - Wind_WildcardConcat_Dynamic    (wind_wildcardconcat_dynamic.py + web/wind_wildcard_concat.js)
#
# 第二批，来自 ComfyUI-CRT-Nodes：
#   - FancyTimerNode 已删除（用户改用顶栏的 Execution Timer 胶囊）。
#     它的字体路由和字体加载逻辑分别并进了 api.py（/windmix/font/<file>）与
#     web/windmix_timer_widget.js —— 胶囊仍然要那份 DS-Digital 字体。
#
# Own additions (not lifted from other plugins):
#   - WindMix_PromptGroups  (windmix_promptgroups.py) — promptLine-style batch
#     prompt node, but groups are split by an explicit separator line ("---")
#     so one group may span multiple lines/paragraphs.
#
# Third batch, from ComfyUI-Studio-Suite:
#   - WMPromptOutput / WMPromptPositiveOutput / WMPromptNegativeOutput
#     (renamed from Studio-Suite's PromptStudio* so both plugins can coexist;
#      ComfyUI node type names are global — a duplicate is silently overwritten)
#     (prompt_studio/ package: nodes.py + api.py HTTP routes + web/js/prompt_studio/*)
#   - The package's __init__ registers its routes on import; we import it as a
#     top-level subpackage and merge its node mappings below.
#
# Fourth batch, from efficiency-nodes-comfyui (prefixed ⚡ to coexist with the
# original plugin, which the user keeps until satisfied):
#   - ⚡ Efficient Loader / ⚡ KSampler (Efficient) / ⚡ KSampler Adv. (Efficient)
#   - ⚡ XY Plot + ⚡ XY Input: LoRA Plot（⚡ XY Input: LoRA 已删除，改由 WindMixLoraXY 提供）
#   - ⚡ DiT Efficient Loader (NEW) — loads separated-file DiT models
#     (Anima / Z-Image / ZiB / Krea-2) and drops into KSampler (Efficient).
#   - （⚡ XY Input: UNet Model 已删除：功能由 📊 XY 输入: UNet 覆盖；
#      📊 XY 输入: Checkpoint 由 WindMixCkptXY 提供，两者共用同一套前端界面）
#   - ⚡ 模型组合加载器 (NEW, windmix_model_set_loader.py) — 参考 ComfyUI-TJ_NODE 的
#     model_set_loader：分别选 unet/clip/vae，委托原生 UNETLoader/CLIPLoader/VAELoader
#     一次性输出 MODEL+CLIP+VAE，每槽位支持 [none]，支持 GGUF 与 dtype。
#   - All XY-Plot nodes (⚡ XY Plot / LoRA Plot + 📊 XY 输入: LoRA/UNet/UNet2/Checkpoint)
#     live in nodes/windmix_xy_plot_nodes.py (plot engine) + nodes/windmix_xy_inputs.py (axes),
#     both imported directly in NODE_MODULES below. The stitched grid is exposed
#     by the KSampler nodes' "XY Plot" output pin (the old standalone
#     ⚡ XY 图表拼接 node was removed).
#   - ⚡prompt studio 合并文本 (NEW, windmix_merge_text.py) — 参考 ComfyUI-ZML-Image 的
#     ZML_MergeText：最多 20 个 forceInput STRING 动态接口 + 可调分隔符，输出
#     「合并文本」(单值) 与「文本列表」(列表)；标点清理函数内联，自包含不依赖 ZML 插件。
#     归类到 ⚡ WindMix/🎨 Prompt Studio。
#   - wind_efficiency_nodes.py needs its siblings wind_utils.py and
#     windmix_adv_encode.py (all flat in `nodes/`), imported as part of the
#     `nodes` package. Renamed from the upstream `efficiency_nodes`/`tsc_utils`
#     to avoid a sys.modules collision with the original efficiency-nodes-comfyui
#     plugin (which keeps those bare module names).

import importlib
import os

# 版本号：与 pyproject.toml 的 [project] version 保持一致（ComfyUI-Manager 读 pyproject，
# 本地排查时读这里，两处别写岔）。
__version__ = "0.9.0"

NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}

# Only the node modules we want to keep.
NODE_MODULES = [
    "windmix_modelloaderwithname",
    "wind_wildcardconcat_dynamic",
    "windmix_promptgroups",
    "wind_efficiency_nodes",
    "windmix_xy_plot_nodes",
    "windmix_lora_nodes",
    "windmix_xy_inputs",
    "windmix_model_set_loader",
    "windmix_merge_text",
    "windmix_preset_text",
    "windmix_resolution",
    "windmix_image_compare",
]

for module_name in NODE_MODULES:
    try:
        mod = importlib.import_module(f".nodes.{module_name}", __name__)
        NODE_CLASS_MAPPINGS.update(getattr(mod, "NODE_CLASS_MAPPINGS", {}))
        NODE_DISPLAY_NAME_MAPPINGS.update(getattr(mod, "NODE_DISPLAY_NAME_MAPPINGS", {}))
    except Exception as e:
        print(f"[WindMix] ERROR loading {module_name}: {e}")

# prompt_studio is a top-level subpackage (kept at the plugin root so its
# __file__-derived storage/web paths resolve correctly). Its __init__ registers
# the HTTP routes on import; we merge its node mappings here.
try:
    prompt_studio_pkg = importlib.import_module(".prompt_studio", __name__)
    NODE_CLASS_MAPPINGS.update(getattr(prompt_studio_pkg, "NODE_CLASS_MAPPINGS", {}))
    NODE_DISPLAY_NAME_MAPPINGS.update(getattr(prompt_studio_pkg, "NODE_DISPLAY_NAME_MAPPINGS", {}))
    # Idempotent; re-call in case PromptServer.instance was not ready at import.
    if hasattr(prompt_studio_pkg, "register_prompt_studio_routes"):
        prompt_studio_pkg.register_prompt_studio_routes()
except Exception as e:
    print(f"[WindMix] ERROR loading prompt_studio: {e}")

# HTTP routes (LoRA metadata.json reader for tag auto-fill, etc.)
try:
    importlib.import_module(".api", __name__)
except Exception as e:
    print(f"[WindMix] ERROR loading api: {e}")

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "__version__"]

# Expose web assets only if the folder exists.
_web_dir = os.path.join(os.path.dirname(__file__), "web")
if os.path.isdir(_web_dir):
    WEB_DIRECTORY = "./web"
    __all__.append("WEB_DIRECTORY")
