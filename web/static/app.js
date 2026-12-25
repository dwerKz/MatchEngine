// Answers come from the local server, or from Python running in the page (the hosted demo).
async function request(path, body) {
  if (window.localEngine) return window.localEngine(path, body);
  const options = body === undefined
    ? {}
    : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const response = await fetch(path, options);
  return response.json();
}
const MAX_SUBS = 5;

const FORMATION_LAYOUT = {
  "4-4-2": [
    { pos: "GK", x: 6, y: 50 },
    { pos: "LB", x: 22, y: 16 }, { pos: "CB", x: 18, y: 38 }, { pos: "CB", x: 18, y: 62 }, { pos: "RB", x: 22, y: 84 },
    { pos: "LM", x: 50, y: 16 }, { pos: "CM", x: 46, y: 38 }, { pos: "CM", x: 46, y: 62 }, { pos: "RM", x: 50, y: 84 },
    { pos: "ST", x: 80, y: 40 }, { pos: "ST", x: 80, y: 60 },
  ],
  "4-3-3": [
    { pos: "GK", x: 6, y: 50 },
    { pos: "LB", x: 22, y: 16 }, { pos: "CB", x: 18, y: 38 }, { pos: "CB", x: 18, y: 62 }, { pos: "RB", x: 22, y: 84 },
    { pos: "CDM", x: 40, y: 50 }, { pos: "CM", x: 52, y: 32 }, { pos: "CM", x: 52, y: 68 },
    { pos: "LW", x: 78, y: 16 }, { pos: "ST", x: 85, y: 50 }, { pos: "RW", x: 78, y: 84 },
  ],
  "4-2-3-1": [
    { pos: "GK", x: 6, y: 50 },
    { pos: "LB", x: 22, y: 16 }, { pos: "CB", x: 18, y: 38 }, { pos: "CB", x: 18, y: 62 }, { pos: "RB", x: 22, y: 84 },
    { pos: "CDM", x: 38, y: 38 }, { pos: "CDM", x: 38, y: 62 },
    { pos: "LM", x: 62, y: 16 }, { pos: "CAM", x: 62, y: 50 }, { pos: "RM", x: 62, y: 84 },
    { pos: "ST", x: 85, y: 50 },
  ],
  "3-5-2": [
    { pos: "GK", x: 6, y: 50 },
    { pos: "CB", x: 18, y: 30 }, { pos: "CB", x: 16, y: 50 }, { pos: "CB", x: 18, y: 70 },
    { pos: "LWB", x: 38, y: 10 }, { pos: "CM", x: 48, y: 35 }, { pos: "CM", x: 46, y: 50 }, { pos: "CM", x: 48, y: 65 }, { pos: "RWB", x: 38, y: 90 },
    { pos: "ST", x: 80, y: 40 }, { pos: "ST", x: 80, y: 60 },
  ],
};

function layoutSide(side, mirrored) {
  const template = FORMATION_LAYOUT[side.formation];
  const used = new Set();
  const out = [];
  for (const slot of template) {
    let player = side.players.find((p) => p.position === slot.pos && !used.has(p.name));
    if (!player) player = side.players.find((p) => !used.has(p.name));
    if (!player) continue;
    used.add(player.name);
    // Each side stands in its own half, so the two sets of dots never cover each other.
    const ownHalf = 3 + slot.x * 0.5;
    const x = mirrored ? 100 - ownHalf : ownHalf;
    out.push({ player, x, y: slot.y, sentOff: side.removed.has(player.name) });
  }
  return out;
}


function ballTargetFor(state, ev, counter) {
  const possIsHome = ev.possessing_side === "home";
  const actingIsHome = ev.acting_side === "home";
  if ((ev.type === "sut" || ev.type === "penalty")) {
    const xBase = actingIsHome ? 93 : 7;
    const y = 50 + (hashJitter(counter) * 14 - 7);
    return { x: xBase, y: Math.max(38, Math.min(62, y)) };
  }
  if (ev.type === "corner") {
    const xBase = actingIsHome ? 97 : 3;
    const y = hashJitter(counter) > 0.5 ? 4 : 96;
    return { x: xBase, y };
  }
  const zoneMap = possIsHome ? { aparare: 15, mijloc: 50, atac: 85 } : { aparare: 85, mijloc: 50, atac: 15 };
  const y = 50 + (hashJitter(counter) * 40 - 20);
  return { x: zoneMap[ev.zone] ?? 50, y: Math.max(10, Math.min(90, y)) };
}
function hashJitter(seedInt) {
  const x = Math.sin(seedInt * 999.77) * 10000;
  return x - Math.floor(x);
}


const App = {
  teams: [],
  matchId: null,
  home: null, away: null,
  eventsShown: [],
  playing: false, speed: 1, timer: null,
  activeTab: "commentary", debugOn: false, lastEvent: null,
  trail: [], eventCounter: 0,
  stats: null,
  serverOffline: false,
  finished: false,

  async init() {
    this.renderLoading();
    try {
      this.teams = await request("/api/teams");
      this.renderSetup();
    } catch (e) {
      this.serverOffline = true;
      this.renderOfflineError();
    }
  },

  renderLoading() {
    document.getElementById("app").innerHTML = `<div class="setup-screen"><div class="loading">${window.localEngine ? "Se incarca motorul Python in browser, prima data dureaza cateva secunde..." : "Se conecteaza la motor..."}</div></div>`;
  },

  renderOfflineError() {
    document.getElementById("app").innerHTML = `
      <div class="setup-screen">
        <div class="setup-card">
          <div class="setup-title" style="color:var(--red)">SERVER NECONECTAT</div>
          <div class="setup-sub">
            Aceasta pagina are nevoie de serverul Python pornit.<br/><br/>
            In terminal, din folderul proiectului:<br/>
            <code>python3 -m web.server</code><br/><br/>
            apoi reincarca aceasta pagina.
          </div>
          <button class="btn-primary" onclick="location.reload()">REINCARCA</button>
        </div>
      </div>`;
  },

  groupedTeamOptions() {
    const demo = this.teams.filter((t) => ["FC Atlas", "CS Speranta", "AS Fulger"].includes(t.name));
    const real = this.teams.filter((t) => !demo.includes(t));
    return { demo, real };
  },

  renderSetup() {
    const { demo, real } = this.groupedTeamOptions();
    const optionsHtml = (defaultName) => {
      let html = '<optgroup label="Cluburi reale">';
      real.forEach((t) => { html += `<option value="${t.name}" ${t.name === defaultName ? "selected" : ""}>${t.name}</option>`; });
      html += '</optgroup><optgroup label="Fixtures demo">';
      demo.forEach((t) => { html += `<option value="${t.name}">${t.name}</option>`; });
      html += "</optgroup>";
      return html;
    };
    document.getElementById("app").innerHTML = `
      <div class="setup-screen">
        <div class="setup-card">
          <div class="setup-title">MOTOR DE MECI</div>
          <div class="setup-sub connected">conectat la motorul Python (localhost)</div>
          <div class="setup-row">
            <div class="team-picker"><label>Gazda</label><select id="home-select">${optionsHtml("FC Barcelona")}</select></div>
            <div class="vs-label">VS</div>
            <div class="team-picker"><label>Oaspete</label><select id="away-select">${optionsHtml("Real Madrid")}</select></div>
          </div>
          <div class="setup-row seed-row">
            <label>Seed (optional)</label>
            <input id="seed-input" type="number" placeholder="aleator" />
          </div>
          <button id="start-btn" class="btn-primary">PORNESTE MECIUL</button>
          <div id="setup-error" class="setup-error"></div>
        </div>
      </div>`;
    document.getElementById("start-btn").onclick = () => this.startMatch();
  },

  async startMatch() {
    const homeName = document.getElementById("home-select").value;
    const awayName = document.getElementById("away-select").value;
    const seedRaw = document.getElementById("seed-input").value;
    const seed = seedRaw === "" ? null : parseInt(seedRaw, 10);
    const errEl = document.getElementById("setup-error");
    errEl.textContent = "";

    if (homeName === awayName) { errEl.textContent = "Alege doua echipe diferite."; return; }

    try {
      const data = await request("/api/match", { home: homeName, away: awayName, seed });
      if (data.error) { errEl.textContent = data.error; return; }

      this.matchId = data.match_id;
      this.home = {};
      this.away = {};
      this.applyState(data);
      this.eventsShown = [];
      this.eventCounter = 0;
      this.playing = false; this.speed = 1; this.finished = false;

      this.renderMatch();
      this.updatePitch(null);
    } catch (e) {
      errEl.textContent = "Nu s-a putut porni meciul - verifica daca serverul ruleaza.";
    }
  },

  teamName(side) { return side === "home" ? this.home.name : this.away.name; },

  renderMatch() {
    const h = this.home, a = this.away;
    document.getElementById("app").innerHTML = `
      <div class="match-screen">
        <div class="scorebar">
          <div class="team-chip" style="--tc:${h.colors.primary}"><span class="dot"></span>${h.name}</div>
          <div class="score-block"><span id="score-home">0</span><span class="score-sep">:</span><span id="score-away">0</span></div>
          <div class="team-chip right" style="--tc:${a.colors.primary}">${a.name}<span class="dot"></span></div>
          <div class="clock" id="clock">1'</div>
        </div>
        <div class="main-area">
          <div class="pitch-wrap">
            <svg id="pitch" viewBox="0 0 100 100" preserveAspectRatio="xMidYMid meet"></svg>
            <div class="pitch-controls">
              <button id="play-btn" class="ctrl-btn">▶</button>
              <div class="speed-group">
                ${[0.5, 1, 2, 5, 20].map((s) => `<button class="speed-btn" data-speed="${s}">${s === 20 ? "MAX" : s + "x"}</button>`).join("")}
              </div>
              <button id="debug-btn" class="ctrl-btn small">DEBUG</button>
              <button id="new-match-btn" class="ctrl-btn small">MECI NOU</button>
            </div>
          </div>
          <div class="side-panel">
            <div class="tabs">
              <button class="tab-btn active" data-tab="commentary">COMENTARIU</button>
              <button class="tab-btn" data-tab="subs-home">${shortName(h.name)}</button>
              <button class="tab-btn" data-tab="subs-away">${shortName(a.name)}</button>
              <button class="tab-btn" data-tab="stats">STATS</button>
            </div>
            <div class="tab-content" id="tab-content"></div>
          </div>
        </div>
        <div id="debug-panel" class="debug-panel hidden"></div>
      </div>`;
    document.getElementById("play-btn").onclick = () => this.togglePlay();
    document.getElementById("new-match-btn").onclick = () => { clearTimeout(this.timer); this.playing = false; this.renderSetup(); };
    document.querySelectorAll(".speed-btn").forEach((b) => {
      b.onclick = () => { this.speed = parseFloat(b.dataset.speed); this.highlightSpeed(); if (this.playing) this.restartTimer(); };
    });
    document.getElementById("debug-btn").onclick = () => { this.debugOn = !this.debugOn; this.renderDebug(); };
    document.querySelectorAll(".tab-btn").forEach((b) => { b.onclick = () => this.setTab(b.dataset.tab); });
    this.highlightSpeed();
    this.setTab("commentary");
    this.drawPitchBase();
  },

  highlightSpeed() {
    document.querySelectorAll(".speed-btn").forEach((b) => b.classList.toggle("active", parseFloat(b.dataset.speed) === this.speed));
  },

  setTab(tab) {
    this.activeTab = tab;
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
    this.renderTabContent();
  },

  renderTabContent() {
    const el = document.getElementById("tab-content");
    if (!el) return;
    if (this.activeTab === "commentary") {
      el.innerHTML = `<div class="commentary-feed">${this.eventsShown.slice().reverse().map(commentaryLineHtml).join("")}</div>`;
    } else if (this.activeTab === "subs-home") {
      el.innerHTML = this.subsPanelHtml(this.home, "home");
      this.wireSubsPanel("home");
    } else if (this.activeTab === "subs-away") {
      el.innerHTML = this.subsPanelHtml(this.away, "away");
      this.wireSubsPanel("away");
    } else if (this.activeTab === "stats") {
      el.innerHTML = this.statsHtml();
    }
  },

  applyState(data) {
    for (const key of ["home", "away"]) {
      Object.assign(this[key], data[key]);
      this[key].removed = new Set([...data[key].injured, ...data[key].sent_off]);
    }
    this.stats = data.stats;
    this.finished = data.finished;
  },

  subsPanelHtml(side, key) {
    const canSub = side.subs_used < MAX_SUBS && !this.finished;
    const rows = side.players.map((p) => {
      const sentOff = side.sent_off.includes(p.name);
      const tag = sentOff ? "ELIMINAT" : side.injured.includes(p.name) ? "ACCIDENTAT" : "";
      return `
      <div class="player-row ${tag ? "removed" : ""}">
        <span class="p-pos">${p.position}</span><span class="p-name">${p.name}</span>
        ${tag ? `<span class="p-tag">${tag}</span>` : ""}
        ${canSub && !sentOff ? `<button class="sub-btn" data-out="${p.name}" data-side="${key}">SCHIMBA</button>` : ""}
      </div>`;
    }).join("");
    const bench = side.bench.map((p) => `<div class="bench-row"><span class="p-pos">${p.position}</span><span class="p-name">${p.name}</span></div>`).join("");
    return `
      <div class="subs-used">Schimbari facute: ${side.subs_used}/${MAX_SUBS}</div>
      <div class="subs-section-title">TITULARI</div>${rows}
      <div class="subs-section-title">BANCA (${side.bench.length})</div>${bench || '<div class="bench-empty">Banca goala</div>'}
    `;
  },

  wireSubsPanel(key) {
    document.querySelectorAll(".sub-btn").forEach((btn) => {
      btn.onclick = () => this.openSubPicker(key, btn.dataset.out);
    });
  },

  async openSubPicker(sideKey, outName) {
    const side = sideKey === "home" ? this.home : this.away;
    const outPlayer = side.players.find((p) => p.name === outName);
    const outIsGk = outPlayer.position === "GK";
    const eligibleBench = side.bench
      .map((p, originalIdx) => ({ ...p, originalIdx }))
      .filter((p) => (p.position === "GK") === outIsGk);

    if (eligibleBench.length === 0) {
      alert(outIsGk ? "Nu mai e niciun portar de rezerva pe banca." : "Nu mai sunt jucatori de camp pe banca.");
      return;
    }
    const choice = eligibleBench.map((p, i) => `${i + 1}. ${p.name} (${p.position})`).join("\n");
    const answer = prompt(`Cine intra in locul lui ${outName}?\n\n${choice}\n\nScrie numarul:`);
    const pick = parseInt(answer, 10) - 1;
    if (isNaN(pick) || pick < 0 || pick >= eligibleBench.length) return;
    const idx = eligibleBench[pick].originalIdx;

    try {
      const data = await request(`/api/match/${this.matchId}/substitute`, {
        side: sideKey, out_name: outName, bench_index: idx,
      });
      if (data.error) { alert(data.error); return; }

      this.applyState(data);
      this.pushSystemLine(`⇄ Schimbare la ${side.name}: ${data.result.out} iese, ${data.result.in} intra.`);
      this.renderTabContent();
      this.updatePitch(this.lastEvent);
    } catch (e) {
      alert("Schimbarea a esuat - verifica conexiunea la server.");
    }
  },

  statsHtml() {
    const rows = [
      ["Posesie %", "possession_pct"], ["Suturi", "shots"], ["Pe poarta", "shots_on_target"],
      ["Cornere", "corners"], ["Faulturi", "fouls"], ["Galbene", "yellow_cards"],
      ["Rosii", "red_cards"], ["Accidentari", "injuries"],
    ];
    const value = (side, key) => Math.round(this.stats[side][key]);
    return `<table class="stats-table">${rows.map(([label, key]) => `<tr><td>${value("home", key)}</td><td class="stat-label">${label}</td><td>${value("away", key)}</td></tr>`).join("")}</table>`;
  },

  togglePlay() {
    this.playing = !this.playing;
    document.getElementById("play-btn").textContent = this.playing ? "⏸" : "▶";
    if (this.playing) this.restartTimer(); else clearTimeout(this.timer);
  },

  restartTimer() {
    clearTimeout(this.timer);
    if (!this.playing) return;
    const delay = Math.max(25, Math.min(1600, 900 / this.speed));
    this.timer = setTimeout(async () => { await this.tick(); if (this.playing) this.restartTimer(); }, delay);
  },

  async tick() {
    if (!this.matchId || this.finished) { this.playing = false; return; }
    let data;
    try {
      data = await request(`/api/match/${this.matchId}/step`, {});
    } catch (e) {
      this.playing = false;
      this.pushSystemLine("Conexiunea la server s-a intrerupt.");
      return;
    }
    const ev = data.event;
    if (!ev) { this.stop(); return; }
    this.eventCounter += 1;
    this.lastEvent = ev;
    this.applyState(data);

    if (data.halftime) {
      this.eventsShown.push({ type: "halftime", text: "--- PAUZA ---", minute_label: "PAUZA" });
    }
    this.eventsShown.push(ev);
    document.getElementById("score-home").textContent = ev.home_score;
    document.getElementById("score-away").textContent = ev.away_score;
    document.getElementById("clock").textContent = ev.minute_label;
    this.updatePitch(ev);

    // The subs tabs are redrawn only when the lineup changes, so their buttons stay clickable.
    if (!this.activeTab.startsWith("subs") || ev.red_card || ev.injury || data.finished) this.renderTabContent();
    this.renderDebug();

    if (ev.injury && this[ev.hurt_side].subs_used < MAX_SUBS && !data.finished) {
      this.stop();
      this.pushSystemLine(`${ev.hurt_player} s-a accidentat. Il poti schimba din tab-ul echipei, apoi apasa ▶.`);
    }
    if (data.finished) {
      this.stop();
      this.pushSystemLine(`FLUIER FINAL: ${this.home.name} ${ev.home_score} - ${ev.away_score} ${this.away.name}`);
    }
  },

  stop() {
    this.playing = false;
    clearTimeout(this.timer);
    const btn = document.getElementById("play-btn");
    if (btn) btn.textContent = "▶";
  },

  pushSystemLine(text) {
    this.eventsShown.push({ type: "system", text, minute_label: "" });
    if (this.activeTab === "commentary") this.renderTabContent();
  },


  drawPitchBase() {
    const svg = document.getElementById("pitch");
    svg.innerHTML = `
      <defs>
        <pattern id="stripes" width="12.5" height="100" patternUnits="userSpaceOnUse">
          <rect width="12.5" height="100" fill="var(--pitch-dark)"/>
          <rect width="6.25" height="100" fill="var(--pitch-light)"/>
        </pattern>
      </defs>
      <rect x="0" y="0" width="100" height="100" fill="url(#stripes)" />
      <rect x="1" y="4" width="98" height="92" fill="none" stroke="var(--line)" stroke-width="0.4"/>
      <line x1="50" y1="4" x2="50" y2="96" stroke="var(--line)" stroke-width="0.4"/>
      <circle cx="50" cy="50" r="9" fill="none" stroke="var(--line)" stroke-width="0.4"/>
      <rect x="1" y="30" width="14" height="40" fill="none" stroke="var(--line)" stroke-width="0.4"/>
      <rect x="85" y="30" width="14" height="40" fill="none" stroke="var(--line)" stroke-width="0.4"/>
      <rect x="1" y="40" width="5" height="20" fill="none" stroke="var(--line)" stroke-width="0.4"/>
      <rect x="94" y="40" width="5" height="20" fill="none" stroke="var(--line)" stroke-width="0.4"/>
      <g id="trail"></g>
      <g id="home-players"></g>
      <g id="away-players"></g>
      <circle id="ball" cx="50" cy="50" r="1.3" fill="var(--accent)" stroke="#00000055" stroke-width="0.2"/>
    `;
  },

  updatePitch(ev) {
    if (!this.home) return;
    this.renderSide("home-players", layoutSide(this.home, false), "home", ev);
    this.renderSide("away-players", layoutSide(this.away, true), "away", ev);
    const target = ev ? ballTargetFor(this, ev, this.eventCounter) : { x: 50, y: 50 };
    this.animateBall(target, ev);
  },

  renderSide(groupId, layout, sideKey, ev) {
    const g = document.getElementById(groupId);
    if (!g) return;
    const side = sideKey === "home" ? this.home : this.away;
    const activeName = ev && ev.player;
    g.innerHTML = layout.map((slot) => {
      const isActive = ev && slot.player.name === activeName && ev.acting_side === sideKey;
      const cls = ["player-mark"];
      if (slot.sentOff) cls.push("sent-off");
      if (isActive) cls.push(ev.is_goal ? "pulse-goal" : "pulse-active");
      return `<g class="${cls.join(" ")}" transform="translate(${slot.x},${slot.y})">
        <circle r="2.6" fill="${side.colors.primary}" stroke="${side.colors.secondary}" stroke-width="0.35"/>
      </g>`;
    }).join("");
  },

  animateBall(target, ev) {
    const ball = document.getElementById("ball");
    if (!ball) return;
    ball.setAttribute("cx", target.x);
    ball.setAttribute("cy", target.y);
    this.trail.push({ x: target.x, y: target.y });
    if (this.trail.length > 5) this.trail.shift();
    const trailG = document.getElementById("trail");
    if (trailG) {
      trailG.innerHTML = this.trail.map((t, i) =>
        `<circle cx="${t.x}" cy="${t.y}" r="${0.5 + i * 0.15}" fill="var(--accent)" opacity="${0.08 + i * 0.07}"/>`
      ).join("");
    }
    if (ev && ev.is_goal) this.flashGoal();
  },

  flashGoal() {
    const wrap = document.querySelector(".pitch-wrap");
    if (!wrap) return;
    const flash = document.createElement("div");
    flash.className = "goal-flash";
    wrap.appendChild(flash);
    setTimeout(() => flash.remove(), 900);
  },

  renderDebug() {
    const panel = document.getElementById("debug-panel");
    if (!panel) return;
    if (!this.debugOn || !this.lastEvent || !this.lastEvent.debug) { panel.classList.add("hidden"); return; }
    panel.classList.remove("hidden");
    const ev = this.lastEvent, d = ev.debug;
    const probLines = Object.entries(d.event_probabilities).sort((a, b) => b[1] - a[1])
      .map(([k, v]) => `<span class="prob-item ${k === d.chosen_event_type ? "chosen" : ""}">${k}: ${(v * 100).toFixed(1)}%</span>`).join(" ");
    panel.innerHTML = `
      <div class="debug-title">DEBUG (din motorul Python real) — ${ev.minute_label} — zona: ${d.zone}</div>
      <div class="debug-probs">${probLines}</div>
      <div class="debug-ratings">
        <span>${d.possession_team_name}: atac ${d.possession_ratings.attack.toFixed(1)} mijloc ${d.possession_ratings.midfield.toFixed(1)} aparare ${d.possession_ratings.defense.toFixed(1)}</span>
      </div>
    `;
  },
};

function shortName(name) {
  return name.length > 14 ? name.split(" ").map((w) => w[0]).join("") : name;
}
function commentaryLineHtml(e) {
  const cls = e.type === "halftime" || e.type === "system" ? "line system" : "line" + (e.is_goal ? " goal-line" : "") + (e.red_card ? " red-line" : "");
  return `<div class="${cls}"><span class="minute">${e.minute_label || ""}</span><span class="text">${e.text}</span></div>`;
}

window.addEventListener("DOMContentLoaded", () => App.init());
window.App = App;
