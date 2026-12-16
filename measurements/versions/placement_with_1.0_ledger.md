# OpenSSL release series from symbols: placement

Generated once by `placement.py` with a 1.0 series added from `util/libeay.num` at `OpenSSL_1_0_2u`; that series is not committed (`README.md`).

- OpenSSL `libcrypto` builds placed in exactly their true series: 12 of 15.
- Series with a build tested: 1.1, 3.0, 3.1, 3.3, 3.5, 3.6, 4.1. Without one: 1.0, 3.2, 3.4, 4.0.
- OpenSSL files no set was learned from, placed: 3 of 5.
- Other forks' `libcrypto` builds the rule gives any series: 0 of 17.

| entry | role | version | format | file | symbols a ledger knows | true series | consistent series | placed |
|---|---|---|---|---|---|---|---|---|
| boringssl | build | 14.0.0+r11 | elf | `boringssl:usr/lib/x86_64-linux-gnu/android/libcrypto.so.0` | 1882 | - | none | - |
| boringssl | build | 10.0.0+r36 | elf | `boringssl-debian-11:usr/lib/x86_64-linux-gnu/android/libcrypto.so.0` | 1875 | - | none | - |
| boringssl | build | 13.0.0+r24 | elf | `boringssl-debian-12:usr/lib/x86_64-linux-gnu/android/libcrypto.so.0` | 1917 | - | none | - |
| boringssl | build | 14.0.0+r45 | elf | `boringssl-debian-13:usr/lib/x86_64-linux-gnu/android/libcrypto.so.0` | 1882 | - | none | - |
| boringssl | build | 14.0.0+r45 | elf | `boringssl-debian-sid:usr/lib/x86_64-linux-gnu/android/libcrypto.so.0` | 1882 | - | none | - |
| boringssl | build | 10.0.0+r36 | elf | `boringssl-ubuntu-22.04:usr/lib/x86_64-linux-gnu/android/libcrypto.so.0` | 1875 | - | none | - |
| boringssl | build | 14.0.0+r45 | elf | `boringssl-ubuntu-25.10:usr/lib/x86_64-linux-gnu/android/libcrypto.so.0` | 1882 | - | none | - |
| boringssl | build | 14.0.0+r45 | elf | `boringssl-ubuntu-26.04:usr/lib/x86_64-linux-gnu/android/libcrypto.so.0` | 1882 | - | none | - |
| boringssl | build | 0.20240913.0 | elf | `static-boringssl-0.20240913.0:shared/libcrypto.so` | 1807 | - | none | - |
| boringssl | build | 0.20261208.0 | elf | `static-boringssl-0.20261208.0:shared/libcrypto.so` | 1775 | - | none | - |
| libressl | build | 3.1.2 | elf | `alpine-3.12:lib/libcrypto.so.46.0.1` | 3642 | - | none | - |
| libressl | build | 3.5.3 | elf | `alpine-3.16:usr/lib/libcrypto.so.49.0.0` | 3827 | - | none | - |
| libressl | build | 3.7.3 | elf | `alpine-3.18:usr/lib/libcrypto.so.50.0.2` | 3891 | - | none | - |
| libressl | build | 3.8.4 | elf | `alpine-3.20:usr/lib/libcrypto.so.52.0.0` | 3521 | - | none | - |
| libressl | build | 4.1.2 | elf | `alpine-3.22:usr/lib/libcrypto.so.56.0.0` | 3181 | - | none | - |
| libressl | build | 4.4.1 | macho | `brew-cellar:libressl/4.4.1/lib/libcrypto.57.dylib` | 3180 | - | none | - |
| libressl | build | 3.8.2 | pe | `system32-dlls:libcrypto.dll` | 3521 | - | none | - |
| openssl | build | 1.1.1n | elf | `alpine-3.12:lib/libcrypto.so.1.1` | 4330 | 1.1 | 1.1 | yes |
| openssl | build | 1.1.1w | elf | `alpine-3.16:lib/libcrypto.so.1.1` | 4330 | 1.1 | 1.1 | yes |
| openssl | build | 1.1.1w | elf | `bullseye:usr/lib/x86_64-linux-gnu/libcrypto.so.1.1` | 4384 | 1.1 | 1.1 | yes |
| openssl | build | 3.0.13 | elf | `usr-lib:x86_64-linux-gnu/libcrypto.so.3` | 5363 | 3.0 | 3.0 | yes |
| openssl | build | 3.1.8 | elf | `alpine-3.18:lib/libcrypto.so.3` | 5320 | 3.1 | 3.1 | yes |
| openssl | build | 3.3.7 | elf | `alpine-3.20:lib/libcrypto.so.3` | 5426 | 3.3 | 3.3 | yes |
| openssl | build | 3.3.0 | pe | `strawberry:c/bin/libcrypto-3-x64__.dll` | 5507 | 3.3 | 3.3 | yes |
| openssl | build | 3.5.9 | elf | `alpine-3.22:usr/lib/libcrypto.so.3` | 5802 | 3.5 | 3.5 | yes |
| openssl | build | 3.5.10 | macho | `brew-cellar:openssl@3/3.5.10/lib/libcrypto.3.dylib` | 5889 | 3.5 | none | no |
| openssl | build | 3.5.6 | elf | `postgres16:usr/lib/x86_64-linux-gnu/libcrypto.so.3` | 5859 | 3.5 | 3.5 | yes |
| openssl | build | 3.5.10 | elf | `static:shared/libcrypto.so.3` | 5802 | 3.5 | 3.5 | yes |
| openssl | build | 3.6.5 | pe | `openssl:bin/libcrypto-3-x64.dll` | 5895 | 3.6 | 3.6 | yes |
| openssl | build | 4.1.1 | macho | `brew-cellar:openssl@4/4.1.1/lib/libcrypto.4.dylib` | 5707 | 4.1 | none | no |
| openssl | build | 4.1.0 | pe | `git:ucrt64/bin/libcrypto-4-x64.dll` | 5701 | 4.1 | 4.1 | yes |
| openssl | build | 4.1.0 | pe | `git:usr/bin/msys-crypto-4.dll` | 5704 | 4.1 | none | no |
| openssl | sample | 1.0.2u | elf | `stretch:usr/lib/x86_64-linux-gnu/libcrypto.so.1.0.2` | 3709 | 1.0 | 1.0 | yes |
| openssl | sample | 1.0.2g | elf | `xenial:lib/x86_64-linux-gnu/libcrypto.so.1.0.0` | 3650 | 1.0 | 1.0 | yes |
| openssl | sample | 1.1.0l | elf | `stretch:usr/lib/x86_64-linux-gnu/libcrypto.so.1.1` | 4066 | 1.1 | 1.1 | yes |
| openssl | sample | 3.5.10 | elf | `static:waybill-fixture-static-tls` | 4832 | 3.5 | none | no |
| openssl | sample | 3.5.10 | elf | `static:waybill-fixture-static-sha256` | 4536 | 3.5 | none | no |
