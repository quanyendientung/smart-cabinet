# Volume 1

# System Architecture Design

---

# Chapter 1. Architecture Overview

## 1.1 Purpose

This document defines the overall architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It establishes the structural organization of the system, allocates responsibilities among major subsystems, and defines the architectural principles governing development and integration.

This architecture serves as the authoritative reference for all subsequent discipline-specific designs, including mechanical, electrical, embedded, software, artificial intelligence, communication, and system integration.

---

# 1.2 Architectural Objectives

The system architecture is designed to achieve the following objectives:

- Modular subsystem decomposition.
- Clear separation between business logic and hardware control.
- Deterministic real-time control for cabinet operations.
- High maintainability and extensibility.
- Fault isolation between subsystems.
- Offline operational capability.
- Secure integration with hospital information systems.
- Support for future functional expansion without major architectural redesign.

---

# 1.3 Architectural Principles

The following principles govern the architecture.

## AP-001 Layered Architecture

The system shall be partitioned into logical layers with clearly defined responsibilities.

---

## AP-002 Separation of Concerns

Each subsystem shall implement a single primary responsibility.

Business rules, hardware control, user interfaces, and artificial intelligence shall remain independent.

---

## AP-003 Interface-Based Design

Subsystem interactions shall occur exclusively through documented interfaces.

Direct dependency on internal subsystem implementations is prohibited.

---

## AP-004 Modularity

Subsystems shall be independently maintainable, replaceable, and testable.

---

## AP-005 Fault Containment

Failures shall be isolated whenever technically feasible.

A failure in one subsystem shall not unnecessarily propagate to unrelated subsystems.

---

## AP-006 Technology Independence

Business architecture shall remain independent from specific hardware platforms, programming languages, databases, and communication protocols.

---

# 1.4 Architectural Drivers

The following engineering drivers significantly influence the architecture.

| Driver               | Impact                                   |
| -------------------- | ---------------------------------------- |
| High Availability    | Offline operation, local database        |
| Safety               | Deterministic embedded control           |
| Security             | Authentication, RBAC, audit logging      |
| Maintainability      | Modular subsystem design                 |
| Scalability          | Modular drawers and devices              |
| Performance          | Local processing and distributed control |
| Hospital Integration | HL7/FHIR interoperability                |

---

# 1.5 System Context

The cabinet operates as an intermediate node between hospital enterprise systems and local hardware devices.

```
+------------------------------------------------------+|                  Hospital Information Systems         ||  HIS | EMR | Pharmacy | Identity | Monitoring         |+--------------------------▲---------------------------+                           │                     Ethernet / REST / HL7 / FHIR                           │+------------------------------------------------------+|              Intelligent Medication Cabinet          ||                                                      ||  User Interface                                      ||  Cabinet Controller                                  ||  Local Database                                      ||  AI Services                                         ||  Device Management                                   ||                                                      |+--------------------------▼---------------------------+                           │                     CAN / UART / USB                           │+------------------------------------------------------+|             Embedded Control Layer                   ||  STM32 Master + Drawer Controllers                   |+--------------------------▼---------------------------+                           │+------------------------------------------------------+| Physical Devices                                     || Drawers | Locks | LEDs | Sensors | Cameras | UPS     |+------------------------------------------------------+
```

---

# 1.6 Layered Architecture

The system shall be organized into five architectural layers.

| Layer                  | Responsibility                             |
| ---------------------- | ------------------------------------------ |
| Enterprise Layer       | Hospital systems and external services     |
| Application Layer      | Business logic and workflow management     |
| Device Service Layer   | Hardware abstraction and device management |
| Embedded Control Layer | Real-time deterministic control            |
| Physical Layer         | Sensors, actuators, mechanical assemblies  |

Each layer communicates only with adjacent layers through defined interfaces.

---

# 1.7 High-Level Subsystems

The architecture comprises the following major subsystems.

| Subsystem              | Primary Responsibility                 |
| ---------------------- | -------------------------------------- |
| User Interface         | Human interaction                      |
| Authentication Service | User verification                      |
| Medication Service     | Dispensing workflow                    |
| Inventory Service      | Stock management                       |
| Device Manager         | Hardware coordination                  |
| AI Service             | Face recognition and vision processing |
| Integration Service    | HIS communication                      |
| Audit Service          | Traceability and compliance            |
| Embedded Controller    | Real-time hardware control             |
| Physical Cabinet       | Medication storage and dispensing      |

---

# 1.8 Architectural Boundaries

The system is divided into three implementation domains.

### Enterprise Domain

- HIS
- EMR
- Pharmacy System
- Authentication Provider

### Cabinet Domain

- Industrial PC
- Local Database
- Application Services
- AI Processing
- Device Management

### Embedded Domain

- STM32 Master
- Drawer Controllers
- Hardware Drivers
- Sensors
- Actuators

No domain shall directly bypass another without a defined interface.

---

# 1.9 Quality Attributes

The architecture shall prioritize the following quality attributes.

| Attribute       | Design Goal                             |
| --------------- | --------------------------------------- |
| Availability    | Continuous cabinet operation            |
| Reliability     | Deterministic hardware control          |
| Security        | Strong authentication and authorization |
| Maintainability | Modular replacement and updates         |
| Scalability     | Support additional drawers and devices  |
| Performance     | Low-latency dispensing workflow         |
| Testability     | Independent subsystem verification      |

---

# 1.10 Architectural Decisions (ADRs)

The following architectural decisions have been made at this stage.

| ADR ID  | Decision                                                 | Rationale                                         |
| ------- | -------------------------------------------------------- | ------------------------------------------------- |
| ADR-001 | Two-level computing architecture (Industrial PC + STM32) | Separates business logic from real-time control.  |
| ADR-002 | Local database within cabinet                            | Enables offline operation during network outages. |
| ADR-003 | Hardware abstraction layer                               | Reduces coupling between software and devices.    |
| ADR-004 | Layered architecture                                     | Improves maintainability and scalability.         |
| ADR-005 | Modular drawer controllers                               | Simplifies expansion and fault isolation.         |

Future ADRs should be documented rather than silently changing the architecture.

---

# Chapter Summary

This chapter defines the foundational architecture of the I-AMDC, including architectural objectives, guiding principles, subsystem decomposition, implementation domains, quality attributes, and initial architectural decisions. These elements provide the reference framework for all subsequent architecture chapters and detailed subsystem designs.



# Chapter 2. Architectural Views (4+1 View Model)

---

# 2.1 Purpose

This chapter presents the architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC) using the **4+1 Architectural View Model**. Each view addresses the concerns of different stakeholders while collectively describing the complete system architecture.

The architecture is described through the following views:

- Use Case View
- Logical View
- Process View
- Development View
- Physical (Deployment) View

---

# 2.2 Use Case View

The Use Case View defines the primary interactions between external actors and the system.

## Primary Actors

| Actor               | Responsibility                |
| ------------------- | ----------------------------- |
| Nurse               | Dispense medication           |
| Pharmacist          | Restock medication            |
| Physician           | Issue medication orders       |
| Biomedical Engineer | Hardware maintenance          |
| IT Administrator    | System administration         |
| HIS                 | External information exchange |

---

## Primary System Use Cases

```
                     I-AMDC Authenticate User        │        ├── Dispense Medication        ├── Restock Medication        ├── View Inventory        ├── Review Audit Logs        ├── Run Diagnostics        ├── Update Firmware        └── Synchronize HIS
```

The Use Case View defines functional expectations and serves as the basis for validation.

---

# 2.3 Logical View

The Logical View describes how responsibilities are partitioned into software and system components.

```
                   User Interface                          │        ┌─────────────────┼─────────────────┐        │                 │                 │ Authentication     Medication      Inventory        │                 │                 │        ├─────────────────┼─────────────────┤        │                 │                 │ Device Manager      Audit Service    AI Service        │        ▼ Hardware Abstraction Layer        │        ▼ Embedded Controller
```

Each logical subsystem encapsulates a distinct business responsibility.

---

## Logical Subsystems

| Subsystem            | Responsibility            |
| -------------------- | ------------------------- |
| Presentation         | User interaction          |
| Authentication       | Identity verification     |
| Medication           | Dispensing workflow       |
| Inventory            | Stock management          |
| Device Manager       | Hardware coordination     |
| AI Service           | Face recognition & vision |
| Audit Service        | Logging                   |
| Integration          | Hospital communication    |
| Hardware Abstraction | Device abstraction        |

---

# 2.4 Process View

The Process View focuses on runtime execution.

The architecture separates execution into independent concurrent processes.

```
 Industrial PC ├── UI Process ├── Authentication Service ├── Inventory Service ├── Medication Service ├── Device Manager ├── AI Inference Engine ├── Database Service ├── Audit Service └── Integration Service
```

Embedded side

```
STM32├── Sensor Task├── Drawer Task├── Lock Task├── CAN Task├── LED Task├── Safety Task└── Watchdog Task
```

These processes communicate asynchronously whenever possible.

---

## Runtime Characteristics

The runtime architecture shall support:

- concurrent task execution
- asynchronous messaging
- event-driven processing
- deterministic embedded scheduling
- process isolation

---

# 2.5 Development View

The Development View organizes implementation into engineering modules.

```
Source Repository├── cabinet-ui├── cabinet-backend├── authentication-service├── inventory-service├── medication-service├── audit-service├── integration-service├── ai-service├── device-service├── firmware├── hardware└── documentation
```

Each repository shall have independent version control and CI/CD pipelines.

---

## Development Ownership

| Team       | Primary Responsibility    |
| ---------- | ------------------------- |
| Backend    | Business services         |
| Embedded   | STM32 firmware            |
| AI         | Vision algorithms         |
| Mechanical | Cabinet hardware          |
| Electrical | Electrical system         |
| QA         | Verification & Validation |

---

# 2.6 Physical (Deployment) View

The Physical View describes hardware deployment.

```
                  Hospital Network                         │                  Ethernet Switch                         │                Industrial PC                Ubuntu / Windows                         │      ┌──────────────────┼──────────────────┐      │                  │                  │   Camera          Barcode Scanner      RFID Reader                         │                    CAN Bus                         │                  STM32 Master                         │      ┌──────────────────┼──────────────────┐      │                  │                  │ Drawer MCU         Drawer MCU        Drawer MCU      │                  │                  │ Locks             Sensors            LEDs
```

                  Hospital Network
                         │
                  Ethernet Switch
                         │
                Industrial PC
                Ubuntu / Windows
                         │
      ┌──────────────────┼──────────────────┐
      │                  │                  │

   Camera          Barcode Scanner      RFID Reader
                         │
                    CAN Bus
                         │
                  STM32 Master
                         │
      ┌──────────────────┼──────────────────┐
      │                  │                  │
 Drawer MCU         Drawer MCU        Drawer MCU
      │                  │                  │
 Locks             Sensors            LEDs

---

## Deployment Responsibilities

| Node            | Responsibilities               |
| --------------- | ------------------------------ |
| Hospital Server | Orders, users, synchronization |
| Industrial PC   | Business logic, AI, database   |
| STM32 Master    | Cabinet coordination           |
| Drawer MCU      | Local drawer control           |
| Sensors         | State acquisition              |
| Actuators       | Physical dispensing            |

---

# 2.7 View Consistency

The architectural views shall remain mutually consistent.

| View        | Answers                       |
| ----------- | ----------------------------- |
| Use Case    | What the users need           |
| Logical     | What the software consists of |
| Process     | How the software executes     |
| Development | How engineers build it        |
| Physical    | Where it runs                 |

Each architectural decision shall be reflected consistently across all five views.

---

# 2.8 Architectural Traceability

```
Use Case      │      ▼Logical Component      │      ▼Runtime Process      │      ▼Deployment Node      │      ▼Verification Test
```

Use Case
      │
      ▼
Logical Component
      │
      ▼
Runtime Process
      │
      ▼
Deployment Node
      │
      ▼
Verification Test

This mapping ensures that functional requirements are traceable from stakeholder interactions through implementation and deployment.

---

# 2.9 Chapter Summary

This chapter presents the architecture of the I-AMDC using the 4+1 View Model. By separating stakeholder concerns into Use Case, Logical, Process, Development, and Physical views, the architecture becomes easier to analyze, implement, test, and evolve while maintaining consistency across disciplines.



# Chapter 3. System Context Diagram & Context Analysis

---

# 3.1 Purpose

This chapter defines the operational context of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It identifies external actors, systems, devices, and communication boundaries that interact with the cabinet throughout its lifecycle.

The objective is to establish clear system boundaries and interface ownership before detailed subsystem design.

---

# 3.2 System Boundary

The I-AMDC is treated as a single System of Interest (SoI).

Everything inside the system boundary is designed, implemented, and maintained as part of the project.

Everything outside the boundary is considered an external system or actor.

```
                 +--------------------------------------+                 |                                      |                 |   Intelligent Medication Cabinet     |                 |                                      |                 +--------------------------------------+
```

---

# 3.3 External Environment

The cabinet interacts with the following external entities.

| External Entity                   | Category          |
| --------------------------------- | ----------------- |
| Nurse                             | Human Actor       |
| Pharmacist                        | Human Actor       |
| Physician                         | Human Actor       |
| Biomedical Engineer               | Human Actor       |
| Hospital IT Administrator         | Human Actor       |
| Hospital Information System (HIS) | Enterprise System |
| Electronic Medical Record (EMR)   | Enterprise System |
| Pharmacy Information System       | Enterprise System |
| Identity Provider                 | Enterprise System |
| Hospital Ethernet Network         | Infrastructure    |
| AC Power Supply                   | Infrastructure    |

---

# 3.4 Level-0 Context Diagram

```
                     +----------------------+                     |      Physician       |                     +----------+-----------+                                |                                | Medication Orders                                |+-------------+                 || Pharmacist  |                 |+------+------+                 |       |                        |       | Inventory              |       |                        |       ▼                        ▼        +------------------------------------------+        |                                          |        |     Intelligent Medication Cabinet       |        |                                          |        +------------------------------------------+       ▲                        ▲       |                        |       | Dispensing             | Authentication       |                        |+------+------+          +-------+-------+|   Nurse    |          | Identity Server|+-------------+          +---------------+             ▲             |             |     +-------+--------+     | Hospital HIS   |     +----------------+
```

                     +----------------------+
                     |      Physician       |
                     +----------+-----------+
                                |
                                | Medication Orders
                                |

+-------------+                 |
| Pharmacist  |                 |
+------+------+                 |
       |                        |
       | Inventory              |
       |                        |
       ▼                        ▼

        +------------------------------------------+
        |                                          |
        |     Intelligent Medication Cabinet       |
        |                                          |
        +------------------------------------------+
    
       ▲                        ▲
       |                        |
       | Dispensing             | Authentication
       |                        |

+------+------+          +-------+-------+
|   Nurse    |          | Identity Server|
+-------------+          +---------------+

             ▲
             |
             |
     +-------+--------+
     | Hospital HIS   |
     +----------------+

---

# 3.5 Internal Context

Internally, the cabinet consists of multiple cooperating subsystems.

```
User↓User Interface↓Business Services↓Device Services↓Embedded Controller↓Physical Devices
```

The external environment shall never directly access embedded hardware.

User

↓

User Interface

↓

Business Services

↓

Device Services

↓

Embedded Controller

↓

Physical Devices

---

# 3.6 Enterprise Context

Within the hospital ecosystem, the cabinet acts as an intelligent edge device.

```
Hospital Enterprise│├── HIS├── EMR├── Pharmacy├── Identity├── Monitoring│└──── Intelligent Cabinet
```

The cabinet consumes enterprise data but remains capable of autonomous operation during temporary communication failures.

User

↓

User Interface

↓

Business Services

↓

Device Services

↓

Embedded Controller

↓

Physical Devices

---

# 3.7 Human Interaction Context

### Nurse

Responsibilities:

- Authenticate
- Select patient
- Retrieve medication
- Confirm dispensing

---

### Pharmacist

Responsibilities:

- Restock inventory
- Verify medications
- Update stock

---

### Biomedical Engineer

Responsibilities:

- Diagnostics
- Calibration
- Firmware updates
- Hardware replacement

---

### IT Administrator

Responsibilities:

- User management
- System configuration
- Backup
- Security

---

# 3.8 Physical Context

The cabinet consists of interconnected physical components.

```
Industrial PC↓CAN Bus↓STM32 Master↓Drawer Controller↓Drawer Hardware
```

Industrial PC

↓

CAN Bus

↓

STM32 Master

↓

Drawer Controller

↓

Drawer Hardware

Each physical subsystem has clearly defined electrical and communication interfaces.

---

# 3.9 Information Context

The cabinet exchanges several categories of information.

| Information Type   | Direction                 |
| ------------------ | ------------------------- |
| Medication Orders  | HIS → Cabinet             |
| Dispensing Records | Cabinet → HIS             |
| Inventory Updates  | Cabinet ↔ HIS             |
| User Credentials   | Identity Server → Cabinet |
| Audit Logs         | Cabinet → Hospital        |
| Device Status      | Cabinet → Monitoring      |

Each information flow shall have a documented owner, format, and interface specification.

---

# 3.10 Trust Boundaries

The architecture contains multiple trust zones.

```
Hospital Network──────────── Trust Boundary ────────────Industrial PC──────────── Trust Boundary ────────────Embedded Controller──────────── Trust Boundary ────────────Physical Devices
```

Each trust boundary shall enforce appropriate authentication and authorization mechanisms.

Hospital Network
──────────── Trust Boundary ────────────

Industrial PC

──────────── Trust Boundary ────────────

Embedded Controller

──────────── Trust Boundary ────────────

Physical Devices

---

# 3.11 Failure Boundaries

Failures shall be contained within subsystem boundaries whenever possible.

Examples:

| Failure               | Impact                                        |
| --------------------- | --------------------------------------------- |
| Camera Failure        | Authentication fallback to RFID               |
| Network Failure       | Offline Mode                                  |
| Drawer Failure        | Isolate affected drawer                       |
| Sensor Failure        | Disable associated function                   |
| Industrial PC Restart | Embedded controller maintains hardware safety |
| Drawer MCU Failure    | Other drawers continue operating              |

Subsystem isolation minimizes service disruption.

---

# 3.12 Context Constraints

The following contextual constraints apply:

- Hospital systems are externally managed.
- The cabinet shall not modify HIS business rules.
- Physical access is restricted to authorized personnel.
- Enterprise network availability is not guaranteed.
- The cabinet shall tolerate intermittent network outages.
- Maintenance activities shall not compromise medication security.

---

# 3.13 Context Assumptions

The architecture assumes:

- Valid medication orders are provided by the HIS.
- Hospital users are provisioned by the identity management system.
- Ethernet connectivity is available during normal operation.
- Preventive maintenance is performed according to schedule.
- Power interruptions are mitigated by the UPS.

These assumptions shall be reviewed during deployment planning.

---

# 3.14 Chapter Summary

This chapter establishes the operational context of the I-AMDC by defining its system boundary, external actors, enterprise integration points, physical environment, information exchanges, trust boundaries, and failure boundaries. These contextual relationships provide the foundation for defining subsystem interfaces, communication architecture, and security architecture in subsequent chapters.



# Chapter 4. Layered Architecture & Dependency Rules

---

# 4.1 Purpose

This chapter defines the layered architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the architectural layers, assigns responsibilities to each layer, and establishes dependency rules governing interactions between layers.

The layered architecture aims to improve modularity, maintainability, testability, scalability, and fault isolation throughout the system lifecycle.

---

# 4.2 Layered Architecture Overview

The I-AMDC architecture is organized into six hierarchical layers.

```
┌────────────────────────────────────────────┐│ Layer 6 : Enterprise Layer                 ││ HIS • EMR • Pharmacy • Identity Provider   │└────────────────────────────────────────────┘                    ▲                    │┌────────────────────────────────────────────┐│ Layer 5 : Application Layer                ││ Business Logic & Workflow                  │└────────────────────────────────────────────┘                    ▲                    │┌────────────────────────────────────────────┐│ Layer 4 : Domain Layer                     ││ Inventory • Medication • Authentication    │└────────────────────────────────────────────┘                    ▲                    │┌────────────────────────────────────────────┐│ Layer 3 : Infrastructure Layer             ││ Database • Messaging • Device Drivers      │└────────────────────────────────────────────┘                    ▲                    │┌────────────────────────────────────────────┐│ Layer 2 : Embedded Control Layer           ││ STM32 • FreeRTOS • CAN                     │└────────────────────────────────────────────┘                    ▲                    │┌────────────────────────────────────────────┐│ Layer 1 : Physical Layer                   ││ Drawers • Sensors • Locks • UPS            │└────────────────────────────────────────────┘
```

┌────────────────────────────────────────────┐
│ Layer 6 : Enterprise Layer                 │
│ HIS • EMR • Pharmacy • Identity Provider   │
└────────────────────────────────────────────┘
                    ▲
                    │
┌────────────────────────────────────────────┐
│ Layer 5 : Application Layer                │
│ Business Logic & Workflow                  │
└────────────────────────────────────────────┘
                    ▲
                    │
┌────────────────────────────────────────────┐
│ Layer 4 : Domain Layer                     │
│ Inventory • Medication • Authentication    │
└────────────────────────────────────────────┘
                    ▲
                    │
┌────────────────────────────────────────────┐
│ Layer 3 : Infrastructure Layer             │
│ Database • Messaging • Device Drivers      │
└────────────────────────────────────────────┘
                    ▲
                    │
┌────────────────────────────────────────────┐
│ Layer 2 : Embedded Control Layer           │
│ STM32 • FreeRTOS • CAN                     │
└────────────────────────────────────────────┘
                    ▲
                    │
┌────────────────────────────────────────────┐
│ Layer 1 : Physical Layer                   │
│ Drawers • Sensors • Locks • UPS            │
└────────────────────────────────────────────┘

---

# 4.3 Layer Responsibilities

## Layer 6 – Enterprise Layer

Purpose:

Provide enterprise-level hospital services.

Responsibilities:

- Hospital Information System (HIS)
- Electronic Medical Record (EMR)
- Pharmacy Information System
- Identity Provider
- Central Monitoring
- Hospital Database

The cabinet consumes services from this layer but does not implement enterprise business rules.

---

## Layer 5 – Application Layer

Purpose:

Coordinate system workflows.

Responsibilities:

- Medication Dispensing Workflow
- Restocking Workflow
- Authentication Workflow
- Audit Workflow
- Synchronization Workflow
- Maintenance Workflow

This layer orchestrates business processes without directly interacting with hardware.

---

## Layer 4 – Domain Layer

Purpose:

Implement core business logic.

Primary services:

- Authentication Service
- Inventory Service
- Medication Service
- Device Manager
- AI Service
- Audit Service
- Integration Service

The Domain Layer contains business rules and remains independent of infrastructure details.

---

## Layer 3 – Infrastructure Layer

Purpose:

Provide technical capabilities required by the domain.

Responsibilities:

- Database Access
- REST Client
- Message Queue
- File Storage
- Hardware Abstraction Layer (HAL)
- Logging Framework
- Configuration Management

This layer encapsulates technology-specific implementations.

---

## Layer 2 – Embedded Control Layer

Purpose:

Execute deterministic real-time control.

Responsibilities:

- Drawer Controller
- Lock Controller
- Sensor Manager
- LED Manager
- CAN Communication
- Safety Monitor
- Watchdog

This layer controls physical devices and enforces timing constraints.

---

## Layer 1 – Physical Layer

Purpose:

Represent physical hardware components.

Components include:

- Cabinet Frame
- Drawers
- Solenoid Locks
- Load Cells
- IR Sensors
- LEDs
- Cameras
- Barcode Scanner
- RFID Reader
- UPS

---

# 4.4 Dependency Rules

The architecture enforces strict dependency rules.

## DR-001

Higher layers may depend only on the immediately lower layer.

Example:

```
Application↓Domain↓Infrastructure↓Embedded↓Physical
```

Application

↓

Domain

↓

Infrastructure

↓

Embedded

↓

Physical

Skipping layers is prohibited.

---

## DR-002

Lower layers shall never depend on higher layers.

Example:

Embedded firmware shall not reference business services.

---

## DR-003

Business logic shall never directly access hardware devices.

Correct flow:

```
Medication Service↓Hardware Abstraction↓Embedded Controller↓Drawer
```

Medication Service

↓

Hardware Abstraction

↓

Embedded Controller

↓

Drawer

Incorrect flow:

```
Medication Service↓Drawer Controller
```

Medication Service

↓

Drawer Controller

---

## DR-004

Hardware-specific code shall remain confined to the Infrastructure and Embedded Layers.

This prevents hardware changes from affecting business logic.

---

## DR-005

The Domain Layer shall remain independent of:

- Database vendor
- Operating system
- Communication protocol
- Hardware platform

This improves portability and testability.

---

## DR-006

External systems shall communicate only through the Integration Service.

Direct access to internal services is prohibited.

---

# 4.5 Layer Communication

The following communication paths are permitted.

| Source Layer   | Target Layer   | Allowed |
| -------------- | -------------- | ------- |
| Enterprise     | Application    | ✓       |
| Application    | Domain         | ✓       |
| Domain         | Infrastructure | ✓       |
| Infrastructure | Embedded       | ✓       |
| Embedded       | Physical       | ✓       |

The following communication paths are prohibited.

| Source Layer | Target Layer | Allowed |
| ------------ | ------------ | ------- |
| Enterprise   | Embedded     | ✗       |
| Domain       | Physical     | ✗       |
| Application  | Embedded     | ✗       |
| Physical     | Enterprise   | ✗       |

---

# 4.6 Cross-Cutting Concerns

Certain concerns span multiple layers and shall be implemented as shared services.

| Concern        | Applicable Layers        |
| -------------- | ------------------------ |
| Authentication | Application, Domain      |
| Authorization  | Application, Domain      |
| Logging        | All Layers               |
| Configuration  | Infrastructure, Embedded |
| Error Handling | All Layers               |
| Monitoring     | All Layers               |
| Security       | All Layers               |

These concerns shall be centralized wherever practical.

---

# 4.7 Error Propagation

Errors shall propagate upward in a controlled manner.

```
Physical Fault↓Embedded Detection↓Infrastructure Translation↓Domain Decision↓Application Notification↓User Interface
```

Physical Fault

↓

Embedded Detection

↓

Infrastructure Translation

↓

Domain Decision

↓

Application Notification

↓

User Interface

Each layer shall translate errors into abstractions appropriate for the next layer.

---

# 4.8 Layer Isolation

Subsystem failures shall remain isolated whenever possible.

Examples:

| Failure            | Isolated Layer | Expected Behavior                        |
| ------------------ | -------------- | ---------------------------------------- |
| Camera Failure     | Infrastructure | Authentication falls back to RFID        |
| Drawer MCU Failure | Embedded       | Other drawers continue operating         |
| Database Failure   | Infrastructure | Switch to cached/local mode if available |
| HIS Failure        | Enterprise     | Cabinet operates in offline mode         |

---

# 4.9 Design Guidelines

The following architectural practices shall be followed.

- Prefer interface-based communication.
- Minimize coupling between layers.
- Maximize cohesion within each layer.
- Avoid circular dependencies.
- Keep business rules independent of implementation details.
- Treat hardware as replaceable through abstraction layers.
- Maintain deterministic behavior in real-time components.

---

# 4.10 Chapter Summary

This chapter establishes the layered architecture of the I-AMDC, defines the responsibilities of each architectural layer, and formalizes dependency rules governing subsystem interactions. These rules provide a stable architectural foundation for software, embedded, AI, and hardware development while improving maintainability, portability, and long-term scalability.



# Chapter 5. Hardware Abstraction Layer (HAL) Architecture

---

# 5.1 Purpose

This chapter defines the Hardware Abstraction Layer (HAL) architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC).

The HAL provides a stable interface between application services and physical hardware, ensuring that business logic remains independent of specific devices, communication protocols, and embedded implementations.

The HAL shall be treated as an architectural boundary rather than a simple driver library.

---

# 5.2 Design Objectives

The HAL shall:

- Isolate hardware dependencies.
- Standardize device interfaces.
- Support hardware replacement.
- Simplify testing through mock devices.
- Enable simulation without physical hardware.
- Provide uniform error reporting.
- Decouple business services from embedded firmware.

---

# 5.3 Position in the Architecture

```
Application Services│├── Medication Service├── Inventory Service├── Authentication Service├── Device Manager└── AI Service            │            ▼═══════════════════════════════════════      Hardware Abstraction Layer═══════════════════════════════════════            │            ▼Communication Layer(CAN / UART / USB / Ethernet)            │            ▼STM32 Embedded Controller            │            ▼Physical Devices
```

Application Services
│
├── Medication Service
├── Inventory Service
├── Authentication Service
├── Device Manager
└── AI Service
            │
            ▼
═══════════════════════════════════════
      Hardware Abstraction Layer
═══════════════════════════════════════
            │
            ▼
Communication Layer
(CAN / UART / USB / Ethernet)
            │
            ▼
STM32 Embedded Controller
            │
            ▼
Physical Devices

The HAL is the only software layer permitted to invoke hardware communication APIs.

---

# 5.4 HAL Components

The HAL is composed of the following logical components.

```
Hardware Abstraction Layer├── Drawer HAL├── Lock HAL├── Sensor HAL├── Camera HAL├── Barcode HAL├── RFID HAL├── UPS HAL├── Environment HAL└── Communication HAL
```

Hardware Abstraction Layer

├── Drawer HAL
├── Lock HAL
├── Sensor HAL
├── Camera HAL
├── Barcode HAL
├── RFID HAL
├── UPS HAL
├── Environment HAL
└── Communication HAL

Each HAL component exposes a technology-independent interface.

---

# 5.5 Device Registry

All hardware shall be registered through a centralized Device Registry.

Example:

| Device ID | Type      | Status | Firmware | Location     |
| --------- | --------- | ------ | -------- | ------------ |
| DRW-001   | Drawer    | Online | 1.0.2    | Drawer 1     |
| LC-001    | Load Cell | Online | 1.0.0    | Drawer 1     |
| CAM-001   | Camera    | Online | 2.1.1    | Front Panel  |
| UPS-001   | UPS       | Online | 1.2.0    | Power Module |

The registry enables dynamic discovery, health monitoring, and diagnostics.

---

# 5.6 Command Interface

The HAL shall expose standardized commands to application services.

Example operations:

### Drawer

- Unlock()
- Lock()
- OpenStatus()
- CloseStatus()

### Lock

- Engage()
- Release()

### Load Cell

- ReadWeight()
- Calibrate()
- Tare()

### LED

- On()
- Off()
- Blink()

### Camera

- CaptureImage()
- StartStream()
- StopStream()

The interface shall remain stable even if the underlying hardware changes.

---

# 5.7 Event Interface

Hardware shall communicate upward using asynchronous events.

Examples:

```
DrawerOpenedDrawerClosedWeightChangedMedicationRemovedDoorForcedUPSLowBatteryCameraDisconnectedSensorFailure
```

DrawerOpened

DrawerClosed

WeightChanged

MedicationRemoved

DoorForced

UPSLowBattery

CameraDisconnected

SensorFailure

Application services subscribe to these events rather than polling devices continuously.

---

# 5.8 Error Model

All hardware errors shall be translated into standardized error codes.

| Error Code | Description           |
| ---------- | --------------------- |
| HW-001     | Communication Timeout |
| HW-002     | Device Offline        |
| HW-003     | Sensor Failure        |
| HW-004     | Calibration Required  |
| HW-005     | Drawer Jam            |
| HW-006     | Lock Failure          |
| HW-007     | Camera Failure        |
| HW-008     | UPS Alarm             |

Technology-specific error details shall remain within the HAL.

---

# 5.9 Device State Model

Each managed device shall follow a common lifecycle.

```
Registered      │      ▼Initializing      │      ▼Ready      │      ▼Busy      │      ▼Ready
```

Registered
      │
      ▼
Initializing
      │
      ▼
Ready
      │
      ▼
Busy
      │
      ▼
Ready

Exceptional transitions:

```
Ready↓Fault↓Recovery↓Ready
```

Ready

↓

Fault

↓

Recovery

↓

Ready

or

```
Fault↓Offline
```

Fault

↓

Offline

This common lifecycle simplifies monitoring and diagnostics.

---

# 5.10 Communication Independence

Application services shall never depend on communication protocols.

The HAL hides protocol-specific details such as:

- CAN
- UART
- USB
- RS485
- Ethernet

Changing a protocol shall not require modifications to business logic.

---

# 5.11 Simulation Support

The HAL shall support both real and simulated hardware.

```
Application↓HAL├── Real Driveror└── Simulated Driver
```

Application

↓

HAL

├── Real Driver

or

└── Simulated Driver

Simulation enables:

- software development before hardware availability,
- automated testing,
- regression testing,
- training environments.

---

# 5.12 Dependency Rules

The following rules apply:

- Application Services → HAL ✓
- HAL → Communication Layer ✓
- HAL → Drivers ✓
- HAL → Embedded Controller ✓

Prohibited:

- Application → Embedded ✗
- Application → Driver ✗
- Domain → CAN Protocol ✗
- Domain → UART ✗

---

# 5.13 Benefits

The HAL provides the following architectural benefits.

| Benefit         | Description                                           |
| --------------- | ----------------------------------------------------- |
| Portability     | Hardware replacement without business logic changes   |
| Testability     | Mock devices and simulation                           |
| Maintainability | Centralized hardware interfaces                       |
| Scalability     | New devices integrated through additional HAL modules |
| Reliability     | Uniform error handling and recovery                   |
| Modularity      | Clear separation between software and hardware        |

---

# 5.14 Chapter Summary

The Hardware Abstraction Layer defines a stable architectural contract between application services and physical devices. By encapsulating hardware communication, standardizing device interfaces, and supporting both real and simulated implementations, the HAL enables independent development of software, firmware, and hardware while reducing coupling and improving maintainability.



# Chapter 6. Interface Architecture

---

# 6.1 Purpose

This chapter defines the interface architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the communication contracts between logical subsystems, embedded controllers, enterprise systems, and physical devices.

The interface architecture ensures interoperability, modularity, maintainability, and independent subsystem development.

---

# 6.2 Interface Classification

The system defines the following interface categories.

| Interface ID | Category                       | Description                        |
| ------------ | ------------------------------ | ---------------------------------- |
| IF-APP       | Application Interface          | Between software services          |
| IF-HAL       | Hardware Abstraction Interface | Between software and hardware      |
| IF-EMB       | Embedded Interface             | Between STM32 modules              |
| IF-COM       | Communication Interface        | CAN, UART, USB, Ethernet           |
| IF-API       | External API                   | HIS, EMR, Identity Provider        |
| IF-DB        | Database Interface             | Persistent storage                 |
| IF-EVT       | Event Interface                | Event-driven messaging             |
| IF-AI        | AI Interface                   | Face recognition & computer vision |

---

# 6.3 Overall Interface Architecture

```
                 Hospital Systems                        │                 REST / HL7 / FHIR                        │────────────────────────────────────────────             Application Services────────────────────────────────────────────        │            │            │     REST API     Event Bus     Database        │            │            │────────────────────────────────────────────      Hardware Abstraction Layer────────────────────────────────────────────               Communication Layer      CAN │ UART │ USB │ Ethernet────────────────────────────────────────────             Embedded Controller────────────────────────────────────────────              Physical Devices
```

                 Hospital Systems
                        │
                 REST / HL7 / FHIR
                        │

────────────────────────────────────────────
             Application Services
────────────────────────────────────────────
        │            │            │
     REST API     Event Bus     Database
        │            │            │
────────────────────────────────────────────
      Hardware Abstraction Layer
────────────────────────────────────────────
               Communication Layer
      CAN │ UART │ USB │ Ethernet
────────────────────────────────────────────
             Embedded Controller
────────────────────────────────────────────
              Physical Devices

---

# 6.4 Software Interfaces

Software subsystems communicate using well-defined service interfaces.

| Provider       | Consumer       | Interface         |
| -------------- | -------------- | ----------------- |
| Authentication | Medication     | Verify User       |
| Inventory      | Medication     | Check Stock       |
| Device Manager | HAL            | Device Status     |
| Audit          | All Services   | Record Event      |
| AI Service     | Authentication | Face Verification |
| Integration    | HIS            | Prescription Sync |

All interfaces shall be version-controlled and backward compatible where practical.

---

# 6.5 Hardware Abstraction Interface (IF-HAL)

The HAL exposes technology-independent operations.

Example interface:

```
Drawer InterfaceUnlock(drawerId)Lock(drawerId)GetStatus(drawerId)Reset(drawerId)
```

Drawer Interface

Unlock(drawerId)

Lock(drawerId)

GetStatus(drawerId)

Reset(drawerId)

Sensor interface:

```
ReadWeight(sensorId)ReadTemperature()ReadHumidity()Calibrate(sensorId)
```

ReadWeight(sensorId)

ReadTemperature()

ReadHumidity()

Calibrate(sensorId)

The application layer shall never invoke embedded communication directly.

---

# 6.6 Embedded Interfaces (IF-EMB)

Communication between embedded modules shall use standardized commands.

Example:

```
Master MCU↓Drawer MCU↓Lock Driver↓Sensor Driver
```

Master MCU

↓

Drawer MCU

↓

Lock Driver

↓

Sensor Driver

Command examples:

| Command      | Description             |
| ------------ | ----------------------- |
| OPEN_DRAWER  | Unlock specified drawer |
| CLOSE_DRAWER | Lock drawer             |
| READ_WEIGHT  | Acquire weight          |
| READ_IR      | Read infrared sensor    |
| LED_CONTROL  | Change LED state        |
| HEALTH_CHECK | Device status           |

---

# 6.7 Communication Interfaces (IF-COM)

Supported communication technologies:

| Protocol | Usage                                 |
| -------- | ------------------------------------- |
| CAN Bus  | STM32 Master ↔ Drawer Controllers     |
| UART     | Barcode Scanner                       |
| USB      | Camera                                |
| Ethernet | Hospital Network                      |
| SPI      | Local peripherals (if applicable)     |
| I²C      | Environmental sensors (if applicable) |

Protocol selection is based on bandwidth, latency, determinism, fault tolerance, and device support.

---

# 6.8 External API Interfaces (IF-API)

External enterprise systems communicate through REST APIs or healthcare messaging standards.

Example endpoints:

| Endpoint           | Purpose                    |
| ------------------ | -------------------------- |
| GET /patients      | Retrieve patient list      |
| GET /prescriptions | Retrieve medication orders |
| POST /dispensing   | Upload dispensing records  |
| POST /inventory    | Synchronize inventory      |
| POST /audit        | Upload audit logs          |

Authentication shall use OAuth2/JWT or another approved enterprise authentication mechanism.

---

# 6.9 Database Interface (IF-DB)

Persistent storage shall be accessed through repositories or data access services.

```
Application Service↓Repository↓Database
```

Application Service

↓

Repository

↓

Database

Direct SQL execution from presentation or embedded layers is prohibited.

---

# 6.10 Event Interface (IF-EVT)

The architecture adopts an event-driven model for asynchronous operations.

Typical events include:

| Event               | Source             | Consumer            |
| ------------------- | ------------------ | ------------------- |
| UserAuthenticated   | Authentication     | Medication Service  |
| DrawerOpened        | HAL                | Inventory Service   |
| MedicationDispensed | Medication Service | Audit Service       |
| InventoryUpdated    | Inventory Service  | Integration Service |
| DeviceFault         | Device Manager     | Monitoring Service  |
| UPSLowBattery       | HAL                | Maintenance Service |

Events shall include:

- Event ID
- Timestamp
- Source
- Payload
- Correlation ID
- Severity (where applicable)

---

# 6.11 AI Interface (IF-AI)

The AI subsystem shall expose inference services through a defined interface.

Example requests:

```
VerifyFace(image)↓Authentication Result
```

```
RecognizeMedication(image)↓Medication ID
```

```
DetectTampering(image)↓Alert
```

The AI subsystem returns structured results with confidence scores and shall not directly actuate hardware.

---

# 6.12 Interface Contracts

Each interface shall define:

| Property     | Description             |
| ------------ | ----------------------- |
| Interface ID | Unique identifier       |
| Provider     | Source subsystem        |
| Consumer     | Destination subsystem   |
| Data Model   | Message structure       |
| Protocol     | Communication mechanism |
| Error Codes  | Failure definitions     |
| Timing       | Expected latency        |
| Version      | Interface version       |

No interface may be used without a documented contract.

---

# 6.13 Error Handling

All interfaces shall standardize error reporting.

Example:

| Code   | Meaning          |
| ------ | ---------------- |
| IF-001 | Timeout          |
| IF-002 | Invalid Request  |
| IF-003 | Unauthorized     |
| IF-004 | Device Offline   |
| IF-005 | Invalid Payload  |
| IF-006 | Version Mismatch |

Errors shall propagate through standardized response objects rather than protocol-specific messages.

---

# 6.14 Interface Versioning

Interface evolution shall follow semantic versioning.

| Version | Compatibility                    |
| ------- | -------------------------------- |
| 1.0.x   | Bug fixes only                   |
| 1.1.x   | Backward-compatible enhancements |
| 2.0.x   | Breaking changes                 |

Breaking changes require impact assessment and coordinated deployment planning.

---

# 6.15 Chapter Summary

This chapter defines the interface architecture of the I-AMDC, covering software services, hardware abstraction, embedded communication, enterprise integration, event-driven messaging, AI services, and persistent storage. By documenting interface contracts, protocols, data ownership, and versioning rules, the architecture supports independent subsystem development while preserving interoperability and long-term maintainability.



# Chapter 7. Data Architecture & Information Model

---

# 7.1 Purpose

This chapter defines the data architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It identifies the core information entities, ownership, lifecycle, relationships, and information flows across the system.

The data architecture establishes a technology-independent information model that supports software implementation, enterprise integration, and regulatory traceability.

---

# 7.2 Data Architecture Principles

The following principles govern the system's data architecture:

- Single Source of Truth (SSOT)
- Clear Data Ownership
- Separation of Operational and Configuration Data
- Immutable Audit Records
- Data Integrity and Consistency
- Least Privilege Data Access
- Traceability Across the Data Lifecycle
- Standardized Data Exchange

---

# 7.3 Information Domains

The I-AMDC manages information within eight primary domains.

```
Information Architecture├── Identity Domain├── Patient Domain├── Medication Domain├── Inventory Domain├── Device Domain├── Dispensing Domain├── Audit Domain└── Configuration Domain
```

Information Architecture

├── Identity Domain
├── Patient Domain
├── Medication Domain
├── Inventory Domain
├── Device Domain
├── Dispensing Domain
├── Audit Domain
└── Configuration Domain

Each domain has an independent owner and lifecycle.

---

# 7.4 Core Information Entities

| Entity                 | Description                  | Owner                   |
| ---------------------- | ---------------------------- | ----------------------- |
| User                   | Hospital personnel           | HIS / Identity Provider |
| Patient                | Patient demographics         | HIS / EMR               |
| Prescription           | Medication orders            | HIS                     |
| Medication             | Drug catalog                 | Pharmacy System         |
| Inventory              | Current cabinet stock        | Cabinet                 |
| Drawer                 | Storage compartment          | Cabinet                 |
| Device                 | Hardware component           | Cabinet                 |
| Dispensing Transaction | Medication dispensing event  | Cabinet                 |
| Audit Log              | Immutable operational record | Cabinet                 |
| Configuration          | System settings              | Cabinet                 |

---

# 7.5 Entity Relationships

```
User │ ├──────── Dispenses ────────┐ │                           ▼Patient ─── Prescription ─── Medication                                │                                ▼                          Inventory                                │                                ▼                             Drawer                                │                                ▼                    Dispensing Transaction                                │                                ▼                           Audit Log
```

User
 │
 ├──────── Dispenses ────────┐
 │                           ▼
Patient ─── Prescription ─── Medication
                                │
                                ▼
                          Inventory
                                │
                                ▼
                             Drawer
                                │
                                ▼
                    Dispensing Transaction
                                │
                                ▼
                           Audit Log

Each relationship shall be uniquely identifiable and traceable.

---

# 7.6 Data Ownership

| Data          | Owner             | Editable By         |
| ------------- | ----------------- | ------------------- |
| Users         | Identity Provider | IT Administrator    |
| Patients      | HIS               | HIS Only            |
| Prescriptions | HIS               | HIS Only            |
| Inventory     | Cabinet           | Pharmacist          |
| Drawer Status | Cabinet           | System              |
| Device Status | Cabinet           | Embedded Controller |
| Audit Logs    | Cabinet           | Read-only           |
| Configuration | Cabinet           | Administrator       |

Ownership shall be explicitly defined to prevent conflicting updates.

---

# 7.7 Data Lifecycle

Example: Dispensing Transaction

```
Prescription Received        │        ▼Validation        │        ▼Dispensing        │        ▼Inventory Update        │        ▼Audit Logging        │        ▼Synchronization with HIS        │        ▼Archive
```

Prescription Received
        │
        ▼
Validation
        │
        ▼
Dispensing
        │
        ▼
Inventory Update
        │
        ▼
Audit Logging
        │
        ▼
Synchronization with HIS
        │
        ▼
Archive

Every critical entity shall have a documented lifecycle.

---

# 7.8 Information Flow

The following illustrates the primary information flow during medication dispensing.

```
HIS │ ▼Prescription │ ▼Medication Service │ ▼Inventory Service │ ▼HAL │ ▼STM32 │ ▼Drawer │ ▼Dispensing Result │ ▼Audit Service │ ▼HIS
```

HIS
 │
 ▼
Prescription
 │
 ▼
Medication Service
 │
 ▼
Inventory Service
 │
 ▼
HAL
 │
 ▼
STM32
 │
 ▼
Drawer
 │
 ▼
Dispensing Result
 │
 ▼
Audit Service
 │
 ▼
HIS

---

# 7.9 Data Classification

| Classification | Examples                       |
| -------------- | ------------------------------ |
| Public         | Software version               |
| Internal       | Inventory status               |
| Confidential   | Staff accounts                 |
| Sensitive      | Patient information            |
| Restricted     | Authentication credentials     |
| Regulated      | Audit logs, medication history |

Each classification shall have corresponding access controls and retention policies.

---

# 7.10 Data Consistency

The system shall maintain consistency using the following principles:

- HIS is the master source for patient and prescription data.
- The cabinet is the master source for local inventory.
- Audit records are append-only.
- Device status is maintained by the embedded controller.
- Configuration changes shall be versioned.

Synchronization conflicts shall be detected and resolved according to predefined policies.

---

# 7.11 Data Synchronization

The cabinet shall synchronize selected datasets with enterprise systems.

| Data          | Direction            | Frequency             |
| ------------- | -------------------- | --------------------- |
| Users         | HIS → Cabinet        | Scheduled / On Demand |
| Patients      | HIS → Cabinet        | Scheduled             |
| Prescriptions | HIS → Cabinet        | Near Real-Time        |
| Inventory     | Cabinet → HIS        | Event-Driven          |
| Audit Logs    | Cabinet → HIS        | Scheduled             |
| Device Status | Cabinet → Monitoring | Periodic              |

Offline operation shall queue outbound synchronization until connectivity is restored.

---

# 7.12 Information Integrity

The architecture shall ensure:

- Unique identifiers for all entities.
- Referential integrity between related records.
- Transactional updates for critical operations.
- Time-stamped records using synchronized system clocks.
- Validation of mandatory fields before persistence.

Integrity violations shall trigger alarms and audit events.

---

# 7.13 Data Retention

| Data Type          | Retention Policy                                        |
| ------------------ | ------------------------------------------------------- |
| Audit Logs         | According to hospital policy and applicable regulations |
| Dispensing Records | According to hospital policy and applicable regulations |
| Device Logs        | Configurable                                            |
| Temporary Cache    | Automatically purged after synchronization              |
| Diagnostic Logs    | Configurable retention period                           |

The exact retention periods shall be defined during deployment to comply with local legal and institutional requirements.

---

# 7.14 Information Security

Sensitive information shall be protected through:

- Role-Based Access Control (RBAC)
- Encryption in transit
- Encryption at rest (where applicable)
- Digital signatures for critical events (if required)
- Secure credential storage
- Audit logging of privileged operations

The architecture shall minimize exposure of patient-identifiable information.

---

# 7.15 Information Traceability

Every dispensing operation shall be traceable.

```
User │ ▼Authentication │ ▼Prescription │ ▼Medication │ ▼Drawer │ ▼Inventory │ ▼Audit Log │ ▼Synchronization
```

User
 │
 ▼
Authentication
 │
 ▼
Prescription
 │
 ▼
Medication
 │
 ▼
Drawer
 │
 ▼
Inventory
 │
 ▼
Audit Log
 │
 ▼
Synchronization

This traceability supports troubleshooting, auditing, and regulatory compliance.

---

# 7.16 Chapter Summary

This chapter defines the information architecture of the I-AMDC, including core information domains, entity ownership, lifecycle, relationships, synchronization, integrity, security, and traceability. The resulting information model provides the conceptual foundation for the detailed database schema, microservice data ownership, API contracts, and enterprise integration specified in later design volumes.



# Chapter 8. Communication Architecture & Runtime Interaction

---

# 8.1 Purpose

This chapter defines the runtime communication architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the communication patterns, interaction models, message flows, synchronization strategies, and runtime coordination among software services, embedded controllers, AI modules, and hospital information systems.

The objective is to ensure reliable, scalable, and deterministic communication across all architectural layers.

---

# 8.2 Communication Principles

The communication architecture shall follow these principles:

- Loose coupling between subsystems
- Interface-driven communication
- Event-driven processing where appropriate
- Deterministic embedded communication
- Idempotent operations for retryable commands
- Fail-safe behavior during communication failures
- Explicit ownership of messages and events

---

# 8.3 Runtime Communication Topology

```
             Hospital Systems                    │        REST / HL7 / FHIR                    │────────────────────────────────────           Integration Service                    │────────────────────────────────────      Application Services Layer                    │        REST / Event Bus                    │────────────────────────────────────     Hardware Abstraction Layer                    │      CAN / UART / USB                    │────────────────────────────────────        STM32 Master Controller                    │                CAN Bus                    │────────────────────────────────────         Drawer Controllers                    │──────────────────────────────────── Physical Devices & Sensors
```

             Hospital Systems
                    │
        REST / HL7 / FHIR
                    │

────────────────────────────────────
           Integration Service
                    │
────────────────────────────────────
      Application Services Layer
                    │
        REST / Event Bus
                    │
────────────────────────────────────
     Hardware Abstraction Layer
                    │
      CAN / UART / USB
                    │
────────────────────────────────────
        STM32 Master Controller
                    │
                CAN Bus
                    │
────────────────────────────────────
         Drawer Controllers
                    │
────────────────────────────────────
 Physical Devices & Sensors

---

# 8.4 Communication Patterns

The system employs multiple communication models based on subsystem requirements.

| Pattern            | Typical Usage                                           |
| ------------------ | ------------------------------------------------------- |
| Request–Response   | User authentication, inventory query                    |
| Command            | Unlock drawer, calibrate sensor                         |
| Publish–Subscribe  | Device status updates, alarms                           |
| Event Notification | Medication dispensed, authentication completed          |
| Streaming          | Camera video feed                                       |
| Periodic Polling   | UPS health monitoring (where event push is unavailable) |

---

# 8.5 Synchronous Communication

Synchronous communication shall be used when an immediate response is required.

Typical examples:

UI

↓

Authentication Service

↓

Authentication Result

```
UI↓Authentication Service↓Authentication Result
```

```
Medication Service↓Inventory Service↓Stock Availability
```

Medication Service

↓

Inventory Service

↓

Stock Availability

Characteristics:

- Caller waits for response.
- Timeout shall be configurable.
- Errors returned immediately.

---

# 8.6 Asynchronous Communication

Asynchronous messaging shall be used for non-blocking operations.

Example:

```
Medication Dispensed↓Publish Event↓Audit Service↓Integration Service↓Notification Service
```

Medication Dispensed

↓

Publish Event

↓

Audit Service

↓

Integration Service

↓

Notification Service

Benefits:

- Improved scalability
- Reduced coupling
- Fault isolation
- Independent processing

---

# 8.7 Command Flow

Commands request a subsystem to perform an action.

Examples:

| Command          | Destination         |
| ---------------- | ------------------- |
| UnlockDrawer     | HAL                 |
| LockDrawer       | HAL                 |
| StartCalibration | Embedded Controller |
| CaptureImage     | Camera HAL          |
| SyncInventory    | Integration Service |
| UpdateFirmware   | Device Manager      |

Commands shall include:

- Command ID
- Timestamp
- Target Device
- Parameters
- Correlation ID

---

# 8.8 Event Flow

Events describe completed actions or state changes.

Examples:

| Event             | Publisher         | Subscribers        |
| ----------------- | ----------------- | ------------------ |
| UserAuthenticated | Authentication    | Medication Service |
| DrawerUnlocked    | HAL               | UI, Audit          |
| MedicationRemoved | Embedded          | Inventory          |
| InventoryUpdated  | Inventory Service | HIS                |
| DeviceOffline     | Device Manager    | Monitoring         |
| UPSAlarm          | HAL               | Maintenance        |

Events are immutable and shall not require acknowledgement unless explicitly specified.

---

# 8.9 Runtime Sequence

Example: Medication Dispensing

```
Nurse │ ▼UI │ ▼Authentication Service │ ▼Medication Service │ ▼Inventory Service │ ▼HAL │ ▼STM32 │ ▼Drawer Controller │ ▼Sensor Feedback │ ▼Inventory Update │ ▼Audit Event │ ▼HIS Synchronization
```

Nurse
 │
 ▼
UI
 │
 ▼
Authentication Service
 │
 ▼
Medication Service
 │
 ▼
Inventory Service
 │
 ▼
HAL
 │
 ▼
STM32
 │
 ▼
Drawer Controller
 │
 ▼
Sensor Feedback
 │
 ▼
Inventory Update
 │
 ▼
Audit Event
 │
 ▼
HIS Synchronization

---

# 8.10 Runtime State Coordination

The runtime architecture shall coordinate subsystem states.

```
Idle↓Authentication↓Authorization↓Dispensing↓Verification↓Logging↓Synchronization↓Idle
```

Idle

↓

Authentication

↓

Authorization

↓

Dispensing

↓

Verification

↓

Logging

↓

Synchronization

↓

Idle

Illegal state transitions shall be rejected.

---

# 8.11 Timeout and Retry Strategy

Each interface shall define communication timing requirements.

| Interface       | Timeout      | Retry Policy          |
| --------------- | ------------ | --------------------- |
| REST API        | Configurable | Exponential Backoff   |
| CAN Command     | Configurable | Limited Retries       |
| UART Devices    | Configurable | Retry Then Fault      |
| Database        | Configurable | Transaction Rollback  |
| HIS Integration | Configurable | Queue Until Available |

Retries shall be idempotent whenever feasible.

---

# 8.12 Fault Handling

Communication failures shall be classified.

| Failure          | Response                                    |
| ---------------- | ------------------------------------------- |
| Network Loss     | Offline Mode                                |
| CAN Timeout      | Retry, then isolate affected device         |
| Camera Offline   | Switch authentication method                |
| Database Failure | Enter degraded operation if supported       |
| Queue Overflow   | Alarm and apply back-pressure or throttling |

Fault recovery shall be automated whenever practical.

---

# 8.13 Runtime Monitoring

The communication infrastructure shall expose runtime metrics.

Examples:

- Command latency
- Event processing time
- Queue length
- CAN bus utilization
- Message throughput
- Device response time
- Communication error rate

These metrics support diagnostics and capacity planning.

---

# 8.14 Communication Security

Communication channels shall provide:

- Mutual authentication where applicable
- Encryption for enterprise communications
- Message integrity verification
- Replay protection for critical commands
- Access control for service endpoints
- Audit logging of privileged operations

Embedded field buses may rely on network segmentation and higher-layer controls where link-layer security is unavailable.

---

# 8.15 Architectural Constraints

The runtime architecture shall satisfy the following constraints:

- Business services shall not communicate directly with embedded controllers.
- Hardware commands shall pass through the HAL.
- Long-running tasks shall execute asynchronously where practical.
- Blocking operations shall be minimized in user-facing workflows.
- Communication failures shall not compromise medication safety.

---

# 8.16 Chapter Summary

This chapter defines the runtime communication architecture of the I-AMDC, including communication patterns, synchronous and asynchronous interactions, command and event models, runtime sequencing, timeout and retry strategies, monitoring, fault handling, and security. These runtime behaviors provide the operational foundation for reliable coordination among enterprise systems, application services, embedded controllers, and physical devices.



# Chapter 9. Security Architecture

---

# 9.1 Purpose

This chapter defines the security architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It identifies security boundaries, trust zones, authentication mechanisms, authorization policies, secure communications, and defensive controls to protect patient safety, medication integrity, and system availability.

The architecture follows the principle of **Defense in Depth**, applying multiple independent security controls across enterprise, application, embedded, and physical layers.

---

# 9.2 Security Objectives

The architecture shall satisfy the following security objectives:

- Ensure only authorized users access cabinet functions.
- Protect patient and medication information.
- Prevent unauthorized hardware control.
- Preserve integrity of dispensing operations.
- Detect and respond to abnormal behavior.
- Maintain complete auditability.
- Support secure recovery after failures.

---

# 9.3 Security Principles

The architecture adopts the following principles.

| Principle                 | Description                                                         |
| ------------------------- | ------------------------------------------------------------------- |
| Least Privilege           | Users receive only the permissions required.                        |
| Defense in Depth          | Multiple independent security controls.                             |
| Zero Trust Between Layers | Every interface validates identity and authorization.               |
| Secure by Default         | Features are secure without additional configuration.               |
| Fail Secure               | Security failures shall not leave drawers unintentionally unlocked. |
| Complete Traceability     | Every privileged action is auditable.                               |

---

# 9.4 Trust Zones

The architecture is divided into security zones.

```
+------------------------------------------------+| Zone 1 : Hospital Enterprise                   || HIS • EMR • Identity Provider                  |+------------------------------------------------+                     │             Secure API Gateway                     │+------------------------------------------------+| Zone 2 : Cabinet Application                   || UI • Services • AI • Database                  |+------------------------------------------------+                     │               HAL Interface                     │+------------------------------------------------+| Zone 3 : Embedded Control                      || STM32 Master • Drawer MCU                      |+------------------------------------------------+                     │             Electrical Interfaces                     │+------------------------------------------------+| Zone 4 : Physical Devices                      || Locks • Sensors • LEDs • UPS                   |+------------------------------------------------+
```

+------------------------------------------------+
| Zone 1 : Hospital Enterprise                   |
| HIS • EMR • Identity Provider                  |
+------------------------------------------------+
                     │
             Secure API Gateway
                     │
+------------------------------------------------+
| Zone 2 : Cabinet Application                   |
| UI • Services • AI • Database                  |
+------------------------------------------------+
                     │
               HAL Interface
                     │
+------------------------------------------------+
| Zone 3 : Embedded Control                      |
| STM32 Master • Drawer MCU                      |
+------------------------------------------------+
                     │
             Electrical Interfaces
                     │
+------------------------------------------------+
| Zone 4 : Physical Devices                      |
| Locks • Sensors • LEDs • UPS                   |
+------------------------------------------------+

Each trust boundary shall authenticate and validate requests crossing into the next zone.

---

# 9.5 Authentication Architecture

Supported authentication methods include:

| Method                      | Typical User                |
| --------------------------- | --------------------------- |
| Face Recognition            | Nurse, Pharmacist           |
| RFID Card                   | Nurse, Pharmacist, Engineer |
| Username/Password           | Administrator               |
| Multi-Factor Authentication | High-privilege operations   |

Authentication shall establish a time-limited session with a unique session identifier.

---

# 9.6 Authorization Architecture

Role-Based Access Control (RBAC) governs access.

| Role                 | Typical Permissions        |
| -------------------- | -------------------------- |
| Nurse                | Dispense medication        |
| Pharmacist           | Restock inventory          |
| Biomedical Engineer  | Diagnostics, calibration   |
| IT Administrator     | User and system management |
| System Administrator | Security configuration     |

Sensitive operations such as firmware updates and configuration changes require elevated privileges.

---

# 9.7 Secure Communication

Communication channels shall be protected according to their context.

| Communication     | Protection                                     |
| ----------------- | ---------------------------------------------- |
| HIS ↔ Cabinet     | TLS with mutual authentication where supported |
| UI ↔ Backend      | Authenticated sessions                         |
| Service ↔ Service | Token-based authentication                     |
| HAL ↔ STM32       | Message validation and command authorization   |
| Database          | Authenticated access with least privilege      |

Communication security requirements shall be documented for each interface.

---

# 9.8 Firmware Integrity

The embedded platform shall protect firmware integrity.

Recommended controls include:

- Digitally signed firmware images.
- Firmware version verification.
- Controlled update process.
- Firmware rollback protection (where supported by hardware).
- Integrity verification during startup.

Firmware updates shall be auditable.

---

# 9.9 Credential and Secret Management

Sensitive credentials include:

- API credentials.
- Service tokens.
- Database credentials.
- Encryption keys.
- Device identities.

Requirements:

- Credentials shall never be hardcoded.
- Secrets shall be rotated according to operational policy.
- Access to secrets shall be restricted to authorized components.

---

# 9.10 Data Protection

Sensitive information shall be protected throughout its lifecycle.

| Data Type           | Protection                                |
| ------------------- | ----------------------------------------- |
| Patient Information | Restricted access, encrypted transmission |
| Medication Records  | Integrity protection                      |
| Authentication Data | Secure storage                            |
| Audit Logs          | Immutable records                         |
| Configuration       | Access-controlled and versioned           |

---

# 9.11 Physical Security

The cabinet shall include physical protection mechanisms.

Examples:

- Locked maintenance compartment.
- Controlled access to electronics.
- Tamper switches (if implemented).
- Door-open detection.
- Unauthorized drawer access detection.
- UPS enclosure protection.

Physical security events shall generate audit records and alarms.

---

# 9.12 Security Monitoring

The architecture shall continuously monitor:

- Failed login attempts.
- Repeated authentication failures.
- Unauthorized access attempts.
- Device disconnections.
- Firmware update events.
- Communication anomalies.
- Physical tamper events.

Monitoring data shall be available to administrators for investigation.

---

# 9.13 Threat Model

The following threats shall be considered during system design.

| Threat                     | Example Mitigation                      |
| -------------------------- | --------------------------------------- |
| Credential Theft           | MFA, password policy, RFID revocation   |
| Network Eavesdropping      | TLS, network segmentation               |
| Unauthorized Drawer Access | RBAC, audit logging, lock control       |
| Firmware Modification      | Signed firmware, integrity verification |
| Device Spoofing            | Device identity validation              |
| Replay Attack              | Nonces, timestamps, sequence numbers    |
| Denial of Service          | Rate limiting, resource isolation       |
| Insider Misuse             | Audit logs, least privilege             |

This list is an architectural baseline and should be expanded during formal threat modeling.

---

# 9.14 Security Event Flow

```
User Login↓Authentication↓Authorization↓Operation Requested↓Security Validation↓Operation Executed↓Audit Log↓Monitoring System
```

User Login

↓

Authentication

↓

Authorization

↓

Operation Requested

↓

Security Validation

↓

Operation Executed

↓

Audit Log

↓

Monitoring System

Every privileged operation shall pass through security validation before execution.

---

# 9.15 Security Incident Response

When a security event is detected, the system shall:

1. Identify the affected subsystem.
2. Record the event in the audit log.
3. Notify authorized personnel.
4. Restrict or isolate the affected function if necessary.
5. Preserve evidence for forensic analysis.
6. Resume normal operation only after recovery conditions are satisfied.

---

# 9.16 Security Requirements Traceability

Each security control shall be traceable.

| Security Requirement        | Implemented By         | Verified By       |
| --------------------------- | ---------------------- | ----------------- |
| SR-001 Authentication       | Authentication Service | Functional Test   |
| SR-002 Authorization        | RBAC Engine            | Integration Test  |
| SR-003 Secure Communication | Communication Layer    | Security Test     |
| SR-004 Firmware Integrity   | Boot & Update Process  | Verification Test |
| SR-005 Audit Logging        | Audit Service          | Compliance Test   |

---

# 9.17 Chapter Summary

This chapter defines the security architecture of the I-AMDC, including trust zones, authentication, authorization, secure communications, firmware integrity, credential management, physical protection, monitoring, and threat mitigation. These architectural controls provide a foundation for protecting patient safety, medication integrity, and operational continuity while supporting future security verification and regulatory compliance.



# Chapter 10. Fault Tolerance & High Availability

---

# 10.1 Purpose

This chapter defines the fault tolerance and high availability architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It establishes architectural strategies for fault detection, fault isolation, graceful degradation, recovery, and service continuity.

The objective is to maximize operational availability while ensuring patient safety and medication integrity under abnormal operating conditions.

---

# 10.2 Availability Objectives

The architecture shall support the following objectives.

- Continuous operation during temporary network failures.
- Safe handling of hardware faults.
- Automatic recovery whenever practical.
- Isolation of localized failures.
- Prevention of unsafe medication dispensing.
- Preservation of transaction integrity.

---

# 10.3 Fault Classification

System faults are classified into four categories.

| Category            | Examples                                   |
| ------------------- | ------------------------------------------ |
| Hardware Fault      | Drawer jam, sensor failure, camera failure |
| Software Fault      | Service crash, memory leak, deadlock       |
| Communication Fault | CAN timeout, Ethernet loss, USB disconnect |
| External Fault      | HIS unavailable, power outage              |

Each category shall define detection, mitigation, and recovery procedures.

---

# 10.4 Fault Containment Zones

The architecture isolates failures within defined containment zones.

```
Enterprise Zone↓Application Zone↓HAL Zone↓Embedded Zone↓Physical Device Zone
```


Enterprise Zone

↓

Application Zone

↓

HAL Zone

↓

Embedded Zone

↓

Physical Device ZoneA fault in one zone shall not unnecessarily propagate to other zones.

---

# 10.5 Failure Isolation

Examples of failure isolation:

| Failure                   | System Response                                                |
| ------------------------- | -------------------------------------------------------------- |
| Camera Failure            | Fallback to RFID authentication                                |
| Drawer Controller Failure | Disable affected drawer only                                   |
| Weight Sensor Failure     | Mark drawer unavailable                                        |
| Barcode Scanner Failure   | Manual verification workflow                                   |
| AI Service Failure        | Disable face authentication while preserving cabinet operation |
| HIS Failure               | Offline mode with queued synchronization                       |

---

# 10.6 Graceful Degradation

When faults occur, the system shall continue operating with reduced functionality whenever safe.

Examples:

| Fault                        | Degraded Operation                                                            |
| ---------------------------- | ----------------------------------------------------------------------------- |
| HIS Offline                  | Continue using locally cached authorized data according to operational policy |
| Camera Offline               | RFID login only                                                               |
| Notification Service Failure | Continue dispensing; queue notifications                                      |
| Audit Upload Failure         | Store logs locally for later synchronization                                  |
| Monitoring Service Failure   | Local alarms remain active                                                    |

Critical safety functions shall not be degraded if doing so introduces unacceptable risk.

---

# 10.7 Redundancy Strategy

Redundancy shall be applied where justified.

| Component      | Strategy                                                 |
| -------------- | -------------------------------------------------------- |
| Power Supply   | UPS backup                                               |
| Authentication | Face Recognition + RFID                                  |
| Local Data     | Persistent local database with backup strategy           |
| Communication  | Retry and alternate communication paths where applicable |
| Logging        | Local persistence before synchronization                 |

Not all components require hardware redundancy; redundancy shall be based on risk and operational impact.

---

# 10.8 Recovery Strategy

The architecture supports multiple recovery modes.

```
Fault Detected↓Fault Classification↓Isolation↓Recovery Attempt↓Verification↓Resume Operation
```

If recovery fails, the affected subsystem shall transition to a safe state.

---

# 10.9 Offline Operation

The cabinet shall support autonomous operation during temporary loss of enterprise connectivity.

Offline capabilities include:

- User authentication (subject to locally available credentials and policy).
- Inventory management.
- Medication dispensing within approved operational rules.
- Audit logging.
- Local transaction storage.

When connectivity is restored:

```
Network Restored↓Synchronize Queue↓Conflict Detection↓Conflict Resolution↓Normal Operation
```

Network Restored

↓

Synchronize Queue

↓

Conflict Detection

↓

Conflict Resolution

↓

Normal Operation

---

# 10.10 Watchdog Architecture

The architecture employs watchdog mechanisms.

```
Application Watchdog↓HAL Watchdog↓STM32 Watchdog↓Hardware Reset
```

Application Watchdog

↓

HAL Watchdog

↓

STM32 Watchdog

↓

Hardware Reset

Watchdogs shall detect:

- Deadlocks
- Infinite loops
- Unresponsive services
- Firmware hangs

---

# 10.11 Health Monitoring

Continuous health monitoring shall include:

| Component            | Monitored Attributes          |
| -------------------- | ----------------------------- |
| Application Services | Process status, CPU, memory   |
| Database             | Connectivity, response time   |
| STM32                | Heartbeat, firmware status    |
| Drawer Controllers   | Online status                 |
| Sensors              | Valid readings, diagnostics   |
| UPS                  | Battery level, operating mode |
| Network              | Connectivity, latency         |

Health status shall be reported to the monitoring subsystem.

---

# 10.12 Backup and Restore

The system shall support backup and recovery for critical operational data.

Protected data includes:

- Configuration
- Inventory
- User configuration
- Audit logs
- System settings

Backup frequency and retention shall be defined during deployment.

---

# 10.13 Reliability Targets

Architectural reliability objectives should be documented.

| Metric                       | Target          |
| ---------------------------- | --------------- |
| Mean Time to Detect (MTTD)   | Project-defined |
| Mean Time to Recover (MTTR)  | Project-defined |
| Recovery Success Rate        | Project-defined |
| Critical Transaction Success | Project-defined |

Numeric values should be established during system requirements and validation planning rather than assumed in the architecture document.

---

# 10.14 Failure Scenarios

### Scenario 1 – Drawer Jam

```
Unlock Command↓Drawer Jam↓Retry↓Failure Confirmed↓Disable Drawer↓Alarm↓Maintenance Required
```

Unlock Command

↓

Drawer Jam

↓

Retry

↓

Failure Confirmed

↓

Disable Drawer

↓

Alarm

↓

Maintenance Required

---

### Scenario 2 – Network Failure

```
Network Lost↓Offline Mode↓Queue Transactions↓Reconnect↓Synchronization↓Resume Normal Mode
```

Network Lost

↓

Offline Mode

↓

Queue Transactions

↓

Reconnect

↓

Synchronization

↓

Resume Normal Mode

---

### Scenario 3 – Power Failure

```
AC Power Lost↓UPS Activated↓Graceful Shutdown (if required)↓Power Restored↓System Startup↓Integrity Check↓Resume Operation
```

AC Power Lost

↓

UPS Activated

↓

Graceful Shutdown (if required)

↓

Power Restored

↓

System Startup

↓

Integrity Check

↓

Resume Operation

---

# 10.15 Verification Requirements

Fault tolerance shall be verified through:

| Test Type               | Objective                    |
| ----------------------- | ---------------------------- |
| Fault Injection         | Validate recovery behavior   |
| Communication Loss Test | Verify offline mode          |
| Power Interruption Test | Validate UPS transition      |
| Device Failure Test     | Confirm subsystem isolation  |
| Recovery Test           | Verify automatic recovery    |
| Endurance Test          | Validate long-term stability |

---

# 10.16 Architectural Constraints

The architecture shall satisfy the following constraints:

- No single hardware fault shall unintentionally unlock medication storage.
- Faults shall be detectable and reportable.
- Recovery actions shall preserve data integrity.
- Automatic recovery shall not bypass authentication or authorization.
- Safety shall take precedence over availability.

---

# 10.17 Chapter Summary

This chapter defines the fault tolerance and high availability architecture of the I-AMDC. It specifies strategies for fault classification, containment, graceful degradation, recovery, offline operation, watchdog supervision, health monitoring, backup, and verification. These architectural mechanisms ensure that the system remains safe, reliable, and operational despite hardware, software, communication, or infrastructure failures.



# Chapter 11. Architecture Evaluation & Architectural Decision Records (ADR)

---

# 11.1 Purpose

This chapter documents the rationale behind major architectural decisions made during the design of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It also evaluates the architecture against key quality attributes and identifies known risks, trade-offs, and future evolution paths.

The objective is to ensure architectural transparency, maintainability, and long-term decision traceability.

---

# 11.2 Architecture Evaluation Objectives

The architecture is evaluated with respect to the following quality attributes:

- Safety
- Reliability
- Availability
- Security
- Performance
- Scalability
- Maintainability
- Modifiability
- Testability
- Interoperability

Each architectural decision is assessed based on its impact on these attributes.

---

# 11.3 Architectural Decision Record (ADR) Format

Each ADR shall include:

| Field              | Description                                   |
| ------------------ | --------------------------------------------- |
| ADR ID             | Unique identifier                             |
| Title              | Decision title                                |
| Status             | Proposed / Accepted / Superseded / Deprecated |
| Context            | Background and constraints                    |
| Decision           | Selected solution                             |
| Alternatives       | Other considered options                      |
| Consequences       | Positive and negative impacts                 |
| Related Components | Affected subsystems                           |

---

# 11.4 ADR-001 – Hybrid Industrial PC + STM32 Architecture

### Status

Accepted

### Context

The system requires:

- AI inference.
- Hospital information system integration.
- Deterministic real-time control.
- Hardware scalability.

### Decision

Use:

- Industrial PC for high-level software.
- STM32 for deterministic embedded control.

### Alternatives Considered

| Alternative        | Assessment                                                                      |
| ------------------ | ------------------------------------------------------------------------------- |
| PLC Only           | Limited flexibility for AI and complex application logic.                       |
| Industrial PC Only | Reduced determinism for direct hardware control.                                |
| Raspberry Pi Only  | Less suitable for industrial deployment and long-term reliability requirements. |

### Consequences

Advantages:

- Clear separation of concerns.
- Easier maintenance.
- Independent software and firmware evolution.

Disadvantages:

- Additional communication layer.
- Higher architectural complexity.

---

# 11.5 ADR-002 – Hardware Abstraction Layer

### Status

Accepted

### Decision

Introduce a dedicated Hardware Abstraction Layer between application services and embedded hardware.

### Alternatives

- Direct hardware access.
- Device-specific APIs.

### Consequences

Advantages:

- Hardware independence.
- Improved testing.
- Easier hardware replacement.

Trade-off:

- Additional software layer.
- Slight runtime overhead.

---

# 11.6 ADR-003 – Event-Driven Communication

### Status

Accepted

### Decision

Adopt event-driven communication for asynchronous operations.

### Alternatives

- Continuous polling.
- Pure request-response.

### Consequences

Advantages:

- Loose coupling.
- Better scalability.
- Reduced unnecessary communication.

Trade-off:

- More complex debugging.
- Event ordering must be managed.

---

# 11.7 ADR-004 – Face Recognition on Industrial PC

### Status

Accepted

### Context

Face recognition requires significant computational resources and periodic model updates.

### Decision

Execute AI inference on the Industrial PC rather than on the STM32.

### Consequences

Advantages:

- Higher inference performance.
- Support for larger AI models.
- Independent AI lifecycle.

Disadvantages:

- Requires communication between AI service and embedded controller.
- AI availability depends on Industrial PC health.

---

# 11.8 ADR-005 – Offline-Capable Operation

### Status

Accepted

### Decision

The cabinet shall continue selected operations during temporary loss of connectivity to enterprise systems.

### Consequences

Advantages:

- Higher operational availability.
- Reduced dependency on hospital network.

Trade-off:

- Synchronization complexity.
- Conflict resolution mechanisms required.

---

# 11.9 Architecture Trade-Off Analysis

| Decision           | Benefit                               | Cost                          |
| ------------------ | ------------------------------------- | ----------------------------- |
| Hybrid IPC + STM32 | Deterministic control + AI capability | Increased system complexity   |
| HAL                | Loose coupling                        | Additional abstraction        |
| Event Bus          | Scalability                           | More complex tracing          |
| Offline Mode       | Availability                          | Synchronization complexity    |
| Local Database     | Fast response                         | Data synchronization overhead |
| Microservices      | Independent deployment                | Operational complexity        |

---

# 11.10 Architecture Risks

| Risk                     | Potential Impact               | Mitigation                                    |
| ------------------------ | ------------------------------ | --------------------------------------------- |
| Industrial PC failure    | AI and application unavailable | Health monitoring, controlled recovery        |
| CAN bus failure          | Drawer communication loss      | Fault isolation, retries, diagnostics         |
| HIS downtime             | Synchronization interruption   | Offline mode, queued synchronization          |
| Firmware incompatibility | Device malfunction             | Version management and compatibility checks   |
| Database corruption      | Data inconsistency             | Backup, integrity checks, recovery procedures |

Risks shall be periodically reviewed as the system evolves.

---

# 11.11 Future Evolution

The architecture is intended to support future enhancements such as:

- Additional dispensing cabinet units.
- Mobile maintenance applications.
- Advanced AI-assisted medication verification.
- Predictive maintenance.
- Integration with IoT monitoring platforms.
- Cloud-based analytics (where organizational policy permits).
- Expanded interoperability with additional hospital systems.

Future changes should preserve the architectural principles established in this document.

---

# 11.12 Quality Attribute Assessment

| Quality Attribute | Architectural Support                           |
| ----------------- | ----------------------------------------------- |
| Safety            | Layer isolation, fail-safe design, auditability |
| Reliability       | Watchdogs, fault isolation, recovery strategies |
| Availability      | Offline mode, graceful degradation              |
| Security          | Defense in depth, RBAC, secure communication    |
| Performance       | Distributed processing, local execution         |
| Scalability       | Modular architecture, service separation        |
| Maintainability   | HAL, layered architecture, ADR documentation    |
| Testability       | Simulation support, interface abstraction       |
| Interoperability  | Standardized APIs, HL7/FHIR integration         |

This assessment provides qualitative evidence that the architecture addresses the primary non-functional requirements.

---

# 11.13 Architectural Compliance

Future implementation shall be evaluated against the following architectural rules:

- Layer dependency rules shall not be violated.
- Hardware access shall occur only through the HAL.
- Interfaces shall follow documented contracts.
- Security controls shall remain consistent across all trust boundaries.
- Architectural changes shall be reviewed and documented through new ADRs.

Compliance reviews should be conducted before major releases.

---

# 11.14 Lessons Learned

Key architectural lessons include:

- Early separation between business logic and hardware reduces long-term maintenance effort.
- Explicit interface contracts simplify parallel development across teams.
- Event-driven communication improves scalability but requires disciplined monitoring and observability.
- Offline capability significantly increases resilience but introduces synchronization complexity.
- Recording architectural decisions helps preserve design intent throughout the project lifecycle.

---

# 11.15 Chapter Summary

This chapter documents the major architectural decisions, evaluates their impact on key quality attributes, identifies architectural risks, and establishes governance for future evolution. The use of Architectural Decision Records (ADRs) provides traceability and preserves the rationale behind design choices, supporting long-term maintenance and informed evolution of the I-AMDC architecture.
