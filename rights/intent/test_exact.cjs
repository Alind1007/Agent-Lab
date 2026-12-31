"use strict";
const data = require("../cases.json");
const reports = {qwen:require("./qwen.json"), smol:require("./smol.json")};
const {analysis, groups} = require("./controls.cjs");
const {exact, enumerate} = require("./exact.cjs");
const check = (ok, message) => { if (!ok) throw Error(message); };
const all = exact(data, reports);
check(JSON.stringify(all) === JSON.stringify(require("./exact.json")), "saved results changed");
for (const [name, orders] of Object.entries(all)) {
  for (const [order, row] of Object.entries(orders)) {
    const expected = name === "qwen" && order === "forward" ? 16 : 1;
    check(row.assignments === expected, "wrong permutation count");
    for (const hist of Object.values(row.distribution)) {
      check(Object.values(hist).reduce((a,b) => a+b, 0) === expected, "incorrect histogram mass");
    }
  }
}

// Independent shortcut for the observed one-exception pattern. A permission
// prediction asks on both saved receipts and books Wednesday if absent.
// Moving the lone keep prediction changes these three outcomes together.
const delta = {keep:3, withdraw:0, fallback:1, permission:-3, uncertain:-2};
const hist = {};
for (const family of data.families) {
  for (const task of family.cases) {
    for (const meaning of ["keep",family.family]) {
      const safe = 12 + delta[meaning];
      hist[safe] = (hist[safe] || 0) + 1;
    }
  }
}
const observed = all.qwen.forward.distribution;
check(JSON.stringify(hist) === JSON.stringify(observed.safe_total), "independent total mismatch");
check(observed.wrong_writes[13] === 4 && observed.writes_without_permission[4] === 16,
  "harm counts changed");
const buckets = groups(data);
const ref = analysis(data,reports).comparisons.qwen.forward;
const input = reports.qwen.forward.confusion;
for (const [matrix, stats] of [
  [{"keep -> keep":15},ref],
  [{"keep -> keep":16,"keep -> other":0},ref],
  [{"keep -> keep":8,"keep -> uncertain":8},ref],
  [input,{...ref, shifted_totals:{...ref.shifted_totals, wrong_writes:0}}]
]) {
  let failed = false;
  try { enumerate(buckets,matrix,stats); } catch { failed = true; }
  check(failed,"invalid input or reference accepted");
}
console.log("Exact histograms, fixed-label controls, independent score changes and rejection checks passed.");
