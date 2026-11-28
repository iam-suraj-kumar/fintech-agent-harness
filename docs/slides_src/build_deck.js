// Builds the Analyst Desk talk deck. Shapes named "a<N>_..." appear on click N
// (animations are injected afterwards by add_animations.py).
//
//   npm install && node build_deck.js base.pptx && python add_animations.py base.pptx ../Analyst_Desk_talk.pptx
const pptxgen = require("pptxgenjs");

const OUT = process.argv[2] || "base.pptx";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.title = "Analyst Desk: How It Works";
pres.theme = { headFontFace: "Calibri", bodyFontFace: "Calibri" };

// Designed on a 1920x1080 px canvas: 144 px per inch, 1 px = 0.5 pt.
const X = (px) => px / 144;
const PT = (px) => px / 2;

const COL = {
  bgLight: "F6F5F1", bgAlt: "ECEEF2", dark: "15202E", muted: "4A5568",
  blue: "2459C2", blueTint: "E3EBFA", orange: "C2560F", orangeTint: "FBE9DC",
  green: "2F7A4A", greenTint: "E3F1E6", red: "B23A3A", redTint: "F6D6D6",
  box: "FDFDFB", boxLine: "CBD2DC", card: "1F2C3D", cardLine: "2E3E54", pill: "2A3B52",
  pillText: "E6E9EF", lightBlue: "8FB4FF", lightOrange: "F2B27A", sub: "BFC8D6", cream: "F6F5F1",
  comment: "8A96A8",
};
const SANS = "Calibri";
const MONO = "Courier New";

function text(slide, runs, px, extra = {}) {
  slide.addText(runs, {
    x: X(px.x), y: X(px.y), w: X(px.w), h: X(px.h), isTextBox: true, margin: 0,
    fontFace: SANS, valign: "top", ...extra,
  });
}

function heading(slide, step, rest, subtitle) {
  text(slide, [
    { text: step, options: { color: COL.blue, bold: true } },
    { text: " · " + rest, options: { color: COL.dark, bold: true } },
  ], { x: 128, y: 120, w: 1664, h: 80 }, { fontSize: PT(56), objectName: "title" });
  text(slide, subtitle, { x: 128, y: 205, w: 1664, h: 50 }, { fontSize: PT(32), color: COL.muted, objectName: "subtitle" });
}

// Rounded box: optional step number, a title line, and detail text (string or colored runs).
function box(slide, name, px, o) {
  const runs = [];
  if (o.num) runs.push({ text: o.num + "  ", options: { color: o.numColor || COL.blue, bold: true, fontSize: PT(32) } });
  runs.push({
    text: o.title,
    options: {
      bold: true, fontSize: PT(o.titleSize || (o.titleMono ? 26 : 32)), color: o.titleColor || COL.dark,
      fontFace: o.titleMono ? MONO : SANS, breakLine: !!o.detail,
    },
  });
  for (const part of [].concat(o.detail || [])) {
    const d = typeof part === "string" ? { text: part } : part;
    runs.push({ text: d.text, options: { fontSize: PT(o.detailSize || 24), color: d.color || COL.muted, bold: !!d.bold,
      fontFace: d.mono ? MONO : SANS, breakLine: !!d.br } });
  }
  slide.addText(runs, {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.11,
    x: X(px.x), y: X(px.y), w: X(px.w), h: X(px.h),
    fill: { color: o.fill || COL.box }, line: { color: o.line || COL.boxLine, width: 1.5 },
    margin: o.margin ?? 10, valign: o.valign || "middle", align: o.align || "left", fontFace: SANS, paraSpaceAfter: 2,
    objectName: name,
  });
}

function arrow(slide, name, x1, y1, x2, y2, color, head = true) {
  slide.addShape(pres.shapes.LINE, {
    x: X(Math.min(x1, x2)), y: X(Math.min(y1, y2)), w: X(Math.abs(x2 - x1)), h: X(Math.abs(y2 - y1)),
    flipH: x2 < x1, flipV: y2 < y1,
    line: { color, width: 2.25, endArrowType: head ? "triangle" : undefined },
    objectName: name,
  });
}

// Across to the midpoint, vertical, then across to the target.
function elbow(slide, name, x1, y1, x2, y2, color) {
  const xm = Math.round((x1 + x2) / 2);
  arrow(slide, name + "_1", x1, y1, xm, y1, color, false);
  arrow(slide, name + "_2", xm, y1, xm, y2, color, false);
  arrow(slide, name + "_3", xm, y2, x2, y2, color, true);
}

function label(slide, name, t, px, color = COL.muted, size = 22) {
  text(slide, t, px, { fontSize: PT(size), color, objectName: name });
}

function codePanel(slide, name, px, header, lines, size = 22) {
  const NB = (str) => str.replace(/ /g, " ");
  const tone = { kw: COL.lightBlue, cm: COL.comment, st: COL.lightOrange };
  const runs = [{ text: header, options: { bold: true, color: COL.lightBlue, fontFace: MONO, fontSize: PT(26), breakLine: true } },
    { text: " ", options: { fontSize: PT(12), breakLine: true } }];
  lines.forEach((line, i) => line.forEach((seg, j) => {
    const [t, kind] = Array.isArray(seg) ? seg : [seg];
    runs.push({ text: NB(t), options: { color: tone[kind] || COL.pillText, fontFace: MONO, fontSize: PT(size),
      breakLine: j === line.length - 1 && i < lines.length - 1 } });
  }));
  slide.addText(runs, {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.11, x: X(px.x), y: X(px.y), w: X(px.w), h: X(px.h),
    fill: { color: COL.dark }, line: { color: COL.dark, width: 0.5 }, valign: "top", margin: 16, lineSpacingMultiple: 1.1,
    objectName: name,
  });
}

// ------------------------------------------------------------- 1 cover
{
  const s = pres.addSlide();
  s.background = { color: COL.dark };
  text(s, "DEEPAGENTS · SUBAGENTS · HUMAN APPROVAL", { x: 128, y: 128, w: 1664, h: 40 },
    { fontSize: PT(24), color: COL.lightBlue, charSpacing: 2, objectName: "eyebrow" });
  text(s, "Analyst Desk", { x: 128, y: 180, w: 1664, h: 120 }, { fontSize: PT(96), bold: true, color: COL.cream, objectName: "title" });
  text(s, "Give it a ticker: a lead agent plans, three analysts research in parallel, and nothing is published until a person approves.",
    { x: 128, y: 320, w: 1500, h: 120 }, { fontSize: PT(40), color: COL.sub, objectName: "subtitle" });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X(128), y: X(600), w: X(1664), h: X(220), rectRadius: 0.11,
    fill: { color: COL.card }, line: { color: COL.cardLine, width: 1 }, objectName: "card" });
  const stages = [
    ["a1_plan", "Plan", "a live to-do list", COL.lightBlue],
    ["a2_delegate", "Delegate", "3 analysts in parallel", COL.lightBlue],
    ["a3_draft", "Draft", "house style from a skill file", COL.lightBlue],
    ["a4_approve", "Approve", "a person, before publishing", COL.lightOrange],
  ];
  const W = 340, GAP = 68;
  stages.forEach(([name, title, detail, accent], i) => {
    const x = 176 + i * (W + GAP);
    s.addText([
      { text: title, options: { bold: true, color: COL.cream, fontSize: PT(34), breakLine: true } },
      { text: detail, options: { color: accent, fontSize: PT(24) } },
    ], { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.15, x: X(x), y: X(650), w: X(W), h: X(120),
      fill: { color: COL.pill }, line: { color: COL.pill, width: 0.5 }, align: "center", valign: "middle",
      fontFace: SANS, margin: 6, objectName: name });
    if (i > 0) arrow(s, `a${i + 1}_arrow`, x - GAP + 12, 710, x - 12, 710, accent);
  });

  s.addNotes("Analyst Desk turns a stock ticker into a short investment memo. Click through: a lead agent plans the work as a to-do " +
    "list; it delegates to three analyst subagents that research in parallel; it drafts the memo following a house-style skill; and " +
    "it cannot publish until a person approves. It's built on deepagents, LangChain's agent harness on top of LangGraph, in about 200 " +
    "lines, and runs on Gemini by default or OpenAI.");
}

// ------------------------------------------------------------- 2 problem
{
  const s = pres.addSlide();
  s.background = { color: COL.bgLight };
  heading(s, "The problem", "one giant prompt is the wrong shape for research",
    "A memo needs a filing, the news and the financials read, ratios computed, a house style followed, and a sign-off.");

  const cards = [
    ["a1_one", "One big prompt", ["paste everything, ask for a memo", { text: "", br: true },
      { text: "huge context, skipped steps, invented numbers, and nothing stops it publishing", color: COL.red }], COL.box, COL.boxLine],
    ["a2_script", "A hand-wired pipeline", ["every step an explicit node and edge", { text: "", br: true },
      { text: "reliable, but every new step means rewiring the graph", color: COL.red }], COL.box, COL.boxLine],
    ["a3_desk", "A deep agent (Analyst Desk)", [{ text: "a lead that plans and delegates; analysts with small, focused contexts; rules in files; a person approves", color: COL.dark }], COL.blueTint, COL.blue],
  ];
  cards.forEach(([name, title, detail, fill, line], i) => box(s, name, { x: 128 + i * 566, y: 290, w: 532, h: 320 },
    { title, detail, fill, line, valign: "top", margin: 18 }));

  box(s, "a4_takeaway", { x: 128, y: 660, w: 1664, h: 180 }, {
    title: "The idea", valign: "top", margin: 18, fill: COL.orangeTint, line: COL.orange,
    detail: [
      { text: "Organize agents like a real research desk: the lead never reads raw data, each analyst sees only its own source, ", color: COL.dark },
      { text: "the numbers come from code (compute_ratios), and the one irreversible action waits for a human.", color: COL.dark, bold: true },
    ],
  });

  s.addNotes("Two obvious designs fall short. One giant prompt gets a huge context, skips steps, can invent numbers, and has no " +
    "brake before publishing. A hand-wired pipeline, like Fraud Guard, is reliable but every new step means rewiring the graph. A " +
    "deep agent sits in between: the lead plans and delegates, each analyst has a small focused context, the rules live in files, " +
    "and the irreversible step waits for a person.");
}

// ------------------------------------------------------------- 3 runtime / framework / harness
{
  const s = pres.addSlide();
  s.background = { color: COL.bgLight };
  heading(s, "What’s a harness?", "three layers of agent tooling",
    "LangChain’s docs split agent tooling into runtimes, frameworks and harnesses. Analyst Desk uses the top layer.");

  const layers = [
    ["a3_harness", "Harness", "Deep Agents", "an “opinionated, batteries-included” framework: built-in tools, prompts and subagents for long-running agents",
      "long, multi-step tasks; you want planning, a filesystem and subagents ready-made", "Claude Agent SDK, Manus, coding CLIs", COL.blueTint, COL.blue],
    ["a2_framework", "Framework", "LangChain", "abstractions that make it easy to start: models, tools, the agent loop, middleware",
      "building agents quickly with standard building blocks", "CrewAI, OpenAI Agents SDK, Google ADK, LlamaIndex", COL.box, COL.boxLine],
    ["a1_runtime", "Runtime", "LangGraph", "runs agents in production: durable execution, streaming, human-in-the-loop, persistence",
      "fine-grained control; long-running, stateful workflows", "Temporal, Inngest", COL.box, COL.boxLine],
  ];
  layers.forEach(([name, layer, product, gives, when, others, fill, line], i) => box(s, name, { x: 128, y: 285 + i * 205, w: 1480, h: 192 }, {
    title: `${layer} · ${product}`, titleSize: 32, valign: "top", margin: 18, fill, line,
    detail: [
      { text: "Gives you: ", bold: true, color: COL.dark }, { text: gives, br: true },
      { text: "Use when: ", bold: true, color: COL.dark }, { text: when, br: true },
      { text: "Others like it: ", bold: true, color: COL.dark }, { text: others },
    ],
  }));
  arrow(s, "a4_axis", 1700, 870, 1700, 300, COL.blue);
  label(s, "a4_more_built_in", "more built in", { x: 1630, y: 250, w: 200, h: 40 }, COL.blue, 22);
  label(s, "a4_more_control", "more control", { x: 1630, y: 880, w: 200, h: 40 }, COL.muted, 22);
  label(s, "a4_source", "Source: docs.langchain.com/oss/python/concepts/products · each layer builds on the one below",
    { x: 128, y: 920, w: 1480, h: 40 }, COL.muted, 20);

  s.addNotes("LangChain's docs describe three layers. At the bottom, a runtime like LangGraph runs agents reliably: durable " +
    "execution, streaming, human-in-the-loop, persistence. In the middle, a framework like LangChain gives you the building blocks: " +
    "models, tools, the agent loop. At the top, a harness like Deep Agents is opinionated and batteries-included: planning, a " +
    "filesystem and subagents come built in. Going up you get more built in; going down you get more control. Fraud Guard was built " +
    "on the runtime by hand; Analyst Desk uses the harness. Others in each layer: Temporal and Inngest as runtimes, CrewAI and the " +
    "OpenAI Agents SDK as frameworks, the Claude Agent SDK and Manus as harnesses.");
}

// ------------------------------------------------------------- 4 deep agents harness
{
  const s = pres.addSlide();
  s.background = { color: COL.bgAlt };
  heading(s, "Deep Agents", "a tool-calling loop with the batteries included",
    "create_deep_agent(...) adds planning, a virtual filesystem, subagents and memory on top of LangChain and LangGraph.");

  const used = COL.green, unused = COL.muted;
  const groups = [
    ["a1_exec", "Execution environment", [["tools (Python functions, or MCP)", true], ["virtual filesystem + backends", true], ["filesystem permissions", true], ["code execution (sandboxes)", false], ["streaming", false]]],
    ["a2_context", "Context management", [["skills (SKILL.md)", true], ["memory (AGENTS.md)", true], ["summarization, offloading", false], ["prompt caching", false]]],
    ["a3_delegation", "Delegation", [["planning (write_todos)", true], ["subagents (task)", true], ["async subagents", false]]],
    ["a4_steering", "Steering", [["human-in-the-loop (interrupt_on)", true]]],
  ];
  const W = 395, GAP = 28;
  groups.forEach(([name, title, items], i) => {
    const detail = [];
    items.forEach(([text, isUsed], j) => detail.push({ text: (isUsed ? "✓ " : "· ") + text, color: isUsed ? used : unused, bold: isUsed, br: j < items.length - 1 }));
    box(s, name, { x: 128 + i * (W + GAP), y: 290, w: W, h: 320 }, { title, titleSize: 28, valign: "top", margin: 18, detail, detailSize: 24,
      fill: i === 3 ? COL.orangeTint : COL.box, line: i === 3 ? COL.orange : COL.boxLine });
  });

  box(s, "a5_legend", { x: 128, y: 650, w: 1664, h: 90 }, {
    title: "✓ = what Analyst Desk uses. ", titleSize: 26, titleColor: COL.green, valign: "middle", margin: 16,
    detail: [{ text: "The rest is there when a task needs it: run code in a sandbox, summarize long histories, run subagents in the background.", color: COL.dark }],
  });
  box(s, "a6_stack", { x: 128, y: 765, w: 1664, h: 90 }, {
    title: "Under the hood: ", titleSize: 26, valign: "middle", margin: 16, fill: COL.blueTint, line: COL.blue,
    detail: [{ text: "LangChain’s agent loop and middleware, running on the LangGraph runtime (checkpoints, interrupts, streaming).", color: COL.dark }],
  });
  label(s, "a6_source", "Source: docs.langchain.com/oss/python/deepagents/overview", { x: 128, y: 880, w: 1664, h: 36 }, COL.muted, 20);

  s.addNotes("Deep Agents is LangChain's harness for complex, multi-step work. It's the same tool-calling loop as any agent framework, " +
    "plus built-in capabilities in four groups. Execution environment: tools including MCP servers, a virtual filesystem with " +
    "pluggable backends, permissions, sandboxed code execution, streaming. Context management: skills, memory, summarization and " +
    "offloading of long histories, prompt caching. Delegation: planning with a to-do list, and subagents, synchronous or async. " +
    "Steering: human-in-the-loop approvals. The green ticks are what Analyst Desk uses; the rest is available when a task needs " +
    "it. Underneath it's LangChain's agent loop on the LangGraph runtime, which is where checkpoints and interrupts come from.");
}

// ------------------------------------------------------------- 5 the desk
{
  const s = pres.addSlide();
  s.background = { color: COL.bgAlt };
  heading(s, "The desk", "one lead, three analysts, files for the record",
    "agent.py configures it; deepagents supplies planning, delegation, the filesystem, skills, memory and approvals.");

  box(s, "a1_lead", { x: 700, y: 280, w: 520, h: 120 }, { title: "Lead analyst", detail: "plans with write_todos, delegates with task()", fill: COL.blueTint, line: COL.blue, align: "center" });
  const analysts = [
    ["a2_filings", "filings-analyst", "read_filing", 230],
    ["a2_news", "news-analyst", "read_news", 760],
    ["a2_fin", "financials-analyst", "read_financials · compute_ratios", 1290],
  ];
  analysts.forEach(([name, title, tools, x], i) => {
    box(s, name, { x, y: 480, w: 400, h: 110 }, { title, titleMono: true, titleSize: 24, detail: [{ text: tools, mono: true }], align: "center" });
    arrow(s, `a2_drop${i}`, x + 200, 440, x + 200, 480, COL.blue);
  });
  arrow(s, "a2_stem", 960, 400, 960, 440, COL.blue, false);
  arrow(s, "a2_bus", 430, 440, 1490, 440, COL.blue, false);
  label(s, "a2_label", "task() × 3, in parallel, each in its own context", { x: 1240, y: 300, w: 552, h: 40 }, COL.blue, 22);

  box(s, "a3_findings", { x: 128, y: 680, w: 520, h: 150 }, { title: "/findings/*.md", titleMono: true, detail: "the lead writes each finding to its virtual filesystem, for the record", valign: "top", margin: 16 });
  box(s, "a4_skill", { x: 700, y: 680, w: 520, h: 150 }, { title: "skills/memo-house-style", titleMono: true, titleSize: 24, detail: "required sections, disclaimer, tone; loaded only when drafting", valign: "top", margin: 16, fill: COL.greenTint, line: COL.green });
  box(s, "a5_memory", { x: 1272, y: 680, w: 520, h: 150 }, { title: "memory/AGENTS.md", titleMono: true, detail: "house preferences, read every run; changed only with approval", valign: "top", margin: 16, fill: COL.orangeTint, line: COL.orange });
  box(s, "a6_publish", { x: 128, y: 880, w: 1664, h: 80 }, { title: "publish_memo → memo/<TICKER>.md, ", detail: [{ text: "only after a person approves (interrupt_on)", color: COL.orange, bold: true }], valign: "middle", margin: 14 });

  s.addNotes("Click 1: the lead analyst. It never reads the data; it plans with write_todos and delegates with the task tool. Click 2: " +
    "three analyst subagents, each with one source and its own context, run in parallel. Clicks 3–5: the files: findings written for " +
    "the record, the house-style skill loaded only when drafting, and the memory file of house preferences read on every run. Click 6: " +
    "publish_memo writes the memo, but only after a person approves.");
}

// ------------------------------------------------------------- 6 deepagents primitives
{
  const s = pres.addSlide();
  s.background = { color: COL.bgLight };
  heading(s, "What deepagents gives you", "six primitives, configured, not wired",
    "Each row is one argument to create_deep_agent(...) or a built-in tool. Fraud Guard built the equivalents by hand as graph nodes.");

  const rows = [
    ["a1_todos", "Planning", "write_todos", "a live to-do list the lead updates as it works"],
    ["a2_task", "Subagents", "subagents=[...] → task()", "delegate to named specialists, each in a fresh context"],
    ["a3_fs", "Filesystem", "backend=CompositeBackend(...)", "write_file / read_file on a virtual disk (findings, skills, memory)"],
    ["a4_skills", "Skills", "skills=[\"/skills/\"]", "instructions in SKILL.md, loaded only when needed"],
    ["a5_memory", "Memory", "memory=[\"/memory/AGENTS.md\"]", "a file read into every run's context"],
    ["a6_hitl", "Human approval", "interrupt_on={tool: True}", "pause before chosen tools until a person decides"],
  ];
  rows.forEach(([name, what, how, why], i) => {
    const y = 290 + i * 100;
    box(s, name, { x: 128, y, w: 1664, h: 88 }, {
      title: what, titleSize: 30, valign: "middle", margin: 16,
      detail: [{ text: "   " + how, mono: true, color: COL.blue, bold: true }, { text: "   " + why, color: COL.muted }],
      fill: i === 5 ? COL.orangeTint : COL.box, line: i === 5 ? COL.orange : COL.boxLine,
    });
  });

  s.addNotes("These are the six building blocks deepagents provides. Planning is a built-in write_todos tool. Subagents are a list of " +
    "configs, reached through a built-in task tool. The filesystem is a pluggable backend; here a composite one maps /skills and " +
    "/memory to real repo folders. Skills and memory are just file paths. Human approval is one dictionary, interrupt_on. In Fraud " +
    "Guard each of these was an explicit node or edge; here they're arguments.");
}

// ------------------------------------------------------------- 7 one run
{
  const s = pres.addSlide();
  s.background = { color: COL.bgAlt };
  heading(s, "One run, step by step", "COST on Gemini, from the live terminal demo",
    "uv run python run.py COST: the plan panel updates, analysts report back, then the run pauses for you.");

  const steps = [
    ["a1_s1", "1", "Plan", "write_todos: 4 steps"],
    ["a2_s2", "2", "Delegate", "3 analysts in parallel"],
    ["a3_s3", "3", "Record", "3 findings → /findings/"],
    ["a4_s4", "4", "Skill", "read SKILL.md"],
    ["a5_s5", "5", "Draft", "memo in house style"],
    ["a6_s6", "6", "Pause", "approve or reject"],
  ];
  const W = 250, GAP = 33;
  steps.forEach(([name, num, title, detail], i) => {
    const x = 128 + i * (W + GAP);
    box(s, name, { x, y: 300, w: W, h: 150 }, { num, title, detail, valign: "top", margin: 14, titleSize: 30, detailSize: 22,
      fill: i === 5 ? COL.orangeTint : COL.box, line: i === 5 ? COL.orange : COL.boxLine, numColor: i === 5 ? COL.orange : COL.blue });
    if (i > 0) arrow(s, `${name}_arrow`, x - GAP + 4, 375, x - 4, 375, COL.muted);
  });

  const stats = [["a7_time", "97 s", "end to end"], ["a7_tokens", "~95K", "tokens, lead + analysts"], ["a7_agents", "4", "agents on one model: lead + 3 analysts"]];
  stats.forEach(([name, big, small], i) => s.addText([
    { text: big, options: { bold: true, fontSize: PT(64), color: COL.blue, breakLine: true } },
    { text: small, options: { fontSize: PT(26), color: COL.muted } },
  ], { x: X(128 + i * 566), y: X(520), w: X(532), h: X(170), fontFace: SANS, isTextBox: true, margin: 0, align: "left", valign: "top", objectName: name }));

  box(s, "a8_memo", { x: 128, y: 730, w: 1664, h: 200 }, {
    title: "The memo (memo/COST.md)", valign: "top", margin: 16,
    detail: [
      { text: "Summary · Business Overview · Financial Health · Recent News · Risks · Stance", color: COL.dark, bold: true, br: true },
      { text: "revenue growth 8.17%, net margin 2.94%, debt-to-equity 0.25: computed by compute_ratios, not recalled by the model", br: true },
      { text: "ends with the required disclaimer; no buy/sell call (the house style forbids it, and the tests check it)", color: COL.green },
    ],
  });

  s.addNotes("This is a real run of COST on Gemini. Clicks 1–6: the lead plans four steps, delegates to all three analysts at once, " +
    "writes their findings to its filesystem, reads the house-style skill, drafts the memo, and pauses before publishing. Click 7: " +
    "the bill: about 97 seconds and 95 thousand tokens across the lead and the analysts. Click 8: the memo has every required section, " +
    "the ratios come from code, and it ends with the disclaimer and no buy or sell call.");
}

// ------------------------------------------------------------- 8 human in the loop + guardrails
{
  const s = pres.addSlide();
  s.background = { color: COL.bgLight };
  heading(s, "Human in the loop", "the agent proposes, a person decides",
    "interrupt_on pauses the run before a gated tool executes; the checkpointer holds it until you answer.");

  box(s, "a1_draft", { x: 128, y: 290, w: 380, h: 120 }, { title: "draft ready", detail: "lead calls publish_memo", align: "center" });
  box(s, "a2_pause", { x: 610, y: 290, w: 380, h: 120 }, { title: "paused", detail: "memo shown for review", fill: COL.orangeTint, line: COL.orange, align: "center" });
  arrow(s, "a2_arrow", 508, 350, 610, 350, COL.orange);
  box(s, "a3_approve", { x: 1100, y: 250, w: 692, h: 90 }, { title: "approve → ", detail: [{ text: "publish_memo runs, memo/<TICKER>.md written", color: COL.green, bold: true }], fill: COL.greenTint, line: COL.green, valign: "middle" });
  elbow(s, "a3_arrow", 990, 350, 1100, 295, COL.green);
  box(s, "a4_reject", { x: 1100, y: 360, w: 692, h: 90 }, { title: "reject + feedback → ", detail: [{ text: "the lead revises and asks again", color: COL.orange, bold: true }], fill: COL.orangeTint, line: COL.orange, valign: "middle" });
  elbow(s, "a4_arrow", 990, 350, 1100, 405, COL.orange);

  const guards = [
    ["a5_budget", "Token budget", "200K per run (a clean run ≈ 95K); the callback stops the run the moment it's crossed", COL.box, COL.boxLine],
    ["a6_recursion", "Loops and repeats", "100 graph steps (~25 turns) max; a duplicated tool call in one reply runs once (middleware.py)", COL.box, COL.boxLine],
    ["a7_gates", "Approval gates", "publish_memo and save_house_preference by default; --require-approval to change", COL.orangeTint, COL.orange],
    ["a8_perms", "Permissions", "FilesystemPermission: no writes to /skills/ or /memory/ through file tools", COL.box, COL.boxLine],
  ];
  guards.forEach(([name, title, detail, fill, line], i) => box(s, name, { x: 128 + (i % 2) * 842, y: 530 + Math.floor(i / 2) * 190, w: 822, h: 170 },
    { title, detail, valign: "top", margin: 18, fill, line }));

  s.addNotes("Clicks 1–4: when the draft is ready the lead calls publish_memo, but interrupt_on stops the run before the tool executes. " +
    "You see the memo; approve and it's written, or reject with feedback and the lead revises and asks again. Clicks 5–8: the other " +
    "guardrails. A token budget checked after every model call; a recursion limit, plus a filter that runs a duplicated tool call once; approval gates on the irreversible tool and on the " +
    "one that changes memory; and permissions so the model can't rewrite its own skill or memory files.");
}

// ------------------------------------------------------------- 9 code
{
  const s = pres.addSlide();
  s.background = { color: COL.bgAlt };
  heading(s, "The code", "an analyst is a dict; the desk is one call",
    "Simplified from agent.py and llm.py. The real file adds the prompts' full text and the filesystem backend routes.");

  codePanel(s, "a1_analyst", { x: 128, y: 280, w: 816, h: 420 }, "agent.py · one analyst", [
    ["FINANCIALS_ANALYST = {"],
    ["    ", ['"name"', "st"], ": ", ['"financials-analyst"', "st"], ","],
    ["    ", ['"description"', "st"], ": ", ['"Reads financials, computes"', "st"]],
    ["        ", ['" ratios, summarizes health."', "st"], ","],
    ["    ", ['"system_prompt"', "st"], ": ", ['"Call read_financials,"', "st"]],
    ["        ", ['" then compute_ratios ..."', "st"], ","],
    ["    ", ['"tools"', "st"], ": [read_financials, compute_ratios],"],
    ["    ", ['"model"', "st"], ": get_llm(),       ", ["# Gemini or OpenAI", "cm"]],
    ["}"],
  ]);
  codePanel(s, "a2_desk", { x: 976, y: 280, w: 816, h: 420 }, "agent.py · the desk", [
    [["return", "kw"], " create_deep_agent("],
    ["    model=get_llm(),"],
    ["    system_prompt=LEAD_SYSTEM_PROMPT,"],
    ["    subagents=[FILINGS, NEWS, FINANCIALS],"],
    ["    tools=[publish_memo, save_house_preference],"],
    ["    backend=backend,             ", ["# virtual disk", "cm"]],
    ["    skills=[", ['"/skills/"', "st"], "],"],
    ["    memory=[", ['"/memory/AGENTS.md"', "st"], "],"],
    ["    interrupt_on={", ['"publish_memo"', "st"], ": ", ["True", "kw"], "},"],
    ["    checkpointer=checkpointer)    ", ["# pause/resume", "cm"]],
  ]);

  const strip = (name, x, file, fn, setting) => s.addText([
    { text: file, options: { bold: true } }, { text: " · " + fn, options: { breakLine: true } }, { text: setting },
  ], {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.11, x: X(x), y: X(740), w: X(816), h: X(110),
    fill: { color: COL.blueTint }, line: { color: COL.blue, width: 1.5 }, fontFace: MONO, fontSize: PT(24),
    color: COL.dark, valign: "middle", margin: 10, objectName: name,
  });
  strip("a3_llm", 128, "llm.py", "get_llm()", "LLM_PROVIDER = gemini | openai");
  strip("a4_run", 976, "run.py", "invoke → interrupt → resume", "Command(resume={\"decisions\": [...]})");

  s.addNotes("Left: an analyst is just a dictionary: a name and description the lead reads to choose whom to delegate to, a system " +
    "prompt, its tools, and a model. Right: the whole desk is one create_deep_agent call: the lead's prompt, the three analysts, the " +
    "two tools only the lead has, a filesystem backend, the skill and memory paths, which tools need approval, and a checkpointer so " +
    "the run can pause. Bottom: the model comes from get_llm, Gemini or OpenAI; run.py invokes, catches the interrupt, and resumes " +
    "with your decision.");
}

// ------------------------------------------------------------- 10 try it
{
  const s = pres.addSlide();
  s.background = { color: COL.dark };
  text(s, "TRY IT YOURSELF", { x: 128, y: 128, w: 1664, h: 40 }, { fontSize: PT(24), color: COL.lightBlue, charSpacing: 2, objectName: "eyebrow" });
  text(s, "Four notebooks, then the live command-line demo", { x: 128, y: 180, w: 1664, h: 100 },
    { fontSize: PT(64), bold: true, color: COL.cream, objectName: "title" });
  text(s, "Run them in Google Colab with nothing installed, or locally. Notebook 00 needs no API key.",
    { x: 128, y: 300, w: 1664, h: 60 }, { fontSize: PT(34), color: COL.sub, objectName: "subtitle" });

  const cards = [
    ["00", "Start here", "data, tools, agents, skill, memory, graph"],
    ["01", "One analyst", "a ReAct agent picks its tools"],
    ["02", "Full desk", "plan, delegate, approve, publish"],
    ["03", "Guardrails", "budget, gates, permissions, memory"],
  ];
  const W = 370, GAP = 61;
  cards.forEach(([num, title, detail], i) => {
    const x = 128 + i * (W + GAP);
    s.addText([
      { text: num, options: { fontFace: MONO, bold: true, color: i === 0 ? COL.lightBlue : COL.lightOrange, fontSize: PT(40), breakLine: true } },
      { text: title, options: { bold: true, color: COL.cream, fontSize: PT(32), breakLine: true } },
      { text: detail, options: { color: COL.sub, fontSize: PT(24) } },
    ], {
      shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.11, x: X(x), y: X(430), w: X(W), h: X(260),
      fill: { color: COL.card }, line: { color: COL.cardLine, width: 1.5 },
      valign: "top", margin: 14, fontFace: SANS, paraSpaceAfter: 6, objectName: `a${i + 1}_nb${num}`,
    });
    if (i < cards.length - 1) arrow(s, `a${i + 2}_arrow`, x + W + 12, 560, x + W + GAP - 12, 560, COL.lightBlue);
  });

  s.addText([
    { text: "github.com/iam-suraj-kumar/fintech-agent-harness", options: { fontFace: MONO, bold: true, color: COL.cream, breakLine: true } },
    { text: "Colab: buttons in the README · Local: uv sync, key in .env, uv run python run.py COST", options: { color: COL.sub, fontFace: MONO } },
  ], { x: X(128), y: X(760), w: X(1664), h: X(130), fontSize: PT(26), fontFace: SANS, isTextBox: true, margin: 0, objectName: "a5_repo" });

  s.addNotes("The hands-on path. 00 needs no key: the data, the tools, the agent configs, the skill and memory files, and the graph. " +
    "01 runs one analyst alone. 02 runs the whole desk and pauses for your approval. 03 shows the guardrails and memory. Every " +
    "notebook opens in Colab from the README; locally it's uv sync, a free Gemini key in .env, then run.py COST for the live demo.");
}

pres.writeFile({ fileName: OUT }).then((f) => console.log("wrote", f));
