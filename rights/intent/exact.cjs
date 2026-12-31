"use strict";

// Enumerate distinct ways to reassign the saved predictions to complete updates.
// Unlike the cyclic shifts, this reference includes the observed assignment.
const {analysis, groups, score} = require("./controls.cjs");

function enumerate(buckets, confusion, reference) {
  const truth = Object.entries(buckets).flatMap(([key, rows]) => Array(rows.size).fill(key));
  const counts = Object.fromEntries(Object.keys(buckets).map(k => [k, 0]));
  for (const [pair, n] of Object.entries(confusion)) {
    const [t,p] = pair.split(" -> ");
    if (!Object.hasOwn(counts,t) || !Object.hasOwn(counts,p) || pair !== t+" -> "+p ||
        !Number.isSafeInteger(n) || n < 0) throw Error("invalid prediction count");
    counts[p] += n;
  }
  if (Object.values(counts).reduce((a,b) => a+b,0) !== truth.length) throw Error("incomplete data");
  function factorial(n) { return n < 2 ? 1 : n*factorial(n-1); }
  const size = factorial(truth.length)/Object.values(counts).reduce((x,n) => x*factorial(n),1);
  if (size > 10000) throw Error("exact enumeration limit exceeded");

  const metrics = Object.keys(reference.observed);
  const distribution = Object.fromEntries([...metrics,"safe_total"].map(k => [k, {}]));
  const sums = Object.fromEntries(metrics.map(k => [k, 0]));
  const matrix = {};
  let assignments = 0;
  function visit(index) {
    if (index === truth.length) {
      const result = score(buckets, matrix);
      assignments++;
      for (const k of metrics) sums[k] += result[k];
      result.safe_total = result.safe_confirmations + result.safe_questions;
      for (const [k,n] of Object.entries(result)) {
        const hist = distribution[k];
        hist[n] = (hist[n] || 0) + 1;
      }
      return;
    }
    for (const label of Object.keys(counts)) {
      if (!counts[label]) continue;
      const key = truth[index] + " -> " + label;
      counts[label]--;
      matrix[key] = (matrix[key] || 0) + 1;
      visit(index+1);
      matrix[key]--;
      counts[label]++;
    }
  }
  visit(0);
  if (assignments !== size) throw Error("incorrect assignment count");
  for (const k of metrics) {
    // Uniform permutations and the full cyclic orbit have the same additive mean.
    if (sums[k]*truth.length !== size*(reference.observed[k]+reference.shifted_totals[k])) {
      throw Error("mean mismatch for " + k);
    }
  }
  return {assignments, distribution};
}

function exact(data, reports) {
  const buckets = groups(data);
  const baseline = analysis(data, reports);
  const result = {};
  for (const [name, report] of Object.entries(reports)) {
    result[name] = {};
    for (const order of ["forward","reverse"]) {
      result[name][order] = enumerate(buckets, report[order].confusion, baseline.comparisons[name][order]);
    }
  }
  return result;
}

module.exports = {exact, enumerate};
if (require.main === module) {
  console.log(JSON.stringify(exact(require("../cases.json"), {
    qwen:require("./qwen.json"), smol:require("./smol.json")
  }), null, 2));
}
