(function () {
  "use strict";

  var dataNode = document.getElementById("archive-data");
  var data = { year: "", items: [], roster_changes: [] };
  if (dataNode && dataNode.textContent) {
    try {
      data = JSON.parse(dataNode.textContent);
    } catch (error) {
      console.error("Archive data could not be read.");
    }
  }
  data.items = data.items || [];
  data.roster_changes = data.roster_changes || [];

  var form = document.getElementById("filters");
  var statusNode = document.getElementById("filter-status");
  if (!form) {
    return;
  }

  var collegeIds = {
    "Human Medicine": "stat-human-medicine",
    "Osteopathic Medicine": "stat-osteopathic-medicine",
    Nursing: "stat-nursing"
  };

  function readFilters() {
    var minRaw = document.getElementById("min-score").value;
    var minScore = minRaw === "" ? 0 : Number(minRaw);
    if (!isFinite(minScore) || minScore < 0) {
      minScore = 0;
    }
    return {
      college: document.getElementById("college").value,
      department: document.getElementById("department").value,
      type: document.getElementById("type").value,
      category: document.getElementById("category") ? document.getElementById("category").value : "all",
      riskOnly: document.getElementById("risk-only").checked,
      minScore: minScore,
      from: document.getElementById("date-from").value,
      to: document.getElementById("date-to").value,
      query: document.getElementById("q").value.trim().toLowerCase()
    };
  }

  function isDefault(filters) {
    return filters.college === "all" &&
      filters.department === "all" &&
      filters.type === "all" &&
      filters.category === "all" &&
      !filters.riskOnly &&
      filters.minScore <= 0 &&
      !filters.from &&
      !filters.to &&
      !filters.query;
  }

  function blob(parts) {
    return parts.filter(Boolean).join(" ").toLowerCase();
  }

  function itemBlob(item) {
    var sourceNames = (item.sources || []).map(function (source) {
      return source.name;
    });
    return blob([
      item.headline,
      item.summary,
      item.department,
      item.college,
      item.type,
      (item.categories || []).join(" "),
      (item.people || []).join(" "),
      sourceNames.join(" ")
    ]);
  }

  function changeBlob(change) {
    return blob([
      change.name,
      change.title,
      change.note,
      change.department,
      change.college,
      change.change
    ]);
  }

  function needsAttention(item) {
    return item.flag === "risk" || item.type === "risk";
  }

  function matchesItem(item, filters) {
    if (filters.college !== "all" && item.college !== filters.college) {
      return false;
    }
    if (filters.department !== "all" && item.department !== filters.department) {
      return false;
    }
    if (filters.type !== "all" && item.type !== filters.type) {
      return false;
    }
    if (filters.category !== "all" && (item.categories || []).indexOf(filters.category) === -1) {
      return false;
    }
    if (filters.riskOnly && !needsAttention(item)) {
      return false;
    }
    if (filters.minScore > 0 && Number(item.score) < filters.minScore) {
      return false;
    }
    if (filters.from && item.date < filters.from) {
      return false;
    }
    if (filters.to && item.date > filters.to) {
      return false;
    }
    if (filters.query && itemBlob(item).indexOf(filters.query) === -1) {
      return false;
    }
    return true;
  }

  function matchesChange(change, filters) {
    if (filters.riskOnly || filters.type !== "all" || filters.category !== "all" || filters.minScore > 0) {
      return false;
    }
    if (filters.college !== "all" && change.college !== filters.college) {
      return false;
    }
    if (filters.department !== "all" && change.department !== filters.department) {
      return false;
    }
    if (filters.from && change.date < filters.from) {
      return false;
    }
    if (filters.to && change.date > filters.to) {
      return false;
    }
    if (filters.query && changeBlob(change).indexOf(filters.query) === -1) {
      return false;
    }
    return true;
  }

  function setStat(id, value) {
    var node = document.getElementById(id);
    if (node) {
      node.textContent = String(value);
    }
  }

  function hideById(selector, visibleIds) {
    document.querySelectorAll(selector).forEach(function (node) {
      var id = node.getAttribute("data-id");
      node.classList.toggle("is-hidden", !visibleIds.has(id));
    });
  }

  function refreshGroups() {
    document.querySelectorAll(".day").forEach(function (day) {
      var visible = day.querySelectorAll(".item:not(.is-hidden)").length;
      day.classList.toggle("is-hidden", visible === 0);
    });
    document.querySelectorAll(".month").forEach(function (month) {
      var visible = month.querySelectorAll(".day:not(.is-hidden)").length;
      month.classList.toggle("is-hidden", visible === 0);
    });
    document.querySelectorAll(".month-jump a").forEach(function (link) {
      var month = document.getElementById(link.getAttribute("href").slice(1));
      var hidden = !month || month.classList.contains("is-hidden");
      if (link.parentElement) {
        link.parentElement.classList.toggle("is-hidden", hidden);
      }
    });
  }

  function refreshEmptyNotes() {
    document.querySelectorAll("main section").forEach(function (section) {
      var note = section.querySelector(".filter-empty");
      if (!note) {
        return;
      }
      var cards = section.querySelectorAll(".item, .change");
      if (!cards.length) {
        note.hidden = true;
        return;
      }
      var visible = section.querySelectorAll(".item:not(.is-hidden), .change:not(.is-hidden)");
      note.hidden = visible.length !== 0;
    });
  }

  function applyFilters() {
    var filters = readFilters();
    var visibleItems = new Set();
    var collegeCounts = {
      "Human Medicine": 0,
      "Osteopathic Medicine": 0,
      Nursing: 0
    };
    var attention = 0;

    data.items.forEach(function (item) {
      if (!matchesItem(item, filters)) {
        return;
      }
      visibleItems.add(String(item.id));
      if (Object.prototype.hasOwnProperty.call(collegeCounts, item.college)) {
        collegeCounts[item.college] += 1;
      }
      if (needsAttention(item)) {
        attention += 1;
      }
    });
    hideById(".item", visibleItems);

    var visibleChanges = new Set();
    var hires = 0;
    var departures = 0;
    data.roster_changes.forEach(function (change, index) {
      var show = matchesChange(change, filters);
      if (show) {
        visibleChanges.add(String(index));
        if (change.change === "hire") {
          hires += 1;
        } else if (change.change === "departure") {
          departures += 1;
        }
      }
    });
    document.querySelectorAll(".change").forEach(function (node) {
      var index = node.getAttribute("data-change-index");
      node.classList.toggle("is-hidden", !visibleChanges.has(index));
    });

    setStat("stat-total", visibleItems.size);
    setStat("stat-attention", attention);
    setStat("stat-hires", hires);
    setStat("stat-departures", departures);
    Object.keys(collegeIds).forEach(function (college) {
      setStat(collegeIds[college], collegeCounts[college]);
    });

    if (statusNode) {
      if (isDefault(filters)) {
        statusNode.textContent = "Showing the full year (" + visibleItems.size + " items).";
      } else {
        statusNode.textContent = "Showing " + visibleItems.size + " of " + data.items.length + " items.";
      }
    }

    refreshGroups();
    refreshEmptyNotes();
  }

  function csvEscape(value) {
    var text = value === null || value === undefined ? "" : String(value);
    if (/^[=+\-@]/.test(text)) {
      text = "'" + text;
    }
    if (/[",\n\r]/.test(text)) {
      return '"' + text.replace(/"/g, '""') + '"';
    }
    return text;
  }

  function sourceCell(item) {
    return (item.sources || []).map(function (source) {
      return source.name + " (tier " + source.tier + ") " + source.url;
    }).join(" | ");
  }

  function downloadCsv() {
    var filters = readFilters();
    var rows = data.items.filter(function (item) {
      return matchesItem(item, filters);
    });
    var header = [
      "date", "id", "college", "department", "people", "type", "headline",
      "summary", "score", "score_reason", "flag", "confidence", "categories", "sources"
    ];
    var lines = [header.join(",")];
    rows.forEach(function (item) {
      lines.push([
        item.date,
        item.id,
        item.college,
        item.department,
        (item.people || []).join("; "),
        item.type,
        item.headline,
        item.summary,
        item.score,
        item.score_reason,
        item.flag,
        item.confidence,
        (item.categories || []).join("; "),
        sourceCell(item)
      ].map(csvEscape).join(","));
    });
    var blob = new Blob(["\uFEFF" + lines.join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = "msu-healthcare-pr-" + data.year + ".csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    applyFilters();
  });
  form.addEventListener("input", applyFilters);
  form.addEventListener("change", applyFilters);

  var clearButton = document.getElementById("clear-filters");
  if (clearButton) {
    clearButton.addEventListener("click", function () {
      form.reset();
      applyFilters();
    });
  }
  var csvButton = document.getElementById("csv-export");
  if (csvButton) {
    csvButton.addEventListener("click", downloadCsv);
  }
  var printButton = document.getElementById("print-report");
  if (printButton) {
    printButton.addEventListener("click", function () {
      window.print();
    });
  }

  applyFilters();
})();
