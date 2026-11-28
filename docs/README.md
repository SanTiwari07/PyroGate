# PyroGate documentation

PyroGate is a local educational inspection and routing prototype. Start with the [application guide](../README.md), then consult the [verified implementation checkpoint](../planning/PROTOTYPE_STATUS.md).

## Find a topic

| Topic | Guide and evidence |
| --- | --- |
| Branding and screenshots | [Editable banner](brand/README.md), [capture provenance](screenshots/README.md) |
| Installation and operation | [Quick start and inspection workflow](../README.md#run-locally-on-windows), [configuration](../.env.example) |
| Architecture and API | [Architecture](../planning/ARCHITECTURE.md), [API contract](../planning/API_SPECIFICATION.md), [database](../planning/DATABASE.md) |
| Safety decisions | [Safety contract](../planning/SAFETY_AND_SECURITY.md), [architecture decisions](../planning/DECISION_LOG.md) |
| Hardware and firmware | [Canonical ESP32 project](../wokwi/PyroGate/README.md), [firmware contract](../planning/FIRMWARE.md) |
| Connected simulation evidence | [Connected verification](../wokwi/PyroGate/evidence/connected-verification.md), [guided workflow](../wokwi/PyroGate/evidence/v05-guided-verification.md) |
| AI research | [ML guide](../ml/README.md), [experiment results](../ml/EXPERIMENT_RESULTS.md), [independent evaluation](../ml/INDEPENDENT_EVALUATION.md) |
| Data and distribution rights | [Focused data profile](../ml/FOCUSED_DATA_PROFILE.md), [seven-class readiness](../ml/SEVEN_CLASS_DATA_READINESS.md), [acquisition record](../ml/DATA_ACQUISITION.md) |
| Testing and reproducibility | [Testing plan](../planning/TESTING.md), [simulation tests](../planning/SIMULATION_TESTING.md), [actual results](../planning/PROTOTYPE_STATUS.md) |
| Roadmap and history | [Planning index](../planning/README.md), [roadmap](../planning/ROADMAP.md), [change history](../planning/CHANGELOG.md) |

## Read evidence correctly

The focused demonstration covers cylindrical cells, pouch batteries and metal cans. The installed experimental detector remains a seven-class YOLOX-Nano model; there is no qualified three-class replacement. Genuine uploaded images can quarantine or hold, never authorize recycling.

Diagnostic scenarios supply labeled test results. The Virtual Hardware Lab is a local behavioral simulation. Connected Wokwi runs ESP32 firmware in a simulator. Neither is physical telemetry. Physical hardware remains proposed and requires separate verification with inert demonstration objects.

Reported metrics describe their recorded experiment, not deployment qualification. Preserve failed evaluations, unresolved dataset rights and historical compliance records when updating documentation. Use the planning index's source hierarchy to resolve contract conflicts, and the checkpoint to distinguish implementation from intent.
