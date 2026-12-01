#!/usr/bin/env python3
"""Render data/*.json into warm magazine-style static pages."""

from __future__ import annotations

import json
import sys
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
SITE_BASE = "https://addielu-phy.github.io/adhd-parenting-digest"

WEEKDAYS = "一二三四五六日"

BADGE_CLASS = {
    "同儕審查研究": "badge-research",
    "專業衛教": "badge-edu",
    "實務經驗分享": "badge-practice",
}

# Display order for auto-tags and filter buttons. Optional JSON "tags"
# are merged in; unknown custom tags appear after these.
TAG_ORDER = [
    "手機/3C",
    "情緒",
    "溝通",
    "讀書方法",
    "動機",
    "會考",
    "睡眠",
    "時間感",
    "運動",
    "家長自我照顧",
]

# Matched against the issue summary and item titles only (not the
# longer item bodies, which mention too many side topics).
TAG_KEYWORDS = {
    "手機/3C": [
        "手機", "3C", "螢幕", "網路", "電玩", "電動", "遊戲", "社群",
        "下線", "滑手機", "成癮", "充電站", "上網", "沉迷",
    ],
    "情緒": [
        "情緒", "焦慮", "憂鬱", "暴怒", "發火", "生氣", "調節情緒",
        "緊繃", "升學壓力", "看不見的壓力", "被壓力", "壓力藏",
        "爆炸", "超載", "可怕之牆", "先降溫", "情緒失控", "心煩",
    ],
    "溝通": [
        "溝通", "開口", "對話", "吵架", "修補", "語氣", "先聽",
        "不說教", "修關係", "GIVE", "TOV", "降溫溝通", "當偵探",
        "願意開口", "怎麼說", "重說一遍", "先顧關係", "不控制",
        "暗號", "說話的管道", "嘮叨",
    ],
    "讀書方法": [
        "讀書方法", "複習", "自己考自己", "訂正", "組織訓練", "HOPS",
        "執行功能", "整理書包", "記好作業", "排好計畫", "往回填",
        "往回排", "小老師", "動手寫", "讀書就像", "學習策略",
        "規劃能力", "組織技巧", "動起來學習", "鷹架", "寫題",
        "陪讀",
    ],
    "動機": [
        "動機", "不在乎", "不努力", "獎勵", "成就感", "價值感",
        "集點", "點數", "為自己努力", "拖延", "約定",
    ],
    "會考": [
        "會考", "大考", "升學", "應考服務", "衝刺", "考試焦慮",
        "陪考", "九年級", "延長作答", "升學期",
    ],
    "睡眠": [
        "睡眠", "睡不好", "睡好", "半夜", "晚上十點", "作息", "失眠",
    ],
    "時間感": [
        "時間感", "過了多久", "你猜要多久", "估時間", "等待模式",
        "以為要多久", "實際花了", "時間的感覺",
    ],
    "運動": [
        "運動", "動身體", "最低有效量",
    ],
    "家長自我照顧": [
        "家長壓力", "穩住大人", "正念", "先顧自己", "爸媽要先學",
        "先穩住", "自我照顧", "家長的壓力", "壓力從哪裡來",
    ],
}


CSS = """
:root {
  --bg: #FBF6EE;
  --bg-glow-top: rgba(212, 137, 74, 0.10);
  --bg-glow-bottom: rgba(180, 81, 42, 0.05);
  --paper: #FFFCF7;
  --ink: #2C241E;
  --ink-soft: #5A4C40;
  --muted: #7A6A5B;
  --line: rgba(90, 60, 30, 0.10);
  --terracotta: #B4512A;
  --terracotta-dark: #8E3A16;
  --tonight-bg: linear-gradient(180deg, #FBE8D4 0%, #F4D8B8 100%);
  --try-bg: #F8F0E3;
  --limit-bg: #F3EDE3;
  --shadow: 0 10px 30px rgba(80, 50, 20, 0.08);
  --radius: 20px;
}

* { box-sizing: border-box; }

html {
  -webkit-text-size-adjust: 100%;
  text-size-adjust: 100%;
}

body {
  margin: 0;
  color: var(--ink);
  font-family: "Noto Sans TC", "PingFang TC", "Hiragino Sans CNS", "Microsoft JhengHei", sans-serif;
  font-size: 17px;
  line-height: 1.85;
  background-color: var(--bg);
  background-image:
    radial-gradient(ellipse 120% 50% at 50% -10%, var(--bg-glow-top), transparent 60%),
    radial-gradient(ellipse 80% 40% at 80% 110%, var(--bg-glow-bottom), transparent 60%);
  min-height: 100vh;
}

a { color: var(--terracotta-dark); }
a:hover { color: var(--terracotta); }
a:focus-visible {
  outline: 3px solid var(--terracotta);
  outline-offset: 3px;
  border-radius: 4px;
}

.wrap {
  width: min(680px, calc(100% - 40px));
  margin: 0 auto;
  padding: 28px 0 72px;
}
.wrap-index { width: min(740px, calc(100% - 40px)); }

.topbar {
  height: 6px;
  background: linear-gradient(90deg, #8E3A16, #B4512A 40%, #D4894A 75%, #E8C090);
  position: sticky;
  top: 0;
  z-index: 10;
}

.crumb {
  margin: 0 0 10px;
  color: var(--muted);
  font-size: 0.86rem;
  font-weight: 600;
}
.crumb a {
  color: var(--muted);
  text-decoration: none;
}
.crumb a:hover { color: var(--terracotta); }
.crumb span { margin: 0 0.45em; opacity: 0.7; }

.kicker {
  display: block;
  margin: 8px 0 0;
  color: var(--terracotta);
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.22em;
  text-align: center;
}

.rule {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin: 14px 0 18px;
  color: var(--terracotta);
}
.rule::before,
.rule::after {
  content: "";
  width: 56px;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(180, 81, 42, 0.45), transparent);
}
.rule span {
  width: 6px;
  height: 6px;
  border-radius: 1px;
  background: var(--terracotta);
  transform: rotate(45deg);
  opacity: 0.85;
}

.issue-date {
  margin: 0 0 16px;
  text-align: center;
  font-family: "Noto Serif TC", "Songti TC", "PMingLiU", Georgia, serif;
  font-size: clamp(1.65rem, 6.4vw, 2.2rem);
  font-weight: 700;
  line-height: 1.35;
  letter-spacing: 0.02em;
}

.lede {
  margin: 0 auto 28px;
  color: var(--ink-soft);
  text-align: center;
  font-size: 1.02rem;
  line-height: 1.8;
  text-wrap: balance;
  max-width: 32em;
}

.tonight {
  background: var(--tonight-bg);
  border: 1px solid rgba(180, 81, 42, 0.18);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  padding: 22px 22px 24px;
  margin-bottom: 28px;
}
.tonight-label {
  display: inline-block;
  margin: 0 0 10px;
  padding: 3px 10px;
  border-radius: 999px;
  background: rgba(142, 58, 22, 0.10);
  color: var(--terracotta-dark);
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.10em;
}
.tonight p {
  margin: 0;
  font-family: "Noto Serif TC", "Songti TC", "PMingLiU", Georgia, serif;
  font-size: 1.08rem;
  font-weight: 600;
  line-height: 1.8;
}

.card {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  padding: 24px 22px 22px;
  margin-bottom: 20px;
}

@media (hover: hover) {
  .card { transition: transform 0.2s ease, box-shadow 0.2s ease; }
  .card:hover {
    transform: translateY(-2px);
    box-shadow: 0 14px 34px rgba(80, 50, 20, 0.11);
  }
}

.card-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  margin-bottom: 10px;
  border-radius: 50%;
  background: var(--terracotta);
  color: #FFFDF8;
  font-family: "Noto Serif TC", Georgia, serif;
  font-size: 0.95rem;
  font-weight: 700;
  line-height: 1;
}

.card h2 {
  margin: 0 0 12px;
  font-family: "Noto Serif TC", "Songti TC", "PMingLiU", Georgia, serif;
  font-size: 1.28rem;
  font-weight: 700;
  line-height: 1.45;
  overflow-wrap: break-word;
}

.meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 10px;
  margin: 0 0 14px;
}

.source {
  color: var(--muted);
  font-size: 0.88rem;
  line-height: 1.55;
  overflow-wrap: anywhere;
}

.badge {
  display: inline-block;
  flex: 0 0 auto;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  line-height: 1.5;
  white-space: nowrap;
}
.badge-research { background: #E3EDE4; color: #2F5D3A; }
.badge-edu { background: #F6E3D2; color: #8E3A16; }
.badge-practice { background: #EFE6D8; color: #5C4632; }
.badge-default { background: #EEE7DC; color: #5A4C40; }

.limit {
  margin: 0 0 14px;
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--limit-bg);
  color: var(--ink-soft);
  font-size: 0.88rem;
  line-height: 1.65;
}
.limit strong {
  color: var(--terracotta-dark);
  font-weight: 700;
}

.summary { margin: 0; overflow-wrap: break-word; text-wrap: pretty; }
.tonight p, .try p, .limit, .issue-card h2, .hero h2 { text-wrap: pretty; }

.try {
  margin: 16px 0 0;
  padding: 14px 16px 15px;
  border-radius: 14px;
  background: var(--try-bg);
  border-left: 3px solid var(--terracotta);
}
.try-label {
  display: block;
  margin: 0 0 6px;
  color: var(--terracotta-dark);
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.08em;
}
.try p { margin: 0; }

.read {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  margin-top: 16px;
  padding: 10px 18px;
  min-height: 44px;
  border-radius: 999px;
  background: var(--terracotta);
  color: #FFFDF8;
  text-decoration: none;
  font-weight: 600;
  font-size: 0.95rem;
}
.read:hover { background: var(--terracotta-dark); color: #FFFDF8; }
.read:focus-visible { outline-color: var(--terracotta-dark); }

.site-footer {
  margin-top: 36px;
  padding-top: 22px;
  border-top: 1px solid var(--line);
  color: var(--muted);
  font-size: 0.86rem;
  line-height: 1.7;
  text-align: center;
}
.site-footer p { margin: 0 0 8px; }
.site-footer a { font-weight: 600; }

/* ---------- Index / 總覽 ---------- */
.stat {
  margin: -12px auto 28px;
  text-align: center;
  color: var(--muted);
  font-size: 0.92rem;
}

.hero {
  display: block;
  background: var(--tonight-bg);
  border: 1px solid rgba(180, 81, 42, 0.18);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  padding: 24px 22px 22px;
  margin-bottom: 28px;
  text-decoration: none;
  color: inherit;
}
.hero:hover { color: inherit; }
@media (hover: hover) {
  .hero { transition: transform 0.2s ease, box-shadow 0.2s ease; }
  .hero:hover {
    transform: translateY(-2px);
    box-shadow: 0 14px 34px rgba(80, 50, 20, 0.11);
  }
}
.hero-badge {
  display: inline-block;
  margin: 0 0 10px;
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--terracotta);
  color: #FFFDF8;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.12em;
}
.hero .when {
  display: block;
  margin: 0 0 8px;
  color: var(--terracotta-dark);
  font-weight: 700;
  letter-spacing: 0.04em;
  font-size: 0.92rem;
}
.hero h2 {
  margin: 0 0 14px;
  font-family: "Noto Serif TC", "Songti TC", "PMingLiU", Georgia, serif;
  font-size: clamp(1.2rem, 4.6vw, 1.45rem);
  font-weight: 700;
  line-height: 1.55;
}
.hero-tonight {
  margin: 0 0 16px;
  padding: 14px 16px 15px;
  border-radius: 14px;
  background: rgba(255, 252, 247, 0.72);
  border-left: 3px solid var(--terracotta);
}
.hero-tonight p {
  margin: 0;
  font-family: "Noto Serif TC", "Songti TC", "PMingLiU", Georgia, serif;
  font-size: 1.02rem;
  font-weight: 600;
  line-height: 1.75;
}
.hero-foot,
.card-foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px 16px;
}
.item-count {
  color: var(--muted);
  font-size: 0.88rem;
  font-weight: 600;
}
.hero .cta,
.issue-card .cta {
  color: var(--terracotta-dark);
  font-weight: 700;
  font-size: 0.95rem;
}

.toolbar {
  margin: 8px 0 22px;
}
.search {
  display: block;
  position: relative;
  margin-bottom: 14px;
}
.search svg {
  position: absolute;
  left: 16px;
  top: 50%;
  width: 18px;
  height: 18px;
  transform: translateY(-50%);
  color: var(--muted);
  pointer-events: none;
}
.search input {
  width: 100%;
  min-height: 48px;
  padding: 10px 18px 10px 44px;
  border: 1px solid rgba(90, 60, 30, 0.16);
  border-radius: 999px;
  background: var(--paper);
  color: var(--ink);
  font: inherit;
  font-size: 1rem;
  box-shadow: 0 4px 14px rgba(80, 50, 20, 0.04);
}
.search input::placeholder { color: #9A8B7C; }
.search input:focus {
  outline: 3px solid var(--terracotta);
  outline-offset: 2px;
  border-color: transparent;
}

.tag-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.tag-btn {
  appearance: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 40px;
  padding: 6px 14px;
  border: 1px solid rgba(180, 81, 42, 0.22);
  border-radius: 999px;
  background: var(--paper);
  color: var(--terracotta-dark);
  font: inherit;
  font-size: 0.88rem;
  font-weight: 700;
  letter-spacing: 0.02em;
  cursor: pointer;
}
.tag-btn:hover { border-color: var(--terracotta); }
.tag-btn.is-active {
  background: var(--terracotta);
  color: #FFFDF8;
  border-color: var(--terracotta);
}
.tag-btn:focus-visible {
  outline: 3px solid var(--terracotta);
  outline-offset: 2px;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0 0 12px;
}
.tag {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 999px;
  background: rgba(180, 81, 42, 0.10);
  color: var(--terracotta-dark);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  line-height: 1.6;
}
.hero .tag { background: rgba(142, 58, 22, 0.12); }

.archive-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 6px 16px;
  margin: 8px 0 14px;
}
.archive-head h2 {
  margin: 0;
  font-family: "Noto Serif TC", "Songti TC", "PMingLiU", Georgia, serif;
  font-size: 1.15rem;
  font-weight: 700;
}
.result-meta {
  margin: 0;
  color: var(--muted);
  font-size: 0.88rem;
  font-weight: 600;
}

.issue-list { display: grid; gap: 16px; }
.issue-card {
  display: block;
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  padding: 22px 22px 20px;
  text-decoration: none;
  color: inherit;
}
.issue-card:hover { color: inherit; }
@media (hover: hover) {
  .issue-card { transition: transform 0.2s ease, box-shadow 0.2s ease; }
  .issue-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 14px 34px rgba(80, 50, 20, 0.11);
  }
}
.issue-card .when {
  display: block;
  margin: 0 0 8px;
  color: var(--terracotta);
  font-weight: 700;
  letter-spacing: 0.04em;
  font-size: 0.92rem;
}
.issue-card h2 {
  margin: 0 0 12px;
  font-family: "Noto Serif TC", "Songti TC", "PMingLiU", Georgia, serif;
  font-size: 1.12rem;
  font-weight: 700;
  line-height: 1.55;
}
.issue-tonight {
  margin: 0 0 14px;
  padding: 12px 14px 13px;
  border-radius: 14px;
  background: var(--try-bg);
  border-left: 3px solid var(--terracotta);
}
.issue-tonight p {
  margin: 0;
  font-size: 0.95rem;
  line-height: 1.7;
}

.empty {
  text-align: center;
  color: var(--muted);
  padding: 12px 8px 8px;
}
.empty[hidden],
.hero[hidden],
.issue-card[hidden],
.quick-ref[hidden],
.quick-ref li[hidden] { display: none; }

.quick-ref {
  margin-top: 40px;
  padding-top: 8px;
}
.quick-ref h2 {
  margin: 0 0 8px;
  text-align: center;
  font-family: "Noto Serif TC", "Songti TC", "PMingLiU", Georgia, serif;
  font-size: 1.2rem;
  font-weight: 700;
}
.quick-lead {
  margin: 0 auto 18px;
  max-width: 28em;
  text-align: center;
  color: var(--ink-soft);
  font-size: 0.95rem;
  line-height: 1.7;
}
.quick-ref ol {
  list-style: none;
  margin: 0;
  padding: 0;
  border-top: 1px solid var(--line);
}
.quick-ref li a {
  display: grid;
  grid-template-columns: 7.6em 1fr;
  gap: 12px 16px;
  padding: 14px 4px;
  border-bottom: 1px solid var(--line);
  text-decoration: none;
  color: inherit;
  align-items: start;
}
.quick-ref li a:hover { color: inherit; background: rgba(255, 252, 247, 0.7); }
.quick-ref time {
  color: var(--terracotta);
  font-weight: 700;
  font-size: 0.88rem;
  letter-spacing: 0.02em;
  padding-top: 0.15em;
}
.quick-ref .ref-text {
  margin: 0;
  font-size: 0.95rem;
  line-height: 1.7;
  color: var(--ink);
}

@media (max-width: 560px) {
  .quick-ref li a {
    grid-template-columns: 1fr;
    gap: 4px;
  }
}

@media (min-width: 720px) {
  .wrap { padding: 44px 0 88px; }
  body { font-size: 18px; }
  .card, .tonight, .issue-card, .hero { padding: 28px 28px 26px; }
  .card h2 { font-size: 1.4rem; }
}
""".strip()


INDEX_JS = r"""
(function () {
  var search = document.getElementById("q");
  var buttons = Array.prototype.slice.call(document.querySelectorAll(".tag-btn"));
  var hero = document.getElementById("latest");
  var cards = Array.prototype.slice.call(document.querySelectorAll(".issue-card"));
  var refs = Array.prototype.slice.call(document.querySelectorAll(".quick-item"));
  var quick = document.getElementById("quick-ref");
  var meta = document.getElementById("result-meta");
  var empty = document.getElementById("empty");
  var archiveTitle = document.getElementById("archive-title");
  var currentTag = "";

  function norm(s) {
    return (s || "").toLowerCase();
  }

  function match(el) {
    var tags = (el.getAttribute("data-tags") || "").split("|");
    var text = norm(el.getAttribute("data-search") || "");
    var tagOk = !currentTag || tags.indexOf(currentTag) !== -1;
    var query = norm(search && search.value).trim();
    var qOk = !query || text.indexOf(query) !== -1;
    return tagOk && qOk;
  }

  function apply() {
    var query = norm(search && search.value).trim();
    var filtering = currentTag !== "" || query !== "";
    var visible = 0;

    if (hero) hero.hidden = filtering;

    cards.forEach(function (card) {
      var isLatest = card.classList.contains("is-latest");
      var ok = match(card);
      var show = filtering ? ok : !isLatest;
      card.hidden = !show;
      if (show) visible += 1;
    });

    var refVisible = 0;
    refs.forEach(function (li) {
      var ok = filtering ? match(li) : true;
      li.hidden = !ok;
      if (ok) refVisible += 1;
    });
    if (quick) quick.hidden = filtering && refVisible === 0;

    if (meta) {
      if (!filtering) {
        meta.textContent = "共 " + cards.length + " 期";
      } else if (visible) {
        meta.textContent = "找到 " + visible + " 期";
      } else {
        meta.textContent = "沒有符合的期數";
      }
    }
    if (archiveTitle) {
      archiveTitle.textContent = filtering ? "篩選結果" : "過去期數";
    }
    if (empty) empty.hidden = !filtering || visible > 0;
  }

  if (search) search.addEventListener("input", apply);
  buttons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      currentTag = btn.getAttribute("data-tag") || "";
      buttons.forEach(function (other) {
        var on = other === btn;
        other.classList.toggle("is-active", on);
        other.setAttribute("aria-pressed", on ? "true" : "false");
      });
      apply();
    });
  });
  apply();
})();
""".strip()


def chinese_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    w = WEEKDAYS[d.weekday()]
    return f"{d.year} 年 {d.month} 月 {d.day} 日（{w}）"


def short_chinese_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    w = WEEKDAYS[d.weekday()]
    return f"{d.month} 月 {d.day} 日（{w}）"


def infer_tags(issue: dict) -> list[str]:
    parts = [issue.get("summary") or ""]
    for item in issue.get("items") or []:
        parts.append(item.get("title") or "")
    text = "\n".join(parts)
    return [tag for tag, keys in ((t, TAG_KEYWORDS[t]) for t in TAG_ORDER) if any(k in text for k in keys)]


def resolve_tags(issue: dict) -> list[str]:
    manual = issue.get("tags") or []
    if manual and not isinstance(manual, list):
        raise SystemExit(f"tags must be a list of strings in {issue.get('date')}")
    cleaned = [str(t).strip() for t in manual if str(t).strip()]
    wanted = set(infer_tags(issue)) | set(cleaned)
    merged: list[str] = []
    seen: set[str] = set()
    for tag in TAG_ORDER:
        if tag in wanted:
            merged.append(tag)
            seen.add(tag)
    for tag in cleaned:
        if tag not in seen:
            merged.append(tag)
            seen.add(tag)
    return merged


def search_blob(issue: dict) -> str:
    parts = [
        issue["date"],
        chinese_date(issue["date"]),
        short_chinese_date(issue["date"]),
        issue.get("summary") or "",
        issue.get("tonight_one_thing") or "",
        " ".join(issue.get("_tags") or []),
    ]
    for item in issue.get("items") or []:
        parts.extend([
            item.get("title") or "",
            item.get("summary") or "",
            item.get("source") or "",
        ])
    return " ".join(parts)


def collect_filter_tags(issues: list[dict]) -> list[str]:
    present = set()
    extras: list[str] = []
    for issue in issues:
        for tag in issue.get("_tags") or []:
            if tag not in present:
                present.add(tag)
                if tag not in TAG_ORDER:
                    extras.append(tag)
    return [t for t in TAG_ORDER if t in present] + extras


def load_issues() -> list[dict]:
    if not DATA_DIR.exists():
        return []
    issues = []
    for path in sorted(DATA_DIR.glob("*.json")):
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        if "date" not in data:
            raise SystemExit(f"Missing 'date' in {path}")
        if path.stem != data["date"]:
            raise SystemExit(f"Filename {path.name} does not match date {data['date']}")
        data["_tags"] = resolve_tags(data)
        issues.append(data)
    issues.sort(key=lambda x: x["date"], reverse=True)
    return issues


def badge_class(label: str) -> str:
    return BADGE_CLASS.get(label, "badge-default")


def font_links() -> str:
    return """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;600;700&family=Noto+Serif+TC:wght@600;700&display=swap" rel="stylesheet">
""".strip()


def head(title: str, description: str, url: str, og_type: str = "article") -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<meta name="theme-color" content="#FBF6EE">
<meta name="color-scheme" content="light">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:type" content="{escape(og_type)}">
<meta property="og:locale" content="zh_TW">
<meta property="og:url" content="{escape(url)}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{escape(title)}">
<meta name="twitter:description" content="{escape(description)}">
{font_links()}
<style>
{CSS}
</style>
</head>
"""


def render_item(index: int, item: dict) -> str:
    limitation = (item.get("limitation") or "").strip()
    limit_html = ""
    if limitation:
        limit_html = (
            f'<p class="limit"><strong>研究限制</strong>　{escape(limitation)}</p>'
        )
    cred = item.get("credibility") or ""
    return f"""
<article class="card">
  <span class="card-num" aria-hidden="true">{index}</span>
  <h2>{escape(item["title"])}</h2>
  <div class="meta">
    <span class="source">{escape(item["source"])}</span>
    <span class="badge {badge_class(cred)}">{escape(cred)}</span>
  </div>
  {limit_html}
  <p class="summary">{escape(item["summary"])}</p>
  <div class="try">
    <span class="try-label">今晚可以試</span>
    <p>{escape(item["try_tonight"])}</p>
  </div>
  <a class="read" href="{escape(item["link"], quote=True)}" target="_blank" rel="noopener noreferrer">閱讀原文</a>
</article>
""".strip()


def render_daily(issue: dict) -> str:
    iso = issue["date"]
    display = chinese_date(iso)
    title = f"ADHD 青少年親子精選｜{display}"
    url = f"{SITE_BASE}/{iso}/"
    items = "\n".join(
        render_item(i, item) for i, item in enumerate(issue["items"], 1)
    )
    return f"""{head(title, issue["summary"], url)}
<body>
  <div class="topbar" aria-hidden="true"></div>
  <main class="wrap">
    <nav class="crumb" aria-label="麵包屑">
      <a href="../">總覽</a><span aria-hidden="true">／</span>本期
    </nav>
    <header>
      <span class="kicker">ADHD 青少年親子精選</span>
      <div class="rule" aria-hidden="true"><span></span></div>
      <h1 class="issue-date">{escape(display)}</h1>
      <p class="lede">{escape(issue["summary"])}</p>
    </header>
    <section class="tonight" aria-labelledby="tonight-label">
      <p class="tonight-label" id="tonight-label">今晚只試一件事</p>
      <p>{escape(issue["tonight_one_thing"])}</p>
    </section>
    {items}
    <footer class="site-footer">
      <p>本頁內容為家長參考資料彙整，不能取代醫師或心理專業人員的評估與建議。</p>
      <p>本頁內容由 Grok 協助蒐集整理（made by Grok）。</p>
      <p><a href="../">回到總覽</a></p>
    </footer>
  </main>
</body>
</html>
"""


def render_tags(tags: list[str]) -> str:
    if not tags:
        return ""
    pills = "".join(f'<span class="tag">{escape(t)}</span>' for t in tags)
    return f'<div class="tags">{pills}</div>'


def render_issue_card(issue: dict, latest: bool = False) -> str:
    iso = issue["date"]
    display = chinese_date(iso)
    tags = issue.get("_tags") or []
    count = len(issue.get("items") or [])
    klass = "issue-card is-latest" if latest else "issue-card"
    search = escape(search_blob(issue), quote=True)
    tag_attr = escape("|".join(tags), quote=True)
    return f"""
<a class="{klass}" href="{escape(iso, quote=True)}/" data-date="{escape(iso, quote=True)}" data-tags="{tag_attr}" data-search="{search}">
  <span class="when">{escape(display)}</span>
  <h2>{escape(issue["summary"])}</h2>
  <div class="issue-tonight">
    <span class="try-label">今晚只試一件事</span>
    <p>{escape(issue["tonight_one_thing"])}</p>
  </div>
  {render_tags(tags)}
  <div class="card-foot">
    <span class="item-count">{count} 則精選</span>
    <span class="cta">閱讀本期</span>
  </div>
</a>
""".strip()


def render_hero(issue: dict) -> str:
    iso = issue["date"]
    display = chinese_date(iso)
    tags = issue.get("_tags") or []
    count = len(issue.get("items") or [])
    return f"""
<a class="hero" id="latest" href="{escape(iso, quote=True)}/" aria-labelledby="hero-title">
  <span class="hero-badge">最新一期</span>
  <span class="when">{escape(display)}</span>
  <h2 id="hero-title">{escape(issue["summary"])}</h2>
  <div class="hero-tonight">
    <span class="try-label">今晚只試一件事</span>
    <p>{escape(issue["tonight_one_thing"])}</p>
  </div>
  {render_tags(tags)}
  <div class="hero-foot">
    <span class="item-count">{count} 則精選</span>
    <span class="cta">閱讀本期</span>
  </div>
</a>
""".strip()


def render_quick_item(issue: dict) -> str:
    iso = issue["date"]
    tags = issue.get("_tags") or []
    search = escape(search_blob(issue), quote=True)
    tag_attr = escape("|".join(tags), quote=True)
    return f"""
<li class="quick-item" data-tags="{tag_attr}" data-search="{search}">
  <a href="{escape(iso, quote=True)}/">
    <time datetime="{escape(iso, quote=True)}">{escape(short_chinese_date(iso))}</time>
    <p class="ref-text">{escape(issue["tonight_one_thing"])}</p>
  </a>
</li>
""".strip()


def render_index(issues: list[dict]) -> str:
    title = "ADHD 青少年親子精選・總覽"
    description = "每日為家長篩選有參考價值的研究、衛教與實務文章。每期都有一句主題，以及一件今晚就可以試的小事。"
    n = len(issues)

    if not issues:
        listing = '<p class="empty">尚無刊出內容。</p>'
        hero = ""
        toolbar = ""
        archive = ""
        quick = ""
        stat = ""
        js = ""
    else:
        latest = issues[0]
        latest_display = short_chinese_date(latest["date"])
        stat = (
            f'<p class="stat">目前已有 {n} 期，最新一期是 {escape(latest_display)}。</p>'
        )
        hero = render_hero(latest)
        filter_tags = collect_filter_tags(issues)
        buttons = [
            '<button type="button" class="tag-btn is-active" data-tag="" aria-pressed="true">全部</button>'
        ]
        for tag in filter_tags:
            buttons.append(
                f'<button type="button" class="tag-btn" data-tag="{escape(tag, quote=True)}" aria-pressed="false">{escape(tag)}</button>'
            )
        toolbar = f"""
<div class="toolbar">
  <label class="search">
    <span class="visually-hidden" style="position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0;">搜尋期數</span>
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <circle cx="11" cy="11" r="7"></circle>
      <path d="M20 20l-3.5-3.5"></path>
    </svg>
    <input type="search" id="q" placeholder="搜尋主題、建議或日期" autocomplete="off">
  </label>
  <div class="tag-filters" role="group" aria-label="依主題篩選">
    {"".join(buttons)}
  </div>
</div>
""".strip()
        cards = "\n".join(
            render_issue_card(issue, latest=(i == 0)) for i, issue in enumerate(issues)
        )
        archive = f"""
<div class="archive-head">
  <h2 id="archive-title">過去期數</h2>
  <p class="result-meta" id="result-meta">共 {n} 期</p>
</div>
<div class="issue-list" id="issue-list">
{cards}
</div>
<p class="empty" id="empty" hidden>沒有符合的期數，換個主題或關鍵字試試看。</p>
""".strip()
        quick_items = "\n".join(render_quick_item(issue) for issue in issues)
        quick = f"""
<section class="quick-ref" id="quick-ref" aria-labelledby="quick-title">
  <h2 id="quick-title">今晚只試一件事・速查</h2>
  <p class="quick-lead">想快速翻過去哪一晚的那一件事，可以從這裡找。</p>
  <ol>
{quick_items}
  </ol>
</section>
""".strip()
        js = f"<script>\n{INDEX_JS}\n</script>"
        listing = ""

    body_main = "\n".join(
        part for part in (stat, hero, toolbar, listing, archive, quick) if part
    )

    return f"""{head(title, description, SITE_BASE + "/", og_type="website")}
<body>
  <div class="topbar" aria-hidden="true"></div>
  <main class="wrap wrap-index">
    <header>
      <span class="kicker">ADHD 青少年親子精選</span>
      <div class="rule" aria-hidden="true"><span></span></div>
      <h1 class="issue-date">每日精選總覽</h1>
      <p class="lede">{escape(description)}</p>
    </header>
    {body_main}
    <footer class="site-footer">
      <p>本站內容為家長參考資料彙整，不能取代醫師或心理專業人員的評估與建議。</p>
      <p>本頁內容由 Grok 協助蒐集整理（made by Grok）。</p>
    </footer>
  </main>
  {js}
</body>
</html>
"""


def build() -> None:
    issues = load_issues()
    for issue in issues:
        dest = ROOT / issue["date"]
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "index.html").write_text(render_daily(issue), encoding="utf-8")
        print(f"wrote {dest / 'index.html'}")
        print(f"  tags: {', '.join(issue['_tags']) or '（無）'}")
    (ROOT / "index.html").write_text(render_index(issues), encoding="utf-8")
    print(f"wrote {ROOT / 'index.html'} ({len(issues)} issue(s))")


if __name__ == "__main__":
    try:
        build()
    except Exception as exc:  # pragma: no cover
        print(f"build failed: {exc}", file=sys.stderr)
        raise
