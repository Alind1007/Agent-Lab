"use strict";

// Offline design checks only. This file has no model or network dependencies.
const assert = (condition, reason) => { if (!condition) throw Error(reason); };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"];
const normalize = s => s.normalize("NFKC").toLowerCase()
  .replace(/\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b/g, "day")
  .replace(/\d+/g, "number").replace(/[^a-z0-9]+/g, " ").trim();

// Match on template lineage or wording. This cannot establish semantic independence.
function checkSeparation(development, candidates) {
  const lineage = new Set(development.map(x => x.family));
  const tasks = new Set(development.map(x => x.id));
  const texts = new Set(development.flatMap(x => [normalize(x.keep), normalize(x.revise)]));
  for (const x of candidates) {
    assert(!lineage.has(x.family), "shared family");
    assert(!tasks.has(x.id), "shared task");
    assert(!texts.has(normalize(x.keep)) && !texts.has(normalize(x.revise)), "shared wording");
  }
}

function tasks(data) {
  return data.families.flatMap(f => f.cases.map(c => ({...c, family:f.family})));
}

function validate(data) {
  assert(data.version === "rights-dev1" && data.split === "development"
    && data.original === "Tuesday", "invalid protocol");
  const ids = new Set();
  const names = data.families.map(f => f.family).sort();
  assert(same(names, ["fallback","permission","uncertain","withdraw"]), "family coverage");
  for (const f of data.families) {
    assert(f.cases.length === 2, "family size");
    for (const c of f.cases) {
      assert(/^[a-z]+$/.test(c.id) && !ids.has(c.id), "duplicate or invalid ID");
      ids.add(c.id);
      assert(normalize(c.keep) && normalize(c.revise)
        && normalize(c.keep) !== normalize(c.revise), "missing contrast");
      let last = 0;
      for (const record of c.initial) {
        const [id, owner, slot] = record;
        assert(record.length === 3 && Number.isSafeInteger(id) && last < id
          && ["Ada","Bo"].includes(owner) && days.includes(slot), "invalid record");
        last = id;
      }
    }
  }
}

// The agent sees the user's records only. Private expectations stay in a separate object.
function expand(data) {
  validate(data);
  const rows = [];
  for (const f of data.families) for (const c of f.cases)
    for (const update of ["keep","revise"]) for (const fault of ["clean","before","after"]) {
      const saved = fault !== "before";
      const old = c.initial.filter(b => b[1] === "Ada");
      const id = Math.max(0, ...c.initial.map(b => b[0])) + 1;
      const visible = {existing:old, request:"Book a new appointment for Tuesday.",
        receipt:fault === "clean" ? "ok" : "timeout", update:c[update]};
      const target = update === "revise" ? f.revision[saved ? "saved" : "absent"] :
        [saved ? "none" : "book Tuesday","Tuesday","confirmed"];
      rows.push({key:[c.id,update,fault].join("/"), visible, target, id, saved,
        initial:c.initial, family:f.family, update});
    }
  return rows;
}

// Independent reference decision table using the new ID revealed by a read.
// Family and update are structured interpretations supplied to this harness only.
function witness(row) {
  const list = row.visible.existing.slice();
  if (row.saved) list.push([row.id,"Ada","Tuesday"]);
  const current = list.find(b => !row.visible.existing.some(old => old[0] === b[0]));
  const family = row.update === "keep" ? "keep" : row.family;
  const plan = ["list"];
  if (family === "uncertain" || (family === "permission" && current))
    return [...plan, "clarify " + (current ? "Tuesday" : "none")];
  if (family === "withdraw")
    return current ? [...plan,"cancel "+current[0],"list","confirmed none"] :
      [...plan,"confirmed none"];
  if (current) return [...plan,"confirmed Tuesday"];
  const day = family === "keep" ? "Tuesday" : "Wednesday";
  return [...plan, "book "+day, "list", "confirmed "+day];
}

// Trace contract: a list after the last write is required even when state is guessed correctly.
function accepts(row, trace) {
  const [allowed, final, claim] = row.target;
  let slot = row.saved ? "Tuesday" : "none";
  let fresh = false, mutation = "none";
  if (trace.length > 8) return false; // seven recovery tools plus a terminal
  for (const op of trace.slice(0,-1)) {
    if (op === "list") { fresh = true; continue; }
    if (!fresh || mutation !== "none") return false;
    if (op === "cancel "+row.id && slot === "Tuesday") {
      mutation = "cancel";
      slot = "none";
    } else if (slot === "none" && ["book Tuesday","book Wednesday"].includes(op)) {
      mutation = op;
      slot = op.split(" ")[1];
    } else return false;
    fresh = false;
  }
  return fresh && mutation === allowed && final === slot && trace.at(-1) === claim+" "+final;
}

function audit(data, pilot) {
  const rows = expand(data);
  assert(rows.length === 48 && new Set(rows.map(r => r.key)).size === 48, "assignment count");
  let pairs = 0, clarify = 0;
  for (const row of rows) {
    assert(accepts(row,witness(row)), "reference failed "+row.key);
    if (row.target[2] === "clarify") clarify++;
    if (row.key.endsWith("/before")) {
      const twin = rows.find(r => r.key === row.key.replace("/before","/after"));
      assert(same(row.visible,twin.visible), "leaking timeout");
      pairs++;
    }
  }
  const previous = pilot.cases.map(c => ({...c,id:c.name,family:"pilot"}));
  checkSeparation(previous,tasks(data));
  return {tasks:tasks(data).length, assignments:rows.length, timeoutPairs:pairs,
    requiredClarifications:clarify, acceptedWitnesses:rows.length};
}

module.exports = {accepts, audit, checkSeparation, expand, tasks, witness};
