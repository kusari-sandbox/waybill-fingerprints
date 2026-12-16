# waybill-fingerprints: working notes

Identity data for [waybill](https://github.com/kusari-oss/waybill). The data is consumed by released waybill binaries, so a change here can affect scans that are already deployed. Read `README.md` and `CONTRIBUTING.md` first.

## What waybill reads, and what it refuses

- **`libraries/` and nothing else.** waybill's identity decoder reads only `libraries/` (`index.json` and the entries it lists), and refuses unknown fields in an entry (`deny_unknown_fields`).
- **New fields stay out of `libraries/` until waybill reads them.** A new field or kind in `libraries/*.json` makes every released waybill's `waybill corpus update` refuse that commit. Put new data in its own directory until a waybill release reads it.
- **`corpus/`** holds the version-1 symbol records. They are read only under `--fingerprints-corpus`, and their format is frozen.

## Every number needs an observation

- **Trace every number** in data, notes, a PR or an issue to a committed observation: a probe, its inputs by version and digest, and its output. A prediction, an extrapolation or a constructed example says so where it appears.
- **Keep the probe** next to what it justifies, so the number can be re-run when a library or a format changes.
- **Ask the real tool:**
  - for what a binary contains, use `readelf`, `nm`/`otool`, or `llvm-readobj`;
  - for what waybill does with it, run waybill and read its output.

  Don't re-implement a reader in a script and trust the script. If a script is unavoidable, check it against a known answer first.
- **A zero can mean broken.** Before believing "nothing found", build an input that must produce a finding and watch the probe find it.
- **Check the whole output.** Never pipe a check through `head`, and check a command's own exit status, not a pipeline's. A check that did not run looks identical to one that passed.

## Inputs

- **ROCm/TheRock:** measured only through the workflows of `kusari-sandbox/waybill-fixture-therock-sdk`. Nothing from TheRock is fetched or scanned locally.
- **Built controls** use synthetic names (`waybill-fixture-*`).
- **Package versions** come from the package manager's own database (`dpkg`, `apk`, a Homebrew keg), never from the symbols under test.

## Public repository

- **No comparisons with other tools** in anything committed or filed here.
- **Changes land by PR.** The required check is `schema + invariants` (`.github/workflows/validate-corpus.yml`), and a maintainer merges.
