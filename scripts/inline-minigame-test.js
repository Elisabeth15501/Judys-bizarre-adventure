// 内联小游戏端到端测试：真正驱动 index.html 里的覆盖层，不靠 autopass。
// 验的是三件最容易出问题的事：
//   ① 覆盖层能不能弹出来、按钮点得动（"点了没反应"是历史事故）
//   ② 结算结果有没有写进 S.clues / S.storyteller
//   ③ 小游戏结束后主流程能不能接着走（不能卡在覆盖层上）
// 用法：node scripts/inline-minigame-test.js   退出码 0 = 通过
const fs = require("fs");
const path = require("path");

const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const code = html.match(/<script>([\s\S]*?)<\/script>/)[1];

/* ---------- 最小 DOM 桩（支持按 class 查找，故可驱动真实覆盖层） ---------- */
function mkEl(tag) {
  const el = {
    tagName: (tag || "div").toUpperCase(),
    _text: "", _html: "", _byClass: {}, _tagCache: {},
    className: "", children: [], _listeners: {},
    dataset: {}, style: {}, scrollTop: 0, scrollHeight: 0, title: "", id: "",
    _attrs: {},
    getAttribute(k) { return this._attrs[k] !== undefined ? this._attrs[k] : null; },
    setAttribute(k, v) { this._attrs[k] = String(v); },
    scrollIntoView() {},
    addEventListener(t, f) { (this._listeners[t] = this._listeners[t] || []).push(f); },
    appendChild(c) { this.children.push(c); return c; },
    click() { (this._listeners.click || []).forEach(f => f({ stopPropagation() {} })); },
    get textContent() {
      // 真浏览器里 textContent 会递归子节点，桩也必须这样，
      // 否则「按钮文字包在 span 里」之后按文字找按钮就全废了
      if (this._text) return this._text;
      if (this.children && this.children.length) return this.children.map(plainText).join("");
      return plainText(this);
    },
    set textContent(v) { this._text = String(v); },
    get innerHTML() {
      let extra = "";
      for (const c of this.children) {
        extra += c._text || "";
        extra += (c.children && c.children.length) ? c.innerHTML : (c._html || "");
      }
      return this._html + extra;
    },
    set innerHTML(v) {
      this._html = String(v);
      this.children = [];
      this._byClass = {};
      this._tagCache = {};
      if (v === "") return;
      const re = /class="([^"]+)"/g;
      let m;
      while ((m = re.exec(v))) {
        m[1].split(/\s+/).filter(Boolean).forEach(c => {
          if (!this._byClass[c]) {
            const child = mkEl("span");
            child.className = c;
            this._byClass[c] = child;
            this.children.push(child);
          }
        });
      }
    },
    querySelector(sel) {
      if (sel && sel[0] === ".") {
        const c = sel.slice(1);
        if (this._byClass[c]) return this._byClass[c];
        for (const ch of this.children) {
          if (ch.className && ch.className.split(/\s+/).includes(c)) return ch;
          if (ch.querySelector) { const r = ch.querySelector(sel); if (r) return r; }
        }
        return null;
      }
      if (!this._tagCache[sel]) {
        const t = mkEl(sel);
        this._tagCache[sel] = t;
        this.children.push(t);
      }
      return this._tagCache[sel];
    },
    querySelectorAll() { return []; }
  };
  Object.defineProperty(el, "classList", {
    value: {
      add(c) { const s = new Set(el.className.split(/\s+/).filter(Boolean)); s.add(c); el.className = [...s].join(" "); },
      remove(c) { el.className = el.className.split(/\s+/).filter(x => x && x !== c).join(" "); },
      contains(c) { return el.className.split(/\s+/).includes(c); },
      toggle(c, on) {
        if (on === undefined) on = !el.className.split(/\s+/).includes(c);
        if (on) this.add(c); else this.remove(c);
        return on;
      }
    }
  });
  return el;
}

const IDS = ["dayLabel","sceneTag","intelBox","speaker","text","hint","dialogue","choices","shiliaoBox","expVal","prepVal","startBtn","overlay","stage"];
const els = {};
IDS.forEach(i => { els[i] = mkEl("div"); });
const body = mkEl("body");
const f1 = mkEl("i"), f2 = mkEl("i");

let reloaded = false;
global.document = {
  body,
  getElementById: i => els[i] || (els[i] = mkEl("div")),
  querySelector: s => (s.includes("expBar") ? f1 : f2),
  createElement: t => mkEl(t)
};
global.window = global;
global.location = { reload(){ reloaded = true; } };

new Function(code)();
const BB = global.BB;

/* ---------- 工具 ---------- */
const results = [];
const check = (name, cond, extra) => results.push({ name, ok: !!cond, extra });

function byClass(root, cls) {
  for (const ch of root.children || []) {
    if (ch.className && ch.className.split(/\s+/).includes(cls)) return ch;
    const r = byClass(ch, cls);
    if (r) return r;
  }
  return null;
}
function allByClass(root, cls, out) {
  out = out || [];
  for (const ch of root.children || []) {
    if (ch.className && ch.className.split(/\s+/).includes(cls)) out.push(ch);
    allByClass(ch, cls, out);
  }
  return out;
}
function plainText(el) {
  if (!el) return "";
  if (el._text) return el._text;
  if (el.children && el.children.length) return el.children.map(plainText).join("");
  return String(el._html || "").replace(/<[^>]+>/g, "");
}
function nodeCount(el) {
  let n = 1;
  for (const ch of el.children || []) n += nodeCount(ch);
  return n;
}
function byText(root, txt) {
  // 文字会同时出现在按钮和它的外层容器上，必须取最深的那个，
  // 否则拿到的是 .mg-sheet 之类的祖先，点它什么也不会发生
  const hits = [];
  (function walk(el) {
    for (const ch of el.children || []) {
      if (plainText(ch).includes(txt)) hits.push(ch);
      walk(ch);
    }
  })(root);
  hits.sort((a, b) => nodeCount(a) - nodeCount(b));
  return hits[0] || null;
}
function overlayEl() {
  return (body.children || []).find(c => c.className && c.className.includes("mg-overlay")) || null;
}
function overlayShown() {
  const o = overlayEl();
  return !!(o && o.className.includes("show"));
}

// 推进对话/选择，直到满足 stop 条件或步数用尽
function advance(stop, maxSteps, pick){
  let n = 0;
  while (n < (maxSteps || 400)) {
    n++;
    if (reloaded) return "reloaded";
    if (stop && stop()) return "stop";
    const btns = els.choices.children || [];
    if (btns.length) {
      const i = pick ? pick(btns) : 0;
      const b = btns[Math.min(i, btns.length - 1)];
      els.choices.children = [];
      b.click();
    } else {
      els.dialogue.click();
    }
  }
  return "maxsteps";
}

/* ---------- 走到第 2 日验引 ---------- */
els.startBtn.click();
check("开始按钮让开场遮罩关闭", els.overlay.className.includes("hidden"));

advance(() => overlayShown() || (els.sceneTag.textContent || "").includes("巷口") && false, 300);
// 继续推进，直到覆盖层出现（验引是被选择的，需先点到那个选项）
let guard = 0;
while (!overlayShown() && guard < 400) {
  guard++;
  const btns = els.choices.children || [];
  if (btns.length) {
    // 第 2 日那个选项是「让张玉把人堵住，查他的路引」
    let idx = 0;
    for (let i = 0; i < btns.length; i++) {
      if ((btns[i]._html || "").includes("查他的路引")) { idx = i; break; }
    }
    const b = btns[idx];
    els.choices.children = [];
    b.click();
  } else {
    els.dialogue.click();
  }
}
check("第 2 日《验引》覆盖层弹出", overlayShown());

const ov = overlayEl();
const sheet = ov ? byClass(ov, "mg-sheet") : null;
check("覆盖层有卡片容器", !!(sheet && byClass(sheet, "mg-cards")));

const cards = sheet ? allByClass(sheet, "mg-card") : [];
check("验引渲染出 6 张核查卡（4 真矛盾 + 2 诱饵）", cards.length === 6, "实际 " + cards.length);

// 点 4 张真矛盾（0 身长 / 2 手 / 3 印 / 4 期限），干扰项 1（年貌）不点
[0, 2, 3, 4].forEach(i => {
  const row = cards[i] && cards[i].querySelector(".mg-btnrow");
  if (row && row.children[0]) row.children[0].click();
});

const statusEl = sheet ? byClass(sheet, "mg-status") : null;
const settleBtn = statusEl ? byClass(statusEl, "settle") : null;
check("记满 3 处后出现「收手结算」按钮", !!settleBtn);
if (settleBtn) settleBtn.click();

const back1 = sheet ? byText(sheet, "回到主线") : null;
check("结算后出现「回到主线」按钮", !!back1);
const resText = sheet ? sheet.innerHTML : "";
check("结算文本包含判定", /你查出了他的底/.test(resText));

if (back1) back1.click();
check("点击「回到主线」后覆盖层关闭", !overlayShown());
check("线索写入 S.clues（假路引）", !!(BB.S.clues && BB.S.clues["spy-fake-yin"]),
  JSON.stringify(Object.keys(BB.S.clues || {})));

/* ---------- 走到第 3 日听书 ---------- */
guard = 0;
while (!overlayShown() && guard < 500) {
  guard++;
  const btns = els.choices.children || [];
  if (btns.length) {
    let idx = 0;
    for (let i = 0; i < btns.length; i++) {
      if (plainText(btns[i]).includes("瓦子听书")) { idx = i; break; }
    }
    const b = btns[idx];
    els.choices.children = [];
    b.click();
  } else {
    els.dialogue.click();
  }
}
check("第 3 日《听书》覆盖层弹出", overlayShown());

const ov2 = overlayEl();
const sheet2 = ov2 ? byClass(ov2, "mg-sheet") : null;
const box = sheet2 ? byClass(sheet2, "mg-box") : null;
const foot = sheet2 ? byClass(sheet2, "mg-status") : null;
const nextBtn = foot ? byClass(foot, "mg-btn") : null;

check("听书有推进按钮", !!(nextBtn && (nextBtn._text || "").includes("继续")));

// 逐句推进，标出第 2/4/7 句（0 基）
for (let i = 0; i < 10 && box; i++) {
  const line = box.children[box.children.length - 1];
  if (!line) break;
  const dot = line.children[0];
  if ([2, 4, 7].includes(i) && dot) dot.click();
  if (i < 9 && nextBtn) nextBtn.click();
}
check("听书推进到 10 句", !!(box && box.children.filter(c => c.className === "mg-line").length === 10),
  box ? "实际 " + box.children.length : "无");

if (nextBtn) nextBtn.click();   // 第 11 次 = 结算
const back2 = sheet2 ? byText(sheet2, "回到主线") : null;
check("听书结算后出现「回到主线」", !!back2);
if (back2) back2.click();
check("听书结果写入 S.storyteller=2", BB.S.storyteller === 2, "实际 " + BB.S.storyteller);
check("听书线索写入 S.clues", !!BB.S.clues["storyteller-method"]);

/* ---------- 收尾：主流程还能继续 ----------
   D8–D14 已实装，七日不再是终点：小游戏跑完后主流程应推进到第 8 日或之后
   （day>=8 / 结局场景均可），不再以旧「七日切片」为终点断言。 */
advance(() => /结局|切片/.test(els.sceneTag.textContent || "") ||
              /第 (8|9|10|11|12|13|14) 日/.test(els.dayLabel.textContent || ""), 400);
check("小游戏后主流程能继续推进到第 8 日或之后",
  /第 (8|9|10|11|12|13|14) 日/.test(els.dayLabel.textContent || "") ||
  /结局|切片/.test(els.sceneTag.textContent || ""),
  "dayLabel=" + els.dayLabel.textContent + " scene=" + els.sceneTag.textContent);

/* ---------- 输出 ---------- */
let bad = 0;
results.forEach(r => {
  if (!r.ok) bad++;
  console.log((r.ok ? "PASS  " : "FAIL  ") + r.name + (!r.ok && r.extra ? "  (" + r.extra + ")" : ""));
});
console.log("\n" + (bad === 0 ? "全部通过（" + results.length + " 项）" : bad + " 项失败"));
process.exit(bad === 0 ? 0 : 1);
