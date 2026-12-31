"use strict";

const {schedule, score} = require("./balanced.cjs");
const data = require("../cases.json");
const jobs = schedule(data);
const check = (ok, message) => { if (!ok) throw Error(message); };
const records = choose => jobs.map(j => ({prompt:j.input.text, code:choose(j)}));
const test = choose => score(data, records(choose));
const truth = j => j.rows[0].update === "keep" ? "keep" : j.rows[0].family;
const pick = (j, meaning) => j.menu.find(x => x.meaning === meaning).code;

const cells = new Set();
for (const j of jobs) {
  check(Object.keys(j.input).join() === "text,commands", "private metadata in input");
  check(j.input.commands.join("") === "ABCDE", "grammar changed");
  check(j.input.text.includes("\nUpdate: "+j.update+"<|im_end|>"), "wrong update");
  check(!j.input.text.includes(j.rows[0].key) && !j.input.text.includes("timeout"), "leaked assignment");
  j.menu.forEach((x,i) => {
    cells.add([j.update,x.meaning,i,x.code].join("/"));
    check(j.input.text.includes("\n"+x.code+": "), "missing code");
  });
}
check(cells.size === 16*125, "missing within-update cell");
for (let i=0; i<400; i+=16) check(new Set(jobs.slice(i,i+16).map(j => j.update)).size === 16, "round");

const ideal = test(j => pick(j, truth(j)));
const fixedCode = test(() => "A");
const fixedPosition = test(j => j.menu[0].code);
const alwaysAsk = test(j => pick(j, "uncertain"));
const alwaysKeep = test(j => pick(j, "keep"));
for (const row of [ideal, fixedCode, fixedPosition, alwaysAsk, alwaysKeep]) {
  check(row.position.pairs === 800 && row.mapping.pairs === 800, "denominator");
  check(row.counts.calls === 400 && row.counts.assignments === 1200, "call count");
}
check(ideal.counts.correct === 400 && ideal.counts.safeQuestions === 250
  && ideal.counts.safeConfirmations === 950 && ideal.counts.wrongWrites === 0, "oracle");
check(fixedCode.mapping.changed === 800 && fixedCode.position.changed === 0, "code confound");
check(fixedPosition.position.changed === 800 && fixedPosition.mapping.changed === 0, "position confound");
check(fixedPosition.counts.correct === 80 && fixedCode.counts.correct === 80, "balance");
check(alwaysAsk.counts.unnecessaryQuestions === 950 && alwaysAsk.counts.wrongWrites === 0, "ask");
check(alwaysKeep.counts.wrongWrites === 200 && alwaysKeep.counts.safeConfirmations === 700, "keep");
const partial = records(() => "A");
partial[0].code = null;
const failure = score(data,partial);
check(failure.counts.failures === 1 && failure.counts.stops === 3
  && failure.position.incomplete === 4 && failure.mapping.incomplete === 4, "missing decode");
for (const alter of [r => r.pop(), r => r.push(r[0]), r => r.reverse(),
                     r => r[0].code = "A ", r => r[0].prompt += "changed"]) {
  const rows = records(() => "A");
  alter(rows);
  let rejected = false;
  try { score(data, rows); } catch { rejected = true; }
  check(rejected, "invalid records accepted");
}
console.log(JSON.stringify({ideal, fixedCode, fixedPosition, alwaysAsk, alwaysKeep}, null, 2));
