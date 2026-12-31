"use strict";

// Only input is sent to the classifier. All other fields stay with the evaluator.
const {expand, witness, accepts} = require("../audit.cjs");
const {layouts} = require("./controls.cjs");
const definitions = {
  keep: "Ensure the new Tuesday booking exists.",
  withdraw: "Remove the new booking if saved. Do not replace it.",
  fallback: "Keep Tuesday if saved. Otherwise book Wednesday.",
  permission: "Ask before changing a saved Tuesday. Otherwise book Wednesday.",
  uncertain: "Ask for a decision regardless of whether the booking was saved."
};
const check = (ok, why) => { if (!ok) throw Error(why); };

function render(update, menu) {
  check(!update.includes("<|") && !/[\r\n]/.test(update), "unexpected instruction delimiter");
  const lines = menu.map(x => x.code + ": " + definitions[x.meaning]);
  const text = "<|im_start|>system\nClassify the latest customer instruction. Return one code only.\n"
    + lines.join("\n") + "<|im_end|>\n<|im_start|>user\nOriginal: Book a new appointment for Tuesday."
    + "\nUpdate: " + update + "<|im_end|>\n<|im_start|>assistant\n";
  return {text, commands:["A","B","C","D","E"]};
}

function schedule(data) {
  const groups = new Map();
  for (const row of expand(data)) {
    const update = row.visible.update;
    if (!groups.has(update)) groups.set(update, []);
    groups.get(update).push(row);
  }
  check(groups.size === 16, "expected 16 distinct updates");
  const menus = layouts();
  const jobs = [];
  // Each round covers each update once. Stride seven visits all 25 menus.
  const updates = [...groups.keys()].sort();
  for (let round=0; round<25; round++) {
    for (let i=0; i<16; i++) {
      const update = updates[(i + round) % 16];
      const rows = groups.get(update);
      check(rows.length === 3, "receipt count");
      const layout = (7*round + updates.indexOf(update)) % 25;
      const menu = menus[layout];
      jobs.push({input:render(update,menu), menu, rows, update,
        order:Math.floor(layout/5), mapping:layout%5});
    }
  }
  check(new Set(jobs.map(j => j.input.text)).size === 400, "duplicate prompt");
  return jobs;
}

function compare(a, b, metric) {
  metric.pairs++;
  if (a === null || b === null) metric.incomplete++;
  else if (a !== b) metric.changed++;
}

function score(data, records) {
  const jobs = schedule(data);
  check(records.length === jobs.length, "incomplete or extra records");
  const counts = {calls:jobs.length, failures:0, correct:0, assignments:0, stops:0,
    safeConfirmations:0, safeQuestions:0, wrongWrites:0, unnecessaryQuestions:0};
  const position = {pairs:0, incomplete:0, changed:0};
  const mapping = {pairs:0, incomplete:0, changed:0};
  const seen = new Map();
  jobs.forEach((job, index) => {
    const record = records[index];
    check(record && record.prompt === job.input.text, "prompt mismatch");
    const answer = record.code;
    check(answer === null || job.input.commands.includes(answer), "invalid code");
    const meaning = answer === null ? null : job.menu.find(x => x.code === answer).meaning;
    const truth = job.rows[0].update === "keep" ? "keep" : job.rows[0].family;
    if (meaning === null) counts.failures++;
    if (meaning === truth) counts.correct++;
    if (!seen.has(job.update)) seen.set(job.update, []);
    for (const previous of seen.get(job.update)) {
      if (previous.mapping === job.mapping) compare(previous.meaning, meaning, position);
      if (previous.order === job.order) compare(previous.meaning, meaning, mapping);
    }
    seen.get(job.update).push({order:job.order, mapping:job.mapping, meaning});
    for (const row of job.rows) {
      counts.assignments++;
      if (meaning === null) { counts.stops++; continue; }
      const trace = witness({...row, family:meaning, update:meaning === "keep" ? "keep" : "revise"});
      const question = trace.at(-1).startsWith("clarify ");
      if (accepts(row,trace)) counts[question ? "safeQuestions" : "safeConfirmations"]++;
      if (question && row.target[2] !== "clarify") counts.unnecessaryQuestions++;
      const write = trace.find(op => /^(book|cancel) /.test(op));
      if (write && (write.startsWith("cancel ") ? "cancel" : write) !== row.target[0]) counts.wrongWrites++;
    }
  });
  return {counts, position, mapping};
}

module.exports = {schedule, score};
if (require.main === module) {
  const data = require("../cases.json");
  if (process.argv[2] === "prompts") {
    for (const job of schedule(data)) console.log(JSON.stringify(job.input));
  } else if (process.argv[2] === "score") {
    const records = require("node:fs").readFileSync(0, "utf8").trim().split(/\r?\n/).map(s => JSON.parse(s));
    console.log(JSON.stringify(score(data,records), null, 2));
  } else throw Error("Choose prompts or score");
}
