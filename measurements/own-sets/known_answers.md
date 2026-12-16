| job | root | baseline files | identical | missing | added in new run | read, baseline | read, new |
|---|---|---|---|---|---|---|---|
| linux | alpine-3.12 | 5 | 5 | 0 | 7 | {"elf": 21} | {"elf": 21} |
| linux | alpine-3.16 | 5 | 5 | 0 | 6 | {"elf": 21} | {"elf": 21} |
| linux | alpine-3.18 | 5 | 5 | 0 | 8 | {"elf": 22} | {"elf": 22} |
| linux | alpine-3.20 | 5 | 5 | 0 | 8 | {"elf": 22} | {"elf": 22} |
| linux | alpine-3.22 | 5 | 5 | 0 | 8 | {"elf": 22} | {"elf": 22} |
| linux | boringssl | 2 | 2 | 0 | 0 | {"elf": 2} | {"elf": 2} |
| linux | bullseye | 11 | 11 | 0 | 2 | {"elf": 703} | {"elf": 703} |
| linux | postgres16 | 13 | 13 | 0 | 5 | {"elf": 911} | {"elf": 911} |
| linux | sdk | 18 | 18 | 0 | 0 | {"elf": 1708} | {"elf": 1708} |
| linux | static | 8 | 0 | 0 | 2 | {"elf": 8} | {"elf": 10} |
| linux | usr-bin | 0 | 0 | 0 | 1 | {"elf": 882} | {"elf": 882} |
| linux | usr-lib | 30 | 30 | 0 | 4 | {"elf": 3584} | {"elf": 3584} |
| linux | (15 new roots) |  |  |  | 41 |  |  |
| macos | brew-cellar | 22 | 22 | 0 | 8 | {"macho": 1338} | {"macho": 1338} |
| macos | (4 new roots) |  |  |  | 17 |  |  |
| windows | git | 34 | 34 | 0 | 3 | {"pe": 586} | {"pe": 586} |
| windows | openssl | 8 | 8 | 0 | 1 | {"pe": 369} | {"pe": 369} |
| windows | strawberry | 21 | 21 | 0 | 3 | {"pe": 439} | {"pe": 439} |
| windows | system32-dlls | 4 | 4 | 0 | 4 | {"pe": 3396} | {"pe": 3396} |
| windows | (4 new roots) |  |  |  | 10 |  |  |

baseline files compared: 196; differences: 16 lines
linux static:shared/libcrypto.so.3: differs in owner (allowed)
    owner: {"from": "package", "package": "libcrypto3", "version": "libcrypto3: Crypto library from openssl"} -> {"from": "package", "package": "libcrypto3", "version": "3.5.10-r0"}
linux static:shared/libcrypto.so.3-stripped: differs in owner (allowed)
    owner: {"from": "package", "package": "libcrypto3", "version": "libcrypto3: Crypto library from openssl"} -> {"from": "package", "package": "libcrypto3", "version": "3.5.10-r0"}
linux static:shared/libz.so.1.4: differs in owner (allowed)
    owner: {"from": "package", "package": "zlib", "version": "zlib: A compression/decompression Library"} -> {"from": "package", "package": "zlib", "version": "1.4-r0"}
linux static:shared/libz.so.1.4-stripped: differs in owner (allowed)
    owner: {"from": "package", "package": "zlib", "version": "zlib: A compression/decompression Library"} -> {"from": "package", "package": "zlib", "version": "1.4-r0"}
linux static:waybill-fixture-static-tls: differs in owner (allowed)
    owner: {"from": "package", "package": "openssl", "version": "openssl-libs-static: Toolkit for Transport Layer Security (TLS) (static library)"} -> {"from": "package", "package": "openssl", "version": "3.5.10-r0"}
linux static:waybill-fixture-static-tls-stripped: differs in owner (allowed)
    owner: {"from": "package", "package": "openssl", "version": "openssl-libs-static: Toolkit for Transport Layer Security (TLS) (static library)"} -> {"from": "package", "package": "openssl", "version": "3.5.10-r0"}
linux static:waybill-fixture-static-zlib: differs in owner (allowed)
    owner: {"from": "package", "package": "zlib", "version": "zlib-static: A compression/decompression Library (static library)"} -> {"from": "package", "package": "zlib", "version": "1.4-r0"}
linux static:waybill-fixture-static-zlib-stripped: differs in owner (allowed)
    owner: {"from": "package", "package": "zlib", "version": "zlib-static: A compression/decompression Library (static library)"} -> {"from": "package", "package": "zlib", "version": "1.4-r0"}
files that differ and are not allowed, or are missing: 0
