(() => {
  const state = {
    responsable: "",
    periodKey: "quincenal",
    periods: [],
    tiers: [],
    customMode: "reducir",
    customTier: "40H",
    adjustments: [],
    lastResult: null,
  };

  const el = {
    errorBanner: document.getElementById("error-banner"),
    errorMessage: document.getElementById("error-message"),
    errorClose: document.getElementById("error-close"),
    respGroup: document.getElementById("responsable-group"),
    tipInput: document.getElementById("tip-input"),
    periodSelect: document.getElementById("period-select"),
    tiersBody: document.getElementById("tiers-body"),
    btnResetHours: document.getElementById("btn-reset-hours"),
    modeButtons: Array.from(document.querySelectorAll(".mode-pills .pill-btn")),
    adjTierRow: document.getElementById("adj-tier-row"),
    adjTierPills: document.getElementById("adj-tier-pills"),
    adjPeople: document.getElementById("adj-people"),
    adjHoursLabel: document.getElementById("adj-hours-label"),
    adjHours: document.getElementById("adj-hours"),
    adjNote: document.getElementById("adj-note"),
    btnAddAdj: document.getElementById("btn-add-adj"),
    adjList: document.getElementById("adj-list"),
    btnSave: document.getElementById("btn-save"),
    btnPreview: document.getElementById("btn-preview"),
    btnClear: document.getElementById("btn-clear"),
    statusBadge: document.getElementById("status-badge"),
    kpiTotal: document.getElementById("kpi-total"),
    kpiHours: document.getElementById("kpi-hours"),
    kpiRate: document.getElementById("kpi-rate"),
    kpiPeople: document.getElementById("kpi-people"),
    resultsTbody: document.getElementById("results-tbody"),
    distributedSummary: document.getElementById("distributed-summary"),
    btnCopy: document.getElementById("btn-copy"),
    prevEmpty: document.getElementById("prev-empty"),
    prevContent: document.getElementById("prev-content"),
    prevResp: document.getElementById("prev-resp"),
    prevTotal: document.getElementById("prev-total"),
    prevDate: document.getElementById("prev-date"),
    prevTbody: document.getElementById("prev-tbody"),
  };

  function showError(message) {
    el.errorMessage.textContent = message;
    el.errorBanner.classList.remove("hidden");
  }

  function hideError() {
    el.errorBanner.classList.add("hidden");
    el.errorMessage.textContent = "";
  }

  function parseDecimalJS(raw) {
    const cleaned = String(raw || "").trim().replace(/€/g, "").replace(/\s+/g, "");
    if (!cleaned) return NaN;
    let normalized = cleaned;
    if (cleaned.includes(",") && cleaned.includes(".")) {
      normalized = cleaned.lastIndexOf(",") > cleaned.lastIndexOf(".")
        ? cleaned.replace(/\./g, "").replace(",", ".")
        : cleaned.replace(/,/g, "");
    } else if (cleaned.includes(",")) {
      normalized = cleaned.replace(",", ".");
    }
    const num = Number(normalized);
    return Number.isFinite(num) ? num : NaN;
  }

  function formatHoursJS(value) {
    const rounded = Math.round(value * 100) / 100;
    const text = Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(2).replace(/\.?0+$/, "");
    return `${text.replace(".", ",")} h`;
  }

  function getPeriodMultiplier(key) {
    const found = state.periods.find((p) => p.key === key);
    return found ? found.weeks_multiplier : 2;
  }

  function renderResponsables(responsables) {
    el.respGroup.replaceChildren();
    responsables.forEach((name) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "pill-btn";
      btn.textContent = name;
      btn.addEventListener("click", () => {
        state.responsable = name;
        Array.from(el.respGroup.children).forEach((child) => {
          child.classList.toggle("active", child.textContent === name);
        });
        hideError();
      });
      el.respGroup.appendChild(btn);
    });
  }

  function renderPeriods(periods, defaultKey) {
    state.periods = periods;
    state.periodKey = defaultKey;
    el.periodSelect.replaceChildren();
    periods.forEach((p) => {
      const option = document.createElement("option");
      option.value = p.key;
      option.textContent = p.label;
      if (p.key === defaultKey) option.selected = true;
      el.periodSelect.appendChild(option);
    });
  }

  function updateTierSubtotal(tier) {
    const peopleRaw = tier.peopleInput.value.trim();
    const people = peopleRaw === "" ? 0 : Number(peopleRaw);
    if (!Number.isInteger(people) || people < 0) {
      tier.subtotalEl.textContent = "Cantidad inválida";
      return;
    }
    if (people === 0) {
      tier.subtotalEl.textContent = "0 h (no cuenta)";
      return;
    }
    const hours = parseDecimalJS(tier.hoursInput.value);
    if (Number.isNaN(hours) || hours <= 0) {
      tier.subtotalEl.textContent = "Horas inválidas";
      return;
    }
    tier.subtotalEl.textContent = formatHoursJS(people * hours);
  }

  function renderTiers(tiers) {
    el.tiersBody.replaceChildren();
    state.tiers = tiers.map((t) => {
      const row = document.createElement("div");
      row.className = "tier-row";

      const labelSpan = document.createElement("span");
      labelSpan.className = "tier-label";
      labelSpan.textContent = `Personas de ${t.label} (${t.weekly_hours} h/sem)`;

      const peopleInput = document.createElement("input");
      peopleInput.type = "number";
      peopleInput.min = "0";
      peopleInput.max = "500";
      peopleInput.value = "0";
      peopleInput.inputMode = "numeric";
      peopleInput.addEventListener("focus", () => {
        if (peopleInput.value.trim() === "0") peopleInput.select();
      });

      const hoursInput = document.createElement("input");
      hoursInput.type = "text";
      hoursInput.inputMode = "decimal";
      hoursInput.value = String(t.default_hours);

      const subtotalEl = document.createElement("span");
      subtotalEl.className = "tier-subtotal";
      subtotalEl.textContent = "0 h (no cuenta)";

      const tierObj = {
        weekly_hours: t.weekly_hours,
        label: t.label,
        peopleInput,
        hoursInput,
        subtotalEl,
        hoursCustomized: false,
      };

      peopleInput.addEventListener("input", () => updateTierSubtotal(tierObj));
      hoursInput.addEventListener("input", () => {
        tierObj.hoursCustomized = true;
        updateTierSubtotal(tierObj);
      });

      row.append(labelSpan, peopleInput, hoursInput, subtotalEl);
      el.tiersBody.appendChild(row);
      return tierObj;
    });
  }

  function renderAdjTierPills(tiers) {
    el.adjTierPills.replaceChildren();
    tiers.forEach((t, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `pill-btn${idx === 0 ? " active" : ""}`;
      btn.textContent = t.label;
      btn.addEventListener("click", () => {
        state.customTier = t.label;
        Array.from(el.adjTierPills.children).forEach((child) => {
          child.classList.toggle("active", child.textContent === t.label);
        });
      });
      el.adjTierPills.appendChild(btn);
    });
    if (tiers.length > 0) {
      state.customTier = tiers[0].label;
    }
  }

  function syncModeUI() {
    const isReduce = state.customMode === "reducir";
    el.modeButtons.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.mode === state.customMode);
    });
    el.adjTierRow.classList.toggle("hidden", !isReduce);
    el.adjHoursLabel.textContent = isReduce ? "Hrs a reducir" : "Horas extra";
    el.btnAddAdj.textContent = isReduce ? "+ Aplicar" : "+ Añadir";
  }

  function resetStandardHours() {
    const multiplier = getPeriodMultiplier(state.periodKey);
    state.tiers.forEach((t) => {
      t.peopleInput.value = "0";
      t.hoursCustomized = false;
      t.hoursInput.value = String(t.weekly_hours * multiplier);
      updateTierSubtotal(t);
    });
  }

  function renderAdjustments() {
    el.adjList.replaceChildren();
    state.adjustments.forEach((adj, idx) => {
      const li = document.createElement("li");
      li.className = "adj-item";

      const span = document.createElement("span");
      const noteText = adj.label ? ` (${adj.label})` : "";
      const hoursText = formatHoursJS(adj.hoursNumeric);
      if (adj.mode === "reducir") {
        span.textContent = `${adj.target_tier}: -${hoursText} × ${adj.people_count} pers.${noteText}`;
      } else {
        const name = adj.label || "Horas extra";
        span.textContent = `${name}: +${hoursText} × ${adj.people_count} pers.`;
      }

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "btn btn-small";
      removeBtn.textContent = "Quitar";
      removeBtn.addEventListener("click", () => {
        state.adjustments.splice(idx, 1);
        renderAdjustments();
      });

      li.append(span, removeBtn);
      el.adjList.appendChild(li);
    });
  }

  function addAdjustment() {
    hideError();
    const people = Number(el.adjPeople.value);
    if (!Number.isInteger(people) || people <= 0) {
      showError("La cantidad de personas en el ajuste debe ser al menos 1.");
      return;
    }

    const hoursVal = parseDecimalJS(el.adjHours.value);
    if (Number.isNaN(hoursVal) || hoursVal <= 0) {
      showError("Ingresa una cantidad de horas válida mayor que 0 para el ajuste.");
      return;
    }

    if (state.customMode === "reducir") {
      const target = state.tiers.find((t) => t.label === state.customTier);
      const targetPeople = target ? Number(target.peopleInput.value || 0) : 0;
      const alreadyReduced = state.adjustments
        .filter((a) => a.mode === "reducir" && a.target_tier === state.customTier)
        .reduce((acc, a) => acc + a.people_count, 0);
      const availablePeople = Math.max(targetPeople - alreadyReduced, 0);
      if (people > availablePeople) {
        showError(
          `No puedes reducir ${people} persona(s) en ${state.customTier}: quedan ${availablePeople} disponible(s).`
        );
        return;
      }
      const baseHours = target ? parseDecimalJS(target.hoursInput.value) : 0;
      if (hoursVal > baseHours) {
        showError(
          `No puedes descontar ${formatHoursJS(hoursVal)} en ${state.customTier} porque su jornada es de ${formatHoursJS(baseHours)}.`
        );
        return;
      }
    }

    state.adjustments.push({
      mode: state.customMode,
      people_count: people,
      hours: el.adjHours.value.trim(),
      hoursNumeric: hoursVal,
      label: el.adjNote.value.trim(),
      target_tier: state.customMode === "reducir" ? state.customTier : null,
    });

    renderAdjustments();
    el.adjPeople.value = "1";
    el.adjHours.value = "";
    el.adjNote.value = "";
  }

  function populateBreakdownTable(tbody, rows) {
    tbody.replaceChildren();
    rows.forEach((item) => {
      const tr = document.createElement("tr");

      const tdLabel = document.createElement("td");
      tdLabel.textContent = item.label;

      const tdPeople = document.createElement("td");
      tdPeople.className = "col-center";
      tdPeople.textContent = String(item.people_count);

      const tdHours = document.createElement("td");
      tdHours.className = "col-center";
      tdHours.textContent = item.hours_per_person;

      const tdTip = document.createElement("td");
      tdTip.className = "col-right";
      tdTip.textContent = item.tip_per_person;

      const tdSubtotal = document.createElement("td");
      tdSubtotal.className = "col-right";
      tdSubtotal.textContent = item.group_total_tip;

      tr.append(tdLabel, tdPeople, tdHours, tdTip, tdSubtotal);
      tbody.appendChild(tr);
    });
  }

  function renderResult(data) {
    const res = data.result;
    state.lastResult = res;

    el.kpiTotal.textContent = res.formatted_total;
    el.kpiHours.textContent = res.formatted_hours;
    el.kpiRate.textContent = res.formatted_rate;
    el.kpiPeople.textContent = String(res.total_people);

    populateBreakdownTable(el.resultsTbody, res.breakdown);

    let dist = `Total repartido: ${res.formatted_distributed}`;
    if (res.has_rounding_diff) {
      const sign = res.rounding_diff_positive ? "+" : "";
      dist += ` (Diferencia redondeo: ${sign}${res.formatted_rounding_diff})`;
    }
    el.distributedSummary.textContent = dist;

    el.statusBadge.classList.remove("hidden", "status-saved", "status-preview");
    if (data.saved) {
      el.statusBadge.textContent = "Guardado como último reparto";
      el.statusBadge.classList.add("status-saved");
    } else {
      el.statusBadge.textContent = "Vista previa (sin guardar)";
      el.statusBadge.classList.add("status-preview");
    }

    el.btnCopy.disabled = false;
  }

  function renderPreviousRecord(record) {
    if (!record) {
      el.prevEmpty.classList.remove("hidden");
      el.prevContent.classList.add("hidden");
      return;
    }

    el.prevEmpty.classList.add("hidden");
    el.prevContent.classList.remove("hidden");
    el.prevResp.textContent = record.responsable;
    el.prevTotal.textContent = record.formatted_total;
    el.prevDate.textContent = record.fecha;
    populateBreakdownTable(el.prevTbody, record.rows || []);
  }

  async function calculate(save) {
    hideError();
    const payload = {
      responsable: state.responsable,
      total_tip: el.tipInput.value,
      period_key: state.periodKey,
      save,
      tiers: state.tiers.map((t) => ({
        label: t.label,
        weekly_hours: t.weekly_hours,
        people_count: t.peopleInput.value.trim() === "" ? 0 : t.peopleInput.value.trim(),
        hours_per_person: t.hoursInput.value,
      })),
      adjustments: state.adjustments.map((a) => ({
        mode: a.mode,
        people_count: a.people_count,
        hours: a.hours,
        label: a.label,
        target_tier: a.target_tier,
      })),
    };

    try {
      const response = await fetch("/api/calculate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (!response.ok) {
        showError(data.error || "No se pudo realizar el cálculo.");
        return;
      }
      renderResult(data);
      renderPreviousRecord(data.last_record);
    } catch (_err) {
      showError("Error de conexión con el servidor local.");
    }
  }

  function clearForm() {
    hideError();
    state.responsable = "";
    Array.from(el.respGroup.children).forEach((c) => c.classList.remove("active"));
    el.tipInput.value = "";
    el.periodSelect.value = state.periods[0] ? state.periods[0].key : "quincenal";
    state.periodKey = el.periodSelect.value;
    resetStandardHours();

    state.adjustments = [];
    renderAdjustments();
    state.customMode = "reducir";
    if (state.tiers.length > 0) {
      state.customTier = state.tiers[0].label;
      Array.from(el.adjTierPills.children).forEach((c, idx) => c.classList.toggle("active", idx === 0));
    }
    syncModeUI();
    el.adjPeople.value = "1";
    el.adjHours.value = "";
    el.adjNote.value = "";
  }

  async function copySummary() {
    if (!state.lastResult) return;
    const res = state.lastResult;
    const lines = [
      `Reparto de propinas (${res.period_label})`,
      `Responsable: ${res.responsable}`,
      `Fecha: ${res.calculated_at}`,
      `Total bote: ${res.formatted_total} | Total horas: ${res.formatted_hours} | Valor/h: ${res.formatted_rate}`,
      "Detalle por jornada:",
      ...res.breakdown.map(
        (item) => `- ${item.label} (${item.people_count} pers., ${item.hours_per_person}): ${item.tip_per_person} c/u (Subtotal: ${item.group_total_tip})`
      ),
    ];
    const text = lines.join("\n");
    try {
      await navigator.clipboard.writeText(text);
      el.statusBadge.textContent = "Resumen copiado al portapapeles";
    } catch (_err) {
      showError("No se pudo copiar automáticamente al portapapeles.");
    }
  }

  async function init() {
    try {
      const response = await fetch("/api/state");
      const data = await response.json();
      renderResponsables(data.responsables || []);
      renderPeriods(data.periods || [], data.default_period_key || "quincenal");
      el.tipInput.placeholder = data.tip_placeholder || "Ingresa el total de propina";
      renderTiers(data.tiers || []);
      renderAdjTierPills(data.tiers || []);
      syncModeUI();
      renderPreviousRecord(data.last_record);
    } catch (_err) {
      showError("No se pudo cargar el estado inicial del servidor.");
    }
  }

  el.errorClose.addEventListener("click", hideError);
  el.periodSelect.addEventListener("change", () => {
    state.periodKey = el.periodSelect.value;
    const multiplier = getPeriodMultiplier(state.periodKey);
    state.tiers.forEach((t) => {
      if (!t.hoursCustomized) {
        t.hoursInput.value = String(t.weekly_hours * multiplier);
      }
      updateTierSubtotal(t);
    });
  });
  el.btnResetHours.addEventListener("click", resetStandardHours);
  el.modeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      state.customMode = btn.dataset.mode;
      syncModeUI();
    });
  });
  el.btnAddAdj.addEventListener("click", addAdjustment);
  el.btnSave.addEventListener("click", () => calculate(true));
  el.btnPreview.addEventListener("click", () => calculate(false));
  el.btnClear.addEventListener("click", clearForm);
  el.btnCopy.addEventListener("click", copySummary);
  el.tipInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") calculate(true);
  });

  init();
})();
