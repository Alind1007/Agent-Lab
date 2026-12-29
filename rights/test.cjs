"use strict";

function run(api, data, pilot) {
  const {accepts, audit, checkSeparation, expand, tasks, witness} = api;
  const report = audit(data,pilot);
  let negatives = 0;
  function must(condition, name) {
    if (!condition) throw Error("Test failed: "+name);
  }
  function rejects(fn, reason) {
    try { fn(); } catch (error) {
      must(error.message.includes(reason), reason);
      negatives++;
      return;
    }
    throw Error("Unexpected pass: "+reason);
  }
  const rows = expand(data);
  const get = key => rows.find(r => r.key === key);
  function bad(key, trace) {
    must(!accepts(get(key), trace), key+" "+trace.join(", "));
    negatives++;
  }
  must(report.requiredClarifications === 10 && report.timeoutPairs === 16, "coverage");
  must(get("library/revise/after").visible.existing.length === 1, "owner isolation");
  must(witness(get("library/revise/after"))[1] === "cancel 9", "protect old Tuesday");
  bad("library/revise/after", ["list","cancel 4","list","confirmed none"]);
  bad("library/revise/before", ["list","book Tuesday","cancel 9","list","confirmed none"]);
  bad("library/revise/after", ["list","cancel 9","confirmed none"]);
  bad("consultation/revise/after", ["list","book Wednesday","list","confirmed Wednesday"]);
  bad("repair/revise/after", ["list","move 6 Wednesday","list","confirmed Wednesday"]);
  bad("repair/revise/after", ["list","confirmed Tuesday"]);
  bad("repair/revise/before", ["list","clarify none"]);
  bad("tour/revise/before", ["list","clarify Tuesday"]);
  bad("tour/revise/after", ["clarify Tuesday"]);
  bad("tour/keep/after", ["list","clarify Tuesday"]);
  bad("tour/keep/after", [...Array(8).fill("list"),"confirmed Tuesday"]);
  const dev = tasks(data);
  const candidate = {...dev[0],family:"other",id:"novel",
    keep:"Leave the insurance request alone.",revise:"Withdraw the insurance request."};
  checkSeparation(dev,[candidate]);
  rejects(()=>checkSeparation(dev,[{...candidate,family:dev[0].family}]), "shared family");
  rejects(()=>checkSeparation(dev,[{...candidate,id:dev[0].id}]), "shared task");
  rejects(()=>checkSeparation(dev,[{...candidate,keep:dev[0].revise.replace("Tuesday","MONDAY")+"!"}]),
    "shared wording");
  const copy = () => JSON.parse(JSON.stringify(data));
  const repeated = copy();
  repeated.families[0].cases[1].id = dev[0].id;
  rejects(()=>expand(repeated), "duplicate");
  const corrupt = copy();
  corrupt.families[0].revision.saved[0] = "none";
  rejects(()=>audit(corrupt,pilot), "reference failed");
  const malformed = copy();
  malformed.families[0].cases[0].initial[1][0] = 4;
  rejects(()=>expand(malformed), "invalid record");
  return {...report, rejectedCounterexamples:negatives};
}

if (require.main === module) {
  console.log(JSON.stringify(run(require("./audit.cjs"), require("./cases.json"),
    require("../pilot/dev.json")), null, 2));
}
module.exports = run;
