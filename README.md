# Energy-Optimized Industrial Real-Time Location System

[Project guide](Project-guide.md) · [Capacity study](prototype/v2/firmware/UWB-Anchor-R4/analysis/Results.md) · [Qualification plan](prototype/v2/docs/Qualification.md)

The system uses ultra-wideband (UWB) radio to locate personnel and mobile equipment inside factories and warehouses. Battery-powered tags send frequent signals during movement and conserve energy at rest.

![A forklift and a worker carry tags. Three fixed anchors receive the same UWB signal from the forklift.](shared/figures/indoor-positioning.svg)

## Operating principle

Personnel wear a small **tag** or attach it to equipment. Each tag sends a radio signal to fixed receivers called **anchors**.

Each anchor records when the signal arrives. The system compares these times and uses the known anchor positions to estimate the location of the tag.

### Energy management

The tag continues to send frequent signals during brief stops. If it remains stationary, it sends fewer signals to extend the time between charges. The tag resumes frequent transmissions when it detects movement.

![Signals remain frequent during a brief stop. They become less frequent at rest and return to the original rate when movement resumes.](shared/figures/tag-activity.svg)

## Design targets

The following targets apply to Version 2. Each requires field verification.

| Measure | Target | Operating conditions |
| --- | ---: | --- |
| Battery life | **12 months** | One charge with periods of movement and rest |
| Facility capacity | **5,000 tags** | Registered tags across all work areas |
| Zone capacity | **1,000 tags** | Tags within range of the same group of anchors |

The capacity study simulates a facility with up to 1,000 of its 5,000 tags in one zone. Site tests must confirm location accuracy and the time between updates as activity increases.

## Prototype status

**[Version 1 · Bench prototype](prototype/v1/README.md)**  
The test setup uses two tags and three anchors to evaluate movement detection, signal timing and position estimates.

**[Version 2 · Custom prototype](prototype/v2/README.md)**  
The second prototype pairs a compact wearable tag with anchors designed to measure signal direction. Integration and calibration are pending.

The operator application is planned. Deployment requires successful integration and field tests.
