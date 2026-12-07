// 截 UI 图：把 index.html 复制一份、注入一段"自动点几下"的驱动脚本，再用无头 Chrome 拍照。
// 用法：node scripts/shot.js [输出目录]
// 产物：.tmp/shot-*.png（.tmp/ 已在 .gitignore）
//
// 为什么要复制成 _preview.html 而不是直接用 index.html：
//   1. 要自动点到某个场景，生产文件里不该留这种调试代码；
//   2. 拍照要关掉所有过渡，否则截到的是淡入到一半的画面。
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT = path.join(__dirname, "..");
// 输出目录必须绝对路径：Chrome 的 --screenshot= 不接受相对路径，会静默写不进去
const OUT = path.resolve(process.argv[2] || path.join(ROOT, ".tmp"));
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
// 默认按 16:10 出图；量小窗口有没有挤坏时用 WINDOW=1280x720
const SIZE = (process.env.WINDOW || "1440x900").split("x").map(Number);
// 手机版必须走 iframe：无头 Chrome 有个约 526px 的最小布局宽度，
// 直接 --window-size=390 不会得到 390 的视口，只会得到"526 布局裁到 390"——
// 右边一切都被切掉，看着像 CSS 崩了，其实是假象。
const PHONE = process.env.PHONE === "1";
const PHONE_W = Number(process.env.PHONE_W || 390);
const PHONE_H = Number(process.env.PHONE_H || 844);
const html = fs.readFileSync(path.join(ROOT, "index.html"), "utf8");

const DRIVER = `
<style>*{transition:none!important;animation:none!important}</style>
<script>
(function(){
  var CFG = __CFG__;
  function clickDialogue(){ var d=document.getElementById("dialogue"); if(d) d.click(); }
  window.addEventListener("load", function(){
    setTimeout(function(){
      try{
        if(CFG.start){ document.getElementById("startBtn").click(); }
        var n = CFG.steps || 0;
        var t = setInterval(function(){
          if(n > 0){ n--; clickDialogue(); return; }
          clearInterval(t);
          // 场景覆盖放在最后：点了"开始"之后 startDay1 会把场景重置回燕王府
          if(CFG.scene && window.BB && BB.setScene) BB.setScene(CFG.scene);
          if(CFG.theme && window.BB && BB.setTheme) BB.setTheme(CFG.theme);
          if(CFG.text){ var tx=document.getElementById("text"); if(tx) tx.textContent=CFG.text; }
          // 选项走 BB.choose，跟真流程同一套渲染（含新加的"按 1–3 选择"提示）
          if(CFG.choices && window.BB && BB.choose){
            BB.choose(CFG.choices.map(function(o){
              return { label:o.label, sub:o.sub, ghost:!!o.ghost, onPick:function(){} };
            }));
          }
          if(CFG.inject){ var cs=document.getElementById("choices"); if(cs) cs.innerHTML=CFG.inject; }
          if(CFG.shiliao && window.BB && BB.showShiliao){
            BB.showShiliao(CFG.shiliao[0], CFG.shiliao[1], CFG.shiliao[2]);
          }
        }, 30);
      }catch(e){ document.title = "ERR " + e.message; }
    }, 60);
  });
})();
</script>
`;

const DEMO_CHOICES = [
  { label: "克制", sub: "像个正常人。办事快，但眼线会盯上" },
  { label: "适度", sub: "半疯半醒。最稳，但听不到太深的话" },
  { label: "大疯", sub: "当众发狂。最安全，但进不了正经地方", ghost: true }
];

const SHOTS = [
  { name: "01-title", cfg: {} },
  { name: "02-palace", cfg: { start: true, steps: 3 } },
  { name: "03-street-day-choices", cfg: { start: true, steps: 11 } },
  { name: "04-street-night", cfg: { start: true, steps: 2, scene: "第 1 日结束", text: "第一日过去了。你还活着。" } },
  // 结局那枚"重新开始"是 .ghost（灰调按钮），日常流程里看不到，单独拍一张验收
  { name: "05-ghost", cfg: { start: true, steps: 2, scene: "结局 · 被识破", text: "这一日，你被识破了。",
      inject: '<button class="ch ghost"><span class="ch-b">重新开始<small>回到清晨</small></span></button>' } },
  // 五套配色：同一场景、同一组选项，只换 data-theme，方便横向比
  ...["jade", "cinnabar", "indigo", "ochre", "pine"].map(t => ({
    name: "theme-" + t,
    cfg: { start: true, steps: 3, theme: t, choices: DEMO_CHOICES,
           text: "入夜。张昺、谢贵来了。说是探病。" }
  })),
  // 手机竖屏：看情报卡/立绘/纸本/选项四条横带有没有打架
  { name: "m1-mobile-palace", cfg: { start: true, steps: 3, choices: DEMO_CHOICES } },
  { name: "m2-mobile-street", cfg: { start: true, steps: 2, scene: "北平 · 街市",
      text: "茶摊上，粗瓷碗里浮着几片茶叶。", choices: DEMO_CHOICES } },
  // 手机上的史笔小札是浮层，必须验证"点一下就走"和关闭提示都在
  { name: "m3-mobile-shiliao", cfg: { start: true, steps: 2, choices: DEMO_CHOICES,
      shiliao: ["王盛夏围炉，摇颤曰：「寒甚。」", "《明通鉴》建文元年条", "史实"] } }
];

if (!fs.existsSync(OUT)) fs.mkdirSync(OUT, { recursive: true });

// 先把相对资源换成 file:// 绝对路径，免得 _preview.html 放在同目录时又被沙箱拦
const withDriver = (cfg) =>
  html.replace("</body>", DRIVER.replace("__CFG__", JSON.stringify(cfg)) + "</body>");

for (const shot of SHOTS) {
  const file = path.join(ROOT, "_preview-" + shot.name + ".html");
  fs.writeFileSync(file, withDriver(shot.cfg), "utf8");

  let target = file, size = SIZE;
  if (PHONE) {
    target = path.join(ROOT, "_phone-" + shot.name + ".html");
    fs.writeFileSync(target,
      '<!DOCTYPE html><html><head><meta charset="utf-8"><style>' +
      'html,body{margin:0;background:#000;overflow:hidden}' +
      'iframe{display:block;border:0;width:' + PHONE_W + 'px;height:' + PHONE_H + 'px}' +
      '</style></head><body><iframe src="_preview-' + shot.name + '.html"></iframe></body></html>', "utf8");
    size = [PHONE_W, PHONE_H];
  }

  const png = path.join(OUT, "shot-" + shot.name + "-" + size[0] + "x" + size[1] + ".png");
  execFileSync(CHROME, [
    "--headless=new", "--disable-gpu", "--hide-scrollbars",
    "--force-device-scale-factor=1", "--window-size=" + size[0] + "," + size[1],
    "--virtual-time-budget=5000",
    "--screenshot=" + png,
    "file:///" + target.replace(/\\/g, "/")
  ], { stdio: "ignore" });
  console.log("  " + path.relative(ROOT, png));
}
