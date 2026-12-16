# CPE pairs for the libraries in `symbols/` that had none (2026-12-16)

After the move from waybill, 12 libraries with an entry in `libraries/` or
`symbols/` had no entry in `cpe/`. BoringSSL has none on purpose: it has no
release version. The other 11 were probed here, from this repository, with
no API key.

## What was run

1. **Titles**, vendor wildcarded:
   `python3 -I -B measurements/cpe/cpe-titles.py bash zstd zstandard mpfr gnu_mpfr libcap libcap2 libdrm libdw libelf elfutils libblkid libmount util-linux libnl libnl3 libva numactl libnuma waybill-fixture-product`
   → `nvd-titles-2026-12-16.txt`.
   - `bash` is the positive control (92 entries) and the fixture name the
     negative one (0).
   - `libdrm` timed out. `nvd-titles-2026-12-16-retry.txt` (`libdrm drm`)
     timed out on `libdrm` again; `nvd-titles-2026-12-16-retry2.txt`
     (`libdrm`) returned 0 entries.
2. **Counts** for the pairs the titles gave:
   `scripts/probe-cpe-dictionary.sh facebook:zstandard mpfr:gnu_mpfr libcap_project:libcap libnl_project:libnl elfutils_project:elfutils kernel:util-linux util-linux_project:util-linux`
   → `probe-2026-12-16.txt`, exit 0. Controls: `openssl:openssl` 387, the
   fixture pair 0.
3. **Which util-linux vendor NVD's records cite most:**
   `scripts/probe-cpe-dictionary.sh --cves kernel:util-linux util-linux_project:util-linux`
   → `probe-records-2026-12-16.txt`, exit 0: `kernel` 18, `util-linux_project`
   1. So `kernel` is listed first.
4. **`nvd-dictionary-2026-12-16.tsv`** is that output in the form
   `dictionary_evidence` is read in: one `product<TAB>vendor<TAB>count` line
   per pair under the header, with the two controls as `#` lines.

## Result

| Library | NVD's dictionary | Entry |
|---|---|---|
| zstd | `zstd` 0; `zstandard` 67, one vendor, "Facebook Zstandard" | `facebook:zstandard` |
| mpfr | `mpfr` 0; `gnu_mpfr` 2, one vendor, "MPFR GNU MPFR" | `mpfr:gnu_mpfr` |
| libcap | 69, one vendor, "libcap Project libcap" | `libcap_project:libcap` |
| libnl | 57, one vendor, "libnl Project libnl" | `libnl_project:libnl` |
| libdrm | 0 (`drm` 0) | none: not in the dictionary |
| libva | 0 | none: not in the dictionary |
| numactl | 0 (`libnuma` 0) | none: not in the dictionary |
| libdw | `libdw` 0; `elfutils` 62, one vendor, "elfutils project elfutils" | `elfutils_project:elfutils` |
| libblkid, libmount | 0 under their own names; `util-linux` 237 across `kernel` (229) and `util-linux_project` (8) | `kernel:util-linux`, then `util-linux_project:util-linux` |
| libelf | `libelf` 0; elfutils as for libdw | none: see below |

- **libdw, libblkid and libmount are files of a larger project,** and a
  CPE takes the component's own version, so their entries are right only if
  waybill gives the component the project's release. That was not measured
  here. It is reported by waybill's census at `f7772d3b` (fixture runs
  49815540856 and 49815556373): `libblkid@2.42.1` and `libmount@2.42.1`
  from their pkg-config files, util-linux's release; `libdw@0.195` from
  `libdw.pc`, elfutils's release. None carried a soname version.
- **libelf has no entry.** NVD has it only as part of elfutils, but
  `libelf` is also the name, the `.pc` module and the API of other
  implementations, and neither the name nor the symbols tell them apart.
  Under an elfutils entry another implementation's version (0.8.x) would
  read as a very old elfutils. This is a reasoned risk, not an observed
  case: the only libelf waybill's census holds is elfutils's.
- **No entry is not a rejection:** `rejected.json` is for names NVD has as
  other software. `libdrm`, `libva` and `numactl` are simply absent, and can
  be probed again later.
