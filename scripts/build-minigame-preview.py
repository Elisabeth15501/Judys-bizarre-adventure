#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
从 index.html 抽取真实的 CSS + 全部小游戏 render，生成独立预览版面 minigame-preview.html。
保证预览与正式游戏 1:1（同一份 CSS、同一份逻辑），不手抄。
标签由 MINIGAMES[id] 自动发现；玩法指示优先用正式游戏 render 里的 spec.howto。
用法：python scripts/build-minigame-preview.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "index.html")
OUT = os.path.join(ROOT, "minigame-preview.html")

s = open(SRC, encoding="utf-8").read()

def grab(start_marker, end_marker, label):
    i = s.find(start_marker)
    if i < 0:
        raise RuntimeError("找不到起始标记: " + label + " :: " + start_marker[:60])
    j = s.find(end_marker, i)
    if j < 0:
        raise RuntimeError("找不到结束标记: " + label + " :: " + end_marker[:60])
    return s[i:j]

# 1) :root 变量块（含主题），到 --sans 定义结束那一段
css_vars = grab(":root{", "body{", "root vars")
# 2) 小游戏 CSS 段：从注释到「窄屏」注释前（含 .hidden）
css_mg = grab("/* ---------- 小游戏覆盖层 ---------- */", "/* ---------- 窄屏 ---------- */", "minigame css")
# 响应式里对 mg 的微调：直接手写等价规则（预览自己的 media 已覆盖大部分）
resp_mg = "  .mg-head h2{font-size:15px;letter-spacing:1px}\n  .mg-grid{grid-template-columns:1fr}\n  .mg-btn{min-height:40px;padding:9px 14px}\n  .mg-status{font-size:11.5px;gap:8px}"

# 3) JS：工具函数 + 两个小游戏实现（从 mEl 定义到 ting-shu 结束，即“/* ---- 第 1 日 ---- */”之前）
js_mg = grab("  function mEl(cls, html){", "  /* ---- 第 1 日 ---- */", "minigame js")

# 4) 用 docs/29 的新玩法指示替换两个 mg-head 的旧 <p>（做成多行"玩法指示"块）
#    新文案见 docs/29-小游戏玩法指示文案.md §1/§2，4 行动词开头。
YIN_HOWTO = (
    "翻卡：点开卡片看细节，逐张核对身长、年貌、手、印、期限这五处。<br>"
    "记疑：在「记下矛盾」与「划掉」之间取舍，找出三处对不上的地方；记错或误划真线索各扣一次疏忽余量，扣满两次盘查失败。<br>"
    "收手：记满三处，点「收手结算」。<br>"
    "所得：拿到「假路引」线索——第 6 日指认内应时多一张硬证据；记到四处还能拿到「滞留待命」。"
)
SHU_HOWTO = (
    "往下听：点「继续」逐句听，共十句。<br>"
    "记句：听到不对劲的话，点句末圆点记下，再点一次取消。<br>"
    "回想：听完点「回想一下」；记对三句才算听懂，记错两句以上会涨暴露。<br>"
    "所得：拿到「说书人的法子」——往后几日同样的疯能少露破绽；听懂三句，第 8 日还有一种更稳的演法。"
)

# 兼容旧版：仅当正式游戏还没把玩法指示写进 spec.howto 时，才在预览侧补一版。
# 技术侧已按新结构把 howto 放进每个 MINIGAMES[id] 后，这两段会自然失效（旧字符串不存在）。
old_yin_p = '<p>张玉把人堵在巷口。你借口盘查，翻他的路引。<b>五处可疑，找出三处即通过。</b>点开一张卡看细节，再决定记下还是划掉。</p>'
if old_yin_p in js_mg:
    js_mg = js_mg.replace(old_yin_p, '<p><b>玩法指示</b><br>' + YIN_HOWTO + '</p>', 1)

old_shu_p = '<p>台上那人拍了一记醒木，说「今日不说五代，说个近事」。<b>听着不对劲的句子，点句末的圆点记下来。</b></p>'
if old_shu_p in js_mg:
    js_mg = js_mg.replace(old_shu_p, '<p><b>玩法指示</b><br>' + SHU_HOWTO + '</p>', 1)

# mg-head p 需要更大行距容纳 4 行
extra_css = "\n.mg-head .howto{line-height:1.75}\n.mg-head p b{letter-spacing:2px;color:#3F6B4C}"

html = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>小游戏预览 · 北平十四日</title>
<style>
__CSS_VARS__
body{margin:0;background:var(--ink);color:var(--paper);font-family:var(--sans);min-height:100vh}
__CSS_MG__
/* ---------- 预览版面外壳（仅预览用，正式游戏里没有） ---------- */
.prev-bar{position:sticky;top:0;z-index:50;display:flex;align-items:center;gap:10px;flex-wrap:wrap;
  padding:12px 16px;background:#0a120e;border-bottom:1px solid var(--gold-dim)}
.prev-bar h1{font:500 17px/1.4 var(--serif);letter-spacing:3px;color:var(--gold-hi);margin:0 12px 0 0}
.tab{border:1px solid var(--gold-dim);background:transparent;color:var(--paper);
  padding:8px 16px;font:500 13px var(--serif);letter-spacing:2px;border-radius:2px;cursor:pointer}
.tab:hover{border-color:var(--gold)}
.tab.on{background:var(--gold);color:#241c0e;border-color:var(--gold)}
.prev-note{margin-left:auto;font-size:11.5px;color:rgba(217,211,190,.5)}
.mg-overlay{position:fixed;inset:0;display:none;align-items:flex-start;justify-content:center;
  padding:max(16px,3vh) 12px;background:rgba(3,6,5,.86);z-index:20;overflow-y:auto}
.mg-overlay.show{display:flex}
.mg-sheet{width:min(860px,100%);background:var(--paper);color:var(--paper-ink);padding:22px 26px 26px;
  border:1px solid var(--gold-dim);box-shadow:0 24px 70px rgba(0,0,0,.6)}
@media(max-width:720px){.mg-sheet{padding:18px 16px 20px}.mg-head h2{font-size:15px;letter-spacing:1px}
  .mg-grid{grid-template-columns:1fr}.mg-btn{min-height:40px}.mg-status{font-size:11.5px}}
/* 预览页把覆盖层改成静态容器内展示 */
#stage{padding:16px;max-width:900px;margin:0 auto}
#stage .mg-overlay{position:static;background:none;padding:0;display:flex;overflow:visible}
#stage .mg-sheet{width:100%}
</style>
</head>
<body>
<div class="prev-bar">
  <h1>小游戏预览 · 北平十四日</h1>
  <span id="tabs"></span>
  <span class="prev-note">真实版面与逻辑，可直接点着试手感</span>
</div>
<div id="stage"></div>
<script>
/* 预览页的最小全局桩：正式游戏里这些由主流程提供 */
window.BB = { S:{}, mgCalls:0, autopass:null };
__JS_MG__
/* 标签动态生成：自动发现 index.html 里所有 MINIGAMES[id]，无需手改 */
var MG_LABELS = {
  "yan-yin":"甲 · 验引", "ting-shu":"丁 · 听书", "bian-chao":"丙 · 辨钞",
  "xiao-geng":"戊 · 校更", "chai-zi":"己 · 拆字", "qie-cao":"窃草", "dian-mao":"点卯"
};
var MG_ORDER = ["yan-yin","ting-shu","bian-chao","xiao-geng","chai-zi","qie-cao","dian-mao"];
(function buildTabs(){
  var host = document.getElementById("tabs");
  var ids = Object.keys(MINIGAMES);
  ids.sort(function(a,b){
    var ia = MG_ORDER.indexOf(a), ib = MG_ORDER.indexOf(b);
    return (ia<0?99:ia) - (ib<0?99:ib);
  });
  ids.forEach(function(id,i){
    var b = document.createElement("button");
    b.className = "tab" + (i===0?" on":"");
    b.dataset.id = id;
    b.textContent = MG_LABELS[id] || id;
    host.appendChild(b);
  });
})();
/* 预览壳：把小游戏直接渲染进 #stage，不走全屏遮罩 */
function preview(id){
  var stage = document.getElementById("stage");
  stage.innerHTML = "";
  var spec = MINIGAMES[id];
  var node = spec.render(function(r){
    var b = document.createElement("div");
    b.style.cssText = "margin-top:14px;padding:12px 14px;background:#eaf2e2;border:1px solid #3f6b4c;font:13px var(--serif)";
    b.textContent = "结算回传（正式游戏里到此回到主线）：" + JSON.stringify(r);
    stage.appendChild(b);
  });
  var ov = document.createElement("div");
  ov.className = "mg-overlay show";
  var sh = document.createElement("div");
  sh.className = "mg-sheet";
  sh.appendChild(node);
  ov.appendChild(sh);
  stage.appendChild(ov);
  window.scrollTo(0,0);
}
document.querySelectorAll(".tab").forEach(function(t){
  t.addEventListener("click", function(){
    document.querySelectorAll(".tab").forEach(function(x){x.classList.remove("on")});
    t.classList.add("on");
    preview(t.dataset.id);
  });
});
/* 默认打开按 MG_ORDER 排好序的第一个标签，新增小游戏后无需手改 */
var firstTab = document.querySelector("#tabs .tab");
if (firstTab) preview(firstTab.dataset.id);
</script>
</body>
</html>
'''

html = (html.replace("__CSS_VARS__", css_vars)
            .replace("__CSS_MG__", css_mg + "\n" + resp_mg + extra_css)
            .replace("__JS_MG__", js_mg))

open(OUT, "w", encoding="utf-8").write(html)
print("生成:", OUT, round(len(html.encode()) / 1024, 1), "KB")
