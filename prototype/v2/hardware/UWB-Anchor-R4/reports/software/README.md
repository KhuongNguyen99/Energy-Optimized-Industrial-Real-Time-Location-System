# R4 software carryover verification

The `app`, `analysis`, `firmware`, `host`, `inputs`, and `radio` trees were copied from UWB-Anchor-R3. The R4 README headings and local commands identify R4. The visible Kconfig menu title identifies R4. All `r3_` source symbols, `R3_` configuration keys and `R3RX` packet signature remain the compatibility contract. Firmware logic, GPIO assignments, receive timing and the proposed load schedule are unchanged. SHA-256 comparison of 49 R3 source-tree files found differences only in five READMEs, the app object-check script comment, the Kconfig menu label, and `analysis/Results.md` newline normalization after regeneration. No C or Python source changed.

`reports/software/local-checks.log` records a passing offline suite: optimized and sanitized receive-core tests; six host fixture tests; sanitized radio mock tests; all eleven capacity unit tests; capacity model and slot-plan generation with a 117.755 us worst residual; and six Xtensa cross-compiled objects plus a relocatable link. The earlier missing-root-README error was resolved after that document was added.

`reports/native-tests.log` is the direct combined stdout and stderr of `bash host/test_all.sh`. It passed all portable C, Python, radio mock and capacity checks, including the authorized local `127.0.0.1` UDP fixture. That fixture captured 808 valid datagrams and 20,208 records byte for byte and rejected one invalid datagram. This is synthetic loopback, not physical Ethernet or radio evidence. No external network, RF hardware or flashing was used.

A complete ESP-IDF build still requires the licensed QM33120W driver component and its platform support. The relocatable object link does not establish a flashable image. The two-layer R4 carrier requires renewed electrical and RF qualification; these software checks do not verify it. WSL emitted an existing swap-disk access warning on one startup, but the suite completed with exit code zero.

From the R4 project root, rerun with `bash reports/software/run-local-checks.sh` for offline checks or `bash host/test_all.sh` for the suite including local UDP loopback. The script and commands use project-relative paths.
