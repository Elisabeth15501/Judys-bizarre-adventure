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
    children:[], _listeners:{}, _attrs:{},
    getAttribute(k){ return this._attrs[k] !== undefined ? this._attrs[k] : null; },
    setAttribute(k,v){ this._attrs[k] = String(v); },
    classList:{ add(c){cls.add(c);}, remove(c){cls.delete(c);}, contains(c){return cls.has(c);},
                 toggle(c,on){ if(on===undefined) on=!cls.has(c); if(on) cls.add(c); else cls.delete(c); return on; } },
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
  const body = mkEl("body");
  global.document = {
    body,
    getElementById: i => els[i] || mkEl(i),
    querySelector: s => s.includes("expBar") ? f1 : f2,
    createElement: () => mkEl("t")
  };
  global.window = global;
  global.location = { reload(){ reloaded = true; } };

  new Function(code)();

  // 小游戏是覆盖层，桩里点不进去——用游戏内置的测试钩子直接给"通过"结果，
  // 这样仍然能验证 runMinigame → 写 S.clues → 第 6 日证据卡 这条完整下游链路。
  global.BB.autopass = "pass";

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
    mgCalls: (global.BB && global.BB.mgCalls) || 0,
    clues: Object.keys((global.BB && global.BB.S && global.BB.S.clues) || {}),
    storyteller: (global.BB && global.BB.S && global.BB.S.storyteller) || 0,
    reached7: [...days].some(x => x.includes("第 7 日")),
    finished: /切片|结局/.test(lastScene) || reloaded
  };
}

let failed = 0;
let totalMg = 0;
for (const s of [0,1,2]){
  const r = run(s);
  const ok = r.reached7 && r.finished;
  if (!ok) failed++;
  totalMg += r.mgCalls;
  console.log(`\n== 策略 ${s} == ${ok ? "通过" : "失败"}`);
  console.log("经过天数:", r.days.join(" | "));
  console.log("选择次数:", r.picks, "｜推进步数:", r.steps);
  console.log("结局场景:", r.scene, "｜暴露度:", r.exp, "｜准备度:", r.prep);
  console.log("小游戏触发:", r.mgCalls, "次 ｜ 线索:", r.clues.length ? r.clues.join(",") : "无", "｜说书人:", r.storyteller);
  console.log("到第7日:", r.reached7 ? "是" : "否", "｜正常收尾:", r.finished ? "是" : "否");
}

console.log("\n---- 总结 ----");
if (!totalMg){
  console.log("三条分支都没有触发过小游戏——接线可能有断点（第 2 日验引 / 第 3 日听书）。");
  failed++;
}
if (failed){ console.log(`有 ${failed} 条分支未走通，请检查剧情链路。`); process.exit(1); }
console.log("三条分支均走通，小游戏接线正常，剧情链路完整。");
