// 小游戏回归测试：用最小 DOM 桩驱动 prototype/minigames.html，验证两条链路能点通
// 用法：node scripts/minigame-test.js   退出码 0 = 通过
const fs = require("fs");
const path = require("path");

const htmlPath = path.join(__dirname, "..", "prototype", "minigames.html");
const html = fs.readFileSync(htmlPath, "utf8");
const code = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function mkEl(tag) {
  const el = {
    tagName: (tag || "div").toUpperCase(),
    _text: "", _html: "", _byClass: {},
    className: "", children: [], _listeners: {}, _tagCache: {},
    dataset: {}, style: {}, scrollTop: 0, scrollHeight: 0, title: "",
    scrollIntoView() {},
    addEventListener(t, f) { (this._listeners[t] = this._listeners[t] || []).push(f); },
    appendChild(c) { this.children.push(c); return c; },
    click() { (this._listeners.click || []).forEach(f => f({ stopPropagation() {} })); },
    get textContent() { return this._text; },
    set textContent(v) { this._text = String(v); },
    get innerHTML() {
      if (!this.children.length) return this._html;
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
      contains(c) { return el.className.split(/\s+/).includes(c); }
    }
  });
  return el;
}

const els = {};
["stage"].forEach(id => { els[id] = mkEl("div"); });

const tabs = ["yanyin", "tingshu"].map(mg => {
  const t = mkEl("button");
  t.className = "tab";
  t.dataset.mg = mg;
  return t;
});

global.document = {
  getElementById: id => els[id] || (els[id] = mkEl("div")),
  createElement: tag => mkEl(tag),
  querySelectorAll: sel => (sel === ".tab" ? tabs : [])
};
global.window = global;

new Function(code)();

const results = [];
function check(name, cond, extra) {
  results.push({ name, ok: !!cond, extra });
}

function findBtn(root, cls) {
  for (const ch of root.children) {
    if (ch.className && ch.className.split(/\s+/).includes(cls)) return ch;
    const r = ch.querySelector ? findBtn(ch, cls) : null;
    if (r) return r;
  }
  return null;
}

function clickJudge(card) {
  const row = card.querySelector(".btnrow");
  if (!row || !row.children.length) throw new Error("找不到按钮");
  row.children[0].click();
}
function clickSkip(card) {
  const row = card.querySelector(".btnrow");
  if (!row || row.children.length < 2) throw new Error("找不到划掉按钮");
  row.children[1].click();
}

/* ---------- 验引：点 4 张真矛盾，再收手结算 ---------- */
const stage = els.stage;
const cardsEl = stage.children[1].children[1].children[0];
check("验引渲染出 5 张卡", cardsEl.children.length === 5, "实际 " + cardsEl.children.length);

[0, 2, 3, 4].forEach(i => clickJudge(cardsEl.children[i]));

const statusEl = stage.children[2];
const settleBtn = findBtn(statusEl, "settle");
check("验引 记满 3 处后出现收手按钮", !!settleBtn);

if (settleBtn) settleBtn.click();
const resultYin = stage.children[3].innerHTML;
check("验引 4 处全中 → 判定有获", /你查出了他的底/.test(resultYin));
check("验引 4 处全中 → 给第6日证据卡", /＋1/.test(resultYin));

/* ---------- 验引：1 次误判 + 1 次误划 → 失败 ---------- */
tabs[0].click();
const cards2 = els.stage.children[1].children[1].children[0];
clickJudge(cards2.children[1]);   // 年貌：干扰项，记错
clickSkip(cards2.children[0]);    // 身长：真线索，误划
const failHtml = els.stage.children[3].innerHTML;
check("验引 两次疏忽 → 盘查失败", /盘查失败/.test(failHtml));
check("验引 失败后 → 提供重试", /再查一遍/.test(failHtml));

/* ---------- 听书：标 3 句 key ---------- */
tabs[1].click();
const stage3 = els.stage;
const box = stage3.children[1];
check("听书渲染首句", box.children.length === 1, "实际 " + box.children.length);

const foot = stage3.children[2];
const nextBtn = findBtn(foot, "primary");
check("听书有推进按钮", !!nextBtn);

for (let i = 0; i < 10; i++) {
  const line = box.children[box.children.length - 1];
  const dot = line.children[0];
  if ([2, 4, 7].includes(i)) dot.click();
  if (i < 9) nextBtn.click();
}
check("听书共 10 句", box.children.length === 10, "实际 " + box.children.length);

nextBtn.click();
const storyHtml = stage3.children[4].innerHTML;
check("听书 标对 3 句 → 你听懂了", /你听懂了/.test(storyHtml));
check("听书 解锁表演选项", /按说书人说的演/.test(storyHtml));

/* ---------- 输出 ---------- */
let bad = 0;
results.forEach(r => {
  if (!r.ok) bad++;
  console.log((r.ok ? "PASS  " : "FAIL  ") + r.name + (r.extra && !r.ok ? "  (" + r.extra + ")" : ""));
});
console.log("\n" + (bad === 0 ? "全部通过" : bad + " 项失败"));
process.exit(bad === 0 ? 0 : 1);
