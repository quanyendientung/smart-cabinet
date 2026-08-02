# Volume 2 – Mechanical System Design

# Chapter 1. Mechanical Architecture Overview

---

# 1.1 Purpose

This chapter presents the overall mechanical architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It defines the structural organization, modular philosophy, mechanical boundaries, and primary subsystems that constitute the cabinet.

The objective is to establish a scalable, maintainable, and manufacturable mechanical platform capable of supporting automated medication dispensing, embedded electronics, sensing systems, and future expansion.

---

# 1.2 Mechanical Design Objectives

The mechanical architecture shall satisfy the following objectives:

- Modular construction
- Structural rigidity
- Easy maintenance
- Rapid assembly
- High reliability
- Industrial manufacturability
- Scalability for different cabinet sizes
- Safe human interaction
- Efficient cable routing
- Easy component replacement

---

# 1.3 Mechanical Design Philosophy

The cabinet follows a modular architecture.

Instead of treating the cabinet as one monolithic structure, it is divided into replaceable mechanical modules.

Advantages include:

- simplified manufacturing,
- easier maintenance,
- reduced downtime,
- scalable configurations,
- independent subsystem upgrades.

---

# 1.4 Mechanical System Boundary

The mechanical system consists of all load-bearing and motion-related structures.

```
Mechanical System├── Cabinet Frame├── Drawer Modules├── Lock Modules├── Sensor Mounting├── Camera Mounting├── Electronics Enclosure├── Power Compartment├── Cable Management├── Service Panels└── External Housing
```

---

# 1.5 Mechanical Architecture

```
                 Cabinet────────────────────────────────Top Module• Camera• Lighting• UI────────────────────────────────Middle Module• Drawers• Locks• Sensors────────────────────────────────Bottom Module• Electronics• Power Supply• UPS────────────────────────────────Rear Module• Cooling• Cable Routing• Maintenance Access
```

The modular layout separates user interaction from electronics and power infrastructure.

---

# 1.6 Mechanical Functional Decomposition

The cabinet is decomposed into major mechanical functions.

| Function               | Mechanical Component |
| ---------------------- | -------------------- |
| Structural Support     | Aluminum frame       |
| Medication Storage     | Drawer system        |
| Physical Security      | Lock mechanism       |
| Sensor Positioning     | Mounting brackets    |
| Vision Support         | Camera mount         |
| Electronics Protection | Enclosure            |
| Cooling                | Ventilation system   |
| Serviceability         | Access panels        |

---

# 1.7 Mechanical Module Hierarchy

```
Cabinet├── Structural Module├── Drawer Module├── Electronics Module├── Power Module├── Vision Module├── Maintenance Module└── Safety Module
```

Each module shall be removable with minimal impact on neighboring modules.

---

# 1.8 Structural Layout

The structural frame supports:

- static loads,
- drawer operation,
- electronics,
- maintenance activities,
- transportation loads.

The frame shall maintain alignment under normal operating conditions.

---

# 1.9 Mechanical Interfaces

Each module shall expose standardized interfaces.

Examples:

| Module      | Interface                 |
| ----------- | ------------------------- |
| Drawer      | Mounting rails            |
| Electronics | DIN rail / mounting plate |
| Camera      | Adjustable bracket        |
| Lock        | Standard mounting holes   |
| Sensor      | Modular fixture           |
| Side Panels | Fastener interface        |

Interface standardization enables interchangeable modules.

---

# 1.10 Accessibility

Maintenance accessibility shall be considered during mechanical design.

The following components should be accessible without full cabinet disassembly:

- STM32 controller
- Industrial PC
- Power supply
- UPS
- Lock assemblies
- Drawer modules
- Cameras
- Barcode scanner
- RFID reader

---

# 1.11 Maintainability

Mechanical maintenance objectives include:

- rapid drawer replacement,
- tool-minimized servicing,
- modular electronics replacement,
- front and rear maintenance access,
- simplified cable routing,
- standardized fasteners.

Preventive maintenance shall require minimal system downtime.

---

# 1.12 Scalability

The architecture shall support multiple cabinet configurations.

Examples:

```
Small Cabinet4 Drawers↓Medium Cabinet8 Drawers↓Large Cabinet16 Drawers↓Hospital Cabinet ClusterMultiple Cabinets
```

The structural architecture shall remain consistent across all configurations.

---

# 1.13 Mechanical Design Principles

The design shall prioritize:

- modularity,
- manufacturability,
- structural robustness,
- ergonomic access,
- standardized interfaces,
- minimized part count,
- repeatable assembly,
- serviceability.

---

# 1.14 Design Assumptions

The mechanical architecture assumes:

- Indoor hospital environment.
- Controlled temperature and humidity.
- Level floor installation.
- Periodic preventive maintenance.
- Qualified service personnel for repairs.

Environmental assumptions shall be validated during deployment.

---

# 1.15 Chapter Summary

This chapter establishes the overall mechanical architecture of the I-AMDC by defining its modular organization, structural hierarchy, subsystem decomposition, mechanical interfaces, maintainability strategy, and scalability. These architectural principles provide the foundation for detailed mechanical design in the following chapters.



# Volume 2 – Mechanical System Design

# Chapter 2. Mechanical Requirements & Design Constraints

---

# 2.1 Purpose

This chapter defines the mechanical engineering requirements and design constraints for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). These requirements establish the basis for structural design, component selection, manufacturability, safety, maintenance, and future scalability.

All subsequent mechanical design decisions shall be traceable to the requirements defined in this chapter.

---

# 2.2 Mechanical Design Inputs

The mechanical architecture shall satisfy requirements originating from multiple engineering disciplines.

```
System Requirements        │        ▼Mechanical Requirements        │ ┌──────┼────────┐ ▼      ▼        ▼Structure Storage Serviceability        │        ▼CAD Design        │        ▼Prototype
```

System Requirements
        │
        ▼
Mechanical Requirements
        │
 ┌──────┼────────┐
 ▼      ▼        ▼
Structure Storage Serviceability
        │
        ▼
CAD Design
        │
        ▼
Prototype

---

# 2.3 Functional Requirements

The cabinet shall provide the following mechanical functions.

| Requirement ID | Requirement                              |
| -------------- | ---------------------------------------- |
| MR-001         | Store medications securely.              |
| MR-002         | Support automated dispensing operations. |
| MR-003         | Protect embedded electronics.            |
| MR-004         | Allow maintenance access.                |
| MR-005         | Support sensor installation.             |
| MR-006         | Support vision system installation.      |
| MR-007         | Protect users from moving components.    |
| MR-008         | Prevent unauthorized physical access.    |

---

# 2.4 Structural Requirements

The cabinet structure shall:

- support all installed equipment,
- maintain dimensional stability,
- resist deformation during normal operation,
- withstand transportation and installation loads,
- provide sufficient rigidity for precise drawer alignment.

Structural analysis shall verify compliance.

---

# 2.5 Load Requirements

Mechanical loads include:

| Load Type           | Source                           |
| ------------------- | -------------------------------- |
| Dead Load           | Cabinet structure                |
| Equipment Load      | Industrial PC, UPS, Power Supply |
| Drawer Load         | Stored medications               |
| Maintenance Load    | Service personnel interaction    |
| Dynamic Load        | Drawer operation                 |
| Transportation Load | Handling and relocation          |

The design shall account for the combined effects of these loads.

---

# 2.6 Dimensional Constraints

The cabinet dimensions shall consider:

- hospital room accessibility,
- doorway clearance,
- maintenance space,
- operator ergonomics,
- installation environment.

Detailed dimensions will be specified during detailed design.

---

# 2.7 Material Requirements

Candidate materials include:

| Component         | Candidate Material              |
| ----------------- | ------------------------------- |
| Structural Frame  | Aluminum extrusion 2020 / 3030  |
| External Panels   | Powder-coated steel or aluminum |
| Drawer Body       | Sheet steel or aluminum         |
| Internal Brackets | Aluminum                        |
| Covers            | ABS or polycarbonate            |
| Fasteners         | Stainless steel                 |

Final material selection shall consider strength, corrosion resistance, manufacturability, cost, and cleaning requirements.

---

# 2.8 Ergonomic Requirements

The mechanical design shall support safe and efficient human interaction.

Requirements include:

- Comfortable operating height.
- Clear visibility of the user interface.
- Easy drawer access.
- Reduced bending and reaching.
- Accessible maintenance panels.
- Safe edge treatment.

The design shall consider the intended user population and clinical workflow.

---

# 2.9 Serviceability Requirements

Mechanical servicing shall support:

- rapid drawer replacement,
- lock replacement,
- camera adjustment,
- electronics replacement,
- cable inspection,
- sensor calibration.

Routine maintenance shall minimize cabinet downtime.

---

# 2.10 Manufacturing Requirements

The cabinet shall be designed for efficient manufacturing.

Design objectives include:

- standardized components,
- reduced part count,
- simple fabrication,
- repeatable assembly,
- minimized machining,
- commercially available hardware.

Design for Manufacturing and Assembly (DFMA) principles shall be applied.

---

# 2.11 Safety Requirements

Mechanical safety shall include:

- pinch-point reduction,
- rounded exposed edges,
- controlled drawer motion,
- secure locking,
- stable center of gravity,
- protected electrical compartment.

Mechanical hazards shall be identified during design review.

---

# 2.12 Environmental Requirements

The cabinet is intended for indoor hospital environments.

Design considerations include:

- Moderate temperature variations.
- Relative humidity within hospital operating conditions.
- Dust protection appropriate for indoor clinical use.
- Resistance to routine cleaning and disinfection procedures.

Environmental limits shall be finalized according to deployment specifications.

---

# 2.13 Maintainability Requirements

Maintenance objectives include:

| Requirement            | Objective                    |
| ---------------------- | ---------------------------- |
| Preventive Maintenance | Simplified procedures        |
| Corrective Maintenance | Modular replacement          |
| Inspection             | Easy access                  |
| Cleaning               | Removable panels             |
| Calibration            | Accessible adjustment points |

The cabinet shall facilitate scheduled maintenance without major disassembly.

---

# 2.14 Reliability Requirements

Mechanical components shall be selected to support long-term operation.

Examples include:

- industrial-grade drawer slides,
- durable hinges,
- corrosion-resistant fasteners,
- wear-resistant locking mechanisms.

Target service life and maintenance intervals shall be defined during detailed engineering and supplier selection.

---

# 2.15 Scalability Requirements

The mechanical platform shall support future expansion.

Examples:

```
Base Cabinet↓Additional Drawers↓Additional Sensor Modules↓Additional Vision Modules↓Multiple Cabinet Deployment
```

Expansion shall not require redesign of the core structural frame where practical.

---

# 2.16 Cross-Disciplinary Constraints

Mechanical design shall accommodate:

| Discipline | Constraint                             |
| ---------- | -------------------------------------- |
| Electrical | Cable routing and enclosure space      |
| Embedded   | PCB mounting and controller access     |
| Software   | Device accessibility for maintenance   |
| AI Vision  | Stable camera positioning              |
| Networking | Communication hardware installation    |
| Safety     | Emergency access and service clearance |

Mechanical decisions shall be coordinated across disciplines.

---

# 2.17 Requirement Traceability

Every mechanical requirement shall be traceable.

```
System Requirement↓Mechanical Requirement↓Mechanical Design↓CAD Model↓Prototype↓Verification Test
```

System Requirement

↓

Mechanical Requirement

↓

Mechanical Design

↓

CAD Model

↓

Prototype

↓

Verification Test

This traceability supports verification, validation, and future design changes.

---

# 2.18 Chapter Summary

This chapter defines the engineering requirements and design constraints governing the mechanical architecture of the I-AMDC. It establishes the functional, structural, ergonomic, manufacturing, safety, environmental, and maintainability requirements that guide all subsequent mechanical design activities. These requirements provide a traceable engineering foundation for detailed CAD development and mechanical verification.



# Chapter 3. Modular Cabinet Architecture

---

# 3.1 Purpose

This chapter defines the modular mechanical architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the decomposition of the cabinet into independently designed, manufactured, assembled, and serviced modules.

The modular architecture aims to simplify manufacturing, maintenance, scalability, and future product evolution while preserving structural integrity and functional independence.

---

# 3.2 Modular Design Philosophy

The cabinet adopts a modular design strategy based on the following principles:

- Functional separation.
- Standardized interfaces.
- Independent maintenance.
- Simplified assembly.
- Component interchangeability.
- Future expandability.

Each module performs a distinct mechanical function while minimizing dependencies on adjacent modules.

---

# 3.3 Mechanical Module Hierarchy

```
I-AMDC Cabinet│├── Structural Module├── Drawer Module├── Lock Module├── Electronics Module├── Power Module├── Vision Module├── User Interface Module├── Cooling Module├── Cable Management Module└── Maintenance Module
```

Each module shall have clearly defined mechanical boundaries and standardized mounting interfaces.

---

# 3.4 Cabinet Modular Layout

```
┌──────────────────────────────────────┐│ User Interface Module                ││ LCD • RFID • Camera • LED            │├──────────────────────────────────────┤│ Drawer Module                        ││ Drawer 1                             ││ Drawer 2                             ││ Drawer 3                             ││ Drawer N                             │├──────────────────────────────────────┤│ Electronics Module                   ││ IPC • STM32 • Drivers                │├──────────────────────────────────────┤│ Power Module                         ││ PSU • UPS • Protection               │└──────────────────────────────────────┘
```

This layered arrangement separates user interaction, storage, electronics, and power systems.

---

# 3.5 Structural Module

The Structural Module forms the primary load-bearing framework of the cabinet.

Primary responsibilities include:

- Supporting all cabinet modules.
- Maintaining dimensional stability.
- Providing mounting interfaces.
- Resisting transportation loads.
- Preserving drawer alignment.

The structural frame shall remain unchanged across cabinet variants where practical.

---

# 3.6 Drawer Module

Each drawer module shall function as a self-contained mechanical assembly.

Typical components include:

- Drawer body.
- Linear guide rails.
- Lock mechanism.
- Medication compartment.
- Weight sensor mounting.
- Position sensor.
- LED indicator.

Each drawer shall be individually removable without requiring disassembly of adjacent drawers.

---

# 3.7 Electronics Module

The Electronics Module houses the primary control hardware.

Components include:

- Industrial PC.
- STM32 controller.
- Communication interfaces.
- Relay boards (if applicable).
- Power distribution board.

The module shall be mechanically isolated from medication storage areas.

---

# 3.8 Power Module

The Power Module contains:

- AC input.
- Switching power supply.
- UPS.
- Circuit protection.
- Grounding system.

The module shall be physically separated from low-voltage electronics where required by electrical design.

---

# 3.9 Vision Module

The Vision Module provides mechanical support for imaging devices.

Typical components include:

| Component            | Function              |
| -------------------- | --------------------- |
| Camera Mount         | Stable positioning    |
| Lighting Bracket     | Uniform illumination  |
| Protective Cover     | Mechanical protection |
| Adjustment Mechanism | Camera alignment      |

The design shall allow camera calibration without structural modification.

---

# 3.10 User Interface Module

The User Interface Module consists of:

- Touch display.
- RFID reader.
- Status LEDs.
- Speaker (optional).
- Emergency controls.

The module shall be positioned to maximize operator accessibility and visibility.

---

# 3.11 Cable Management Module

Cable routing shall be integrated into the cabinet architecture.

Requirements include:

- Separation of power and signal cables.
- Protected routing paths.
- Strain relief.
- Cable identification.
- Service loops for maintenance.

Cable management shall not obstruct airflow or drawer movement.

---

# 3.12 Maintenance Module

Maintenance features include:

- Rear access panel.
- Removable side covers.
- Electronics service door.
- Cable inspection points.
- Modular mounting plates.

Routine maintenance shall be achievable with minimal cabinet disassembly.

---

# 3.13 Module Interfaces

Each module shall define standardized interfaces.

| Module      | Mechanical Interface         |
| ----------- | ---------------------------- |
| Drawer      | Linear rail + mounting plate |
| Electronics | DIN rail / mounting plate    |
| Power       | Bolted frame interface       |
| Vision      | Adjustable bracket           |
| UI          | Front panel mounting         |
| Cooling     | Fan bracket                  |

Interface dimensions shall be standardized across cabinet variants.

---

# 3.14 Module Independence

Modules shall be designed to minimize interdependence.

Examples:

- Drawer replacement shall not require removal of the electronics module.
- Camera adjustment shall not affect the UI assembly.
- Power module servicing shall not disturb medication storage.
- Cable replacement shall not require frame disassembly.

This reduces maintenance time and simplifies future upgrades.

---

# 3.15 Scalability Strategy

The modular architecture supports multiple product configurations.

```
Compact Cabinet│├── 4 Drawers├── Single Camera└── Basic Electronics↓Standard Cabinet│├── 8 Drawers├── Dual Camera└── UPS↓Large Cabinet│├── 16 Drawers├── Multiple Sensor Modules└── Expanded Electronics↓Cabinet Cluster│├── Shared Network├── Independent Electronics└── Central Management
```

A common mechanical platform reduces redesign effort across product families.

---

# 3.16 Assembly Strategy

Recommended assembly sequence:

```
Structural Frame        │        ▼Power Module        │        ▼Electronics Module        │        ▼Cable Routing        │        ▼Drawer Modules        │        ▼Vision Module        │        ▼User Interface Module        │        ▼Functional Inspection
```

This sequence minimizes rework and simplifies manufacturing.

---

# 3.17 Design Guidelines

The modular architecture shall:

- Maximize use of standardized components.
- Minimize custom-machined parts.
- Reduce assembly complexity.
- Enable parallel manufacturing of modules.
- Facilitate field replacement of failed modules.
- Support future product variants with minimal structural redesign.

---

# 3.18 Chapter Summary

This chapter defines the modular mechanical architecture of the I-AMDC by decomposing the cabinet into independent functional modules with standardized interfaces. The resulting architecture supports efficient manufacturing, simplified maintenance, scalable product configurations, and future system evolution while maintaining structural integrity and functional independence.



# Chapter 4. Cabinet Frame Design

---

# 4.1 Purpose

This chapter defines the structural frame design of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It describes the structural concept, load-bearing elements, material selection criteria, assembly methods, and design considerations necessary to provide a rigid, maintainable, and manufacturable cabinet structure.

The frame serves as the primary mechanical backbone supporting all cabinet modules throughout the product lifecycle.

---

# 4.2 Design Objectives

The cabinet frame shall:

- Support all mechanical and electrical modules.
- Maintain structural rigidity.
- Preserve drawer alignment.
- Resist transportation and operational loads.
- Allow modular assembly.
- Facilitate maintenance.
- Support future cabinet expansion.

---

# 4.3 Structural Configuration

The cabinet frame consists of:

```
Cabinet Frame├── Vertical Columns├── Top Frame├── Bottom Frame├── Horizontal Cross Members├── Drawer Support Rails├── Electronics Mounting Frame├── Rear Maintenance Frame└── Side Reinforcement Members
```

Cabinet Frame

├── Vertical Columns
├── Top Frame
├── Bottom Frame
├── Horizontal Cross Members
├── Drawer Support Rails
├── Electronics Mounting Frame
├── Rear Maintenance Frame
└── Side Reinforcement Members

The structural configuration shall provide sufficient stiffness while minimizing unnecessary material usage.

---

# 4.4 Structural Load Path

The primary load path is illustrated below.

```
Top Module      │      ▼Vertical Columns      │      ▼Horizontal Members      │      ▼Bottom Frame      │      ▼Leveling Feet / Casters      │      ▼Floor
```

Top Module
      │
      ▼
Vertical Columns
      │
      ▼
Horizontal Members
      │
      ▼
Bottom Frame
      │
      ▼
Leveling Feet / Casters
      │
      ▼
Floor

Dynamic loads generated during drawer operation shall be transferred through the structural frame without excessive deformation.

---

# 4.5 Material Selection

Candidate materials are evaluated based on engineering criteria.

| Material           | Advantages                                | Limitations                      |
| ------------------ | ----------------------------------------- | -------------------------------- |
| Aluminum Extrusion | Lightweight, modular, corrosion resistant | Higher material cost             |
| Welded Steel       | High rigidity, lower material cost        | Heavier, less modular            |
| Stainless Steel    | Excellent corrosion resistance            | High cost, difficult fabrication |

Material selection shall consider:

- Structural performance
- Manufacturability
- Cost
- Corrosion resistance
- Availability
- Maintenance

---

# 4.6 Structural Connections

Typical connection methods include:

| Connection         | Application              |
| ------------------ | ------------------------ |
| Corner Brackets    | Extrusion joints         |
| Bolted Connections | Modular assembly         |
| Rivets             | Sheet metal panels       |
| Welded Joints      | Steel frame alternatives |
| Threaded Inserts   | Service panels           |

Mechanical joints shall withstand operational vibration without loosening under normal service conditions.

---

# 4.7 Drawer Mounting Structure

The frame shall provide dedicated mounting interfaces for each drawer module.

Requirements include:

- Accurate rail alignment.
- Repeatable positioning.
- Replaceable mounting brackets.
- Independent drawer installation.
- Adjustable alignment where necessary.

Misalignment shall not accumulate across multiple drawer positions.

---

# 4.8 Electronics Mounting Structure

The electronics compartment shall provide mounting interfaces for:

- Industrial PC.
- STM32 Controller.
- Power Supply.
- Communication Modules.
- Terminal Blocks.
- Wiring Channels.

Electronics shall be isolated from medication storage areas.

---

# 4.9 Power Module Support

The structural frame shall support:

- UPS.
- Power Supply Unit.
- AC Distribution.
- Circuit Protection Components.

The power compartment shall maintain sufficient clearance for installation, cooling, and maintenance.

---

# 4.10 Stability Considerations

Structural stability shall be maintained during:

- Full drawer loading.
- Simultaneous drawer extension (according to operational policy).
- Transportation.
- Maintenance.

Design measures may include:

- Low center of gravity.
- Wider base dimensions.
- Floor anchoring.
- Anti-tip mechanisms.

The required strategy shall be validated through engineering analysis.

---

# 4.11 Deflection Control

Structural deflection shall be limited to preserve:

- Drawer alignment.
- Lock engagement.
- Sensor positioning.
- Camera calibration.
- Door operation.

Allowable deflection limits shall be defined during detailed structural analysis and verified through calculation or finite element analysis (FEA).

---

# 4.12 Manufacturing Considerations

The frame shall be designed for efficient production.

Objectives include:

- Standard profile lengths.
- Minimal custom machining.
- Repeatable fabrication.
- Modular subassemblies.
- Simplified inspection.

The design shall support Design for Manufacturing and Assembly (DFMA) principles.

---

# 4.13 Maintenance Considerations

The frame shall allow:

- Removal of drawer modules.
- Electronics replacement.
- Cable inspection.
- Sensor servicing.
- Access to fasteners.
- Cleaning of internal compartments.

Routine maintenance shall not require structural disassembly.

---

# 4.14 Structural Verification

Structural verification activities include:

| Verification Method           | Objective                     |
| ----------------------------- | ----------------------------- |
| Static Load Analysis          | Verify structural strength    |
| Deflection Analysis           | Verify stiffness              |
| Finite Element Analysis (FEA) | Evaluate stress distribution  |
| Assembly Inspection           | Confirm dimensional accuracy  |
| Prototype Load Test           | Validate physical performance |

Verification shall confirm compliance with mechanical requirements defined in Chapter 2.

---

# 4.15 Risks and Design Trade-offs

| Design Decision    | Benefit              | Trade-off                |
| ------------------ | -------------------- | ------------------------ |
| Aluminum Extrusion | Modular, lightweight | Higher material cost     |
| Welded Steel       | High rigidity        | Reduced modularity       |
| Bolted Assembly    | Easy maintenance     | More fasteners to manage |
| Reinforced Frame   | Improved stiffness   | Increased weight         |

Design choices shall balance structural performance, manufacturability, and lifecycle cost.

---

# 4.16 Chapter Summary

This chapter defines the structural frame design of the I-AMDC, including structural configuration, load paths, material selection criteria, connection methods, stability considerations, manufacturability, maintenance, and verification. The frame provides the mechanical foundation upon which all cabinet modules are integrated and supports safe, reliable operation throughout the system lifecycle.



# Chapter 5. Drawer System Design

---

# 5.1 Purpose

This chapter defines the mechanical design of the drawer system for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the structural configuration, motion mechanism, storage layout, sensor integration, locking interfaces, and maintenance considerations for each drawer module.

The drawer system serves as the primary interface between healthcare personnel and the medication storage system.

---

# 5.2 Functional Objectives

Each drawer shall:

- Securely store medications.
- Enable controlled access.
- Support automatic locking.
- Allow accurate inventory monitoring.
- Integrate sensing components.
- Support rapid maintenance.
- Operate reliably throughout its service life.

---

# 5.3 Drawer Assembly

Each drawer consists of the following assemblies.

```
Drawer Module├── Drawer Housing├── Front Panel├── Internal Medication Tray├── Linear Slide Rails├── Lock Interface├── Weight Sensor Mount├── Position Sensor Mount├── LED Module└── Fastening Hardware
```

Drawer Module

├── Drawer Housing
├── Front Panel
├── Internal Medication Tray
├── Linear Slide Rails
├── Lock Interface
├── Weight Sensor Mount
├── Position Sensor Mount
├── LED Module
└── Fastening Hardware

Each assembly shall be replaceable independently where practical.

---

# 5.4 Drawer Structure

```
Front View+---------------------------+| Drawer Front Panel        |+---------------------------+Top View+-------------------------------------+| Medication Tray                     ||                                     ||  Compartments                       ||                                     |+-------------------------------------+Bottom View+-------------------------------------+| Sensor Mount                        || Rail Interface                      || Lock Interface                      |+-------------------------------------+
```

Front View

+---------------------------+
| Drawer Front Panel        |
+---------------------------+

Top View

+-------------------------------------+
| Medication Tray                     |
|                                     |
|  Compartments                       |
|                                     |
+-------------------------------------+

Bottom View

+-------------------------------------+
| Sensor Mount                        |
| Rail Interface                      |
| Lock Interface                      |
+-------------------------------------+

The structural design shall provide sufficient rigidity while minimizing weight.

---

# 5.5 Medication Tray Design

The medication tray shall:

- Organize medications.
- Prevent unintended mixing.
- Support removable dividers.
- Allow easy cleaning.
- Enable rapid inventory inspection.

Possible configurations include:

| Configuration       | Application              |
| ------------------- | ------------------------ |
| Fixed Compartments  | Standard medications     |
| Adjustable Dividers | Variable package sizes   |
| Removable Tray      | Maintenance and cleaning |

---

# 5.6 Linear Motion System

The drawer shall move using industrial-grade linear guide rails.

Candidate technologies:

| Type               | Advantages               | Limitations               |
| ------------------ | ------------------------ | ------------------------- |
| Ball Bearing Slide | Smooth motion, long life | Higher cost               |
| Telescopic Slide   | Full extension           | Larger installation space |
| Roller Slide       | Lower cost               | Lower precision           |

Selection criteria:

- Load capacity.
- Extension length.
- Cycle life.
- Smoothness.
- Maintenance requirements.

---

# 5.7 Drawer Travel

```
Closed Position│──────────────│↓Unlock↓Partial Extension↓Full Extension↓Return↓Lock
```

Closed Position

│──────────────│

↓

Unlock

↓

Partial Extension

↓

Full Extension

↓

Return

↓

Lock

Mechanical end stops shall prevent over-travel.

---

# 5.8 Lock Integration

The drawer shall interface with the electronic locking mechanism.

```
Drawer↓Lock Plate↓Solenoid Lock↓Frame
```

Requirements:

- Repeatable engagement.
- Adjustable alignment.
- Low wear.
- Reliable locking.

---

# 5.9 Weight Sensor Integration

Each drawer shall provide a mounting interface for the load cell.

```
Medication Tray↓Load Distribution Plate↓Load Cell↓Frame
```

Medication Tray

↓

Load Distribution Plate

↓

Load Cell

↓

Frame

Mechanical design shall minimize off-axis loading and ensure repeatable force transmission.

---

# 5.10 Position Detection

Drawer position may be detected using:

| Technology         | Application            |
| ------------------ | ---------------------- |
| Limit Switch       | Fully closed detection |
| Hall Effect Sensor | Contactless detection  |
| Optical Sensor     | Position verification  |

The selected method shall meet the required reliability and maintenance objectives.

---

# 5.11 LED Integration

Each drawer may include a visual guidance indicator.

Functions:

- Drawer identification.
- Pick-to-Light assistance.
- Error indication.
- Maintenance indication.

The LED assembly shall be easily replaceable.

---

# 5.12 Mechanical Tolerances

Critical tolerances include:

| Component          | Requirement                |
| ------------------ | -------------------------- |
| Rail Alignment     | Maintain smooth travel     |
| Lock Alignment     | Ensure reliable engagement |
| Sensor Mount       | Repeatable positioning     |
| Drawer Front Panel | Uniform appearance         |

Tolerance values shall be determined through detailed engineering analysis and prototype validation.

---

# 5.13 Ergonomics

Drawer operation shall consider:

- Comfortable grip.
- Smooth opening force.
- Adequate opening distance.
- Clear labeling.
- Safe edges.
- Visibility of medication compartments.

The drawer shall support efficient clinical workflows.

---

# 5.14 Durability

The drawer system shall be designed for repeated operation.

Critical wear components include:

- Linear slides.
- Lock interface.
- Hinges (if applicable).
- Fasteners.
- Handles.

Service life requirements shall be established during detailed design and verified through endurance testing.

---

# 5.15 Cleaning and Maintenance

The drawer shall facilitate:

- Removal of medication trays.
- Cleaning of internal surfaces.
- Sensor inspection.
- Lock servicing.
- Rail lubrication (if required).
- Component replacement.

Routine maintenance shall not require removal of the cabinet frame.

---

# 5.16 Verification

Verification activities include:

| Test                    | Objective                    |
| ----------------------- | ---------------------------- |
| Load Test               | Verify structural integrity  |
| Opening Force Test      | Measure operating force      |
| Alignment Inspection    | Confirm assembly accuracy    |
| Lock Engagement Test    | Verify locking reliability   |
| Endurance Cycling       | Validate long-term operation |
| Sensor Integration Test | Confirm sensor functionality |

---

# 5.17 Design Risks

| Risk                       | Mitigation                         |
| -------------------------- | ---------------------------------- |
| Drawer Misalignment        | Adjustable mounting interfaces     |
| Rail Wear                  | Industrial-grade components        |
| Lock Misalignment          | Alignment features and inspection  |
| Uneven Weight Distribution | Load distribution plate            |
| Excessive Friction         | Precision assembly and lubrication |

---

# 5.18 Chapter Summary

This chapter defines the mechanical design of the drawer system, including structural configuration, motion mechanisms, storage organization, locking interfaces, sensor integration, tolerances, durability, ergonomics, and verification. The drawer module forms the primary mechanical interaction point between users and the cabinet and is therefore designed to maximize reliability, maintainability, and operational safety.



# Chapter 5A. Tolerance Stack-up & Geometric Dimensioning and Tolerancing (GD&T)

---

# 5A.1 Purpose

This chapter defines the dimensional control strategy for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It establishes tolerance allocation, datum reference systems, geometric tolerancing principles, and tolerance stack-up analysis to ensure reliable assembly, consistent drawer operation, and long-term mechanical performance.

The objective is to minimize manufacturing variation while maintaining functional interchangeability between components.

---

# 5A.2 Dimensional Engineering Objectives

The dimensional design shall:

- Ensure reliable assembly.
- Maintain drawer alignment.
- Guarantee lock engagement.
- Preserve sensor positioning.
- Support interchangeable components.
- Minimize cumulative dimensional errors.
- Simplify manufacturing inspection.

---

# 5A.3 GD&T Philosophy

Instead of controlling only linear dimensions, the design shall control functional geometry using GD&T principles.

Primary objectives:

- Control functional surfaces.
- Reduce assembly variation.
- Improve manufacturability.
- Increase interchangeability.
- Simplify quality inspection.

---

# 5A.4 Datum Reference System

The cabinet shall establish primary datums for all mechanical assemblies.

```
Datum ABottom Frame↓Datum BRear Structural Plane↓Datum CLeft Side Structural Plane
```

These datums define the global coordinate system for mechanical assembly.

---

# 5A.5 Local Datum Systems

Each subsystem shall define local datums.

Example:

```
Drawer ModuleA = Rail Mounting SurfaceB = Front PanelC = Bottom Surface
```

Example:

```
Camera ModuleA = Mounting PlateB = Optical AxisC = Adjustment Slot
```

Each module shall maintain independent dimensional references while remaining compatible with cabinet-level datums.

---

# 5A.6 Critical Functional Dimensions

The following dimensions are considered function-critical.

| Component      | Functional Characteristic |
| -------------- | ------------------------- |
| Drawer Rails   | Parallelism               |
| Lock Plate     | Position                  |
| Solenoid       | Alignment                 |
| Load Cell      | Flatness                  |
| Camera Bracket | Perpendicularity          |
| Front Panel    | Flushness                 |
| Sensor Mount   | Repeatability             |

These dimensions require tighter control than cosmetic features.

---

# 5A.7 Tolerance Stack-up

Dimensional variation accumulates across multiple components.

Example:

```
Frame↓Rail Bracket↓Linear Rail↓Drawer↓Lock Plate↓Solenoid
```

If each component introduces positional variation, the cumulative effect may prevent proper lock engagement.

Tolerance analysis shall identify worst-case and statistical accumulation paths.

---

# 5A.8 Critical Stack-up Chains

Typical tolerance chains include:

### Chain 1

Drawer alignment

```
Frame↓Rail↓Drawer Housing↓Front Panel
```

Frame

↓

Rail

↓

Drawer Housing

↓

Front Panel

---

### Chain 2

Lock alignment

```
Frame↓Lock Mount↓Solenoid↓Drawer Plate
```

Frame

↓

Lock Mount

↓

Solenoid

↓

Drawer Plate

---

### Chain 3

Load Cell

```
Tray↓Load Plate↓Load Cell↓Frame
```

Tray

↓

Load Plate

↓

Load Cell

↓

Frame

---

### Chain 4

Vision Module

```
Frame↓Camera Bracket↓Camera↓Field of View
```

Frame

↓

Camera Bracket

↓

Camera

↓

Field of View

---

# 5A.9 Recommended GD&T Controls

Typical controls include:

| Feature         | Recommended Control |
| --------------- | ------------------- |
| Frame Base      | Flatness            |
| Rails           | Parallelism         |
| Lock Plate      | Position            |
| Camera Mount    | Perpendicularity    |
| Drawer Front    | Profile             |
| Load Cell Mount | Flatness            |
| PCB Mount       | Position            |

Specific tolerance values shall be determined during detailed engineering.

---

# 5A.10 Assembly Alignment

Assembly fixtures shall reference common datums.

```
Cabinet Frame↓Assembly Fixture↓Rail Installation↓Drawer Installation↓Alignment Inspection
```

Cabinet Frame

↓

Assembly Fixture

↓

Rail Installation

↓

Drawer Installation

↓

Alignment Inspection

Reference fixtures reduce assembly variation.

---

# 5A.11 Inspection Strategy

Inspection methods may include:

| Component        | Inspection Method                                  |
| ---------------- | -------------------------------------------------- |
| Structural Frame | Coordinate Measurement (CMM) or precision fixtures |
| Drawer Assembly  | Functional gauge                                   |
| Rail Alignment   | Dial indicator or alignment fixture                |
| Lock Position    | Functional test                                    |
| Camera Mount     | Optical alignment fixture                          |

Inspection shall verify functional characteristics rather than nominal dimensions alone.

---

# 5A.12 Interchangeability

Replacement components shall be interchangeable without requiring custom fitting.

Requirements:

- Standardized hole patterns.
- Consistent mounting interfaces.
- Controlled positional tolerances.
- Repeatable assembly.

Interchangeability reduces maintenance time and spare part complexity.

---

# 5A.13 Manufacturing Variation

Sources of variation include:

- Material deformation.
- Machining tolerances.
- Extrusion dimensional variation.
- Fastener positioning.
- Assembly error.
- Thermal expansion.

The tolerance strategy shall consider these sources during design.

---

# 5A.14 Design Verification

Tolerance verification shall include:

| Verification Activity | Objective                        |
| --------------------- | -------------------------------- |
| CAD Stack-up Analysis | Predict dimensional accumulation |
| Prototype Assembly    | Validate assembly feasibility    |
| Functional Testing    | Verify drawer operation          |
| Inspection Reports    | Confirm manufacturing capability |
| Repeatability Testing | Evaluate assembly consistency    |

---

# 5A.15 Design Guidelines

The dimensional engineering strategy shall:

- Minimize critical tolerance chains.
- Use standardized datum references.
- Avoid unnecessary tight tolerances.
- Allocate tolerances based on functional importance.
- Support cost-effective manufacturing.
- Facilitate inspection and maintenance.

---

# 5A.16 Chapter Summary

This chapter defines the dimensional engineering strategy for the I-AMDC, including datum reference systems, GD&T principles, tolerance stack-up analysis, inspection methods, and interchangeability requirements. These controls ensure reliable assembly, consistent mechanical performance, and manufacturable product quality throughout the cabinet lifecycle.



# Chapter 6. Locking Mechanism Design

---

# 6.1 Purpose

This chapter defines the mechanical locking system of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the functional requirements, locking architecture, actuation mechanisms, mechanical interfaces, emergency release strategy, and verification requirements.

The locking mechanism is responsible for preventing unauthorized access while enabling controlled dispensing operations.

---

# 6.2 Functional Requirements

The locking mechanism shall:

- Secure each drawer independently.
- Prevent unauthorized access.
- Unlock only after successful authorization.
- Automatically re-lock after drawer closure.
- Support emergency access procedures.
- Provide feedback on lock status.
- Operate reliably over its intended service life.

---

# 6.3 Locking Architecture

```
Authentication        │        ▼Software Command        │        ▼STM32 Controller        │        ▼Lock Driver        │        ▼Mechanical Lock        │        ▼Drawer
```

The mechanical lock shall be independent of the authentication method.

---

# 6.4 Candidate Locking Technologies

Several technologies were considered.

| Technology           | Advantages                                         | Limitations                                                 |
| -------------------- | -------------------------------------------------- | ----------------------------------------------------------- |
| Solenoid Lock        | Simple, fast response                              | Generates heat when energized (depending on design)         |
| Motorized Latch      | Lower holding power consumption, controlled motion | More complex mechanism                                      |
| Electromagnetic Lock | Simple construction                                | Requires continuous power to hold unless specialized design |
| Rotary Cam Lock      | High mechanical strength                           | Requires additional transmission mechanism                  |

The final selection shall be based on lifecycle cost, reliability, maintenance, power consumption, and safety.

---

# 6.5 Selected Locking Concept

The selected concept shall consist of:

```
Drawer↓Lock Plate↓Actuator↓Mounting Bracket↓Cabinet Frame
```

The actuator engages or releases the lock plate while the structural frame absorbs reaction forces.

---

# 6.6 Lock Actuation Sequence

```
Locked↓Authentication Approved↓Unlock Command↓Actuator Retracts↓Drawer Opens↓Drawer Closes↓Actuator Extends↓Locked
```

Locked

↓

Authentication Approved

↓

Unlock Command

↓

Actuator Retracts

↓

Drawer Opens

↓

Drawer Closes

↓

Actuator Extends

↓

Locked

The mechanism shall provide repeatable engagement under normal operating conditions.

---

# 6.7 Mechanical Interfaces

The locking module interfaces with:

| Component         | Interface             |
| ----------------- | --------------------- |
| Drawer            | Lock plate            |
| Cabinet Frame     | Mounting bracket      |
| STM32             | Electrical connector  |
| Position Sensor   | Lock status detection |
| Maintenance Panel | Service access        |

Interfaces shall be standardized across all drawer modules.

---

# 6.8 Lock Plate Design

The lock plate shall:

- Resist wear.
- Guide actuator engagement.
- Compensate for minor assembly tolerances.
- Avoid jamming during repeated operation.

Recommended design features include:

- Chamfered lead-in surfaces.
- Rounded contact edges.
- Reinforced engagement region.

---

# 6.9 Alignment Requirements

Critical alignment relationships include:

```
Frame↓Lock Bracket↓Actuator↓Lock Plate↓Drawer
```

Frame

↓

Lock Bracket

↓

Actuator

↓

Lock Plate

↓

Drawer

Misalignment shall not exceed the allowable limits established through tolerance analysis.

---

# 6.10 Position Feedback

The locking system shall verify its state.

Possible sensing methods include:

| Sensor             | Purpose                    |
| ------------------ | -------------------------- |
| Hall Effect Sensor | Lock engaged detection     |
| Limit Switch       | End-of-travel confirmation |
| Optical Sensor     | Position verification      |

Lock status shall be confirmed before dispensing is considered complete.

---

# 6.11 Emergency Release

The cabinet shall support controlled emergency access.

Possible approaches include:

- Mechanical override key.
- Internal maintenance release.
- Authorized service procedure.

Emergency release mechanisms shall be protected against unauthorized use and shall generate audit events where supported by the control system.

---

# 6.12 Safety Considerations

The locking mechanism shall:

- Prevent accidental unlocking.
- Tolerate expected vibration during operation.
- Avoid pinch hazards.
- Fail in a defined safe state consistent with system safety requirements.
- Prevent drawer ejection due to stored spring energy.

The exact fail-safe behavior (e.g., fail-secure or fail-safe) shall be determined from the system safety analysis and applicable operational requirements.

---

# 6.13 Reliability Requirements

The locking mechanism shall be evaluated for:

- Repeated locking cycles.
- Mechanical wear.
- Misalignment tolerance.
- Dust accumulation.
- Mechanical shock.
- Vibration.

Target cycle life shall be specified during component selection and supplier qualification.

---

# 6.14 Maintenance

The locking module shall support:

- Rapid actuator replacement.
- Lock plate replacement.
- Sensor adjustment.
- Wiring inspection.
- Functional testing after maintenance.

Replacement shall not require removal of the cabinet frame.

---

# 6.15 Verification

| Test                        | Objective                                 |
| --------------------------- | ----------------------------------------- |
| Lock Force Test             | Verify holding capability                 |
| Unlock Time Test            | Measure response time                     |
| Endurance Test              | Validate repeated operation               |
| Misalignment Test           | Evaluate tolerance robustness             |
| Emergency Release Test      | Verify manual override                    |
| Functional Integration Test | Confirm interaction with STM32 and drawer |

---

# 6.16 Failure Mode Analysis

| Failure Mode              | Potential Cause                | Expected Response                                                    |
| ------------------------- | ------------------------------ | -------------------------------------------------------------------- |
| Actuator fails to retract | Electrical or mechanical fault | Drawer remains locked and fault is reported                          |
| Actuator fails to engage  | Wear or misalignment           | Drawer disabled and maintenance required                             |
| Lock sensor failure       | Sensor malfunction             | System requests inspection and uses configured fault-handling policy |
| Mechanical jam            | Debris or deformation          | Retry (if applicable), then isolate the affected drawer              |

---

# 6.17 Design Trade-offs

| Decision                      | Benefit                         | Trade-off                            |
| ----------------------------- | ------------------------------- | ------------------------------------ |
| Individual lock per drawer    | Fault isolation and flexibility | Higher component count               |
| Standardized lock module      | Easier maintenance              | Requires common interface dimensions |
| Mechanical alignment features | Improved reliability            | Increased machining complexity       |
| Feedback sensor               | State verification              | Additional hardware and wiring       |

---

# 6.18 Chapter Summary

This chapter defines the locking mechanism architecture of the I-AMDC, including candidate technologies, selected concept, mechanical interfaces, alignment strategy, emergency release, reliability considerations, maintenance, and verification. The locking system forms the primary physical security barrier of the cabinet and must provide consistent, repeatable, and verifiable operation throughout the product lifecycle.



# Chapter 7. Medication Storage Module Design

---

# 7.1 Purpose

This chapter defines the mechanical design of the medication storage module for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the storage architecture, compartment organization, modular tray configuration, medication compatibility, labeling strategy, and maintenance considerations.

The medication storage module shall ensure secure, organized, and efficient storage while supporting accurate dispensing and inventory management.

---

# 7.2 Functional Objectives

The storage module shall:

- Store medications securely.
- Prevent unintended mixing of medications.
- Support multiple medication package types.
- Facilitate rapid restocking.
- Enable accurate inventory verification.
- Support sensor and vision integration.
- Simplify cleaning and maintenance.

---

# 7.3 Storage Architecture

```
Drawer├── Medication Tray│├── Adjustable Dividers│├── Identification Labels│├── Load Distribution Plate│└── Sensor Interface
```

Drawer

├── Medication Tray
│
├── Adjustable Dividers
│
├── Identification Labels
│
├── Load Distribution Plate
│
└── Sensor Interface

The storage architecture shall support modular expansion and flexible compartment layouts.

---

# 7.4 Compartment Configuration

The medication tray shall consist of configurable compartments.

Possible layouts include:

```
Example Layout+----+----+----+----+| A1 | A2 | A3 | A4 |+----+----+----+----+| B1 | B2 | B3 | B4 |+----+----+----+----+| C1 | C2 | C3 | C4 |+----+----+----+----+
```

Example Layout

+----+----+----+----+
| A1 | A2 | A3 | A4 |
+----+----+----+----+
| B1 | B2 | B3 | B4 |
+----+----+----+----+
| C1 | C2 | C3 | C4 |
+----+----+----+----+

Compartment dimensions may be customized according to medication size.

---

# 7.5 Adjustable Divider System

The divider system shall support:

- Variable compartment width.
- Variable compartment length.
- Tool-free adjustment where practical.
- Easy removal for cleaning.
- Secure positioning during operation.

Adjustable dividers increase storage flexibility without requiring replacement of the entire tray.

---

# 7.6 Medication Package Compatibility

The storage module shall accommodate common medication packaging formats.

| Package Type       | Compatibility                                 |
| ------------------ | --------------------------------------------- |
| Blister Packs      | Supported                                     |
| Medicine Bottles   | Supported (subject to compartment dimensions) |
| Small Boxes        | Supported                                     |
| Sachets            | Supported                                     |
| Unit-dose Packages | Supported                                     |

The detailed dimensional range shall be defined during product specification.

---

# 7.7 Labeling System

Each compartment shall support unique identification.

Possible identification methods include:

- Printed labels.
- QR code labels.
- Barcode labels.
- RFID tags (optional).

Identification shall remain visible during normal operation.

---

# 7.8 Restocking Workflow

```
Unlock Drawer↓Remove Tray (if required)↓Refill Medication↓Verify Inventory↓Close Drawer↓Automatic Lock
```

Unlock Drawer

↓

Remove Tray (if required)

↓

Refill Medication

↓

Verify Inventory

↓

Close Drawer

↓

Automatic Lock

The design shall minimize the time required for restocking while reducing the risk of placing medication in the wrong compartment.

---

# 7.9 Load Distribution

The storage module shall distribute the medication load uniformly.

```
Medication↓Tray↓Load Plate↓Load Cell↓Frame
```

Medication

↓

Tray

↓

Load Plate

↓

Load Cell

↓

Frame

The tray shall minimize localized loading that could reduce measurement accuracy.

---

# 7.10 Vision Compatibility

The storage module shall support imaging systems.

Requirements include:

- Clear visibility of compartments.
- Minimal visual obstruction.
- Consistent compartment geometry.
- Stable camera field of view.
- Uniform lighting exposure.

The mechanical design shall facilitate automated visual verification.

---

# 7.11 Cleaning and Hygiene

The storage module shall support routine cleaning.

Requirements include:

- Smooth internal surfaces.
- Minimal debris accumulation.
- Rounded internal corners where practical.
- Removable trays.
- Chemical compatibility with hospital cleaning agents.

The design shall facilitate infection control procedures.

---

# 7.12 Material Requirements

Candidate materials include:

| Component  | Candidate Material           |
| ---------- | ---------------------------- |
| Tray       | ABS, Polycarbonate, Aluminum |
| Divider    | ABS or Polycarbonate         |
| Load Plate | Aluminum                     |
| Labels     | Chemical-resistant polyester |
| Fasteners  | Stainless steel              |

Material selection shall consider durability, cleanability, chemical resistance, and manufacturability.

---

# 7.13 Capacity Planning

Storage capacity shall be scalable.

Example configurations:

| Cabinet Type | Drawers | Compartments per Drawer | Total Compartments |
| ------------ | ------- | ----------------------- | ------------------ |
| Compact      | 4       | 8                       | 32                 |
| Standard     | 8       | 12                      | 96                 |
| Large        | 16      | 16                      | 256                |

Final capacity shall depend on clinical requirements and drawer dimensions.

---

# 7.14 Maintenance

Maintenance activities include:

- Tray replacement.
- Divider replacement.
- Label replacement.
- Cleaning.
- Inspection for wear or damage.

The storage module shall allow maintenance without affecting adjacent drawers.

---

# 7.15 Verification

| Test                      | Objective                        |
| ------------------------- | -------------------------------- |
| Capacity Verification     | Confirm usable storage volume    |
| Divider Retention Test    | Verify divider stability         |
| Cleaning Validation       | Evaluate ease of cleaning        |
| Load Distribution Test    | Verify consistent force transfer |
| Vision Compatibility Test | Confirm unobstructed imaging     |
| Restocking Trial          | Evaluate workflow efficiency     |

---

# 7.16 Risks and Mitigation

| Risk                           | Potential Impact       | Mitigation                                                    |
| ------------------------------ | ---------------------- | ------------------------------------------------------------- |
| Incorrect medication placement | Dispensing error       | Clear labeling, compartment separation, software verification |
| Divider movement               | Mixed compartments     | Positive locking features                                     |
| Tray deformation               | Load measurement error | Adequate structural stiffness                                 |
| Label degradation              | Identification issues  | Durable, chemical-resistant labels                            |
| Excessive compartment density  | Reduced usability      | Balance storage density with accessibility                    |

---

# 7.17 Design Guidelines

The medication storage module shall:

- Maximize usable storage volume.
- Maintain clear compartment organization.
- Support interchangeable trays.
- Minimize restocking errors.
- Enable accurate inventory sensing.
- Facilitate cleaning and inspection.
- Integrate seamlessly with the drawer, locking, sensing, and vision subsystems.

---

# 7.18 Chapter Summary

This chapter defines the medication storage module of the I-AMDC, including tray architecture, compartment configuration, divider systems, package compatibility, labeling, load distribution, vision compatibility, maintenance, and verification. The storage module provides the physical organization required to ensure safe, efficient, and traceable medication management.



# Chapter 8. Sensor & Vision Integration Design

---

# 8.1 Purpose

This chapter defines the mechanical integration strategy for sensing and vision components within the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies mounting methods, positioning requirements, cable routing, environmental protection, alignment procedures, and maintainability considerations.

The objective is to ensure reliable sensor performance while maintaining modularity, serviceability, and long-term mechanical stability.

---

# 8.2 Integration Objectives

The sensor integration architecture shall:

- Provide rigid mounting.
- Minimize measurement error.
- Maintain repeatable positioning.
- Simplify calibration.
- Support modular replacement.
- Protect sensors from mechanical damage.
- Facilitate maintenance.

---

# 8.3 Integrated Sensor Architecture

```
Cabinet├── Drawer Sensors│     ├── Load Cell│     ├── Hall Sensor│     ├── Position Sensor│├── Vision Module│     ├── Camera│     ├── LED Lighting│├── User Interface Sensors│     ├── RFID│     └── Barcode Scanner│└── Environmental Sensors (Optional)
```

Cabinet

├── Drawer Sensors
│     ├── Load Cell
│     ├── Hall Sensor
│     ├── Position Sensor
│
├── Vision Module
│     ├── Camera
│     ├── LED Lighting
│
├── User Interface Sensors
│     ├── RFID
│     └── Barcode Scanner
│
└── Environmental Sensors (Optional)

Each sensor shall be mounted independently while remaining mechanically compatible with the cabinet architecture.

---

# 8.4 Load Cell Mounting

The load cell mounting system shall:

- Apply force along the intended measurement axis.
- Minimize off-axis loading.
- Prevent structural interference.
- Maintain consistent preload where required.
- Protect against accidental overload.

```
Medication↓Tray↓Load Plate↓Load Cell↓Frame
```

Medication

↓

Tray

↓

Load Plate

↓

Load Cell

↓

Frame

Mechanical mounting shall preserve measurement repeatability.

---

# 8.5 Drawer Position Sensor

The drawer position sensing assembly shall include:

- Sensor bracket.
- Target surface or magnet.
- Cable routing.
- Alignment features.

Possible sensing technologies include:

| Technology     | Typical Application     |
| -------------- | ----------------------- |
| Hall Effect    | Drawer closed detection |
| Reed Switch    | Simple position sensing |
| Limit Switch   | End-of-travel detection |
| Optical Sensor | Position verification   |

The mechanical design shall maintain stable sensor-to-target spacing.

---

# 8.6 Lock Status Sensor

The locking mechanism shall provide mechanical interfaces for lock position feedback.

```
Lock↓Sensor↓Bracket↓Frame
```

Lock

↓

Sensor

↓

Bracket

↓

Frame

Sensor alignment shall remain stable throughout the operational life of the cabinet.

---

# 8.7 Vision System Mounting

The camera mounting assembly shall provide:

- Adjustable positioning.
- Rigid fixation.
- Vibration resistance.
- Repeatable installation.
- Easy replacement.

```
Camera↓Adjustable Bracket↓Mounting Plate↓Cabinet Frame
```

Camera

↓

Adjustable Bracket

↓

Mounting Plate

↓

Cabinet Frame

The adjustment mechanism shall support calibration without requiring structural modification.

---

# 8.8 Lighting Integration

The illumination system shall provide:

- Uniform lighting.
- Reduced shadows.
- Minimized reflections.
- Stable illumination geometry.

Possible lighting arrangements include:

- Ring illumination.
- Linear LED strips.
- Diffused panel lighting.

Selection shall depend on imaging requirements established in the vision subsystem.

---

# 8.9 Barcode and RFID Integration

Mechanical mounting shall support:

| Device          | Mounting Considerations                   |
| --------------- | ----------------------------------------- |
| Barcode Scanner | Field of view, accessibility              |
| RFID Reader     | User reach, electromagnetic compatibility |

The installation shall minimize obstruction while maintaining user ergonomics.

---

# 8.10 Cable Routing

Cable routing shall satisfy the following principles:

- Separate power and signal wiring.
- Avoid moving components.
- Provide strain relief.
- Maintain minimum bend radius.
- Permit module removal without rewiring adjacent modules.

```
Camera↓Cable Guide↓Cable Duct↓Electronics Compartment
```

Camera

↓

Cable Guide

↓

Cable Duct

↓

Electronics Compartment

---

# 8.11 Environmental Protection

Sensors shall be protected from:

- Mechanical impact.
- Dust accumulation.
- Cleaning fluids.
- Excessive vibration.
- Accidental contact during maintenance.

Protective covers shall not interfere with normal sensor operation.

---

# 8.12 Mechanical Calibration

Mechanical calibration shall include:

- Camera alignment.
- Sensor positioning.
- Load cell leveling.
- Lock sensor adjustment.
- Drawer reference position.

Calibration interfaces shall be accessible without complete cabinet disassembly.

---

# 8.13 Replaceability

Each sensing module shall support:

- Independent replacement.
- Standard mounting interfaces.
- Minimal calibration after replacement.
- Rapid maintenance.

Replacement shall not require modification of the cabinet frame.

---

# 8.14 Verification

| Test                        | Objective                    |
| --------------------------- | ---------------------------- |
| Sensor Alignment Inspection | Verify installation accuracy |
| Camera Calibration Test     | Confirm imaging geometry     |
| Load Cell Mount Test        | Validate force transmission  |
| Cable Routing Inspection    | Verify routing integrity     |
| Maintenance Trial           | Confirm replaceability       |
| Environmental Test          | Validate protection strategy |

---

# 8.15 Design Risks

| Risk                   | Mitigation                     |
| ---------------------- | ------------------------------ |
| Camera vibration       | Reinforced mounting bracket    |
| Load cell overload     | Mechanical overload protection |
| Sensor misalignment    | Adjustable mounting features   |
| Cable damage           | Cable ducts and strain relief  |
| Lighting inconsistency | Fixed lighting geometry        |

---

# 8.16 Design Guidelines

The sensor integration architecture shall:

- Preserve measurement accuracy.
- Minimize vibration effects.
- Facilitate calibration.
- Support modular replacement.
- Protect against environmental exposure.
- Simplify maintenance procedures.
- Maintain compatibility with future sensor upgrades.

---

# 8.17 Chapter Summary

This chapter defines the mechanical integration of sensing and vision components within the I-AMDC, including mounting strategies, alignment requirements, cable routing, environmental protection, calibration, replaceability, and verification. Proper integration ensures that sensing subsystems achieve reliable performance while remaining maintainable and scalable.



# Chapter 9. Thermal & Environmental Design

---

# 9.1 Purpose

This chapter defines the thermal management and environmental design strategy for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies heat sources, airflow architecture, ventilation, environmental protection, and verification requirements to ensure reliable operation of mechanical and electronic subsystems.

The objective is to maintain acceptable operating conditions while preserving equipment reliability and medication storage integrity.

---

# 9.2 Design Objectives

The thermal design shall:

- Dissipate internally generated heat.
- Prevent localized hot spots.
- Protect electronic components.
- Maintain suitable conditions for stored medications.
- Support passive and active cooling strategies.
- Minimize dust ingress.
- Facilitate maintenance.

---

# 9.3 Thermal Architecture

```
Ambient Air↓Air Intake↓Electronics Compartment↓Industrial PC↓Power Supply↓UPS↓Exhaust Fans↓Ambient Environment
```

Ambient Air

↓

Air Intake

↓

Electronics Compartment

↓

Industrial PC

↓

Power Supply

↓

UPS

↓

Exhaust Fans

↓

Ambient Environment

The thermal path shall provide continuous airflow through major heat-generating components.

---

# 9.4 Heat Sources

Major heat-generating components include:

| Component                  | Heat Source                          |
| -------------------------- | ------------------------------------ |
| Industrial PC              | CPU, GPU, SSD                        |
| Power Supply               | AC/DC conversion losses              |
| UPS                        | Battery charging and inverter losses |
| Motor Drivers (if present) | Switching losses                     |
| LED Lighting               | Electrical power dissipation         |
| Network Equipment          | Electronic circuitry                 |

Thermal loads shall be quantified during detailed design.

---

# 9.5 Compartment Separation

The cabinet shall be divided into thermal zones.

```
Upper ZoneUICameraLighting────────────Middle ZoneMedication Drawers────────────Lower ZoneIndustrial PCPower SupplyUPS────────────Rear ZoneCooling Airflow
```

Upper Zone

UI
Camera
Lighting

────────────

Middle Zone

Medication Drawers

────────────

Lower Zone

Industrial PC
Power Supply
UPS

────────────

Rear Zone

Cooling Airflow

Medication storage shall be isolated from the primary heat sources wherever practical.

---

# 9.6 Airflow Design

Cooling airflow shall:

- Enter through filtered intake openings.
- Pass across major heat sources.
- Exit through exhaust vents.
- Avoid stagnant air regions.
- Minimize recirculation.

Preferred airflow direction:

```
Cool Air↓Electronics↓Power Supply↓Industrial PC↓Exhaust Fan↓Warm Air Out
```

Cool Air

↓

Electronics

↓

Power Supply

↓

Industrial PC

↓

Exhaust Fan

↓

Warm Air Out

---

# 9.7 Ventilation Strategy

Possible cooling methods include:

| Method              | Advantages             | Limitations               |
| ------------------- | ---------------------- | ------------------------- |
| Passive Ventilation | No moving parts        | Limited cooling capacity  |
| Forced Air Cooling  | Effective heat removal | Fan maintenance required  |
| Heat Sink Cooling   | Simple and reliable    | Requires adequate airflow |

The selected strategy shall be based on thermal analysis and component requirements.

---

# 9.8 Environmental Protection

The cabinet shall provide protection against:

- Dust.
- Routine cleaning fluids.
- Mechanical impact.
- Accidental contact with electronics.
- Vibration during operation.

Protection measures shall not compromise ventilation effectiveness.

---

# 9.9 Humidity Considerations

The design shall account for:

- Condensation prevention.
- Moisture resistance.
- Corrosion mitigation.
- Ventilation during high humidity.

Environmental operating limits shall be defined in the system specification.

---

# 9.10 Noise Control

Cooling systems shall minimize acoustic emissions.

Potential noise sources include:

- Cooling fans.
- Air turbulence.
- Drawer movement.
- Vibrating panels.

Noise reduction measures may include:

- Low-noise fans.
- Rubber vibration isolators.
- Balanced airflow.
- Structural damping.

---

# 9.11 Thermal Monitoring

The cabinet may incorporate temperature monitoring.

Typical monitoring locations include:

| Location                | Purpose                          |
| ----------------------- | -------------------------------- |
| Industrial PC           | CPU temperature                  |
| Power Supply            | Internal temperature             |
| UPS                     | Battery temperature              |
| Electronics Compartment | Ambient monitoring               |
| Cabinet Interior        | Overall environmental monitoring |

Thermal monitoring data may be used by the embedded controller for diagnostics and alarm generation.

---

# 9.12 Maintenance

Thermal management components shall support:

- Fan replacement.
- Filter cleaning.
- Vent inspection.
- Heat sink cleaning.
- Temperature sensor replacement.

Routine maintenance shall not require removal of the cabinet frame.

---

# 9.13 Verification

| Test                    | Objective                              |
| ----------------------- | -------------------------------------- |
| Temperature Mapping     | Identify hot spots                     |
| Airflow Measurement     | Verify ventilation performance         |
| Fan Performance Test    | Confirm cooling capacity               |
| Dust Ingress Inspection | Evaluate environmental protection      |
| Thermal Soak Test       | Assess long-duration operation         |
| Recovery Test           | Verify cooling after high thermal load |

---

# 9.14 Risks and Mitigation

| Risk              | Potential Impact           | Mitigation                                               |
| ----------------- | -------------------------- | -------------------------------------------------------- |
| Fan failure       | Elevated temperatures      | Redundant monitoring, fault alarms                       |
| Air blockage      | Reduced cooling efficiency | Accessible filters and maintenance schedule              |
| Heat accumulation | Reduced component lifespan | Compartment separation and airflow optimization          |
| Dust buildup      | Degraded cooling           | Filtered intake and preventive maintenance               |
| Condensation      | Electrical damage          | Environmental control and appropriate material selection |

---

# 9.15 Design Guidelines

The thermal and environmental design shall:

- Isolate medication storage from major heat sources.
- Promote efficient airflow.
- Minimize dust accumulation.
- Support routine maintenance.
- Protect electronics from environmental exposure.
- Provide monitoring for critical thermal conditions.

---

# 9.16 Chapter Summary

This chapter defines the thermal and environmental design of the I-AMDC, including heat source identification, airflow architecture, ventilation strategies, environmental protection, thermal monitoring, maintenance, and verification. These measures ensure reliable operation of electronic and mechanical subsystems while preserving suitable conditions for medication storage.



# Chapter 10. Design for Manufacturing and Assembly (DFMA)

---

# 10.1 Purpose

This chapter defines the Design for Manufacturing and Assembly (DFMA) strategy for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It establishes design principles that improve manufacturability, reduce assembly complexity, minimize production cost, and enhance product quality.

The DFMA strategy shall support efficient transition from engineering design to mass production.

---

# 10.2 Design Objectives

The mechanical design shall:

- Reduce manufacturing cost.
- Simplify assembly.
- Reduce component count.
- Improve product consistency.
- Shorten assembly time.
- Improve serviceability.
- Facilitate quality inspection.

---

# 10.3 DFMA Philosophy

The cabinet shall be designed according to the following principles:

- Standardize components wherever practical.
- Eliminate unnecessary parts.
- Reduce assembly operations.
- Simplify manufacturing processes.
- Design for modular replacement.
- Minimize adjustment during assembly.
- Support repeatable production.

---

# 10.4 Manufacturing Strategy

The cabinet shall be divided into manufacturing subassemblies.

```
Cabinet├── Structural Assembly├── Drawer Assembly├── Electronics Assembly├── Power Assembly├── Vision Assembly├── Door & Panel Assembly└── Final Assembly
```

Cabinet

├── Structural Assembly

├── Drawer Assembly

├── Electronics Assembly

├── Power Assembly

├── Vision Assembly

├── Door & Panel Assembly

└── Final Assembly

Each subassembly shall be manufacturable and testable independently before final integration.

---

# 10.5 Standardization

Standardization shall be applied to:

| Component         | Strategy                              |
| ----------------- | ------------------------------------- |
| Fasteners         | Common thread sizes                   |
| Aluminum Profiles | Standard profile lengths              |
| Drawer Rails      | Single product family where practical |
| Locks             | One standardized module               |
| Sensors           | Common mounting interfaces            |
| Panels            | Shared dimensions where feasible      |

Standardization reduces inventory complexity and procurement cost.

---

# 10.6 Part Count Reduction

The design shall minimize the total number of unique components.

Examples include:

- Multi-functional brackets.
- Integrated mounting plates.
- Shared structural members.
- Reusable fastening hardware.
- Common drawer architecture.

Part consolidation shall not compromise maintainability or structural performance.

---

# 10.7 Assembly Sequence

Recommended assembly process:

```
Frame Assembly↓Power Module Installation↓Electronics Installation↓Cable Routing↓Drawer Installation↓Vision System Installation↓UI Installation↓Functional Inspection↓Final Quality Inspection
```

Frame Assembly

↓

Power Module Installation

↓

Electronics Installation

↓

Cable Routing

↓

Drawer Installation

↓

Vision System Installation

↓

UI Installation

↓

Functional Inspection

↓

Final Quality Inspection

The sequence shall minimize rework and reduce handling of completed assemblies.

---

# 10.8 Assembly Accessibility

The design shall ensure access for:

- Fastener installation.
- Cable connection.
- Electrical testing.
- Mechanical inspection.
- Maintenance operations.

Hidden or obstructed fasteners should be avoided where practical.

---

# 10.9 Fastener Strategy

Fastener selection shall prioritize:

- Standard sizes.
- Reduced tool changes.
- Corrosion resistance.
- Reusability for maintenance.
- Availability from multiple suppliers.

The number of fastener types shall be minimized.

---

# 10.10 Tolerance for Manufacturing

Manufacturing tolerances shall:

- Reflect process capability.
- Avoid unnecessary precision.
- Be based on functional requirements.
- Support repeatable assembly.

Critical tolerances shall be validated through prototype manufacturing.

---

# 10.11 Modular Manufacturing

Each module shall support:

- Independent fabrication.
- Independent inspection.
- Functional testing.
- Replacement without structural modification.

Examples include:

- Drawer Module.
- Power Module.
- Electronics Module.
- Vision Module.

---

# 10.12 Quality Inspection

Inspection activities shall include:

| Stage                       | Inspection Objective         |
| --------------------------- | ---------------------------- |
| Incoming Inspection         | Verify purchased components  |
| Subassembly Inspection      | Confirm assembly quality     |
| Final Mechanical Inspection | Verify dimensional accuracy  |
| Functional Inspection       | Confirm mechanical operation |
| Final Product Inspection    | Validate complete cabinet    |

Inspection criteria shall be documented within manufacturing procedures.

---

# 10.13 Serviceability

The cabinet shall support:

- Replacement of modular components.
- Access to wiring.
- Replacement of damaged panels.
- Replacement of locking mechanisms.
- Replacement of drawer assemblies.

Maintenance shall require minimal specialized tools.

---

# 10.14 Packaging and Transportation

The mechanical design shall consider:

- Transportation loads.
- Lifting points.
- Protective packaging.
- Shock resistance.
- Vibration during shipment.

The cabinet shall withstand transportation without permanent structural damage.

---

# 10.15 Cost Optimization

Cost reduction strategies include:

| Strategy                | Expected Benefit         |
| ----------------------- | ------------------------ |
| Standardized components | Reduced procurement cost |
| Modular design          | Lower maintenance cost   |
| Reduced machining       | Lower manufacturing cost |
| Shared parts            | Simplified inventory     |
| Simplified assembly     | Reduced labor cost       |

Cost optimization shall not compromise safety, reliability, or regulatory compliance.

---

# 10.16 Verification

| Verification Activity | Objective                       |
| --------------------- | ------------------------------- |
| Prototype Assembly    | Evaluate assembly process       |
| Assembly Time Study   | Measure production efficiency   |
| Manufacturing Trial   | Validate production feasibility |
| Serviceability Test   | Confirm maintainability         |
| Inspection Audit      | Verify quality process          |

---

# 10.17 Risks and Mitigation

| Risk                    | Mitigation                                |
| ----------------------- | ----------------------------------------- |
| Excessive part variety  | Component standardization                 |
| Difficult assembly      | Modular design and assembly fixtures      |
| High manufacturing cost | Simplified fabrication                    |
| Long maintenance time   | Accessible module layout                  |
| Inconsistent quality    | Standard work instructions and inspection |

---

# 10.18 Chapter Summary

This chapter defines the DFMA strategy for the I-AMDC, including manufacturing architecture, standardization, part count reduction, assembly planning, quality inspection, serviceability, transportation, cost optimization, and verification. These principles improve production efficiency while maintaining product quality and long-term maintainability.



# Chapter 11. Reliability, Serviceability & Maintainability

---

# 11.1 Purpose

This chapter defines the reliability, serviceability, and maintainability strategy for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It establishes engineering principles to maximize operational lifetime, reduce downtime, simplify maintenance activities, and improve lifecycle performance.

The objective is to ensure that the cabinet remains dependable and economically maintainable throughout its intended service life.

---

# 11.2 Design Objectives

The mechanical design shall:

- Maximize operational reliability.
- Reduce unscheduled downtime.
- Simplify corrective maintenance.
- Support preventive maintenance.
- Facilitate component replacement.
- Minimize maintenance cost.
- Improve long-term lifecycle performance.

---

# 11.3 Reliability Philosophy

Reliability shall be achieved through:

- Proven industrial components.
- Conservative mechanical design.
- Modular replacement.
- Reduced moving part complexity.
- Proper alignment.
- Environmental protection.
- Preventive maintenance.

Reliability shall be considered throughout the entire product lifecycle.

---

# 11.4 Reliability-Critical Components

The following components have the greatest influence on system reliability.

| Component         | Primary Failure Mechanisms    |
| ----------------- | ----------------------------- |
| Drawer Slides     | Wear, contamination           |
| Lock Mechanism    | Mechanical wear, misalignment |
| Load Cell Mount   | Mechanical deformation        |
| Cooling Fan       | Bearing wear, dust            |
| Hinges and Panels | Fatigue, loosening            |
| Cable Carriers    | Repeated bending              |
| Fasteners         | Loosening due to vibration    |

These components shall receive priority during reliability analysis.

---

# 11.5 Serviceability Strategy

The cabinet shall support modular servicing.

```
Fault Detected↓Identify Module↓Remove Module↓Install Replacement↓Functional Test↓Resume Operation
```

Fault Detected

↓

Identify Module

↓

Remove Module

↓

Install Replacement

↓

Functional Test

↓

Resume Operation

Repair shall focus on replacing failed modules rather than repairing them inside the cabinet.

---

# 11.6 Preventive Maintenance

Typical preventive maintenance activities include:

| Activity                     | Purpose                       |
| ---------------------------- | ----------------------------- |
| Clean ventilation paths      | Maintain airflow              |
| Inspect drawer rails         | Detect wear                   |
| Verify lock alignment        | Prevent dispensing failures   |
| Inspect cable routing        | Prevent cable damage          |
| Tighten accessible fasteners | Maintain structural integrity |
| Clean medication trays       | Maintain hygiene              |

Maintenance intervals shall be established based on operating conditions and supplier recommendations.

---

# 11.7 Corrective Maintenance

Corrective maintenance shall support:

- Drawer replacement.
- Lock replacement.
- Sensor replacement.
- Camera replacement.
- Fan replacement.
- Panel replacement.

The mechanical architecture shall minimize repair time.

---

# 11.8 Wear Components

Typical wear items include:

| Component      | Replacement Consideration                           |
| -------------- | --------------------------------------------------- |
| Drawer Slides  | Periodic inspection and replacement                 |
| Cooling Fans   | Replace upon degradation or end of service life     |
| Lock Actuator  | Replace when reliability criteria are no longer met |
| Rubber Dampers | Replace if cracked or hardened                      |
| Labels         | Replace when no longer legible                      |

Replacement intervals shall be validated through testing and operational experience.

---

# 11.9 Accessibility

Maintenance accessibility shall be evaluated for:

- Reachability.
- Tool access.
- Component visibility.
- Removal clearance.
- Cable accessibility.

Critical components shall not require major cabinet disassembly for replacement.

---

# 11.10 Mean Time to Repair (MTTR)

The design shall aim to minimize MTTR through:

- Modular components.
- Standard fasteners.
- Accessible mounting.
- Clear labeling.
- Simple replacement procedures.

Target MTTR values should be defined during system-level maintenance planning rather than assumed in the mechanical design.

---

# 11.11 Spare Parts Strategy

Recommended spare parts categories include:

| Category   | Examples                           |
| ---------- | ---------------------------------- |
| Mechanical | Drawer rails, lock plates, handles |
| Electrical | Fans, sensors, connectors          |
| Fasteners  | Standard screws, nuts, washers     |
| Cosmetic   | Front panels, labels               |

Spare parts shall use standardized interfaces wherever practical.

---

# 11.12 Maintenance Documentation

Maintenance documentation shall include:

- Exploded assembly drawings.
- Replacement procedures.
- Torque specifications.
- Inspection checklists.
- Maintenance schedules.
- Safety precautions.

Documentation shall support both preventive and corrective maintenance.

---

# 11.13 Reliability Verification

Reliability shall be evaluated through:

| Test                   | Objective                                    |
| ---------------------- | -------------------------------------------- |
| Endurance Cycling      | Validate long-term operation                 |
| Vibration Test         | Assess structural robustness                 |
| Shock Test             | Evaluate transportation durability           |
| Wear Inspection        | Measure component degradation                |
| Environmental Exposure | Confirm durability under expected conditions |

---

# 11.14 Failure Reporting

Mechanical failures shall be categorized.

| Severity | Example                             |
| -------- | ----------------------------------- |
| Critical | Drawer cannot lock or unlock safely |
| Major    | Drawer movement impaired            |
| Minor    | Cosmetic panel damage               |
| Advisory | Label wear or minor surface damage  |

Failure classification supports maintenance prioritization and continuous improvement.

---

# 11.15 Design Guidelines

The mechanical reliability strategy shall:

- Favor proven industrial components over unverified custom mechanisms.
- Reduce the number of moving interfaces where possible.
- Standardize replacement procedures.
- Ensure safe maintenance access.
- Minimize the likelihood of maintenance-induced damage.
- Enable field replacement of high-failure components.

---

# 11.16 Lifecycle Considerations

The design shall support the complete product lifecycle, including:

```
Design↓Manufacturing↓Assembly↓Installation↓Operation↓Preventive Maintenance↓Corrective Maintenance↓Upgrade↓End-of-Life Disposal
```

Design

↓

Manufacturing

↓

Assembly

↓

Installation

↓

Operation

↓

Preventive Maintenance

↓

Corrective Maintenance

↓

Upgrade

↓

End-of-Life Disposal

Mechanical decisions should consider impacts across all lifecycle stages.

---

# 11.17 Chapter Summary

This chapter defines the reliability, serviceability, and maintainability strategy for the I-AMDC. It addresses reliability-critical components, preventive and corrective maintenance, accessibility, spare parts, maintenance documentation, verification, and lifecycle considerations. These principles reduce downtime, improve maintainability, and support long-term operational performance.



# Chapter 12. Mechanical Verification & Validation

---

# 12.1 Purpose

This chapter defines the verification and validation (V&V) strategy for the mechanical design of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It establishes the testing framework used to confirm that the mechanical system satisfies the engineering requirements specified throughout this volume.

Verification confirms that the design has been implemented correctly, while validation confirms that the completed system fulfills its intended operational purpose.

---

# 12.2 Objectives

The mechanical verification process shall:

- Verify structural integrity.
- Verify dimensional accuracy.
- Verify functional performance.
- Verify assembly quality.
- Verify maintainability.
- Validate operation under expected service conditions.
- Demonstrate compliance with design requirements.

---

# 12.3 Verification Framework

```
System Requirements        │        ▼Mechanical Design        │        ▼Engineering Analysis        │        ▼Prototype Manufacturing        │        ▼Verification Testing        │        ▼Validation Testing        │        ▼Design Approval
```

System Requirements
        │
        ▼
Mechanical Design
        │
        ▼
Engineering Analysis
        │
        ▼
Prototype Manufacturing
        │
        ▼
Verification Testing
        │
        ▼
Validation Testing
        │
        ▼
Design Approval

Verification activities shall be traceable to documented system requirements.

---

# 12.4 Verification Matrix

Each major subsystem shall be verified.

| Mechanical Subsystem | Verification Method                         |
| -------------------- | ------------------------------------------- |
| Cabinet Frame        | Static load analysis and physical load test |
| Drawer Assembly      | Functional cycling and alignment inspection |
| Lock Mechanism       | Lock/unlock functional testing              |
| Medication Tray      | Load distribution and fit inspection        |
| Sensor Mounts        | Position verification                       |
| Camera Bracket       | Optical alignment verification              |
| Thermal Design       | Temperature measurements                    |

---

# 12.5 Dimensional Verification

Dimensional inspection shall verify:

- Cabinet dimensions.
- Drawer alignment.
- Rail parallelism.
- Lock positioning.
- Sensor mounting locations.
- Camera mounting geometry.

Measurement equipment may include:

- Vernier calipers.
- Height gauges.
- Coordinate Measuring Machine (CMM), where available.
- Inspection fixtures.

---

# 12.6 Structural Verification

Structural verification shall confirm:

- Static load capacity.
- Structural stiffness.
- Permanent deformation.
- Fastener integrity.
- Frame stability.

Where appropriate, analytical methods such as finite element analysis (FEA) shall be correlated with prototype testing.

---

# 12.7 Functional Verification

Functional verification shall evaluate:

| Function           | Verification Activity           |
| ------------------ | ------------------------------- |
| Drawer Motion      | Smooth opening and closing      |
| Locking            | Repeatable engagement           |
| Tray Installation  | Proper seating                  |
| Sensor Mounting    | Stable positioning              |
| Camera Alignment   | Correct field of view           |
| Maintenance Access | Removal and installation trials |

Each function shall operate without unacceptable interference.

---

# 12.8 Environmental Verification

Mechanical performance shall be assessed under representative environmental conditions.

Typical evaluations include:

- Elevated temperature exposure.
- High humidity exposure.
- Dust exposure (where relevant).
- Mechanical vibration.
- Transportation shock.

Acceptance criteria shall be derived from system requirements.

---

# 12.9 Endurance Testing

Representative endurance testing may include:

| Test             | Objective                       |
| ---------------- | ------------------------------- |
| Drawer Cycling   | Evaluate slide durability       |
| Lock Cycling     | Assess actuator wear            |
| Handle Operation | Verify mechanical robustness    |
| Panel Removal    | Confirm repeated serviceability |
| Fan Operation    | Evaluate continuous operation   |

Cycle counts shall be established according to product requirements and supplier specifications.

---

# 12.10 Assembly Verification

Assembly verification shall confirm:

- Correct installation sequence.
- Assembly repeatability.
- Required tools.
- Assembly time.
- Accessibility of fasteners.
- Cable clearance.

Results shall be used to improve manufacturing procedures.

---

# 12.11 Maintainability Validation

Maintenance validation shall demonstrate that:

- Modules can be replaced independently.
- Replacement procedures are practical.
- Access panels provide sufficient clearance.
- Calibration can be completed after replacement.
- Maintenance documentation is adequate.

Maintenance trials should be performed by personnel other than the original designers where practical.

---

# 12.12 Acceptance Criteria

Mechanical verification shall define objective acceptance criteria.

Examples include:

| Category      | Example Acceptance Requirement                                 |
| ------------- | -------------------------------------------------------------- |
| Structure     | No permanent deformation after specified design load           |
| Drawer Motion | Smooth travel without binding                                  |
| Lock          | Reliable engagement and release                                |
| Alignment     | Within specified engineering tolerances                        |
| Maintenance   | Module replacement completed according to documented procedure |

Numerical acceptance limits shall be established during detailed engineering and testing.

---

# 12.13 Traceability

Each verification activity shall be linked to one or more system requirements.

```
Requirement ID↓Mechanical Design↓Verification Test↓Test Report↓Requirement Status
```

Requirement ID

↓

Mechanical Design

↓

Verification Test

↓

Test Report

↓

Requirement Status

Requirement traceability supports configuration control and design review.

---

# 12.14 Documentation

Verification documentation shall include:

- Test procedures.
- Inspection reports.
- Measurement records.
- Photographic evidence.
- Non-conformance reports.
- Corrective actions.
- Final verification report.

All records shall be retained as part of the product design history.

---

# 12.15 Design Review

Mechanical design reviews should be conducted at key development milestones.

Typical review stages include:

| Review                          | Objective                       |
| ------------------------------- | ------------------------------- |
| Preliminary Design Review (PDR) | Assess design concept           |
| Critical Design Review (CDR)    | Confirm design maturity         |
| Prototype Review                | Evaluate manufactured prototype |
| Final Design Review             | Approve production release      |

Review outcomes shall be documented with assigned actions and closure status.

---

# 12.16 Chapter Summary

This chapter defines the verification and validation strategy for the mechanical design of the I-AMDC. It establishes methods for verifying structural integrity, dimensional accuracy, functional performance, environmental durability, assembly quality, and maintainability. The verification process provides objective evidence that the mechanical system satisfies its engineering requirements and is ready for production.



# Chapter 13. Mechanical Failure Mode and Effects Analysis (Mechanical FMEA)

---

# 13.1 Purpose

This chapter presents the Mechanical Failure Mode and Effects Analysis (FMEA) for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It identifies potential mechanical failure modes, evaluates their effects on system performance, and proposes design controls and mitigation strategies.

The objective is to reduce mechanical risk before production and improve overall system reliability.

---

# 13.2 Objectives

Mechanical FMEA shall:

- Identify potential failure modes.
- Evaluate the consequences of failures.
- Determine potential root causes.
- Assess current design controls.
- Recommend risk reduction actions.
- Support design improvement.

---

# 13.3 FMEA Methodology

The Mechanical FMEA process follows the sequence:

```
Mechanical Function↓Potential Failure Mode↓Potential Effect↓Potential Cause↓Current Design Controls↓Risk Evaluation↓Recommended Actions↓Verification
```

Mechanical Function

↓

Potential Failure Mode

↓

Potential Effect

↓

Potential Cause

↓

Current Design Controls

↓

Risk Evaluation

↓

Recommended Actions

↓

Verification

The analysis shall be updated throughout the product development lifecycle.

---

# 13.4 Mechanical Functions

Major mechanical functions include:

| Subsystem         | Primary Function                    |
| ----------------- | ----------------------------------- |
| Cabinet Frame     | Provide structural support          |
| Drawer System     | Enable controlled medication access |
| Lock Mechanism    | Prevent unauthorized access         |
| Storage Module    | Organize medications                |
| Sensor Mounts     | Maintain measurement accuracy       |
| Camera Mount      | Maintain imaging geometry           |
| Cooling Structure | Support thermal management          |

---

# 13.5 Representative Failure Modes

| Component         | Failure Mode                |
| ----------------- | --------------------------- |
| Drawer Rail       | Excessive wear              |
| Drawer Housing    | Structural deformation      |
| Lock Plate        | Misalignment                |
| Solenoid Bracket  | Loosening                   |
| Load Cell Mount   | Plastic deformation         |
| Camera Bracket    | Position drift              |
| Cooling Fan Mount | Vibration-induced loosening |

---

# 13.6 Failure Effects

Typical effects include:

| Failure Mode           | Possible Effect                              |
| ---------------------- | -------------------------------------------- |
| Drawer jam             | Medication inaccessible                      |
| Lock failure           | Unauthorized access or inability to dispense |
| Sensor misalignment    | Incorrect inventory measurements             |
| Camera displacement    | Reduced inspection accuracy                  |
| Structural deformation | Drawer alignment errors                      |
| Fan mount failure      | Reduced cooling efficiency                   |

Failure effects shall be evaluated at the subsystem and system levels.

---

# 13.7 Potential Causes

Mechanical failures may result from:

- Manufacturing variation.
- Improper assembly.
- Excessive loading.
- Material fatigue.
- Wear.
- Corrosion.
- Vibration.
- Accidental impact.
- Inadequate maintenance.

---

# 13.8 Current Design Controls

Current preventive controls include:

- Structural analysis.
- GD&T and tolerance control.
- Assembly fixtures.
- Standardized fasteners.
- Functional testing.
- Prototype validation.
- Preventive maintenance procedures.

These controls reduce the likelihood of mechanical failures.

---

# 13.9 Recommended Risk Evaluation

A qualitative risk assessment shall be performed using three factors.

| Factor         | Description                                    |
| -------------- | ---------------------------------------------- |
| Severity (S)   | Impact of the failure                          |
| Occurrence (O) | Likelihood of the failure                      |
| Detection (D)  | Likelihood of detecting the failure before use |

Risk prioritization should follow the methodology adopted by the project (for example, AIAG & VDA Action Priority or an equivalent documented process), rather than relying solely on a single numerical index.

---

# 13.10 Example Mechanical FMEA

| Item            | Failure Mode | Effect               | Cause                  | Current Control      | Recommended Action              |
| --------------- | ------------ | -------------------- | ---------------------- | -------------------- | ------------------------------- |
| Drawer Rail     | Wear         | Drawer binding       | Repeated cycling       | Endurance testing    | Specify higher cycle-life rails |
| Lock Plate      | Misalignment | Lock fails to engage | Tolerance accumulation | GD&T inspection      | Add locating features           |
| Camera Bracket  | Drift        | Vision error         | Vibration              | Torque specification | Add locking fasteners           |
| Load Cell Mount | Deformation  | Measurement error    | Overload               | Structural analysis  | Add overload stop               |

---

# 13.11 Corrective Actions

Potential improvements include:

- Reinforcing structural brackets.
- Increasing alignment features.
- Selecting higher durability components.
- Improving assembly procedures.
- Adding inspection points.
- Introducing overload protection.

Corrective actions shall be verified before implementation.

---

# 13.12 Verification of Actions

Each implemented action shall be verified through:

| Verification Method | Objective                       |
| ------------------- | ------------------------------- |
| Functional testing  | Confirm proper operation        |
| Endurance testing   | Evaluate long-term durability   |
| Inspection          | Verify dimensional improvements |
| Prototype testing   | Validate corrective action      |
| Design review       | Confirm implementation          |

---

# 13.13 Documentation

Mechanical FMEA documentation shall include:

- Revision history.
- Team members.
- Design assumptions.
- Failure analysis worksheets.
- Recommended actions.
- Verification records.
- Approval status.

The FMEA shall remain a living document and be updated when significant design changes occur.

---

# 13.14 Continuous Improvement

Mechanical failure data collected during prototype evaluation, production, and field operation should be reviewed periodically to identify recurring issues and improve future revisions of the design.

Lessons learned shall be incorporated into subsequent design iterations.

---

# 13.15 Chapter Summary

This chapter defines the Mechanical Failure Mode and Effects Analysis (FMEA) for the I-AMDC. It identifies potential mechanical failure modes, evaluates their effects and causes, reviews existing design controls, and establishes a structured process for risk reduction and continuous improvement. Mechanical FMEA supports the development of a robust, maintainable, and reliable dispensing cabinet suitable for long-term operation.


