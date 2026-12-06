/* jobs-in — client for the published dataset.
   No framework, no build step. Reads data/jobs.json from this origin, falls back
   to the GitHub raw copy so the page also works from a local file. */

(() => {
  "use strict";

  const RAW =
    "https://raw.githubusercontent.com/Venkatesh-6921/jobs-in/main/data/jobs.json";
  const IST = "Asia/Kolkata";
  const CANDIDATES = ["./data/jobs.json", RAW];
  const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const SORT_LABEL = {
    closing: "Closing soonest",
    vacancies: "Most vacancies",
    title: "Title A–Z",
  };
  const SORTS = Object.keys(SORT_LABEL);
  const DAY_MS = 86400000;

  const $ = (id) => document.getElementById(id);

  const el = {
    dateline: $("dateline"),
    freshness: $("freshness"),
    liveCount: $("liveCount"),
    railDays: $("railDays"),
    railSummary: $("railSummary"),
    stateFilter: $("stateFilter"),
    sort: $("sort"),
    clearFilters: $("clearFilters"),
    resultTitle: $("resultTitle"),
    resultMeta: $("resultMeta"),
    chips: $("chips"),
    loading: $("loading"),
    error: $("error"),
    errorDetail: $("errorDetail"),
    retry: $("retry"),
    empty: $("empty"),
    emptyClear: $("emptyClear"),
    jobs: $("jobs"),
    shownCount: $("shownCount"),
    q: $("q"),
    searchForm: $("searchForm"),
    sourceList: $("sourceList"),
    footTime: $("footTime"),
    footCoverage: $("footCoverage"),
    footMerged: $("footMerged"),
    sizeJobs: $("sizeJobs"),
    termBody: $("termBody"),
    copyCurl: $("copyCurl"),
    panel: $("panel"),
    panelTitle: $("panelTitle"),
    panelOrg: $("panelOrg"),
    panelSource: $("panelSource"),
    panelDate: $("panelDate"),
    panelLeft: $("panelLeft"),
    panelVacancies: $("panelVacancies"),
    panelState: $("panelState"),
    panelChecked: $("panelChecked"),
    panelApply: $("panelApply"),
    panelNotice: $("panelNotice"),
    panelId: $("panelId"),
    panelClose: $("panelClose"),
    copyJson: $("copyJson"),
  };

  const state = {
    jobs: [],
    meta: {},
    bytes: 0,
    query: "",
    place: "",
    date: "",
    week: false,
    sort: "closing",
    openId: "",
    remote: false,
    railBuilt: false,
    lastFocusId: "",
  };

  let fuse = null;
  let searchTimer = 0;
  let lastError = null;

  // A native select is as wide as its longest option, which strands the
  // chevron in empty space. Measure the option on screen and fit the control.
  const ruler = document.createElement("span");
  ruler.className = "select__ruler";
  ruler.setAttribute("aria-hidden", "true");
  document.body.appendChild(ruler);

  /* ---- small utilities ---------------------------------------------------- */

  const esc = (value) =>
    String(value ?? "").replace(
      /[&<>"']/g,
      (ch) =>
        ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
          ch
        ]
    );

  const num = new Intl.NumberFormat("en-IN");

  const plural = (n, one, many) => `${num.format(n)} ${n === 1 ? one : many}`;

  function utc(iso) {
    const [y, m, d] = iso.split("-").map(Number);
    return Date.UTC(y, m - 1, d);
  }

  function istToday() {
    const parts = new Intl.DateTimeFormat("en-GB", {
      timeZone: IST,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).formatToParts(new Date());
    const get = (type) => parts.find((p) => p.type === type).value;
    return `${get("year")}-${get("month")}-${get("day")}`;
  }

  function daysLeft(iso) {
    if (!iso) return null;
    return Math.round((utc(iso) - utc(istToday())) / DAY_MS);
  }

  function addDays(iso, n) {
    const d = new Date(utc(iso) + n * DAY_MS);
    return d.toISOString().slice(0, 10);
  }

  function dayRange(start, count) {
    return Array.from({ length: count }, (_, i) => addDays(start, i));
  }

  function weekday(iso) {
    return WEEKDAYS[new Date(utc(iso)).getUTCDay()];
  }

  const MONTHS = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
  ];

  function fmtDay(iso) {
    if (!iso) return "";
    const [, m, d] = iso.split("-").map(Number);
    return `${String(d).padStart(2, "0")} ${MONTHS[m - 1]}`;
  }

  function fmtFull(iso) {
    if (!iso) return "";
    const [y] = iso.split("-");
    return `${fmtDay(iso)} ${y}`;
  }

  function fmtLong(iso) {
    return new Intl.DateTimeFormat("en-GB", {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric",
      timeZone: "UTC",
    }).format(new Date(utc(iso)));
  }

  function relative(d) {
    if (d === null) return "";
    if (d < 0) return "closed";
    if (d === 0) return "closes today";
    if (d === 1) return "closes tomorrow";
    return `in ${d} days`;
  }

  function relativeLong(d) {
    if (d === null) return "The source did not publish one.";
    if (d < 0) return "This deadline has passed.";
    if (d === 0) return "Closes today, IST.";
    if (d === 1) return "Closes tomorrow, IST.";
    return `Closes in ${d} days, IST.`;
  }

  function safeUrl(value) {
    if (!value) return "";
    try {
      const url = new URL(value, location.href);
      return url.protocol === "http:" || url.protocol === "https:"
        ? url.href
        : "";
    } catch {
      return "";
    }
  }

  async function copy(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      const area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      const ok = document.execCommand("copy");
      area.remove();
      return ok;
    }
  }

  function flash(button, done, reset) {
    const original = button.textContent;
    button.textContent = done;
    window.setTimeout(() => {
      button.textContent = original;
    }, 1600);
    if (reset) reset();
  }

  /* ---- data --------------------------------------------------------------- */

  async function load() {
    setLoading(true);
    lastError = null;
    el.error.hidden = true;
    const attempts = [];

    for (const url of CANDIDATES) {
      try {
        const response = await fetch(url, { cache: "no-cache" });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const text = await response.text();
        const data = JSON.parse(text);
        if (!data || !Array.isArray(data.jobs)) {
          throw new Error("The file is not a jobs-in payload.");
        }
        state.jobs = data.jobs;
        state.meta = data.meta || {};
        state.bytes = new Blob([text]).size;
        state.remote = url !== CANDIDATES[0];
        start();
        return;
      } catch (error) {
        lastError = error;
        const label = url === CANDIDATES[0] ? "data/jobs.json" : "GitHub raw copy";
        attempts.push(`${label}: ${error.message || error}`);
      }
    }

    showError(lastError, attempts);
  }

  function start() {
    renderChrome();
    buildPlaces();
    buildFuse();
    readUrl();
    buildRail();
    renderList();
    paintFilters();
    updateRail();
    fitSelect(el.stateFilter);
    fitSelect(el.sort);
    setLoading(false);
    if (state.openId) openPanel(state.openId, false);
  }

  function buildFuse() {
    if (typeof window.Fuse !== "function") {
      fuse = null;
      return;
    }
    fuse = new window.Fuse(state.jobs, {
      keys: [
        { name: "title", weight: 0.66 },
        { name: "organization", weight: 0.2 },
        { name: "state", weight: 0.14 },
      ],
      threshold: 0.34,
      ignoreLocation: true,
      minMatchCharLength: 2,
    });
  }

  /* ---- chrome ------------------------------------------------------------- */

  function renderChrome() {
    const meta = state.meta;
    const count = Number(meta.count ?? state.jobs.length);

    el.dateline.textContent = new Intl.DateTimeFormat("en-GB", {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric",
      timeZone: IST,
    }).format(new Date());

    el.liveCount.textContent = num.format(count);
    el.footTime.textContent = meta.generated ? shortMoment(meta.generated) : "–";
    el.footCoverage.textContent = meta.closing_date_coverage_pct
      ? `${meta.with_closing_date ?? "–"} of ${count} (${meta.closing_date_coverage_pct}%)`
      : "–";
    el.footMerged.textContent =
      meta.duplicates_merged != null ? num.format(meta.duplicates_merged) : "–";

    const kb = Math.max(1, Math.round(state.bytes / 1024));
    el.sizeJobs.textContent = `${plural(state.jobs.length, "row", "rows")} · ${kb} KB`;

    if (meta.generated) {
      const age = (Date.now() - new Date(meta.generated).getTime()) / 3600000;
      const moment = shortMoment(meta.generated);
      if (age > 36) {
        el.freshness.className = "issue__fresh issue__fresh--stale";
        el.freshness.innerHTML = `Data from ${esc(moment)}. The daily refresh may have failed. <a href="https://github.com/Venkatesh-6921/jobs-in/actions/workflows/refresh.yml">Check the run</a>`;
      } else {
        el.freshness.className = "issue__fresh";
        el.freshness.textContent = `Updated ${moment} IST`;
      }
    } else {
      el.freshness.textContent = state.remote
        ? "Read from GitHub"
        : "Read from this repository";
    }

    renderSources();
    renderTerminal();
  }

  function shortMoment(value) {
    return new Intl.DateTimeFormat("en-GB", {
      day: "numeric",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
      timeZone: IST,
    }).format(new Date(value));
  }

  function renderSources() {
    const sources = state.meta.sources || {};
    const errors = state.meta.source_errors || {};
    const names = Object.keys(sources);

    if (!names.length) {
      el.sourceList.innerHTML =
        '<li><span>Not reported</span><span>–</span></li>';
      return;
    }

    names.sort();
    el.sourceList.innerHTML = names
      .map((name) => {
        const rows = sources[name] ?? 0;
        const error = errors[name];
        const label = error
          ? `${plural(rows, "row", "rows")} · ${esc(error)}`
          : plural(rows, "row", "rows");
        return `<li${error ? ' class="is-error"' : ""}><span>${esc(
          name
        )}</span><span>${label}</span></li>`;
      })
      .join("");
  }

  function renderTerminal() {
    const meta = state.meta;
    const command =
      "curl -s https://raw.githubusercontent.com/Venkatesh-6921/jobs-in/main/data/latest.json";
    const json = JSON.stringify(meta, null, 2);
    el.termBody.innerHTML = `<code><span class="t-cmd">${esc(
      command
    )}</span>\n\n${highlight(json)}</code>`;
    el.copyCurl.dataset.copy = command;
  }

  function highlight(json) {
    return esc(json)
      .replace(/(&quot;[^&]*?&quot;)(\s*:)/g, '<span class="t-key">$1</span>$2')
      .replace(/: (\d+(?:\.\d+)?)/g, ': <span class="t-num">$1</span>')
      .replace(/([{}[\],])/g, '<span class="t-punc">$1</span>');
  }

  /* ---- url ---------------------------------------------------------------- */

  function readUrl() {
    const params = new URLSearchParams(location.search);
    state.query = params.get("q") || "";
    state.place = params.get("state") || "";
    state.date = /^\d{4}-\d{2}-\d{2}$/.test(params.get("date") || "")
      ? params.get("date")
      : "";
    state.week = params.get("week") === "1";
    state.sort = SORTS.includes(params.get("sort")) ? params.get("sort") : "closing";
    state.openId = params.get("job") || "";

    if (
      state.place &&
      !Array.from(el.stateFilter.options).some((option) => option.value === state.place)
    ) {
      state.place = "";
    }

    el.q.value = state.query;
    el.stateFilter.value = state.place;
    el.sort.value = state.sort;
  }

  function queryString(extra) {
    const params = new URLSearchParams();
    if (state.query) params.set("q", state.query);
    if (state.place) params.set("state", state.place);
    if (state.date) params.set("date", state.date);
    if (state.week) params.set("week", "1");
    if (state.sort !== "closing") params.set("sort", state.sort);
    if (state.openId) params.set("job", state.openId);

    if (extra) {
      for (const [key, value] of Object.entries(extra)) {
        if (value) params.set(key, String(value));
        else params.delete(key);
      }
    }

    const qs = params.toString();
    return qs ? `?${qs}` : location.pathname;
  }

  function writeUrl(mode) {
    const next = queryString();
    if (next === location.pathname + location.search) return;
    if (mode === "push") history.pushState(null, "", next);
    else history.replaceState(null, "", next);
  }

  /* ---- filters ------------------------------------------------------------ */

  function hasFilters() {
    return Boolean(state.query || state.place || state.date || state.week);
  }

  function buildPlaces() {
    const counts = new Map();
    for (const job of state.jobs) {
      if (!job.state) continue;
      counts.set(job.state, (counts.get(job.state) || 0) + 1);
    }
    const names = Array.from(counts.keys()).sort((a, b) => a.localeCompare(b));
    const india = names.filter((n) => n === "All India");
    const rest = names.filter((n) => n !== "All India");

    el.stateFilter.innerHTML =
      '<option value="">All states</option>' +
      [...india, ...rest]
        .map(
          (name) =>
            `<option value="${esc(name)}">${esc(name)} (${counts.get(name)})</option>`
        )
        .join("");
  }

  // A native select is as wide as its longest option, which leaves the chevron
  // stranded in empty space. Measure the option on screen and fit the control.
  function fitSelect(select) {
    const option = select.options[select.selectedIndex];
    if (!option) return;
    const style = getComputedStyle(select);
    ruler.style.fontFamily = style.fontFamily;
    ruler.style.fontSize = style.fontSize;
    ruler.style.fontWeight = style.fontWeight;
    ruler.style.letterSpacing = style.letterSpacing;
    ruler.textContent = option.text;
    const width = ruler.getBoundingClientRect().width;
    select.style.width = `${Math.min(240, Math.max(88, Math.ceil(width) + 26))}px`;
  }

  function matching() {
    let list = state.jobs;
    const needle = state.query.trim();

    if (needle) {
      if (fuse && needle.length > 1) {
        const ids = new Set(fuse.search(needle).map((hit) => hit.item.id));
        list = list.filter((job) => ids.has(job.id));
      } else {
        const lower = needle.toLowerCase();
        list = list.filter((job) =>
          `${job.title} ${job.organization} ${job.state}`
            .toLowerCase()
            .includes(lower)
        );
      }
    }

    if (state.place) list = list.filter((job) => job.state === state.place);
    if (state.date) list = list.filter((job) => job.last_date === state.date);
    if (state.week) {
      list = list.filter((job) => {
        const left = daysLeft(job.last_date);
        return left !== null && left >= 0 && left <= 7;
      });
    }

    return sortJobs(list);
  }

  function sortJobs(list) {
    const rows = list.slice();
    const byDate = (a, b) => {
      const da = a.last_date || "9999-99-99";
      const db = b.last_date || "9999-99-99";
      if (da !== db) return da < db ? -1 : 1;
      return a.title.localeCompare(b.title, "en", { sensitivity: "base" });
    };

    if (state.sort === "vacancies") {
      rows.sort(
        (a, b) =>
          (b.vacancies ?? -1) - (a.vacancies ?? -1) || byDate(a, b)
      );
    } else if (state.sort === "title") {
      rows.sort(
        (a, b) =>
          a.title.localeCompare(b.title, "en", { sensitivity: "base" }) ||
          byDate(a, b)
      );
    } else {
      // A post whose deadline has passed should not lead "closing soonest".
      const today = istToday();
      const rank = (job) =>
        !job.last_date ? 1 : job.last_date < today ? 2 : 0;
      rows.sort((a, b) => rank(a) - rank(b) || byDate(a, b));
    }
    return rows;
  }

  /* ---- rail --------------------------------------------------------------- */

  function buildRail() {
    const today = istToday();
    const counts = new Map();
    for (const job of state.jobs) {
      if (!job.last_date || job.last_date < today) continue;
      counts.set(job.last_date, (counts.get(job.last_date) || 0) + 1);
    }

    let start = today;
    const firstWindow = dayRange(today, 14);
    if (!firstWindow.some((day) => counts.has(day))) {
      const later = Array.from(counts.keys()).sort()[0];
      if (later) start = later;
    }

    const days = dayRange(start, 14);
    const max = Math.max(1, ...days.map((day) => counts.get(day) || 0));

    el.railDays.innerHTML = days
      .map((day, index) => {
        const total = counts.get(day) || 0;
        const classes = ["day"];
        if (day === today) classes.push("day--today");
        if (total === 0) classes.push("day--zero");
        if (total === max && max > 1) classes.push("day--peak");
        const height = total === 0 ? 0 : Math.max(6, Math.round((total / max) * 100));
        const label = `${fmtLong(day)}, ${
          total === 1 ? "1 vacancy closes" : `${total} vacancies close`
        }`;
        return `<button type="button" class="${classes.join(
          " "
        )}" data-date="${day}" aria-pressed="false" aria-label="${esc(
          label
        )}" style="--h:${height}%;--delay:${index * 18}ms">
          <span class="day__dow">${day === today ? "Today" : weekday(day)}</span>
          <span class="day__num">${day.slice(8)}</span>
          <span class="day__bar"><span class="day__fill"></span></span>
          <span class="day__count">${total}</span>
        </button>`;
      })
      .join("");

    el.railDays.classList.add("rail--enter");
    state.railBuilt = true;

    const weekTotal = dayRange(today, 8).reduce(
      (sum, day) => sum + (counts.get(day) || 0),
      0
    );
    if (weekTotal > 0) {
      el.railSummary.innerHTML = `<button type="button" id="weekButton" aria-pressed="false">${plural(
        weekTotal,
        "vacancy closes",
        "vacancies close"
      )} in the next 7 days</button>`;
      $("weekButton").addEventListener("click", () => {
        state.week = !state.week;
        if (state.week) state.date = "";
        renderList();
        paintFilters();
        updateRail();
        writeUrl("replace");
      });
    } else {
      el.railSummary.textContent = "Nothing closes in the next 7 days";
    }
  }

  function updateRail() {
    for (const button of el.railDays.querySelectorAll("button[data-date]")) {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.date === state.date)
      );
    }
    const weekButton = $("weekButton");
    if (weekButton) weekButton.setAttribute("aria-pressed", String(state.week));
  }

  /* ---- list --------------------------------------------------------------- */

  function jobRow(job) {
    const left = daysLeft(job.last_date);
    const urgent = left !== null && left >= 0 && left <= 6;
    const classes = ["job"];
    if (urgent) classes.push("job--urgent");
    if (!job.last_date) classes.push("job--none");

    const meta = [];
    if (job.organization && job.organization !== "Government of India") {
      meta.push(`<span>${esc(job.organization)}</span>`);
    }
    if (job.state) meta.push(`<span class="job__state">${esc(job.state)}</span>`);
    if (job.vacancies != null) {
      meta.push(
        `<span class="job__count">${plural(job.vacancies, "post", "posts")}</span>`
      );
    }

    const href = queryString({ job: job.id });
    const day = job.last_date ? fmtDay(job.last_date) : "No date";
    const note = job.last_date ? relative(left) : "";

    return `<li><a class="${classes.join(
      " "
    )}" href="${esc(href)}" data-id="${esc(job.id)}">
      <span class="job__main">
        <span class="job__title">${esc(job.title)}</span>
        ${meta.length ? `<span class="job__meta">${meta.join("")}</span>` : ""}
      </span>
      <span class="job__date">
        <span class="job__day">${esc(day)}</span>
        ${note ? `<span class="job__left">${esc(note)}</span>` : ""}
      </span>
    </a></li>`;
  }

  function renderList() {
    const rows = matching();
    const total = state.jobs.length;
    const shown = rows.length;

    el.jobs.innerHTML = rows.map(jobRow).join("");
    el.jobs.hidden = shown === 0;
    el.empty.hidden = shown !== 0;

    el.resultTitle.textContent =
      shown === total
        ? plural(total, "vacancy", "vacancies")
        : `${num.format(shown)} of ${num.format(total)} vacancies`;

    const pct = state.meta.closing_date_coverage_pct;
    const meta = [SORT_LABEL[state.sort]];
    if (state.date) meta.push(`closing ${fmtDay(state.date)}`);
    if (state.week) meta.push("next 7 days");
    if (pct != null) meta.push(`${pct}% dated`);
    el.resultMeta.textContent = meta.join(" · ");

    el.shownCount.textContent = shown
      ? `Showing ${num.format(shown)} of ${num.format(total)} posts.`
      : "";

    paintFilters();
  }

  function paintFilters() {
    el.clearFilters.hidden = !hasFilters();
    const chips = [];

    if (state.query) {
      chips.push({
        key: "query",
        text: `“${state.query}”`,
        label: `Remove search: ${state.query}`,
      });
    }
    if (state.place) {
      chips.push({
        key: "place",
        text: state.place,
        label: `Remove state filter: ${state.place}`,
      });
    }
    if (state.date) {
      chips.push({
        key: "date",
        text: `Closes ${fmtDay(state.date)}`,
        label: `Remove closing date: ${fmtLong(state.date)}`,
      });
    }
    if (state.week) {
      chips.push({
        key: "week",
        text: "Next 7 days",
        label: "Remove the next 7 days filter",
      });
    }

    el.chips.hidden = chips.length === 0;
    el.chips.innerHTML = chips
      .map(
        (chip) => `<span class="chip">${esc(chip.text)}<button type="button" data-clear="${
          chip.key
        }" aria-label="${esc(chip.label)}">
          <svg width="12" height="12" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true" focusable="false"><path d="m5 5 10 10M15 5 5 15"/></svg>
        </button></span>`
      )
      .join("");
  }

  function clearFilters() {
    state.query = "";
    state.place = "";
    state.date = "";
    state.week = false;
    el.q.value = "";
    el.stateFilter.value = "";
    renderList();
    updateRail();
    writeUrl("replace");
  }

  /* ---- panel -------------------------------------------------------------- */

  function openPanel(id, push) {
    const job = state.jobs.find((row) => row.id === id);
    if (!job) return;

    state.lastFocusId = id;
    state.openId = id;
    fillPanel(job);

    if (!el.panel.open) el.panel.showModal();
    el.panel.querySelector(".panel__body").focus({ preventScroll: true });
    if (push) history.pushState(null, "", queryString());
  }

  function fillPanel(job) {
    const left = daysLeft(job.last_date);
    const urgent = left !== null && left >= 0 && left <= 6;

    el.panelTitle.textContent = job.title;
    el.panelOrg.textContent = job.organization || "Employer not stated";
    el.panelSource.textContent = job.source || "source";
    el.panelDate.textContent = job.last_date
      ? fmtFull(job.last_date)
      : "No closing date";
    el.panelLeft.textContent = relativeLong(left);
    el.panelDate
      .closest(".fact")
      .classList.toggle("is-urgent", urgent && Boolean(job.last_date));

    el.panelVacancies.textContent =
      job.vacancies != null
        ? plural(job.vacancies, "post", "posts")
        : "–";
    el.panelVacancies.title =
      job.vacancies != null ? "" : "Not published by the source";
    el.panelState.textContent = job.state || "–";
    el.panelChecked.textContent = job.updated ? fmtFull(job.updated) : "–";

    const apply = safeUrl(job.apply_url);
    el.panelApply.hidden = !apply;
    if (apply) el.panelApply.href = apply;

    const notice = safeUrl(job.notice_url);
    el.panelNotice.hidden = !notice || notice === apply;
    if (notice) el.panelNotice.href = notice;

    el.panelId.textContent = job.id;
    el.copyJson.dataset.id = job.id;
    el.panel.querySelector(".panel__body").scrollTop = 0;
  }

  function closePanel() {
    if (el.panel.open) el.panel.close();
  }

  /* ---- loading and errors ------------------------------------------------- */

  function setLoading(on) {
    el.loading.hidden = !on;
    if (on) {
      el.jobs.hidden = true;
      el.error.hidden = true;
      el.empty.hidden = true;
      el.chips.hidden = true;
      el.resultTitle.textContent = "Vacancies";
      el.resultMeta.textContent = "";
    }
  }

  function showError(error, attempts) {
    el.loading.hidden = true;
    el.jobs.hidden = true;
    el.empty.hidden = true;
    el.error.hidden = false;
    el.errorDetail.textContent =
      attempts && attempts.length
        ? `Tried ${attempts.join(" · ")}`
        : error
        ? String(error.message || error)
        : "The request failed.";
    el.liveCount.textContent = "–";
    el.resultTitle.textContent = "Vacancies";
    el.resultMeta.textContent = "";
    el.railSummary.textContent = "No dates to read";
    el.sourceList.innerHTML =
      '<li><span>Not loaded</span><span>–</span></li>';
  }

  /* ---- events ------------------------------------------------------------- */

  el.searchForm.addEventListener("submit", (event) => event.preventDefault());

  el.q.addEventListener("input", () => {
    window.clearTimeout(searchTimer);
    searchTimer = window.setTimeout(() => {
      state.query = el.q.value.trim();
      state.openId = "";
      renderList();
      writeUrl("replace");
    }, 110);
  });

  el.q.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    if (el.q.value) {
      el.q.value = "";
      state.query = "";
      renderList();
      writeUrl("replace");
    } else {
      el.q.blur();
    }
  });

  el.stateFilter.addEventListener("change", () => {
    state.place = el.stateFilter.value;
    fitSelect(el.stateFilter);
    renderList();
    writeUrl("replace");
  });

  el.sort.addEventListener("change", () => {
    state.sort = SORTS.includes(el.sort.value) ? el.sort.value : "closing";
    fitSelect(el.sort);
    renderList();
    writeUrl("replace");
  });

  el.clearFilters.addEventListener("click", clearFilters);
  el.emptyClear.addEventListener("click", clearFilters);

  el.chips.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-clear]");
    if (!button) return;
    const key = button.dataset.clear;
    if (key === "query") {
      state.query = "";
      el.q.value = "";
    } else if (key === "place") {
      state.place = "";
      el.stateFilter.value = "";
    } else if (key === "date") {
      state.date = "";
    } else if (key === "week") {
      state.week = false;
    }
    renderList();
    updateRail();
    writeUrl("replace");
  });

  el.railDays.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-date]");
    if (!button) return;
    const date = button.dataset.date;
    state.date = state.date === date ? "" : date;
    if (state.date) state.week = false;
    renderList();
    updateRail();
    writeUrl("replace");
  });

  el.jobs.addEventListener("click", (event) => {
    const row = event.target.closest("a.job");
    if (!row) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) {
      return;
    }
    event.preventDefault();
    openPanel(row.dataset.id, true);
  });

  el.retry.addEventListener("click", load);

  el.panelClose.addEventListener("click", closePanel);

  el.panel.addEventListener("click", (event) => {
    if (event.target === el.panel) closePanel();
  });

  el.panel.addEventListener("close", () => {
    const id = state.lastFocusId;
    state.openId = "";
    if (new URLSearchParams(location.search).has("job")) writeUrl("replace");
    const row = id
      ? el.jobs.querySelector(`a.job[data-id="${window.CSS.escape(id)}"]`)
      : null;
    if (row) row.focus();
  });

  el.copyCurl.addEventListener("click", async () => {
    const text = el.copyCurl.dataset.copy || "";
    const ok = await copy(text);
    flash(el.copyCurl, ok ? "Copied" : "Failed");
  });

  el.copyJson.addEventListener("click", async () => {
    const job = state.jobs.find((row) => row.id === el.copyJson.dataset.id);
    if (!job) return;
    const ok = await copy(JSON.stringify(job, null, 2));
    flash(el.copyJson, ok ? "Copied" : "Failed");
  });

  document.addEventListener("keydown", (event) => {
    if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey) return;
    const target = event.target;
    if (
      target instanceof HTMLElement &&
      (target.tagName === "INPUT" ||
        target.tagName === "TEXTAREA" ||
        target.tagName === "SELECT" ||
        target.isContentEditable)
    ) {
      return;
    }
    event.preventDefault();
    el.q.focus();
    el.q.select();
  });

  window.addEventListener("popstate", () => {
    readUrl();
    renderList();
    paintFilters();
    updateRail();
    if (state.openId) {
      openPanel(state.openId, false);
    } else if (el.panel.open) {
      el.panel.close();
    }
  });

  document.fonts?.ready.then(() => {
    if (!state.jobs.length) return;
    fitSelect(el.stateFilter);
    fitSelect(el.sort);
  });

  load();
})();
