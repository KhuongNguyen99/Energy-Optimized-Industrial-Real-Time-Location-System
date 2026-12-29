# Energy-Optimized Industrial Real-Time Location System

[Features](#key-features) · [Applications](#industrial-applications) · [Targets](#design-targets) · [Documentation](#engineering-documentation)

This system uses ultra-wideband (UWB) radio to locate personnel and mobile equipment inside factories and warehouses. Tags send frequent signals during movement and use less battery power at rest.

[Open the live monitor](https://khuongnguyen99.github.io/Energy-Optimized-Industrial-Real-Time-Location-System/) · [Set up the receiver and viewer access](prototype/v1/software/cloud/README.md)

![A worker and a forklift carry tags. Three fixed anchors receive the same radio signal from the forklift.](shared/figures/indoor-positioning.svg)

## Key features

The **Version 1** prototype detects movement and estimates tag positions on the test bench. The **Version 2** design adds the following features. Integration and testing are pending.

| Feature | Intended benefit |
| --- | --- |
| **Wearable tag** | A compact badge or clip keeps the tag with the worker throughout a shift. |
| **Wireless charging** | Crews can recharge tags on a pad without connecting a cable to each tag. |
| **Battery monitoring** | Crews can use battery voltage readings to plan charging between shifts. |
| **Contactless setup** | A phone with near-field communication (NFC) lets technicians set up each tag. |
| **Bluetooth updates** | Technicians can install updates without opening the tag enclosure. |
| **Direction sensing** | Fixed receivers can measure the direction of a signal to help locate a tag. |
| **Network connection** | One network cable supplies power and carries data for each fixed receiver. |

## Industrial applications

The operator application is in the planning stage. These examples show how teams could use location data.

- **Equipment dispatch** — A dispatcher finds the forklift nearest a loading bay before assigning a pickup.
- **Personnel coordination** — A supervisor checks which maintenance team is closest to a stopped production line.
- **Material flow** — A production planner compares how long tagged carts wait at each station to identify delays.
- **Restricted areas** — A site manager reviews when personnel enter and leave a designated work area.
- **Emergency drills** — A coordinator compares tag locations with the roll call at the assembly point.

The prototype is for evaluation only. It has not been qualified for safety functions.

## Energy management

The tag sends frequent signals during brief stops. If the tag remains stationary, it sends fewer signals to extend the time between charges. It resumes frequent transmissions when it detects movement.

![Signals remain frequent during a brief stop. They become less frequent at rest and return to the original rate when movement resumes.](shared/figures/tag-activity.svg)

## System operation

1. A **tag** on a person or a vehicle sends a short radio signal.
2. Fixed receivers called **anchors** record when the signal arrives.
3. The system compares the arrival times and uses the known anchor locations to estimate the position of the tag.

## Design targets

Site tests must confirm these Version 2 targets.

| Measure | Target | Operating conditions |
| --- | ---: | --- |
| Battery life | **12 months** | One charge with periods of movement and rest |
| Facility capacity | **5,000 tags** | Registered tags across all work areas |
| Zone capacity | **1,000 tags** | Tags within range of the same group of anchors |

The [Anchor V2 study](prototype/v2/firmware/UWB-Anchor-V2/analysis/Results.md) compares a busy zone with 1,000 tags to a case where receivers can hear all 5,000 tags. The field evaluation will measure location accuracy and the time between updates as activity increases.

## Development roadmap

- **[Version 1 · Bench prototype](prototype/v1/README.md)** — The test setup has two tags and four anchors. [Open the tracker guide](prototype/v1/software/README.md).
- **[Version 2 · Custom prototype](prototype/v2/README.md)** — The next steps are assembly, integration and calibration.
- **Field evaluation** — The [qualification plan](prototype/v2/docs/Qualification.md) covers battery life, radio coverage and performance in busy work areas.

## Engineering documentation

[Project guide](Project-guide.md) · [Assembly guide](prototype/v1/docs/Build.md) · [Procurement](prototype/v2/docs/Procurement.md)
