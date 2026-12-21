# 1,000 wearable UWB tags

[Open the QM33110W and QM33120W comparison](comparison/QM331xx-1000-tags.html) in a web browser. The calculator works offline. The linked manufacturer references require internet access.

**Selection is open.** The current work compares two possible radios for a distributed facility with crowded areas. No new tag or anchor PCB has been released. The existing DWM3001CDK firmware was reviewed without changing or flashing it. The radio, charging and routing folders contain preliminary research and candidate files from before the selection pause. They are not an approved design or bill of materials.

## How to use the comparison

1. Set the active hours for a busy tag and the days per year it is used. The 8-hour, 260-day example is an assumption. Use the continuous preset if tags can remain in the fast state all year.
2. Replace the 15 µA baseline and 100 µC incremental charge per report with whole-tag measurements when available. Set the moving interval to the battery limit to try the fastest rate rounded up to a tenth of a second.
3. Set the number of tags audible at one busy receiver and the fraction moving simultaneously. These inputs describe an instant during a busy period. They are separate from annual motion time. The 5% overlap screen is an illustration. Only an on-site trial can establish a useful update rate.
4. Test timing alone and timing with angle measurements on the same routes, with people wearing the tags. Compare actual fix gaps and wrong-zone assignments. Recheck charge and frame duration for the chosen packet format.

## Evidence

- [Independent year model](power/README.md) and [calculated scenarios](power/candidate_results.csv)
- [Timing model versus simulation](comparison/timing-checks.csv) and [reproducible browser and arithmetic checks](comparison/verify.py). Run `python comparison/verify.py` here with NumPy, Playwright and Chrome. Tests use synthetic arrivals and do not exercise actual RF hardware.
- [Current local protocol and board roles](../../../v1/firmware/tdoa/README.md)
