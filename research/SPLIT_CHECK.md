# Screen a candidate evaluation split locally

The [family design](FAMILY_DESIGN.md) depends on independent task families. Run this screen before model collection and before any private data enters a prompt or report. It compares candidate tasks with 16 public context entries in pilot/dev.json, rights/cases.json, rights/lookup/cases.json and dispatch/cases.json. It also flags shared templates and text between candidate families. It does not decide whether two tasks are semantically independent.

## Input

Use a local JSON array with one object per authored task. All four fields are required. Use stable string IDs shared across authoring rounds. Keep fault twins, layout variants and retries under the same task. List each distinct update wording once. Do not include grades, target states, source documents or customer records.

This example is synthetic and intentionally overlaps a public update after weekday normalization.

~~~json
[
  {
    "family": "example-family",
    "task": "example-task",
    "template": "example-template",
    "updates": ["Keep Friday."]
  }
]
~~~

Run from the repository root with Python 3.12. Keep the actual input outside the checkout. The program reads standard input and makes no network requests. It emits aggregate counts only. Keep reports on private material local as well.

~~~sh
python -m scripts.split_check < /path/to/local-candidate-manifest.json
~~~

- **Exit 0** means the specified checks found no collision. The output still requires semantic review.
- **Exit 1** means one or more review flags. The example raises a masked text flag because a public pilot update says “Keep Tuesday.”
- **Exit 2** means malformed input or unavailable reference data. The error does not echo the submitted JSON.

## What gets flagged

Public flags count candidate tasks, once per category. A task may match multiple categories. The flagged_tasks field counts distinct input rows with any public match. Other fields count unordered candidate pairs. Duplicate task IDs are always flagged. Shared template IDs and similar wording are flagged between different candidate families. Shared wording within a family can be intentional.

The screen applies Unicode NFKC normalization, case folding, punctuation removal and whitespace normalization. It compares family, task and template IDs within each namespace. The pilot uses dev1 as a family and template proxy. The three lookup contexts share the lookup-dev1 proxy and two updates. Repeated matches to the same update flag a candidate once per category. Each rights family uses its revision family name for both. These proxies cannot capture every source template.

Text matching checks normalized equality, then equality after masking English weekday names and whole numeric tokens, then word-set Jaccard similarity of at least 0.80 when each side has five or more distinct masked words. This heuristic can flag unrelated examples and miss translations, synonym substitutions and renamed templates. It covers the four named manifests only. It cannot check external pretraining data or unlisted prompts. Pairwise comparison grows quadratically with task count.

## Review before proceeding

Check shared causal structure, permissions, recovery paths and authorship even for a zero-flag result. Group aliases and near-duplicates before assigning splits. Document review decisions outside the public repository, freeze the family mapping before inference and rerun the screen after changes. Avoid editing candidate wording merely to evade a match. Keep genuine derivatives on the development side.

The [tests](../tests/test_split_check.py) use only public fixtures and synthetic strings. They cover normalized matching, changed numbers and weekdays, shared template IDs, duplicate JSON fields, malformed input and aggregate-only output.

## Compare calibration and held-out tasks before collection

Run the two sets together. Screening them separately misses shared families even when neither set resembles the public data.

~~~sh
python -m scripts.split_check --partitions < /path/to/local-partitions.json
~~~

The input object must contain exactly two nonempty arrays in the existing task format. This synthetic example deliberately reuses a family while changing every other field.

~~~json
{
  "calibration": [
    {"family":"dispatch","task":"send","template":"parcel","updates":["Ship the box."]}
  ],
  "held-out": [
    {"family":"dispatch","task":"return","template":"label","updates":["Print a label."]}
  ]
}
~~~

The command exits 1 for the shared family. Each array gets the original public and within-set checks. Across the boundary, every calibration task is compared with every held-out task, including those with the same family. The cross_split counts report pairs sharing a family, task, template or matching update text. A pair matching multiple categories contributes once to flagged_pairs. Keep an entire related family on one side. A clean screen still requires independent review of authorship and task structure.
