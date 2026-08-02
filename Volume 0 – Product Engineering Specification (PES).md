# Volume 0

# Product Engineering Specification (PES)

## Chapter 1. Product Definition

### 1.1 Product Name

**Intelligent Automated Medication Dispensing Cabinet (I-AMDC)**

---

### 1.2 Product Description

The Intelligent Automated Medication Dispensing Cabinet (I-AMDC) is a modular cyber-physical medical device designed to automate medication storage, inventory management, user authentication, and controlled medication dispensing within hospital environments.

Unlike conventional medication cabinets, the proposed system integrates industrial automation, embedded systems, computer vision, biometric authentication, and Hospital Information System (HIS) interoperability into a unified platform.

The cabinet operates as a decentralized point-of-care medication station capable of securely dispensing medications while maintaining a complete digital audit trail of every transaction.

---

### 1.3 Product Objectives

The primary objectives of the system are:

- Reduce medication dispensing errors.
- Increase medication security.
- Improve inventory accuracy.
- Reduce nursing workload.
- Support controlled substance management.
- Provide full traceability.
- Operate independently during temporary network failures.
- Integrate seamlessly with existing Hospital Information Systems.

---

### 1.4 Product Scope

The product includes the following subsystems:

### Hardware

- Modular medication cabinet
- Drawer modules
- Electronic locking system
- Embedded controller
- Industrial PC
- UPS subsystem
- Camera module
- RFID reader
- Face Recognition camera
- Barcode scanner
- Weight sensing modules
- Environmental sensors

---

### Software

- Cabinet Controller
- Inventory Management Engine
- Authentication Engine
- Device Manager
- Sensor Fusion Engine
- Audit Engine
- Maintenance Console
- Calibration Utility
- Pharmacy Dashboard
- REST API Gateway

---

### AI Components

- Face Recognition
- Passive Liveness Detection
- Barcode Recognition
- OCR
- Drug Recognition (Future)
- Inventory Verification

---

### Communication

- Ethernet
- TCP/IP
- REST API
- HL7
- FHIR
- CAN Bus
- USB
- UART
- RS485

---

### 1.5 Intended Users

Primary users include:

- Nurses
- Pharmacists
- Physicians
- Biomedical Engineers
- Hospital IT Administrators
- Maintenance Engineers
- System Administrators

---

### 1.6 Operating Environment

The cabinet is intended for indoor hospital deployment.

Typical installation locations include:

- Emergency Department
- Intensive Care Unit (ICU)
- Operating Room
- Pharmacy
- Inpatient Wards
- Outpatient Clinics

Environmental assumptions:

- Indoor operation only
- Stable AC power
- Ethernet connectivity
- Temperature-controlled hospital environment

---

### 1.7 Product Boundaries

The proposed system **includes**:

- Medication dispensing
- Medication inventory
- User authentication
- Local database
- Synchronization with HIS
- Audit logging
- Hardware control
- AI-assisted verification

The proposed system **does not include**:

- Electronic Medical Record (EMR)
- Hospital billing
- Pharmacy purchasing
- Clinical Decision Support System (CDSS)
- Drug interaction checking
- Hospital scheduling
- Laboratory Information System (LIS)

These functions remain the responsibility of external hospital information systems.

---

### 1.8 High-Level Product Architecture

```
                    Hospital Network                           │        ┌──────────────────┴──────────────────┐        │                                     │      HIS / EMR                         Pharmacy Server        │                                     │        └──────────────────┬──────────────────┘                           │                     Cabinet Controller                     (Industrial PC)                           │      ┌──────────────┬──────────────┬──────────────┐      │              │              │ Device Manager  Inventory Engine  Authentication      │              │              │      └──────────────┴──────────────┘                     │              Sensor Fusion Engine                     │              Embedded Controller                 (STM32 Master)                     │      ┌──────────────┼──────────────┐      │              │              │ Drawer MCU      Drawer MCU     Drawer MCU      │              │              │ Sensors       Solenoids      LEDs Loadcells     IR Sensors     Buttons
```

## 

                    Hospital Network
                           │
        ┌──────────────────┴──────────────────┐
        │                                     │
      HIS / EMR                         Pharmacy Server
        │                                     │
        └──────────────────┬──────────────────┘
                           │
                     Cabinet Controller
                     (Industrial PC)
                           │
      ┌──────────────┬──────────────┬──────────────┐
      │              │              │

 Device Manager  Inventory Engine  Authentication
      │              │              │
      └──────────────┴──────────────┘
                     │
              Sensor Fusion Engine
                     │
              Embedded Controller
                 (STM32 Master)
                     │
      ┌──────────────┼──────────────┐
      │              │              │
 Drawer MCU      Drawer MCU     Drawer MCU
      │              │              │
 Sensors       Solenoids      LEDs
 Loadcells     IR Sensors     Buttons

## 2.1 Introduction

This chapter defines the functional and non-functional requirements of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). These requirements establish the engineering baseline for subsequent mechanical, electrical, embedded, software, artificial intelligence, and system integration designs.

All engineering disciplines shall conform to the requirements defined in this document unless formally revised through the engineering change process.

---

# 2.2 Stakeholders

The product interacts with multiple stakeholders, each having distinct operational responsibilities and expectations.

| Stakeholder               | Primary Responsibilities                                            |
| ------------------------- | ------------------------------------------------------------------- |
| Nurse                     | Dispense medications according to physician orders                  |
| Pharmacist                | Restock medications, manage inventory, verify controlled substances |
| Physician                 | Prescribe medications through HIS/EMR                               |
| Biomedical Engineer       | Hardware maintenance and calibration                                |
| Hospital IT Administrator | System deployment, network management, and software maintenance     |
| System Administrator      | User management, access control, audit review                       |
| Manufacturer              | Firmware updates, hardware support, diagnostics                     |

---

# 2.3 Functional Requirements

The cabinet shall provide the following core functional capabilities.

## FR-001 User Authentication

The system shall authenticate users before allowing access to any medication storage compartment.

Supported authentication methods include:

- Face Recognition
- RFID Identification Card
- Username and Password
- Multi-factor Authentication (Future)

---

## FR-002 Authorization

The system shall determine user permissions based on assigned roles.

Typical roles include:

- Nurse
- Pharmacist
- Physician
- Biomedical Engineer
- Administrator

Authorization shall comply with the hospital's role-based access control (RBAC) policy.

---

## FR-003 Medication Dispensing

The system shall dispense only medications that have been authorized by the Hospital Information System.

Unauthorized drawer access shall be prohibited.

---

## FR-004 Inventory Management

The system shall continuously maintain inventory records including:

- Medication ID
- Storage Location
- Quantity
- Batch Number
- Expiration Date
- Inventory Status

Inventory updates shall occur automatically after every successful dispensing or restocking transaction.

---

## FR-005 Hardware Control

The system shall manage all cabinet hardware components, including:

- Drawer Locks
- Solenoids
- LEDs
- Barcode Scanner
- Cameras
- Weight Sensors
- Environmental Sensors
- UPS Status

---

## FR-006 Event Logging

Every critical event shall be recorded.

Examples include:

- User Login
- Authentication Failure
- Drawer Open
- Drawer Close
- Medication Dispensed
- Inventory Adjustment
- Alarm Triggered
- Firmware Update

Audit records shall be immutable.

---

## FR-007 Offline Operation

The cabinet shall continue operating during temporary network failures using locally synchronized data.

When network connectivity is restored, synchronization shall occur automatically.

---

## FR-008 HIS Integration

The cabinet shall exchange information with external Hospital Information Systems.

Supported operations include:

- Retrieve medication orders
- Update dispensing records
- Synchronize inventory
- Upload audit logs

---

## FR-009 Alarm Management

The system shall detect and report abnormal operating conditions, including:

- Unauthorized Access
- Drawer Jam
- Sensor Failure
- Low UPS Battery
- Temperature Alarm
- Communication Failure
- Inventory Mismatch

---

## FR-010 Maintenance Mode

Authorized maintenance personnel shall be able to:

- Test hardware
- Calibrate sensors
- Update firmware
- Execute diagnostics
- Review hardware logs

---

# 2.4 Non-Functional Requirements

## NFR-001 Reliability

The cabinet shall support continuous operation within hospital environments.

Target availability:

**≥ 99.9%**

---

## NFR-002 Performance

The cabinet shall satisfy the following response requirements.

| Operation           | Target |
| ------------------- | ------ |
| User Authentication | < 2 s  |
| Drawer Unlock       | < 1 s  |
| Inventory Update    | < 1 s  |
| Barcode Recognition | < 1 s  |
| Face Verification   | < 1 s  |
| HIS Synchronization | < 5 s  |

---

## NFR-003 Scalability

The architecture shall support:

- Additional drawer modules
- Additional sensor modules
- Refrigerated storage modules
- Multiple cabinet deployment
- Future AI modules

without requiring major software redesign.

---

## NFR-004 Maintainability

Hardware modules shall be independently replaceable.

Software modules shall support independent updates whenever technically feasible.

---

## NFR-005 Security

The product shall implement:

- Encrypted communication
- Role-Based Access Control (RBAC)
- Audit logging
- Secure credential storage
- Secure firmware update
- Device authentication

---

## NFR-006 Usability

The graphical user interface shall minimize operational complexity.

Routine medication dispensing shall require minimal user interaction after authentication.

---

## NFR-007 Availability

Temporary failures of external hospital systems shall not immediately interrupt cabinet operation.

The cabinet shall continue operating using local synchronized data.

---

## NFR-008 Extensibility

The architecture shall permit future integration of:

- Drug recognition AI
- Voice assistant
- Automatic robotic restocking
- Additional biometric methods
- Cloud analytics

without redesigning the system architecture.

---

# 2.5 External Interfaces

The cabinet shall interface with:

## Hardware

- Industrial PC
- STM32 Controller
- RFID Reader
- Cameras
- Barcode Scanner
- Load Cells
- Solenoid Locks
- Environmental Sensors
- UPS

---

## Software

- Hospital Information System
- Database Server
- Authentication Server
- Pharmacy Management System

---

## Communication

- Ethernet
- TCP/IP
- REST API
- CAN Bus
- UART
- USB
- RS485

---

# 2.6 Requirement Priorities

| Priority | Description                                               |
| -------- | --------------------------------------------------------- |
| Critical | Authentication, Dispensing, Drawer Control, Audit Logging |
| High     | Inventory Management, HIS Integration, Alarm Handling     |
| Medium   | Dashboard, Reporting, Maintenance Tools                   |
| Low      | Predictive Analytics, AI Optimization, Voice Assistance   |

---

# Chapter Summary

This chapter establishes the baseline requirements that govern the entire engineering lifecycle of the I-AMDC. All subsequent architecture, subsystem designs, implementation activities, and verification plans shall trace back to these functional and non-functional requirements. Requirement traceability will later be formalized in a **Requirements Traceability Matrix (RTM)** to ensure every requirement is implemented and validated.



# Volume 0 – Product Engineering Specification (PES)

# Chapter 3. System Constraints & Engineering Assumptions

---

# 3.1 Purpose

This chapter defines the engineering constraints and assumptions governing the design, implementation, integration, deployment, and maintenance of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC).

These constraints establish the permissible design space for all engineering disciplines.

---

# 3.2 Product Classification

The proposed system shall be classified as:

**Cyber-Physical Medical Device**

consisting of:

- Mechanical System
- Electrical System
- Embedded Control System
- Industrial Computing Platform
- AI-Based Vision System
- Enterprise Software System
- Hospital Integration Platform

The cabinet shall function as a decentralized Point-of-Care medication dispensing terminal.

---

# 3.3 Operational Constraints

The cabinet shall operate exclusively within controlled indoor hospital environments.

Operational assumptions include:

- Continuous indoor operation (24 hours/day)
- Stable hospital-grade AC power
- Controlled ambient temperature
- Controlled humidity
- Clean indoor environment
- Restricted physical access
- Professional medical operators

Outdoor operation is explicitly excluded.

---

# 3.4 Physical Constraints

The cabinet shall satisfy the following physical limitations.

## Installation

- Floor-mounted cabinet
- Indoor deployment only
- Standard hospital corridor accessibility
- Front-service maintenance
- Rear maintenance access where applicable

---

## Transportation

The cabinet shall support:

- Forklift transportation
- Pallet transportation
- Elevator transportation inside hospitals

---

## Expansion

The cabinet architecture shall allow future expansion through modular hardware without redesigning the base cabinet.

Supported future modules include:

- Auxiliary drawer cabinet
- Refrigerated cabinet
- Controlled substance cabinet
- Supply cabinet

---

# 3.5 Power Constraints

Primary input power:

- 100–240 VAC
- 50/60 Hz

Internal regulated buses:

- 24 VDC
- 12 VDC
- 5 VDC
- 3.3 VDC

The system shall support automatic transition to UPS power during mains failure.

---

# 3.6 Computing Constraints

The architecture shall separate computing responsibilities into two layers.

## High-Level Computing

Industrial PC responsibilities:

- User Interface
- Local Database
- AI Inference
- HIS Communication
- Device Management
- Business Logic
- Audit Logging

---

## Real-Time Embedded Control

Embedded Controller responsibilities:

- Drawer Control
- Lock Control
- LED Control
- Sensor Acquisition
- Motor Control
- Safety Monitoring
- Real-Time Scheduling

The embedded layer shall remain operational even if the industrial PC application is restarted.

---

# 3.7 Communication Constraints

The architecture shall support heterogeneous communication protocols.

## Internal Communication

- CAN Bus
- UART
- USB
- I²C
- SPI

---

## External Communication

- Ethernet
- TCP/IP
- REST API
- HTTPS

---

## Hospital Communication

- HL7 v2.x
- HL7 FHIR

---

The communication architecture shall permit protocol replacement without requiring redesign of unrelated subsystems.

---

# 3.8 Database Constraints

The cabinet shall maintain:

- Local operational database
- Local audit database
- Local configuration database

The cabinet shall continue operating during temporary loss of connection to the central hospital database.

Database synchronization shall occur automatically after network recovery.

---

# 3.9 Software Constraints

The application architecture shall follow modular software engineering principles.

Major software components shall be independently maintainable.

Recommended architectural pattern:

- Layered Architecture
- Domain-Driven Design (DDD)
- Microservice-compatible APIs
- Event-driven communication where appropriate

Business logic shall not directly access hardware devices without passing through an abstraction layer.

---

# 3.10 Embedded Constraints

Embedded firmware shall satisfy:

- Deterministic execution
- Interrupt-driven design
- Hardware abstraction
- Watchdog recovery
- Fault isolation
- Safe boot procedure

Blocking delays shall be minimized in production firmware.

---

# 3.11 Artificial Intelligence Constraints

AI shall be treated as an assistive subsystem rather than the primary safety mechanism.

Examples:

Face Recognition

✓ Authenticate user

×

Control drawer lock directly

---

Computer Vision

✓ Verify medication

×

Replace inventory database

---

All safety-critical decisions shall remain deterministic.

---

# 3.12 Security Constraints

The system shall enforce:

- Authentication before access
- Authorization before dispensing
- Encrypted communication
- Immutable audit logging
- Secure firmware updates
- Secure password storage
- Device authentication
- Session timeout

No anonymous hardware control shall be permitted.

---

# 3.13 Reliability Constraints

The cabinet shall tolerate failures of individual subsystems whenever feasible.

Examples:

Loss of Face Recognition

↓

Fallback to RFID

---

Network Failure

↓

Offline Mode

---

Barcode Failure

↓

Manual Verification

---

Camera Failure

↓

Restricted Operation

---

Single-component failure shall not necessarily result in complete cabinet shutdown.

---

# 3.14 Maintainability Constraints

The cabinet shall support:

- Line Replaceable Units (LRU)
- Independent firmware updates
- Independent software updates
- Remote diagnostics
- Local diagnostics
- Hardware self-test
- Calibration procedures

Routine maintenance shall not require complete cabinet disassembly.

---

# 3.15 Scalability Constraints

The architecture shall support future expansion including:

- Additional drawers
- Additional cameras
- Additional sensors
- Additional authentication devices
- Additional AI modules
- Multiple synchronized cabinets

without major architectural redesign.

---

# 3.16 Engineering Assumptions

The following assumptions apply throughout the project unless explicitly revised.

| ID     | Assumption                                                                              |
| ------ | --------------------------------------------------------------------------------------- |
| EA-001 | The cabinet operates within a secure hospital network.                                  |
| EA-002 | Hospital staff have valid user accounts and assigned roles.                             |
| EA-003 | HIS provides valid medication orders before dispensing.                                 |
| EA-004 | Power interruptions are temporary and mitigated by the UPS.                             |
| EA-005 | Network outages are intermittent, allowing later synchronization.                       |
| EA-006 | Preventive maintenance is performed according to schedule.                              |
| EA-007 | All hardware modules conform to their defined communication interfaces.                 |
| EA-008 | Expansion modules comply with the standard electrical and communication specifications. |

---

# Chapter Summary

This chapter defines the engineering boundaries within which the I-AMDC shall be developed. These constraints ensure consistency across mechanical, electrical, embedded, software, AI, and system integration activities while preserving modularity, safety, maintainability, and future scalability.



# Chapter 4. Product Technical Specifications

## 4.1 Purpose

This chapter defines the preliminary technical specifications of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). These specifications establish measurable engineering targets for product development, integration, and verification.

The values specified in this document represent design objectives for the prototype system and may be refined following subsystem validation and performance testing.

---

# 4.2 Product Configuration

The prototype shall consist of the following primary assemblies.

| Assembly              | Description                          |
| --------------------- | ------------------------------------ |
| Main Cabinet          | Structural frame and enclosure       |
| Industrial PC         | High-level computing platform        |
| Embedded Controller   | Real-time hardware control           |
| Smart Drawers         | Medication storage modules           |
| Authentication Module | Face recognition and RFID            |
| Vision Module         | Camera and barcode scanner           |
| Sensor Module         | Load cell, IR, environmental sensors |
| Power Module          | AC/DC conversion and UPS             |
| Communication Module  | Ethernet and fieldbus interfaces     |

---

# 4.3 Mechanical Specifications

| Parameter         | Target                               |
| ----------------- | ------------------------------------ |
| Cabinet Type      | Floor Standing                       |
| Cabinet Width     | 700–900 mm                           |
| Cabinet Depth     | 600–800 mm                           |
| Cabinet Height    | 1200–1800 mm                         |
| Frame Material    | Powder-coated steel                  |
| Drawer Material   | Steel + ABS                          |
| Service Access    | Front access, rear maintenance panel |
| Modular Expansion | Supported                            |

---

# 4.4 Storage Capacity

| Parameter                   | Target                                   |
| --------------------------- | ---------------------------------------- |
| Drawer Modules              | 8–24                                     |
| Medication Cells per Drawer | Configurable                             |
| Controlled Drug Drawer      | Supported                                |
| Refrigerated Module         | Optional                                 |
| Maximum Medication Types    | Prototype-defined during detailed design |

---

# 4.5 Electrical Specifications

| Parameter       | Target                 |
| --------------- | ---------------------- |
| Input Voltage   | 100–240 VAC            |
| Frequency       | 50/60 Hz               |
| Internal Bus    | 24 VDC                 |
| Logic Supply    | 5 VDC / 3.3 VDC        |
| Protection      | Fuse + Circuit Breaker |
| Emergency Power | UPS                    |

---

# 4.6 Computing Platform

## Industrial PC

| Parameter        | Target                    |
| ---------------- | ------------------------- |
| Operating System | Ubuntu LTS or Windows IoT |
| CPU              | x86-64 Multi-core         |
| RAM              | ≥ 16 GB                   |
| Storage          | ≥ 512 GB SSD              |
| Network          | Gigabit Ethernet          |

---

## Embedded Controller

| Parameter       | Target    |
| --------------- | --------- |
| MCU Family      | STM32     |
| RTOS            | FreeRTOS  |
| Communication   | CAN, UART |
| Firmware Update | Supported |
| Watchdog        | Enabled   |

---

# 4.7 Authentication Specifications

| Parameter                   | Target           |
| --------------------------- | ---------------- |
| Face Recognition            | Supported        |
| RFID                        | Supported        |
| Password Login              | Supported        |
| Multi-factor Authentication | Future extension |

---

# 4.8 Vision Specifications

| Parameter              | Target           |
| ---------------------- | ---------------- |
| Barcode Recognition    | Supported        |
| OCR                    | Supported        |
| Medication Recognition | Future extension |
| Inventory Verification | Supported        |

---

# 4.9 Sensor Specifications

| Sensor             | Purpose                |
| ------------------ | ---------------------- |
| Load Cell          | Inventory estimation   |
| IR Sensor          | Presence detection     |
| Door Sensor        | Drawer status          |
| Temperature Sensor | Cabinet monitoring     |
| Humidity Sensor    | Environment monitoring |

---

# 4.10 Communication Specifications

| Interface | Purpose                   |
| --------- | ------------------------- |
| Ethernet  | Hospital network          |
| CAN Bus   | Embedded communication    |
| UART      | Peripheral devices        |
| USB       | Cameras and scanners      |
| REST API  | HIS integration           |
| HL7/FHIR  | Clinical interoperability |

---

# 4.11 Performance Targets

| Parameter            | Design Target |
| -------------------- | ------------- |
| User Authentication  | ≤ 2 s         |
| Drawer Unlock        | ≤ 1 s         |
| Drawer Lock          | ≤ 1 s         |
| Inventory Update     | ≤ 1 s         |
| Barcode Scan         | ≤ 1 s         |
| Face Verification    | ≤ 1 s         |
| Local Database Query | ≤ 500 ms      |
| Device Startup       | ≤ 60 s        |

---

# 4.12 Reliability Targets

| Parameter          | Design Target |
| ------------------ | ------------- |
| Availability       | ≥ 99.9%       |
| Offline Operation  | Supported     |
| Automatic Recovery | Supported     |
| Fault Isolation    | Supported     |
| Watchdog Recovery  | Supported     |

---

# 4.13 Safety Features

The cabinet shall provide the following protective mechanisms:

- Electronic drawer locking
- Emergency mechanical override
- User authentication before dispensing
- Audit logging of critical operations
- Alarm notification for abnormal events
- UPS-assisted safe shutdown

---

# 4.14 Security Features

The system shall implement:

- Role-Based Access Control (RBAC)
- Encrypted communication
- Secure credential storage
- Session timeout
- Immutable audit logs
- Device authentication

---

# 4.15 Environmental Conditions

| Parameter             | Design Target                              |
| --------------------- | ------------------------------------------ |
| Installation          | Indoor hospital environment                |
| Operating Temperature | To be determined during hardware selection |
| Relative Humidity     | To be determined during hardware selection |
| IP Rating             | To be determined based on enclosure design |

---

# 4.16 Expandability

The architecture shall support future integration of:

- Additional drawer modules
- Refrigerated cabinet
- Automated robotic dispensing
- Drug recognition AI
- Cloud analytics
- Predictive maintenance
- Remote diagnostics

---

# 4.17 Verification Metrics

Each technical specification shall be verified through one or more of the following methods:

| Verification Method | Description                                          |
| ------------------- | ---------------------------------------------------- |
| Inspection          | Visual or dimensional verification                   |
| Analysis            | Engineering calculation or simulation                |
| Demonstration       | Functional operation under controlled conditions     |
| Test                | Quantitative measurement against acceptance criteria |

---

# Chapter Summary

This chapter establishes the preliminary technical targets for the I-AMDC prototype. These specifications provide measurable design objectives that guide subsystem development while remaining subject to refinement during detailed engineering and validation. Subsequent design documents shall maintain traceability to these specifications, and any deviation shall be documented through the engineering change process.



# Chapter 5. Operational Concept & Use Case Model

---

# 5.1 Purpose

This chapter defines how the Intelligent Automated Medication Dispensing Cabinet (I-AMDC) shall be operated throughout its lifecycle. It describes the interactions between human operators, hospital information systems, and cabinet subsystems under both normal and exceptional operating conditions.

The operational concept provides the foundation for subsequent software architecture, embedded control design, database modeling, and verification activities.

---

# 5.2 Operational Actors

The system interacts with the following actors.

| Actor                       | Description                                                        |
| --------------------------- | ------------------------------------------------------------------ |
| Nurse                       | Dispenses medications to patients                                  |
| Pharmacist                  | Restocks medications and manages inventory                         |
| Physician                   | Issues medication orders through the Hospital Information System   |
| Biomedical Engineer         | Performs maintenance, calibration, and diagnostics                 |
| Hospital IT Administrator   | Manages software deployment, user accounts, and system integration |
| System Administrator        | Configures cabinet policies, roles, and security                   |
| Hospital Information System | Provides medication orders and receives dispensing records         |

---

# 5.3 Operational States

The cabinet operates within several defined system states.

| State                 | Description                                     |
| --------------------- | ----------------------------------------------- |
| Startup               | Hardware initialization and system self-test    |
| Idle                  | Awaiting user interaction                       |
| Authentication        | User identity verification                      |
| Medication Dispensing | Authorized medication retrieval                 |
| Restocking            | Pharmacy inventory replenishment                |
| Maintenance           | Engineering diagnostics and calibration         |
| Synchronization       | Data exchange with hospital systems             |
| Offline Mode          | Temporary autonomous operation                  |
| Emergency Mode        | Controlled operation during abnormal conditions |
| Shutdown              | Safe system power-down                          |

Only one primary operational state shall be active at any given time.

---

# 5.4 Primary Operational Workflow

The standard medication dispensing process shall proceed as follows.

```
Nurse↓Authenticate↓Authentication Engine↓Retrieve Medication Order↓HIS Verification↓Inventory Validation↓Drawer Selection↓Unlock Drawer↓Medication Retrieval↓Inventory Update↓Audit Logging↓Drawer Lock↓Complete Transaction
```

---

# 5.5 Nurse Workflow

## Objective

Enable nurses to retrieve prescribed medications efficiently while minimizing medication errors.

### Workflow

1. Authenticate using Face Recognition or RFID.
2. Select assigned patient.
3. Retrieve active medication orders.
4. Select prescribed medication.
5. Cabinet identifies storage location.
6. Appropriate drawer unlocks.
7. Nurse removes medication.
8. Inventory is automatically updated.
9. Event is logged.
10. Drawer locks automatically.

---

# 5.6 Pharmacist Workflow

## Objective

Maintain inventory accuracy.

### Workflow

1. Authenticate.
2. Enter Restocking Mode.
3. Scan medication barcode.
4. Verify medication identity.
5. Verify lot number.
6. Verify expiration date.
7. Open designated drawer.
8. Place medication.
9. Inventory recalculated.
10. Synchronize inventory.

---

# 5.7 Biomedical Engineer Workflow

## Objective

Maintain cabinet hardware.

Available operations include:

- Sensor calibration
- Drawer diagnostics
- Lock testing
- Camera testing
- Firmware update
- Hardware replacement
- Communication diagnostics
- System logs
- UPS inspection

Medication dispensing is disabled during maintenance mode.

---

# 5.8 Hospital IT Workflow

Responsibilities include:

- Software deployment
- User management
- Role assignment
- Network configuration
- HIS integration
- Database backup
- Security monitoring

No direct hardware maintenance functions shall be available.

---

# 5.9 Emergency Workflow

The cabinet shall support predefined emergency procedures.

Examples include:

### Network Failure

```
Network Lost↓Offline Mode↓Local Database↓Continue Operation↓Automatic Synchronization
```

---

### Face Recognition Failure

```
Face Recognition Failed↓Fallback↓RFID Authentication↓Continue Operation
```

---

### Power Failure

```
AC Power Lost↓UPS Activated↓Safe Operation↓Graceful Shutdown
```

---

### Drawer Jam

```
Unlock Attempt↓Drawer Jam Detected↓Alarm↓Lock Remaining Drawers↓Notify Maintenance
```

---

# 5.10 Operational Modes

The cabinet shall support multiple operating modes.

| Mode        | Description                    |
| ----------- | ------------------------------ |
| Normal      | Routine medication dispensing  |
| Restocking  | Pharmacy inventory update      |
| Maintenance | Engineering diagnostics        |
| Calibration | Sensor calibration             |
| Emergency   | Restricted emergency operation |
| Offline     | Temporary autonomous operation |

Mode transitions shall require appropriate authorization.

---

# 5.11 High-Level Use Cases

| Use Case            | Primary Actor         |
| ------------------- | --------------------- |
| Login               | Nurse                 |
| Authenticate User   | Authentication System |
| Dispense Medication | Nurse                 |
| Restock Medication  | Pharmacist            |
| Verify Inventory    | Pharmacist            |
| Review Audit Logs   | Administrator         |
| Configure Cabinet   | Administrator         |
| Perform Calibration | Biomedical Engineer   |
| Update Firmware     | Biomedical Engineer   |
| Synchronize HIS     | Hospital Server       |

---

# 5.12 Exceptional Scenarios

The cabinet shall detect and respond to abnormal operating conditions.

Examples include:

- Authentication failure
- Medication mismatch
- Inventory discrepancy
- Sensor malfunction
- Communication timeout
- UPS failure
- Camera malfunction
- Drawer obstruction

Each abnormal event shall trigger:

1. Alarm generation
2. Event logging
3. Safe recovery procedure

---

# 5.13 Operational Objectives

The operational concept aims to achieve the following objectives:

- Reduce medication dispensing errors.
- Maintain inventory integrity.
- Protect controlled substances.
- Minimize clinician workload.
- Maintain continuous operation during temporary failures.
- Preserve complete transaction traceability.

---

# 5.14 Lifecycle Operation

The cabinet lifecycle consists of:

```
Installation↓Commissioning↓Calibration↓Normal Operation↓Preventive Maintenance↓Firmware Updates↓Hardware Replacement↓Decommissioning
```

---

# Chapter Summary

This chapter defines the operational behavior of the I-AMDC from the perspective of all system stakeholders. It establishes standardized workflows, operating modes, and exceptional procedures that serve as the foundation for software architecture, embedded firmware state machines, user interface design, and system verification.



# Chapter 6. System Functional Decomposition

---

# 6.1 Purpose

This chapter decomposes the Intelligent Automated Medication Dispensing Cabinet (I-AMDC) into hierarchical functional elements. The objective is to define **what the system must do**, independent of implementation details such as hardware, software, firmware, or mechanical design.

The functional hierarchy serves as the primary reference for subsystem allocation, architecture development, interface definition, and verification planning.

---

# 6.2 Level 0 Functional Model

The highest-level system function is:

```
I-AMDC│└── Secure Medication Management
```

The system exists to perform one mission:

> **Provide secure, accurate, traceable, and automated medication dispensing within a hospital environment.**

---

# 6.3 Level 1 Functional Decomposition

The overall mission is decomposed into nine primary functional domains.

```
I-AMDC│├── F1 Authentication Management├── F2 Medication Management├── F3 Inventory Management├── F4 Hardware Control├── F5 Device Management├── F6 System Administration├── F7 Hospital Integration├── F8 Monitoring & Diagnostics└── F9 Security & Audit
```

These Level-1 functions are independent from implementation technologies.

---

# F1 Authentication Management

Purpose:

Verify user identity and determine access permissions.

Subfunctions:

```
F1 Authentication├── F1.1 Face Recognition├── F1.2 RFID Authentication├── F1.3 Password Authentication├── F1.4 Multi-Factor Authentication├── F1.5 Session Management└── F1.6 Authorization (RBAC)
```

---

# F2 Medication Management

Purpose:

Control medication dispensing operations.

```
F2 Medication├── F2.1 Retrieve Prescription├── F2.2 Validate Order├── F2.3 Select Drawer├── F2.4 Unlock Drawer├── F2.5 Dispense Medication├── F2.6 Lock Drawer└── F2.7 Confirm Completion
```

---

# F3 Inventory Management

Purpose:

Maintain accurate medication inventory.

```
F3 Inventory├── F3.1 Stock Registration├── F3.2 Quantity Tracking├── F3.3 Lot Tracking├── F3.4 Expiration Tracking├── F3.5 Inventory Verification├── F3.6 Restocking└── F3.7 Inventory Synchronization
```

---

# F4 Hardware Control

Purpose:

Operate cabinet hardware safely.

```
F4 Hardware├── F4.1 Drawer Control├── F4.2 Lock Control├── F4.3 LED Control├── F4.4 Sensor Acquisition├── F4.5 Camera Control├── F4.6 Barcode Scanner├── F4.7 UPS Monitoring└── F4.8 Environmental Monitoring
```

---

# F5 Device Management

Purpose:

Manage all connected hardware devices.

```
F5 Device├── F5.1 Device Discovery├── F5.2 Health Monitoring├── F5.3 Firmware Version├── F5.4 Driver Management├── F5.5 Device Diagnostics└── F5.6 Fault Isolation
```

---

# F6 System Administration

Purpose:

Support system configuration and maintenance.

```
F6 Administration├── F6.1 User Management├── F6.2 Role Management├── F6.3 Configuration├── F6.4 Backup├── F6.5 Restore└── F6.6 Software Update
```

---

# F7 Hospital Integration

Purpose:

Exchange information with external hospital systems.

```
F7 Integration├── F7.1 HIS Connection├── F7.2 Prescription Retrieval├── F7.3 Dispensing Upload├── F7.4 Inventory Upload├── F7.5 Audit Upload└── F7.6 Synchronization
```

---

# F8 Monitoring & Diagnostics

Purpose:

Ensure continuous operation.

```
F8 Monitoring├── F8.1 System Health├── F8.2 Alarm Management├── F8.3 Event Monitoring├── F8.4 Calibration├── F8.5 Maintenance└── F8.6 Self-Test
```

---

# F9 Security & Audit

Purpose:

Protect assets and maintain accountability.

```
F9 Security├── F9.1 Audit Logging├── F9.2 Event Logging├── F9.3 Access Logging├── F9.4 Encryption├── F9.5 Secure Communication└── F9.6 Tamper Detection
```

---

# 6.4 Functional Allocation

The identified functions are allocated to engineering domains as follows.

| Function             | Software | Embedded | Mechanical | Electrical | AI  |
| -------------------- | -------- | -------- | ---------- | ---------- | --- |
| Authentication       | ✓        |          |            |            | ✓   |
| Medication           | ✓        | ✓        | ✓          | ✓          |     |
| Inventory            | ✓        |          |            |            | ✓   |
| Hardware Control     |          | ✓        | ✓          | ✓          |     |
| Device Management    | ✓        | ✓        |            |            |     |
| Administration       | ✓        |          |            |            |     |
| Hospital Integration | ✓        |          |            |            |     |
| Monitoring           | ✓        | ✓        |            | ✓          |     |
| Security             | ✓        | ✓        |            |            |     |

---

# 6.5 Functional Dependencies

The following dependency hierarchy shall be maintained.

```
Authentication        │        ▼Authorization        │        ▼Prescription Validation        │        ▼Inventory Validation        │        ▼Drawer Control        │        ▼Medication Dispensing        │        ▼Inventory Update        │        ▼Audit Logging
```

This sequence defines the nominal execution order for a standard dispensing transaction.

---

# 6.6 Functional Traceability

Each function shall satisfy the following traceability chain:

```
Requirement        │        ▼Function        │        ▼Subsystem        │        ▼Software/Firmware Module        │        ▼Test Case        │        ▼Verification Report
```

This ensures that every implemented capability can be traced back to an approved requirement and forward to verification evidence.

---

# Chapter Summary

This chapter establishes the functional architecture of the I-AMDC independently of implementation technologies. The functional hierarchy provides the basis for subsystem partitioning, interface definition, requirements traceability, and verification planning, ensuring that every engineering discipline works from a common functional model.



# Chapter 7. System Logical Architecture

---

# 7.1 Purpose

This chapter defines the logical architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). The logical architecture organizes system functions into interacting logical subsystems while remaining independent of implementation technologies, programming languages, hardware platforms, and deployment environments.

The logical architecture serves as the blueprint for subsequent software architecture, embedded firmware architecture, communication architecture, and system integration.

---

# 7.2 Architectural Principles

The logical architecture shall satisfy the following principles:

- Separation of concerns
- High cohesion within each subsystem
- Low coupling between subsystems
- Layered abstraction
- Modular extensibility
- Fault isolation
- Technology independence
- Interface-driven communication

No logical subsystem shall directly depend on the internal implementation of another subsystem.

---

# 7.3 Top-Level Logical Architecture

The I-AMDC shall be decomposed into nine primary logical subsystems.

```
                   I-AMDC                      │ ┌────────────────────┼────────────────────┐ │                    │                    │Presentation      Application        Infrastructure      │                 │                   │      │                 │                   │      ▼                 ▼                   ▼ User Interface   Business Services   Device Services                         │      ┌──────────────────┼──────────────────┐      │                  │                  │ Authentication    Inventory        Medication      │                  │                  │      ├──────────────────┼──────────────────┤      │                  │                  │ Device Manager     Audit Service     Integration      │      ▼ Embedded Controller
```

---

# 7.4 Presentation Layer

Purpose:

Provide human interaction with the cabinet.

Responsibilities:

- Login screen
- Patient search
- Medication selection
- Drawer status
- Inventory display
- Alarm notification
- Maintenance interface

The Presentation Layer shall not contain business logic.

---

# 7.5 Authentication Subsystem

Responsibilities:

- User authentication
- Session management
- Role verification
- Permission validation
- Authentication logging

Inputs:

- Face Recognition
- RFID
- Password

Outputs:

- Authenticated Session
- Authorization Result

---

# 7.6 Medication Management Subsystem

Responsibilities:

- Retrieve medication orders
- Validate prescriptions
- Select storage location
- Control dispensing workflow
- Confirm medication retrieval

Interfaces:

Consumes:

- Authentication
- Inventory

Produces:

- Dispensing Transaction
- Audit Event

---

# 7.7 Inventory Management Subsystem

Responsibilities:

- Medication registration
- Quantity tracking
- Batch management
- Expiration management
- Stock reconciliation
- Restocking operations

Interfaces:

Receives:

- Dispensing Result
- Restocking Result

Provides:

- Current Inventory
- Stock Availability

---

# 7.8 Hardware Abstraction Subsystem

Purpose:

Hide hardware-specific implementations.

Responsibilities:

- Drawer interface
- Lock interface
- Sensor interface
- Camera interface
- Barcode interface
- UPS interface

Business services shall never communicate directly with physical hardware.

---

# 7.9 Device Management Subsystem

Responsibilities:

- Device discovery
- Device registration
- Device health monitoring
- Driver management
- Firmware version tracking
- Fault reporting

Outputs:

- Device Status
- Health Report
- Alarm Events

---

# 7.10 Monitoring & Diagnostics Subsystem

Responsibilities:

- Self-test
- Health monitoring
- Performance monitoring
- Alarm generation
- Diagnostics
- Calibration management

The subsystem shall operate continuously during cabinet operation.

---

# 7.11 Audit & Logging Subsystem

Responsibilities:

- User activity logging
- Dispensing logging
- Inventory logging
- Security logging
- Error logging
- Diagnostic logging

Audit records shall be immutable and time-stamped.

---

# 7.12 Hospital Integration Subsystem

Responsibilities:

- Retrieve medication orders
- Upload dispensing transactions
- Synchronize inventory
- Synchronize users
- Exchange audit information

Supported logical interfaces:

- HIS
- EMR
- Pharmacy Information System
- Identity Provider

---

# 7.13 Security Subsystem

Responsibilities:

- Access control
- Encryption
- Secure communication
- Session timeout
- Credential management
- Tamper monitoring

The Security Subsystem shall support all other logical subsystems.

---

# 7.14 Logical Interaction Model

The nominal dispensing transaction shall follow the sequence below.

```
User │ ▼Presentation │ ▼Authentication │ ▼Medication Management │ ▼Inventory Management │ ▼Hardware Abstraction │ ▼Embedded Controller │ ▼Drawer Module │ ▼Inventory Update │ ▼Audit Logging │ ▼Hospital Integration
```

Each subsystem communicates only with adjacent logical layers through well-defined interfaces.

---

# 7.15 Cross-Cutting Services

The following services apply across multiple logical subsystems:

| Service        | Applies To                  |
| -------------- | --------------------------- |
| Authentication | All protected functions     |
| Authorization  | All restricted operations   |
| Logging        | All operational events      |
| Error Handling | All subsystems              |
| Configuration  | All configurable components |
| Monitoring     | Entire system               |
| Security       | Entire system               |

Cross-cutting services shall be reusable and centrally managed.

---

# 7.16 Logical Dependency Rules

The following dependency constraints shall be enforced:

- Presentation Layer shall depend only on Application Services.
- Application Services shall not directly access hardware.
- Hardware interaction shall occur exclusively through the Hardware Abstraction Subsystem.
- Embedded firmware shall not implement business logic.
- AI modules shall provide decision support but shall not directly actuate hardware without validation by the application layer.
- Hospital integration shall not bypass application services.

These rules reduce coupling and simplify maintenance.

---

# 7.17 Chapter Summary

This chapter defines the technology-independent logical architecture of the I-AMDC. It partitions system functionality into cohesive logical subsystems, establishes interaction rules, and defines dependency constraints. The logical architecture provides the foundation for transforming system requirements into concrete software, firmware, hardware, and communication architectures in subsequent design volumes.



# Chapter 8. Requirements Traceability Matrix (RTM)

---

# 8.1 Purpose

The Requirements Traceability Matrix (RTM) establishes bidirectional traceability between stakeholder requirements, system requirements, functional decomposition, logical subsystems, implementation components, and verification activities.

The RTM ensures that:

- Every approved requirement is implemented.
- Every implemented feature satisfies one or more approved requirements.
- Every requirement is verified through inspection, analysis, demonstration, or testing.
- Changes can be assessed for engineering impact.

---

# 8.2 Traceability Model

The project shall maintain the following traceability chain.

```
Stakeholder Need        │        ▼System Requirement (FR/NFR)        │        ▼System Function (F1–F9)        │        ▼Logical Subsystem        │        ▼Physical Subsystem        │        ▼Software / Firmware Module        │        ▼Verification Method        │        ▼Test Case        │        ▼Verification Report
```

Traceability shall be maintained throughout the product lifecycle.

---

# 8.3 Requirement Identification Scheme

Each requirement shall receive a unique identifier.

| Prefix | Description                         |
| ------ | ----------------------------------- |
| FR     | Functional Requirement              |
| NFR    | Non-Functional Requirement          |
| SR     | Security Requirement                |
| IR     | Integration Requirement             |
| HW     | Hardware Requirement                |
| SW     | Software Requirement                |
| FW     | Firmware Requirement                |
| AI     | Artificial Intelligence Requirement |

Example:

```
FR-001Authenticate User
```

---

# 8.4 Functional Allocation Matrix

| Requirement                 | Function | Logical Subsystem     |
| --------------------------- | -------- | --------------------- |
| FR-001 Authenticate User    | F1       | Authentication        |
| FR-002 Authorization        | F1       | Authentication        |
| FR-003 Dispense Medication  | F2       | Medication Management |
| FR-004 Inventory Management | F3       | Inventory Management  |
| FR-005 Hardware Control     | F4       | Hardware Abstraction  |
| FR-006 Event Logging        | F9       | Audit Service         |
| FR-007 Offline Operation    | F7       | Integration           |
| FR-008 HIS Integration      | F7       | Integration           |
| FR-009 Alarm Management     | F8       | Monitoring            |
| FR-010 Maintenance Mode     | F8       | Diagnostics           |

---

# 8.5 Logical-to-Physical Allocation

| Logical Subsystem     | Physical Allocation   |
| --------------------- | --------------------- |
| Presentation          | Industrial PC         |
| Authentication        | Industrial PC         |
| Inventory Engine      | Industrial PC         |
| Medication Management | Industrial PC         |
| Device Manager        | Industrial PC         |
| Audit Service         | Industrial PC         |
| Integration Service   | Industrial PC         |
| Hardware Abstraction  | Industrial PC + STM32 |
| Drawer Controller     | STM32                 |
| Lock Controller       | STM32                 |
| Sensor Manager        | STM32                 |
| CAN Communication     | STM32                 |
| UPS Monitor           | STM32                 |

---

# 8.6 Implementation Allocation

Each logical subsystem shall be implemented using one or more engineering components.

| Logical Component | Implementation            |
| ----------------- | ------------------------- |
| Authentication    | Backend Service + Face AI |
| Inventory         | Backend Service           |
| Medication        | Backend Service           |
| Device Manager    | Cabinet Controller        |
| Hardware Control  | Firmware                  |
| Drawer Control    | Firmware                  |
| Logging           | Database                  |
| Monitoring        | Background Service        |
| Integration       | REST/HL7 Gateway          |

---

# 8.7 Verification Mapping

Every requirement shall define a verification method.

| Verification Method | Description                         |
| ------------------- | ----------------------------------- |
| Inspection          | Visual review                       |
| Analysis            | Engineering analysis or calculation |
| Demonstration       | Functional demonstration            |
| Test                | Quantitative validation             |

Example:

| Requirement | Verification              |
| ----------- | ------------------------- |
| FR-001      | Functional Test           |
| FR-003      | System Test               |
| FR-004      | Database Validation       |
| FR-005      | Hardware Integration Test |
| NFR-001     | Reliability Test          |
| NFR-002     | Performance Benchmark     |

---

# 8.8 Requirement Coverage

No requirement shall remain unallocated.

Coverage targets:

| Item                  | Target |
| --------------------- | ------ |
| Requirement Coverage  | 100%   |
| Function Coverage     | 100%   |
| Test Coverage         | 100%   |
| Traceability Coverage | 100%   |

---

# 8.9 Change Impact Analysis

Engineering changes shall be assessed through the RTM.

Example:

```
Requirement Changed↓Affected Functions↓Affected Subsystems↓Affected Software↓Affected Firmware↓Affected Hardware↓Affected Tests↓Regression Testing
```

This process minimizes unintended side effects.

---

# 8.10 Configuration Management

Each requirement shall maintain version history.

Example:

| Requirement | Version | Status   |
| ----------- | ------- | -------- |
| FR-001      | 1.0     | Approved |
| FR-004      | 1.2     | Revised  |
| NFR-003     | 1.0     | Approved |

Requirement revisions shall be controlled through formal engineering change procedures.

---

# 8.11 Acceptance Criteria

A requirement shall be considered complete only when:

- It has been approved.
- It has been allocated to one or more system functions.
- It has been implemented.
- It has been verified.
- Evidence has been documented.
- Traceability has been confirmed.

---

# 8.12 Chapter Summary

The Requirements Traceability Matrix establishes end-to-end traceability from stakeholder needs to implementation and verification. It provides a structured mechanism for requirement management, impact analysis, verification planning, and configuration control, ensuring that the I-AMDC is developed in a systematic and auditable manner.
