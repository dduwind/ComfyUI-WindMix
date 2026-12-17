import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const saveIconSVG = `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"></path><polyline points="17 21 17 13 7 13 7 21"></polyline><polyline points="7 3 7 8 15 8"></polyline></svg>`;
const checkIconSVG = `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>`;
const delIconSVG = `<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12"></path></svg>`;

// 缩略图 / 画布上的标号：用数字（第几张），不用 A/B/C。
// 字母算到第 26 张之后就变成 [ \ ] ^ 这类乱字符，历史上限放开到 100 时会崩。
const frameLabel = (i) => String(i + 1);

app.registerExtension({
    name: "WM.ImageCompare",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name === "WM Image Compare") {
            nodeType.prototype.onExecuted = function(message) {
                const self = this;

                // Clean up old widget to prevent duplicates
                if (this.widgets) {
                    const pos = this.widgets.findIndex((w) => w.name === "wm_ui_root");
                    if (pos !== -1) {
                        this.widgets[pos].onRemove?.();
                        this.widgets.splice(pos, 1);
                    }
                }

                // Main Container
                const container = document.createElement("div");
                container.style.cssText = "display:flex; flex-direction:column; width:100%; height:100%; background:#1a1a1a; overflow:hidden;";

                // 历史累积模式：后端返回的是 temp/wm_compare_hist/<批次>/ 里的
                // 整段历史（含本次），所以这里天然就能"上一张 vs 当前张"。
                let imageList = (message.bypassed_images || message.images || []).slice();
                const prefix = message.prefix ? message.prefix[0] : "wm_compare/comparison";
                const histBatch = message.batch ? message.batch[0] : "default";

                let imgBIndex = Math.max(0, imageList.length - 1);       // 当前这张
                let imgAIndex = Math.max(0, imageList.length - 2);       // 上一张
                let isVertical = false;
                let isDifference = false;
                let zoom = 1.0;
                let panX = 0, panY = 0;
                let sliderPos = 0.5;
                let thumbSize = 100;
                let autoFit = true; // Tracks if the image should scale with the node

                let imageUrls = imageList.map(img =>
                    api.apiURL(`/view?filename=${encodeURIComponent(img.filename)}&type=${img.type}&subfolder=${encodeURIComponent(img.subfolder || "")}`)
                );

                // API Call logic
                const saveToOutput = async (imgObj, btnElem) => {
                    btnElem.innerHTML = saveIconSVG;
                    btnElem.style.background = "#ff9900";
                    try {
                        const response = await api.fetchApi("/wm_compare/save", {
                            method: "POST",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({ filename: imgObj.filename, subfolder: imgObj.subfolder || "", prefix: prefix })
                        });
                        if (response.ok) {
                            btnElem.innerHTML = checkIconSVG;
                            btnElem.style.background = "#3574f0";
                        }
                    } catch(e) {
                        btnElem.textContent = "!";
                        btnElem.style.background = "#dc3545";
                    }
                    setTimeout(() => {
                        btnElem.innerHTML = saveIconSVG;
                        btnElem.style.background = "#444";
                    }, 2000);
                };

                // TOP SECTION
                const topSection = document.createElement("div");
                topSection.style.cssText = "display:flex; flex-direction:column; background:#252525; border-bottom:1px solid #333; flex-shrink:0;";

                const filmstrip = document.createElement("div");
                filmstrip.style.cssText = "display:block; overflow-x:auto; padding:8px; scrollbar-width: thin;";

                const filmstripInner = document.createElement("div");
                filmstripInner.style.cssText = "display:flex; gap:8px; justify-content:center; width:max-content; min-width:100%; margin:0 auto;";

                // 删掉历史里的一张：先让后端真删 temp 文件，再就地更新列表与选中态。
                // 后端没删成也照样从界面移除 —— 下次执行会按目录重新同步。
                const deleteFrame = async (i) => {
                    const img = imageList[i];
                    const wasA = (i === imgAIndex), wasB = (i === imgBIndex);
                    try {
                        await api.fetchApi("/wm_compare/hist/delete", {
                            method: "POST",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({ batch: histBatch, filename: img.filename })
                        });
                    } catch (e) { /* ignore */ }
                    imageList.splice(i, 1);
                    imageUrls.splice(i, 1);
                    const n = imageList.length;
                    if (n === 0) {
                        imgAIndex = imgBIndex = 0;
                        imgA.src = ""; imgB.src = "";
                        ctx.clearRect(0, 0, viewW, viewH);
                        renderFilmstrip();
                        return;
                    }
                    if (wasB) {                        // 删的是当前张 → 退回末尾两张
                        imgBIndex = n - 1;
                        imgAIndex = Math.max(0, n - 2);
                    } else {                           // 删的是别的 → 索引左移，正在看的不跳
                        if (imgAIndex > i) imgAIndex--;
                        if (imgBIndex > i) imgBIndex--;
                        if (wasA) imgAIndex = Math.max(0, imgBIndex - 1);
                        if (imgAIndex === imgBIndex && n > 1) imgAIndex = Math.max(0, imgBIndex - 1);
                    }
                    renderFilmstrip();
                    updateImages();
                };

                const renderFilmstrip = () => {
                    filmstripInner.innerHTML = "";
                    if (imageList.length === 0) {
                        const empty = document.createElement("div");
                        empty.textContent = "暂无历史图 — 出图后会重新累积";
                        empty.style.cssText = "padding:14px 18px; color:#888; font-size:12px;";
                        filmstripInner.appendChild(empty);
                        return;
                    }
                    imageUrls.forEach((url, i) => {
                        const wrapper = document.createElement("div");
                        const borderColor = (i === imgBIndex) ? "#5555ff" : (i === imgAIndex ? "#ff5555" : "#444");
                        wrapper.style.cssText = `display:flex; flex-direction:column; background:#111; border:2px solid ${borderColor}; min-width:${thumbSize}px; transition: border 0.2s;`;

                        const img = new Image();
                        img.src = url;
                        img.style.cssText = `width:${thumbSize}px; height:${thumbSize}px; object-fit:contain; cursor:pointer;`;
                        img.onclick = () => {
                            if (i !== imgBIndex) { imgAIndex = imgBIndex; imgBIndex = i; renderFilmstrip(); updateImages(); }
                        };

                        const bottomBar = document.createElement("div");
                        bottomBar.style.cssText = "display:flex; justify-content:space-between; align-items:center; background:#222; padding:2px 4px;";

                        const label = document.createElement("div");
                        label.textContent = frameLabel(i);
                        label.title = `第 ${frameLabel(i)} 张`;
                        label.style.cssText = "font-size:11px; color:#ccc; font-weight:bold;";

                        const saveBtn = document.createElement("button");
                        saveBtn.innerHTML = saveIconSVG;
                        saveBtn.title = "存到 output（按上面的文件名前缀）";
                        saveBtn.style.cssText = "background:#444; color:white; border:none; border-radius:3px; padding:3px 6px; cursor:pointer; display:flex; align-items:center; justify-content:center; transition: background 0.2s;";
                        saveBtn.onclick = (e) => { e.stopPropagation(); saveToOutput(imageList[i], saveBtn); };

                        // × 只删 temp 里的历史缓存，不动 output，也不影响已保存的图
                        const delBtn = document.createElement("button");
                        delBtn.innerHTML = delIconSVG;
                        delBtn.title = "从历史里删掉这张（只删 temp 缓存，不影响 output）";
                        delBtn.style.cssText = "background:#442222; color:#e88; border:none; border-radius:3px; padding:3px 4px; cursor:pointer; display:flex; align-items:center; justify-content:center; transition: background 0.2s;";
                        delBtn.onclick = (e) => { e.stopPropagation(); deleteFrame(i); };

                        const tools = document.createElement("div");
                        tools.style.cssText = "display:flex; gap:3px;";
                        tools.appendChild(saveBtn);
                        tools.appendChild(delBtn);

                        bottomBar.appendChild(label);
                        bottomBar.appendChild(tools);
                        wrapper.appendChild(img);
                        wrapper.appendChild(bottomBar);
                        filmstripInner.appendChild(wrapper);
                    });
                };

                // Thumbnail Size Controls
                const sliderContainer = document.createElement("div");
                sliderContainer.style.cssText = "display:flex; justify-content:center; align-items:center; padding:0 8px 8px 8px;";

                const sizeSlider = document.createElement("input");
                sizeSlider.type = "range"; sizeSlider.min = "60"; sizeSlider.max = "800"; sizeSlider.value = thumbSize;
                sizeSlider.style.width = "150px";
                sizeSlider.style.accentColor = "#3574f0";

                const updateThumbSize = (val) => {
                    thumbSize = Math.max(60, Math.min(800, val));
                    sizeSlider.value = thumbSize;
                    renderFilmstrip();
                };

                sizeSlider.oninput = (e) => updateThumbSize(e.target.value);

                // Wheel support for filmstrip (Horizontal Scroll + Ctrl/Zoom)
                filmstrip.onwheel = (e) => {
                    if (e.ctrlKey) {
                        e.preventDefault();
                        updateThumbSize(Number(thumbSize) + (e.deltaY > 0 ? -15 : 15));
                    } else if (e.deltaY !== 0) {
                        e.preventDefault();
                        filmstrip.scrollLeft += e.deltaY;
                    }
                };

                sliderContainer.appendChild(sizeSlider);
                filmstrip.appendChild(filmstripInner);
                topSection.appendChild(filmstrip);
                topSection.appendChild(sliderContainer);
                container.appendChild(topSection);

                // CANVAS WRAPPER
                const canvasWrapper = document.createElement("div");
                canvasWrapper.style.cssText = "flex:1; display:flex; overflow:hidden; position:relative; min-height:200px;";

                const canvas = document.createElement("canvas");
                canvas.style.cssText = "background:#000; cursor:crosshair; width:100%; height:100%; display:block;";
                canvasWrapper.appendChild(canvas);
                container.appendChild(canvasWrapper);

                const ctx = canvas.getContext("2d");
                // 缩小适配时用高质量插值，避免默认低质量采样把原图缩糊
                ctx.imageSmoothingEnabled = true;
                ctx.imageSmoothingQuality = "high";
                const imgA = new Image(); const imgB = new Image();

                // 高分屏适配：canvas 的 backing store 尺寸 = CSS 尺寸 × devicePixelRatio，
                // 再用 setTransform(dpr) 把绘制坐标统一成 CSS 逻辑像素。
                // 否则在 125%/150% 缩放的屏幕上画布只有 1× 像素，图会被拉软（比原图糊）。
                let viewW = 0, viewH = 0, curDpr = 1;
                const syncCanvas = (w, h) => {
                    const dpr = Math.max(1, window.devicePixelRatio || 1);
                    viewW = w; viewH = h; curDpr = dpr;
                    canvas.width = Math.max(1, Math.round(w * dpr));
                    canvas.height = Math.max(1, Math.round(h * dpr));
                    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
                };

                const resetView = () => {
                    if (!imgA.naturalWidth || viewW === 0) return;
                    const scaleX = viewW / imgA.naturalWidth;
                    const scaleY = viewH / imgA.naturalHeight;
                    zoom = Math.min(scaleX, scaleY) * 0.98;
                    panX = 0; panY = 0;
                    autoFit = true; // Lock image sizing to node resizing
                    draw();
                };

                const draw = () => {
                    if (viewW === 0 || viewH === 0) return;
                    // 窗口被拖到不同 DPI 的显示器时，dpr 变了但 CSS 尺寸没变 → 重配画布
                    const dprNow = Math.max(1, window.devicePixelRatio || 1);
                    if (dprNow !== curDpr) syncCanvas(viewW, viewH);

                    ctx.clearRect(0, 0, viewW, viewH);
                    if (!imgA.complete || !imgB.complete || !imgA.naturalWidth) return;

                    const drawLayer = (img, clipArea = null) => {
                        ctx.save();
                        if (clipArea) { ctx.beginPath(); ctx.rect(clipArea.x, clipArea.y, clipArea.w, clipArea.h); ctx.clip(); }
                        let dw = img.naturalWidth * zoom; let dh = img.naturalHeight * zoom;
                        const dx = (viewW - dw) / 2 + panX; const dy = (viewH - dh) / 2 + panY;
                        ctx.drawImage(img, dx, dy, dw, dh);
                        ctx.restore();
                    };

                    if (isDifference) {
                        drawLayer(imgA);
                        ctx.globalCompositeOperation = "difference";
                        drawLayer(imgB);
                        ctx.globalCompositeOperation = "source-over";
                    } else {
                        drawLayer(imgB);
                        const clip = isVertical ? { x:0, y:0, w:viewW, h:viewH * sliderPos } : { x:0, y:0, w:viewW * sliderPos, h:viewH };
                        drawLayer(imgA, clip);

                        ctx.strokeStyle = "rgba(128,128,128,0.8)"; ctx.lineWidth = 1; ctx.beginPath();
                        if (isVertical) { ctx.moveTo(0, viewH * sliderPos); ctx.lineTo(viewW, viewH * sliderPos); }
                        else { ctx.moveTo(viewW * sliderPos, 0); ctx.lineTo(viewW * sliderPos, viewH); }
                        ctx.stroke();

                        ctx.font = "bold 20px Arial"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
                        ctx.lineWidth = 3; ctx.strokeStyle = "black"; ctx.fillStyle = "white";
                        const labelA = frameLabel(imgAIndex); const labelB = frameLabel(imgBIndex);

                        const padX = 25; const padY = 20;

                        if (isVertical) {
                            const lineY = viewH * sliderPos;
                            const safeX = viewW - padX - 10;
                            ctx.strokeText(labelA, safeX, lineY - padY); ctx.fillText(labelA, safeX, lineY - padY);
                            ctx.strokeText(labelB, safeX, lineY + padY); ctx.fillText(labelB, safeX, lineY + padY);
                        } else {
                            const lineX = viewW * sliderPos;
                            const safeY = viewH - padY - 10;
                            ctx.strokeText(labelA, lineX - padX, safeY); ctx.fillText(labelA, lineX - padX, safeY);
                            ctx.strokeText(labelB, lineX + padX, safeY); ctx.fillText(labelB, lineX + padX, safeY);
                        }
                    }
                };

                let isPanning = false;

                canvas.onmousemove = (e) => {
                    if (isPanning) {
                        panX += e.movementX; panY += e.movementY;
                    } else if (!isDifference) {
                        const rect = canvas.getBoundingClientRect();
                        if (rect.width > 0 && rect.height > 0) {
                            sliderPos = isVertical ? (e.clientY - rect.top) / rect.height : (e.clientX - rect.left) / rect.width;
                        }
                    }
                    draw();
                };

                canvas.onmouseleave = () => { if (!isDifference && !isPanning) { sliderPos = 0.5; draw(); } };

                canvas.onwheel = (e) => {
                    e.preventDefault();
                    autoFit = false; // User zoomed manually, break the auto-fit behavior
                    zoom = Math.min(Math.max(zoom * (e.deltaY > 0 ? 0.9 : 1.1), 0.05), 20);
                    draw();
                };

                canvas.onmousedown = (e) => {
                    if(e.button === 0) {
                        isPanning = true;
                        autoFit = false; // User panned manually, break the auto-fit behavior
                    }
                };
                window.addEventListener("mouseup", () => isPanning = false);

                const updateImages = () => {
                    imgA.src = imageUrls[imgAIndex]; imgB.src = imageUrls[imgBIndex];
                    imgA.onload = () => { if (autoFit) resetView(); else draw(); };
                    imgB.onload = draw;
                };

                const ro = new ResizeObserver((entries) => {
                    for (let entry of entries) {
                        const { width, height } = entry.contentRect;
                        if (width > 0 && height > 0) {
                            syncCanvas(width, height);
                            // If autoFit is true, auto-scale the image. If false, retain user's custom zoom.
                            if (autoFit && imgA.naturalWidth) resetView(); else draw();
                        }
                    }
                });
                ro.observe(canvasWrapper);

                // FOOTER SECTION
                const footer = document.createElement("div");
                footer.style.cssText = "display:flex; gap:4px; padding:6px; background:#252525; flex-shrink:0; border-top:1px solid #333;";
                const btn = (txt, fn) => {
                    const b = document.createElement("button"); b.textContent = txt;
                    b.style.cssText = "flex:1; padding:8px; font-size:12px; font-weight:bold; cursor:pointer; background:#444; color:white; border:none; border-radius:3px; transition: background 0.2s;";
                    b.onmouseover = () => { if (!b.dataset.armed) b.style.background = "#555"; }
                    b.onmouseout = () => { if (b.textContent !== "Saved All!" && !b.dataset.armed) b.style.background = "#444"; }
                    b.onclick = fn; return b;
                };

                footer.appendChild(btn("Reset View", resetView));
                footer.appendChild(btn("Flip Axis", () => { isVertical = !isVertical; draw(); }));
                footer.appendChild(btn("Toggle Diff", () => { isDifference = !isDifference; draw(); }));

                const saveAllBtn = btn("Save All", async () => {
                    saveAllBtn.textContent = "Saving...";
                    saveAllBtn.style.background = "#ff9900";
                    for (const img of imageList) await saveToOutput(img, document.createElement("div"));
                    saveAllBtn.textContent = "Saved All!";
                    saveAllBtn.style.background = "#3574f0";
                    setTimeout(() => { saveAllBtn.textContent = "Save All"; saveAllBtn.style.background = "#444"; }, 2000);
                });
                footer.appendChild(saveAllBtn);

                // 清空整段历史：第一下只是"上膛"变 Sure?，3 秒内再点一下才真清，
                // 避免手滑把攒了半天的对比全删掉。
                const clearBtn = btn("Clear Hist", async () => {
                    if (!clearBtn.dataset.armed) {
                        clearBtn.dataset.armed = "1";
                        clearBtn.textContent = "Sure?";
                        clearBtn.style.background = "#a33";
                        setTimeout(() => {
                            if (clearBtn.dataset.armed) {
                                delete clearBtn.dataset.armed;
                                clearBtn.textContent = "Clear Hist";
                                clearBtn.style.background = "#444";
                            }
                        }, 3000);
                        return;
                    }
                    delete clearBtn.dataset.armed;
                    clearBtn.textContent = "Clearing...";
                    try {
                        await api.fetchApi("/wm_compare/hist/clear", {
                            method: "POST",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({ batch: histBatch })
                        });
                    } catch (e) { /* ignore */ }
                    imageList.length = 0;
                    imageUrls.length = 0;
                    imgAIndex = imgBIndex = 0;
                    imgA.src = ""; imgB.src = "";
                    ctx.clearRect(0, 0, viewW, viewH);
                    renderFilmstrip();
                    clearBtn.textContent = "Cleared";
                    clearBtn.style.background = "#3574f0";
                    setTimeout(() => { clearBtn.textContent = "Clear Hist"; clearBtn.style.background = "#444"; }, 1500);
                });
                footer.appendChild(clearBtn);

                container.appendChild(footer);

                renderFilmstrip();
                updateImages();

                this.addDOMWidget("wm_ui_root", "ui", container, { serialize: false, hideOnZoom: false });
                setTimeout(() => self.setSize([Math.max(self.size[0], 600), Math.max(self.size[1], 700)]), 50);
            };
        }
    }
});
