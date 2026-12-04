// 冒烟测试：用最小 DOM 桩驱动 index.html，验证从第 1 日到切片结尾能点通。
// 不依赖任何第三方包。用法：node scripts/playtest.js
const fs = require("fs");
const nodePath = require("path");
const path = nodePath.join(__dirname, "..", "index.html");
const html = fs.readFileSync(path, "utf8");
const code = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function mkEl(id){
  const cls = new Set();
  return {
    id, _text:"", _html:"", className:"", style:{},
    children:[], _listeners:{},
    classList:{ add(c){cls.add(c);}, remove(c){cls.delete(c);}, contains(c){return cls.has(c);} },
    set textContent(v){ this._text = String(v); },
    get textContent(){ return this._text; },
    set innerHTML(v){ this._html = String(v); if(v === "") this.children = []; },
    get innerHTML(){ return this._html; },
    addEventListener(t, f){ (this._listeners[t] = this._listeners[t] || []).push(f); },
    appendChild(c){ this.children.push(c); },
    click(){ (this._listeners.click || []).forEach(f => f({})); }
  };
}

let reloaded = false;

function run(strategy){
  reloaded = false;
  const els = {};
  ["dayLabel","sceneTag","intelBox","speaker","text","hint","dialogue","choices","shiliaoBox","expVal","prepVal","startBtn","overlay","stage","_"].forEach(i => els[i] = mkEl(i));
  const f1 = mkEl("a"), f2 = mkEl("b");
  global.document = {
    getElementById: i => els[i] || mkEl(i),
    querySelector: s => s.includes("expBar") ? f1 : f2,
    createElement: () => mkEl("t")
  };
  global.window = global;
  global.location = { reload(){ reloaded = true; } };

  new Function(code)();
  els.startBtn.click();

  const days = new Set();
  let picks = 0, steps = 0, pickIdx = strategy;
  let lastScene = "";

  while (steps < 1200){
    steps++;
    if (els.dayLabel.textContent) days.add(els.dayLabel.textContent);
    lastScene = els.sceneTag.textContent;
    if (reloaded) break;
    if (/切片|结局/.test(els.sceneTag.textContent)) break;

    const btns = els.choices.children;
    if (btns.length){
      const b = btns[pickIdx % btns.length];
      pickIdx++;
      picks++;
      els.choices.children = [];
      b.click();
    } else {
      els.dialogue.click();
    }
  }

  return {
    days: [...days],
    picks, steps,
    scene: lastScene,
    exp: els.expVal.textContent,
    prep: els.prepVal.textContent,
    reached7: [...days].some(x => x.includes("第 7 日")),
    finished: /切片|结局/.test(lastScene) || reloaded
  };
}

let failed = 0;
for (const s of [0,1,2]){
  const r = run(s);
  const ok = r.reached7 && r.finished;
  if (!ok) failed++;
  console.log(`\n== 策略 ${s} == ${ok ? "通过" : "失败"}`);
  console.log("经过天数:", r.days.join(" | "));
  console.log("选择次数:", r.picks, "｜推进步数:", r.steps);
  console.log("结局场景:", r.scene, "｜暴露度:", r.exp, "｜准备度:", r.prep);
  console.log("到第7日:", r.reached7 ? "是" : "否", "｜正常收尾:", r.finished ? "是" : "否");
}

console.log("\n---- 总结 ----");
if (failed){ console.log(`有 ${failed} 条分支未走通，请检查剧情链路。`); process.exit(1); }
console.log("三条分支均走通，剧情链路完整。");
