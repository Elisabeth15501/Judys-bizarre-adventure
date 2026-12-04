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
const OUT = process.argv[2] || path.join(ROOT, ".tmp");
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
// 默认按 16:10 出图；量小窗口有没有挤坏时用 WINDOW=1280x720
const SIZE = (process.env.WINDOW || "1440x900").split("x").map(Number);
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
          if(CFG.text){ var tx=document.getElementById("text"); if(tx) tx.textContent=CFG.text; }
          if(CFG.inject){ var cs=document.getElementById("choices"); if(cs) cs.innerHTML=CFG.inject; }
        }, 30);
      }catch(e){ document.title = "ERR " + e.message; }
    }, 60);
  });
})();
</script>
`;

const SHOTS = [
  { name: "01-title", cfg: {} },
  { name: "02-palace", cfg: { start: true, steps: 3 } },
  { name: "03-street-day-choices", cfg: { start: true, steps: 11 } },
  { name: "04-street-night", cfg: { start: true, steps: 2, scene: "第 1 日结束", text: "第一日过去了。你还活着。" } },
  // 结局那枚"重新开始"是 .ghost（灰调按钮），日常流程里看不到，单独拍一张验收
  { name: "05-ghost", cfg: { start: true, steps: 2, scene: "结局 · 被识破", text: "这一日，你被识破了。",
      inject: '<button class="ch ghost"><span class="ch-b">重新开始<small>回到清晨</small></span></button>' } }
];

if (!fs.existsSync(OUT)) fs.mkdirSync(OUT, { recursive: true });

// 先把相对资源换成 file:// 绝对路径，免得 _preview.html 放在同目录时又被沙箱拦
const withDriver = (cfg) =>
  html.replace("</body>", DRIVER.replace("__CFG__", JSON.stringify(cfg)) + "</body>");

for (const shot of SHOTS) {
  const file = path.join(ROOT, "_preview-" + shot.name + ".html");
  fs.writeFileSync(file, withDriver(shot.cfg), "utf8");
  const png = path.join(OUT, "shot-" + shot.name + "-" + SIZE[0] + "x" + SIZE[1] + ".png");
  execFileSync(CHROME, [
    "--headless=new", "--disable-gpu", "--hide-scrollbars",
    "--force-device-scale-factor=1", "--window-size=" + SIZE[0] + "," + SIZE[1],
    "--virtual-time-budget=5000",
    "--screenshot=" + png,
    "file:///" + file.replace(/\\/g, "/")
  ], { stdio: "ignore" });
  console.log("  " + path.relative(ROOT, png));
}
