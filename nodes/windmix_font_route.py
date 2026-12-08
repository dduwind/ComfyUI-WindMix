# 计时胶囊的字体路由（无节点，只注册一条 HTTP 路由）。
#
# 来历：这段原本住在 Fancy_Timer_Node.py（那个节点已删除）。顶栏的 Execution Timer
# 胶囊仍然要用 <plugin>/Font/DS-Digital-Bold.ttf 显示七段数字，而 ComfyUI 的
# /extensions/ 只服务 web/ 子目录、浏览器够不到顶层 Font/，所以必须保留这条路由。
# 现在它独立成一个模块 —— 没有 NODE_CLASS_MAPPINGS，__init__.py 里照常 import 就行。

import os
from server import PromptServer
from aiohttp import web


@PromptServer.instance.routes.get("/windmix/font/{filename}")
async def windmix_serve_font(request):
    """Serve a font file from <plugin>/Font/ by filename (no path traversal)."""
    filename = request.match_info.get("filename", "")
    if not filename or ".." in filename or "/" in filename or "\\" in filename:
        return web.Response(status=400, text="invalid filename")
    plugin_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    font_path = os.path.join(plugin_root, "Font", filename)
    if not os.path.isfile(font_path):
        return web.Response(status=404, text="font not found")
    return web.FileResponse(font_path)
