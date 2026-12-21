# Energy-Optimized Industrial Real-Time Location System

This project helps people find equipment and coworkers inside a factory or warehouse.
The system updates the location more often during movement. It saves battery power when movement stops.

## How the system finds a tool cart

A worker moves a tool cart from the entrance to the loading bay.
A small device on the cart, called a **tag**, sends a radio signal.

An **anchor** is a receiver at a known location in the building.
Several anchors receive the same signal. Each anchor tells a computer when the signal arrived.

```mermaid
flowchart LR
    tag(["Tag on cart"]) --> door["Anchor at entrance"]
    tag --> aisle["Anchor in aisle"]
    tag --> bay["Anchor at loading bay"]
    door --> computer["Computer"]
    aisle --> computer
    bay --> computer
    computer --> location(["Estimated cart location"])

    style tag fill:#C2E5FF,stroke:#3DADFF,color:#102A43
    style location fill:#CDF4D3,stroke:#66D575,color:#123728
```

The computer compares the arrival times. It uses these times and the anchor locations to estimate where the cart is.
The same method applies when a person wears a tag.

## How the tag saves battery power

The tag sends signals frequently when it detects movement.
When the cart stops, the tag waits a short time. It then sends signals less frequently.

```mermaid
flowchart LR
    motion{"Cart in motion?"} -->|"Yes"| frequent["More frequent signals"]
    motion -->|"No, after a delay"| infrequent["Less frequent signals"]
    frequent --> updates(["More location updates"])
    infrequent --> savings(["Less energy use"])

    style motion fill:#C2E5FF,stroke:#3DADFF,color:#102A43
    style savings fill:#CDF4D3,stroke:#66D575,color:#123728
```

The system can still locate the cart while it is at rest.
When the tag detects movement again, it sends signals more frequently.

## Project status

| Prototype | Purpose | Status |
| --- | --- | --- |
| [Version 1](prototype/v1/README.md) | Test movement detection and location estimates. | The test setup has two tags and three anchors. |
| [Version 2](prototype/v2/README.md) | Make the tag smaller and track more tags in the same area. | The designs are ready for review. |

### Goals for version 2

| What to measure | Goal |
| --- | --- |
| Battery life per tag | **One year** on one charge |
| Number of tags in one facility | **5,000** |
| Number of tags together in one area | **1,000** of the 5,000 tags |

Tests in a facility must confirm these goals. Development of the user application has not started.

The [project guide](Project-guide.md) lists the files and documents for each prototype.
