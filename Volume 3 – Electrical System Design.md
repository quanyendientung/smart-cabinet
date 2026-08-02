# Volume 3 – Electrical System Design

# Chapter 1. Electrical System Requirements

---

# 1.1 Purpose

This chapter defines the electrical requirements for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It establishes the functional, performance, safety, and maintainability requirements for the electrical subsystem, providing the engineering basis for power distribution, control, communication, and protection.

The electrical subsystem shall provide reliable power delivery and control to all mechanical, embedded, sensing, and computing components throughout the operational lifecycle.

---

# 1.2 Scope

This chapter covers:

- Electrical architecture requirements.
- Power requirements.
- Protection requirements.
- Grounding strategy.
- Maintainability.
- Expandability.
- Regulatory considerations.

Detailed circuit implementation is presented in subsequent chapters.

---

# 1.3 Electrical Design Objectives

The electrical subsystem shall:

- Supply stable power to all loads.
- Protect equipment from electrical faults.
- Support modular expansion.
- Facilitate maintenance.
- Minimize electromagnetic interference.
- Ensure operational safety.
- Support continuous operation.

---

# 1.4 Electrical Subsystems

The cabinet electrical architecture consists of:

```
Electrical System├── AC Distribution├── UPS├── DC Power Distribution├── Industrial PC├── PLC├── STM32 Controller├── Sensors├── Actuators├── Network Equipment├── Human Machine Interface└── Protection Devices
```

Each subsystem shall operate independently while remaining electrically integrated.

---

# 1.5 Functional Requirements

The electrical system shall support:

- Cabinet startup.
- Continuous operation.
- Safe shutdown.
- Power failure recovery.
- Battery backup.
- Hardware diagnostics.
- Emergency stop.
- Future hardware expansion.

---

# 1.6 Power Consumers

Typical electrical loads include:

| Category       | Examples                     |
| -------------- | ---------------------------- |
| Computing      | Industrial PC                |
| Control        | PLC, STM32                   |
| Motion         | Solenoid locks               |
| Sensors        | Load cell, Hall sensor, RFID |
| Vision         | Camera, LED lighting         |
| Communication  | Ethernet switch              |
| User Interface | Touchscreen, LEDs, buzzer    |

Power demand shall be evaluated during detailed electrical design.

---

# 1.7 Power Quality Requirements

The electrical system shall provide:

- Stable DC voltage.
- Controlled startup.
- Controlled shutdown.
- Protection against overcurrent.
- Protection against short circuit.
- Protection against reverse polarity where applicable.

Voltage tolerance shall satisfy the requirements of connected equipment.

---

# 1.8 Availability Requirements

Electrical availability shall support:

- Normal operation.
- Temporary utility power interruption.
- Controlled restart after power restoration.
- Fault isolation of individual subsystems where practical.

Critical subsystems should remain operational during short-duration power disturbances in accordance with the system architecture.

---

# 1.9 Safety Requirements

The electrical design shall:

- Protect personnel from electric shock.
- Protect equipment from electrical damage.
- Separate hazardous voltages from low-voltage control circuits.
- Support emergency isolation.
- Prevent accidental energization during maintenance.

---

# 1.10 Grounding Philosophy

Grounding shall include:

- Protective Earth (PE).
- Functional grounding where required.
- Signal reference management.
- Cabinet bonding.

Grounding shall minimize electrical noise while maintaining personnel safety.

---

# 1.11 Maintainability

The electrical architecture shall support:

- Modular replacement.
- Accessible wiring.
- Clear identification.
- Replaceable protection devices.
- Simple troubleshooting.

---

# 1.12 Expandability

Future expansion may include:

- Additional drawers.
- Additional sensors.
- Extra cameras.
- Additional communication modules.
- AI accelerator hardware.
- Remote maintenance hardware.

The electrical architecture shall provide capacity for future growth where practical.

---

# 1.13 Environmental Requirements

The electrical subsystem shall operate within the environmental conditions specified at the system level.

Design considerations include:

- Ambient temperature.
- Relative humidity.
- Dust exposure.
- Mechanical vibration.

Component selection shall be compatible with the intended installation environment.

---

# 1.14 Verification

Electrical requirements shall be verified through:

| Verification Activity | Objective                       |
| --------------------- | ------------------------------- |
| Requirement Review    | Confirm completeness            |
| Design Review         | Verify architecture             |
| Power Budget Analysis | Confirm supply capacity         |
| Prototype Testing     | Validate electrical performance |
| Inspection            | Verify implementation           |

---

# 1.15 Chapter Summary

This chapter establishes the electrical system requirements for the I-AMDC, including power delivery, protection, safety, grounding, maintainability, and expandability. These requirements provide the foundation for the detailed electrical design presented in the following chapters.



# Chapter 2. Electrical System Architecture

---

# 2.1 Purpose

This chapter defines the electrical architecture of the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It establishes the overall organization of electrical subsystems, power flow, signal flow, communication interfaces, and subsystem boundaries.

The architecture provides the framework for subsequent electrical hardware design, wiring, protection, and system integration.

---

# 2.2 Design Objectives

The electrical architecture shall:

- Distribute electrical power safely.
- Separate power and signal circuits.
- Support modular hardware.
- Simplify maintenance.
- Facilitate troubleshooting.
- Allow future expansion.
- Improve overall system reliability.

---

# 2.3 High-Level Electrical Architecture

```
                    AC Utility                        │                Main Circuit Breaker                        │          ┌─────────────┴─────────────┐          │                           │         UPS                    AC Auxiliary          │      AC/DC Power Supply          │     +----+-----+------------------------------+     │          │                              │   24VDC      12VDC                          5VDC     │          │                              │     │          │                              │ PLC / IO    Locks / Fans              STM32 / Sensors     │Industrial Ethernet     │Industrial PC
```

                    AC Utility
                        │
                Main Circuit Breaker
                        │
          ┌─────────────┴─────────────┐
          │                           │
         UPS                    AC Auxiliary
          │
      AC/DC Power Supply
          │
     +----+-----+------------------------------+
     │          │                              │

   24VDC      12VDC                          5VDC
     │          │                              │
     │          │                              │
 PLC / IO    Locks / Fans              STM32 / Sensors
     │
Industrial Ethernet
     │
Industrial PC

The architecture shall isolate power conversion, control, and communication functions while maintaining coordinated system operation.

---

# 2.4 Functional Electrical Modules

The electrical system shall consist of the following modules.

```
Electrical System├── Utility Power Interface├── UPS Module├── Power Supply Module├── DC Distribution Module├── PLC Module├── STM32 Embedded Module├── Industrial PC├── Communication Network├── Sensor Network├── Actuator Network├── Safety Circuits└── Human Machine Interface
```

Electrical System

├── Utility Power Interface
├── UPS Module
├── Power Supply Module
├── DC Distribution Module
├── PLC Module
├── STM32 Embedded Module
├── Industrial PC
├── Communication Network
├── Sensor Network
├── Actuator Network
├── Safety Circuits
└── Human Machine Interface

Each module shall be electrically independent where practical.

---

# 2.5 Power Flow

Electrical power shall follow the sequence below.

```
Utility AC↓Circuit Protection↓UPS↓Power Supply↓DC Distribution↓Electrical Loads
```

Utility AC

↓

Circuit Protection

↓

UPS

↓

Power Supply

↓

DC Distribution

↓

Electrical Loads

Power shall pass through dedicated protection devices before reaching downstream equipment.

---

# 2.6 Signal Flow

Control information shall follow the architecture below.

```
User↓Face Recognition↓Industrial PC↓REST API↓PLC↓STM32↓Sensors / Locks↓Status Feedback↓PLC↓Industrial PC↓HIS Database
```

User

↓

Face Recognition

↓

Industrial PC

↓

REST API

↓

PLC

↓

STM32

↓

Sensors / Locks

↓

Status Feedback

↓

PLC

↓

Industrial PC

↓

HIS Database

The architecture separates high-level application logic from real-time hardware control.

---

# 2.7 Electrical Domain Separation

To improve reliability, electrical functions shall be separated into independent domains.

| Domain        | Typical Equipment        |
| ------------- | ------------------------ |
| Power         | UPS, Power Supply        |
| Control       | PLC                      |
| Embedded      | STM32                    |
| Computing     | Industrial PC            |
| Communication | Ethernet Switch          |
| Sensors       | Load Cells, Hall Sensors |
| Actuation     | Locks, Indicators        |

Domain separation minimizes fault propagation.

---

# 2.8 Voltage Domains

The cabinet may employ multiple DC voltage levels.

| Voltage | Typical Loads                                    |
| ------- | ------------------------------------------------ |
| 24 VDC  | PLC, industrial sensors, solenoid drivers        |
| 12 VDC  | Cooling fans, selected peripherals (if required) |
| 5 VDC   | STM32, logic circuits, USB devices               |
| 3.3 VDC | Microcontrollers and digital ICs                 |

The final voltage architecture shall be determined during component selection.

---

# 2.9 Communication Architecture

The electrical architecture shall support multiple communication networks.

```
Industrial PC↓Gigabit Ethernet↓Managed Switch↓PLC↓STM32 Gateway↓Local Sensors
```

Industrial PC

↓

Gigabit Ethernet

↓

Managed Switch

↓

PLC

↓

STM32 Gateway

↓

Local Sensors

Each communication interface shall operate independently while supporting coordinated system behavior.

---

# 2.10 Hardware Responsibilities

| Hardware        | Primary Responsibility                                  |
| --------------- | ------------------------------------------------------- |
| Industrial PC   | HIS application, AI inference, database synchronization |
| PLC             | Machine control, interlocks, I/O coordination           |
| STM32           | Low-level device control, sensor acquisition            |
| UPS             | Backup power                                            |
| Ethernet Switch | Network connectivity                                    |
| Power Supply    | DC power conversion                                     |

Each controller shall execute only the functions assigned within the system architecture.

---

# 2.11 Fault Isolation

The architecture shall support isolation of electrical faults.

Examples include:

- Individual fuse protection.
- Independent DC branches.
- Separate communication segments.
- Modular connector interfaces.
- Diagnostic status reporting.

Fault isolation reduces system downtime and simplifies troubleshooting.

---

# 2.12 Scalability

The architecture shall support future expansion, including:

- Additional drawers.
- Additional PLC I/O modules.
- Extra STM32 nodes.
- Additional cameras.
- Additional environmental sensors.
- AI accelerator modules.

Expansion shall not require redesign of the primary electrical backbone.

---

# 2.13 Design Principles

The electrical architecture shall:

- Minimize unnecessary wiring.
- Separate noisy and sensitive circuits.
- Standardize connectors.
- Support modular testing.
- Simplify maintenance.
- Provide clear electrical boundaries.

---

# 2.14 Verification

| Verification Activity | Objective                       |
| --------------------- | ------------------------------- |
| Architecture Review   | Validate subsystem organization |
| Interface Review      | Verify electrical interfaces    |
| Power Flow Review     | Confirm distribution paths      |
| Signal Flow Review    | Verify communication paths      |
| Expandability Review  | Confirm future scalability      |

---

# 2.15 Chapter Summary

This chapter defines the electrical architecture of the I-AMDC, including subsystem organization, power distribution, signal flow, voltage domains, communication interfaces, fault isolation, and scalability. The architecture establishes the foundation for detailed electrical implementation presented in subsequent chapters.

# Kỹ thuật – Một điều tôi đề xuất điều chỉnh

Dựa trên toàn bộ các Volume trước, tôi khuyến nghị **không để PLC giao tiếp trực tiếp với tất cả cảm biến**.

Kiến trúc phân tầng sẽ hợp lý hơn:

```
Industrial PC        │        │ Ethernet        │       PLC        │        │ RS-485 / CAN / Ethernet        │      STM32   ┌────┴────┐   │         │Sensors   Actuators
```

Lý do:

- **Industrial PC** xử lý AI, HIS, cơ sở dữ liệu và giao diện người dùng.
- **PLC** chịu trách nhiệm điều khiển trình tự, liên động (interlock) và logic thời gian thực ở cấp máy.
- **STM32** đảm nhiệm các tác vụ thời gian thực ở mức thiết bị như đọc load cell, Hall sensor, điều khiển LED, khóa điện và quét cảm biến.

Kiến trúc này giúp PLC không bị quá tải bởi các tác vụ lấy mẫu tốc độ cao hoặc điều khiển mức thấp, đồng thời giữ được ranh giới rõ ràng giữa phần mềm ứng dụng, điều khiển máy và firmware nhúng. Đây cũng là kiến trúc thường thấy trong các hệ thống mechatronics có tích hợp AI và thị giác máy.



# Chapter 3. Power Budget Analysis

---

# 3.1 Purpose

This chapter defines the electrical power budget for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It estimates power consumption, allocates electrical capacity, and establishes the basis for selecting power supplies, UPS units, protection devices, and wiring.

The power budget shall ensure reliable operation under both normal and backup power conditions.

---

# 3.2 Objectives

The power budget shall:

- Estimate total electrical demand.
- Determine peak power requirements.
- Size power supplies appropriately.
- Support UPS selection.
- Allocate safety margins.
- Prevent electrical overloading.
- Facilitate future expansion.

---

# 3.3 Power Budget Methodology

The electrical power analysis follows the sequence:

```
Identify Loads↓Determine Rated Power↓Estimate Simultaneous Operation↓Calculate Total Power↓Apply Safety Margin↓Select Power Supply↓Verify UPS Capacity
```

Identify Loads

↓

Determine Rated Power

↓

Estimate Simultaneous Operation

↓

Calculate Total Power

↓

Apply Safety Margin

↓

Select Power Supply

↓

Verify UPS Capacity

Power calculations shall be updated whenever hardware changes occur.

---

# 3.4 Electrical Loads

Representative electrical loads include:

| Category             | Typical Equipment              |
| -------------------- | ------------------------------ |
| Industrial Computing | Industrial PC                  |
| Machine Control      | PLC                            |
| Embedded Control     | STM32                          |
| Sensors              | Load cells, Hall sensors, RFID |
| Vision               | Camera, LED illumination       |
| Actuators            | Solenoid locks, buzzers        |
| Networking           | Ethernet switch                |
| Human Interface      | Touchscreen, indicator LEDs    |

Actual power values shall be obtained from component datasheets during detailed design.

---

# 3.5 Load Classification

Electrical loads shall be classified according to operational characteristics.

| Classification    | Description                                   |
| ----------------- | --------------------------------------------- |
| Continuous Load   | Operates continuously during normal operation |
| Intermittent Load | Operates only when required                   |
| Startup Load      | Temporary inrush current                      |
| Emergency Load    | Required during utility power failure         |

This classification supports UPS sizing and protection design.

---

# 3.6 Example Power Budget Structure

| Load             | Voltage | Rated Current | Rated Power | Duty Cycle   |
| ---------------- | ------- | ------------- | ----------- | ------------ |
| Industrial PC    | TBD     | TBD           | TBD         | Continuous   |
| PLC              | TBD     | TBD           | TBD         | Continuous   |
| STM32 Controller | TBD     | TBD           | TBD         | Continuous   |
| Camera           | TBD     | TBD           | TBD         | Continuous   |
| Solenoid Lock    | TBD     | TBD           | TBD         | Intermittent |
| Ethernet Switch  | TBD     | TBD           | TBD         | Continuous   |

Numerical values shall be determined after final hardware selection.

---

# 3.7 Simultaneous Load Analysis

Not all electrical loads operate simultaneously.

```
Continuous Loads+Intermittent Loads+Peak Startup Loads↓Maximum Demand
```

Continuous Loads

+

Intermittent Loads

+

Peak Startup Loads

↓

Maximum Demand

Simultaneous operation assumptions shall be documented and justified.

---

# 3.8 Power Supply Sizing

Power supplies shall be selected considering:

- Continuous load demand.
- Peak demand.
- Startup current.
- Future expansion.
- Manufacturer derating recommendations.

Adequate reserve capacity shall be maintained to accommodate operational variability.

---

# 3.9 UPS Capacity Planning

The UPS shall support critical subsystems during utility power interruption.

Typical protected loads include:

- Industrial PC.
- PLC.
- STM32 Controller.
- Ethernet Switch.
- Critical sensors.

The required backup duration shall be defined by system-level operational requirements.

---

# 3.10 Voltage Drop Considerations

Voltage drop shall be evaluated for:

- Long DC cable runs.
- High-current circuits.
- Solenoid wiring.
- Power distribution branches.

Acceptable voltage limits shall satisfy equipment operating specifications.

---

# 3.11 Power Distribution Margin

Design margin shall account for:

- Future expansion.
- Component aging.
- Manufacturing variation.
- Ambient temperature effects.
- Temporary overload conditions.

Margins shall be documented as part of the power budget.

---

# 3.12 Thermal Implications

Power consumption directly influences thermal performance.

Power budget results shall be coordinated with:

- Cooling system design.
- Ventilation.
- Thermal monitoring.
- Component spacing.

Electrical and thermal analyses shall be reviewed together during detailed design.

---

# 3.13 Verification

| Verification Activity    | Objective                  |
| ------------------------ | -------------------------- |
| Datasheet Review         | Confirm power ratings      |
| Power Budget Calculation | Verify total demand        |
| Prototype Measurement    | Validate calculated values |
| UPS Runtime Test         | Confirm backup duration    |
| Startup Test             | Verify inrush performance  |

---

# 3.14 Documentation

The power budget documentation shall include:

- Load inventory.
- Assumptions.
- Calculation methodology.
- Safety margins.
- Component ratings.
- Revision history.

Documentation shall be maintained throughout product development.

---

# 3.15 Chapter Summary

This chapter defines the power budget analysis for the I-AMDC, including load identification, power estimation, load classification, power supply sizing, UPS planning, voltage drop considerations, and verification. The power budget provides the engineering basis for selecting electrical power components and ensuring reliable operation under both normal and backup conditions.

# Khuyến nghị cho dự án của bạn

Đến đây, thay vì chỉ làm một bảng công suất đơn giản, tôi khuyến nghị xây dựng **ba tài liệu riêng** trong quá trình thiết kế:

1. **Power Budget Table**
   
   - Công suất từng thiết bị.
   - Điện áp.
   - Dòng điện.
   - Duty cycle.
   - Công suất đỉnh và công suất liên tục.

2. **Power Distribution Tree**
   
   ```
   AC 220V   │  MCB   │  UPS   │AC/DC PSU   │├── 24VDC├── 12VDC├── 5VDC└── 3.3VDC
   ```

3. **Power Sequence Diagram**
   
   ```
   AC ON   ↓UPS Ready   ↓24V Available   ↓PLC Boot   ↓STM32 Boot   ↓Ethernet Switch   ↓Industrial PC   ↓HIS Service   ↓Face Recognition   ↓Cabinet Ready
   ```

Ba tài liệu này sẽ được sử dụng xuyên suốt các chương tiếp theo về **AC Distribution**, **DC Distribution**, **UPS Integration** và **Power Protection**, đồng thời là cơ sở cho việc kiểm thử và vận hành hệ thống.

# Chapter 4. AC Power Distribution Design

---

# 4.1 Purpose

This chapter defines the AC power distribution system for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the architecture, protective devices, power routing, isolation methods, and installation requirements for distributing utility power safely and reliably.

The AC distribution system provides the electrical backbone supplying all downstream power conversion and critical equipment.

---

# 4.2 Design Objectives

The AC distribution system shall:

- Safely receive utility power.
- Protect equipment against electrical faults.
- Distribute power efficiently.
- Facilitate maintenance.
- Support emergency isolation.
- Minimize downtime.
- Comply with applicable electrical safety requirements.

---

# 4.3 AC Distribution Architecture

```
        Utility AC            │     Main Disconnect Switch            │     Main Circuit Breaker            │      Surge Protection Device            │        UPS Input            │      UPS Output            │      AC Distribution Block      ├───────────────┐      │               │ Power Supply     Auxiliary AC      │               │      ▼               ▼   DC System      Cooling Fan                  Maintenance Outlet
```

        Utility AC
    
            │
    
     Main Disconnect Switch
    
            │
    
     Main Circuit Breaker
    
            │
    
      Surge Protection Device
    
            │
    
        UPS Input
    
            │
    
      UPS Output
    
            │
    
      AC Distribution Block
    
      ├───────────────┐
      │               │

 Power Supply     Auxiliary AC
      │               │
      ▼               ▼
   DC System      Cooling Fan
                  Maintenance Outlet

The architecture shall provide selective protection and clear separation of power branches.

---

# 4.4 Utility Power Interface

The cabinet shall provide an interface for connection to the facility electrical system.

The interface shall include:

- AC input terminal.
- Protective Earth (PE).
- Main disconnect.
- Cable strain relief.
- Clearly identified terminals.

Electrical ratings shall be defined according to the installation requirements.

---

# 4.5 Main Disconnect Device

The cabinet shall include a main disconnect device capable of isolating all internal AC circuits.

Requirements include:

- Lockable OFF position where required.
- Visible indication of ON/OFF state.
- Accessible location.
- Appropriate interrupting capacity.

The disconnect device shall allow safe maintenance activities.

---

# 4.6 Circuit Protection

Protection devices shall be selected according to the characteristics of each electrical load.

Typical protection devices include:

| Protection Device                               | Function                                 |
| ----------------------------------------------- | ---------------------------------------- |
| Miniature Circuit Breaker (MCB)                 | Overcurrent protection                   |
| Fuse                                            | Branch circuit protection                |
| Residual Current Device (RCD), where applicable | Protection against earth leakage         |
| Surge Protective Device (SPD)                   | Protection against transient overvoltage |

Selection shall be based on equipment ratings and applicable electrical standards.

---

# 4.7 Branch Distribution

The AC distribution system shall separate major loads into independent branches.

Example:

```
Main AC Bus├── UPS├── Auxiliary Outlet├── Cooling Equipment└── Service Power
```

Main AC Bus

├── UPS

├── Auxiliary Outlet

├── Cooling Equipment

└── Service Power

Independent branches improve fault isolation and maintenance.

---

# 4.8 Protective Earth (PE)

Protective Earth shall be connected to:

- Cabinet frame.
- Metal doors.
- Mounting plates.
- Industrial PC chassis.
- Power supply chassis.
- UPS chassis.

Earth continuity shall be verified during commissioning.

---

# 4.9 Neutral Distribution

Neutral conductors shall:

- Be routed separately from Protective Earth.
- Be appropriately sized.
- Be clearly identified.
- Terminate at dedicated terminal blocks.

Neutral-to-earth bonding shall follow local electrical regulations and the selected power system configuration.

---

# 4.10 Cable Selection

AC power cables shall be selected considering:

- Current-carrying capacity.
- Voltage rating.
- Temperature rating.
- Mechanical protection.
- Installation method.

Cable sizing shall be supported by engineering calculations and applicable standards.

---

# 4.11 Internal Wiring

Internal AC wiring shall:

- Be mechanically protected.
- Be routed separately from low-voltage signal wiring.
- Avoid sharp bends.
- Maintain minimum bending radius.
- Use cable ducts or wiring channels where appropriate.

---

# 4.12 Safety Labeling

The cabinet shall include durable labels indicating:

- Incoming AC voltage.
- Protective Earth connection.
- Electrical hazard warnings.
- Main disconnect location.
- Circuit identification.

Labels shall remain legible throughout the expected service life.

---

# 4.13 Maintenance Considerations

The AC distribution system shall support:

- Easy access to protection devices.
- Replacement of circuit breakers.
- Inspection of terminal connections.
- Verification of earth continuity.
- Periodic electrical maintenance.

Maintenance shall be possible without disturbing unrelated subsystems.

---

# 4.14 Verification

| Verification Activity      | Objective                    |
| -------------------------- | ---------------------------- |
| Continuity Test            | Verify electrical continuity |
| Earth Continuity Test      | Confirm protective grounding |
| Insulation Resistance Test | Verify insulation quality    |
| Circuit Breaker Test       | Confirm protection operation |
| Functional Power-Up Test   | Validate AC distribution     |

---

# 4.15 Design Guidelines

The AC distribution system shall:

- Minimize wiring complexity.
- Maximize operator safety.
- Separate power and signal circuits.
- Provide selective fault protection.
- Facilitate inspection and maintenance.
- Support future expansion where practical.

---

# 4.16 Chapter Summary

This chapter defines the AC power distribution design for the I-AMDC, including utility power interface, protective devices, branch circuits, grounding, neutral distribution, cable selection, maintenance, and verification. The AC distribution system establishes the foundation for safe and reliable electrical operation of the cabinet.

# Kỹ thuật – Điều chỉnh quan trọng cho dự án của bạn

Dựa trên kiến trúc bạn đã xây dựng (Industrial PC + PLC + STM32 + UPS), tôi **khuyến nghị không cấp trực tiếp AC cho nhiều thiết bị bên trong tủ**.

Thay vào đó, chỉ nên có một số ít tải AC:

```
220 VAC    │ Main Disconnect    │   MCB    │   SPD    │   UPS    │    ├──────────────┐    │              │AC/DC PSU      Industrial PC*                   │                   (*nếu IPC dùng nguồn AC trực tiếp)
```

Sau đó:

- **24 VDC** → PLC, relay, cảm biến công nghiệp, khóa điện (qua driver), HMI (nếu dùng 24 VDC).
- **12 VDC** → Quạt, LED công suất, một số camera (nếu yêu cầu).
- **5 VDC** → STM32, USB devices, logic.
- **3.3 VDC** → Vi điều khiển và IC số (tạo cục bộ trên bo mạch).

Kiến trúc này có các ưu điểm:

- Giảm số lượng dây AC chạy trong tủ, tăng an toàn.
- Phần lớn hệ thống hoạt động ở điện áp thấp (SELV), dễ bảo trì hơn.
- Đơn giản hóa bảo vệ điện và giảm nguy cơ nhiễu điện từ.
- Phù hợp với cách bố trí của nhiều tủ điều khiển công nghiệp hiện đại.

Chương tiếp theo sẽ là **Chapter 5 – DC Power Distribution Design**, nơi chúng ta thiết kế chi tiết các đường **24 VDC, 12 VDC, 5 VDC và 3.3 VDC**, bao gồm phân phối nguồn, bảo vệ từng nhánh, lựa chọn terminal blocks và nguyên tắc đi dây điện áp thấp.



# Chapter 5. DC Power Distribution Design

---

# 5.1 Purpose

This chapter defines the DC power distribution architecture for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the voltage domains, power conversion, distribution topology, protection strategy, and wiring principles required to supply all DC-powered subsystems safely and reliably.

The objective is to ensure stable DC power delivery while supporting modularity, maintainability, and future expansion.

---

# 5.2 Design Objectives

The DC power distribution system shall:

- Provide regulated DC voltages to all electrical loads.
- Separate voltage domains according to equipment requirements.
- Protect individual power branches.
- Minimize voltage drop.
- Facilitate maintenance and troubleshooting.
- Support modular expansion.
- Improve overall electrical reliability.

---

# 5.3 DC Power Architecture

```
             UPS Output (AC)                    │            AC/DC Power Supply                    │              24 VDC Main Bus                    │      ┌─────────────┼─────────────┐      │             │             │   PLC & I/O    24V Sensors   DC/DC Converter                                      │                           ┌──────────┴──────────┐                           │                     │                        12 VDC               5 VDC                           │                     │                      Fans, LEDs         STM32, USB                                              │                                         LDO / Buck                                              │                                           3.3 VDC
```

             UPS Output (AC)
    
                    │
    
            AC/DC Power Supply
    
                    │
              24 VDC Main Bus
                    │
      ┌─────────────┼─────────────┐
      │             │             │

   PLC & I/O    24V Sensors   DC/DC Converter
                                      │
                           ┌──────────┴──────────┐
                           │                     │
                        12 VDC               5 VDC
                           │                     │
                      Fans, LEDs         STM32, USB
                                              │
                                         LDO / Buck
                                              │
                                           3.3 VDC

The architecture shall minimize unnecessary voltage conversions while maintaining stable output voltages.

---

# 5.4 Voltage Domains

The electrical system shall employ multiple voltage domains.

| Voltage | Typical Loads                                    |
| ------- | ------------------------------------------------ |
| 24 VDC  | PLC, industrial I/O, relays, solenoid drivers    |
| 12 VDC  | Cooling fans, LED illumination, selected cameras |
| 5 VDC   | STM32 boards, USB peripherals, logic modules     |
| 3.3 VDC | MCU cores, digital ICs, communication modules    |

Each voltage domain shall be electrically isolated through dedicated converters or regulators where required.

---

# 5.5 Main DC Bus

The 24 VDC bus shall serve as the primary distribution backbone.

Typical loads include:

- PLC CPU
- Digital I/O modules
- Analog I/O modules
- Industrial sensors
- Relay modules
- Solenoid driver circuits

The main bus shall be capable of supporting continuous operation and anticipated expansion.

---

# 5.6 Secondary DC Rails

Secondary voltage rails shall be generated from the primary 24 VDC bus.

```
24V↓DC/DC Converter↓12V↓DC/DC Converter↓5V↓LDO/Buck↓3.3V
```

24V

↓

DC/DC Converter

↓

12V

↓

DC/DC Converter

↓

5V

↓

LDO/Buck

↓

3.3V

Each converter shall be selected based on efficiency, load capacity, and thermal performance.

---

# 5.7 Branch Distribution

Each load category shall receive power through an independent branch.

Example:

```
24V Bus├── PLC├── I/O Modules├── Solenoid Drivers├── Sensor Power└── DC/DC Converter
```

24V Bus

├── PLC

├── I/O Modules

├── Solenoid Drivers

├── Sensor Power

└── DC/DC Converter

Branch separation improves fault isolation and maintenance.

---

# 5.8 Branch Protection

Each branch shall include appropriate protection.

Possible protection devices include:

| Device                  | Function                               |
| ----------------------- | -------------------------------------- |
| Miniature DC Fuse       | Branch overcurrent protection          |
| Electronic Fuse (eFuse) | Intelligent protection and diagnostics |
| Resettable Fuse (PTC)   | Automatic recovery after overload      |
| DC Circuit Breaker      | High-current branch protection         |

Protection devices shall be coordinated to avoid unnecessary interruption of unrelated loads.

---

# 5.9 Voltage Regulation

Voltage regulation shall satisfy the requirements of connected equipment.

The design shall consider:

- Output voltage accuracy.
- Load regulation.
- Line regulation.
- Ripple and noise.
- Startup behavior.

Power quality shall meet the specifications of each subsystem.

---

# 5.10 Voltage Drop

Voltage drop shall be evaluated for:

- Long cable runs.
- High-current branches.
- Solenoid wiring.
- Camera power cables.

Voltage at the load terminals shall remain within the operating range specified by the equipment manufacturer.

---

# 5.11 Power Sequencing

The DC system shall support controlled startup.

```
24V Available↓PLC Startup↓STM32 Startup↓Network Switch↓Industrial PC↓Camera↓Solenoid Drivers↓System Ready
```

24V Available

↓

PLC Startup

↓

STM32 Startup

↓

Network Switch

↓

Industrial PC

↓

Camera

↓

Solenoid Drivers

↓

System Ready

Power sequencing shall prevent unstable startup conditions and reduce inrush effects.

---

# 5.12 Wiring Principles

DC wiring shall comply with the following principles:

- Separate power and signal cables.
- Maintain cable identification.
- Use standardized wire colors.
- Route cables within designated ducts.
- Avoid unnecessary cable crossings.
- Provide strain relief at connectors.

---

# 5.13 Connector Selection

Connectors shall be selected considering:

- Current rating.
- Mechanical durability.
- Locking mechanism.
- Ease of maintenance.
- Standard availability.

Connector types shall be standardized wherever practical.

---

# 5.14 Monitoring

The electrical system may monitor:

- Main 24 VDC voltage.
- Secondary voltage rails.
- Power supply status.
- Branch current (optional).
- DC fault alarms.

Monitoring information may be used for diagnostics and preventive maintenance.

---

# 5.15 Verification

| Verification Activity      | Objective                 |
| -------------------------- | ------------------------- |
| Output Voltage Measurement | Verify regulation         |
| Load Test                  | Confirm power capacity    |
| Voltage Drop Measurement   | Validate distribution     |
| Branch Protection Test     | Verify protection devices |
| Startup Test               | Confirm power sequence    |

---

# 5.16 Design Guidelines

The DC distribution system shall:

- Minimize conversion losses.
- Standardize voltage domains.
- Protect individual branches.
- Simplify maintenance.
- Support modular expansion.
- Provide stable power under all operating conditions.

---

# 5.17 Chapter Summary

This chapter defines the DC power distribution system of the I-AMDC, including voltage domains, main and secondary power rails, branch protection, voltage regulation, wiring practices, monitoring, and verification. The DC architecture provides reliable low-voltage power to all electronic subsystems while supporting future scalability and maintainability.

# Kỹ thuật – Khuyến nghị nâng cấp kiến trúc

Dựa trên toàn bộ thiết kế của bạn, tôi đề xuất **không cấp 24 VDC trực tiếp vào tất cả các tải** mà chia thành các nhóm nguồn độc lập:

```
24VDC Main Bus│├── Fuse 1 → PLC├── Fuse 2 → Remote I/O├── Fuse 3 → Solenoid Locks├── Fuse 4 → Vision Lighting├── Fuse 5 → Ethernet Switch├── Fuse 6 → DC/DC (12V)├── Fuse 7 → DC/DC (5V)└── Spare Branches
```

Ngoài ra, nên sử dụng **các cầu đấu (terminal blocks)** để phân phối nguồn thay vì nối dây trực tiếp:

- **24 VDC Distribution Terminal**
- **0 VDC (Return) Terminal**
- **Protective Earth (PE) Terminal**

Cách bố trí này có ba ưu điểm chính:

1. Mỗi nhánh có thể được cô lập khi xảy ra sự cố mà không làm mất nguồn toàn bộ hệ thống.
2. Việc bảo trì và mở rộng (thêm ngăn kéo, cảm biến hoặc module) chỉ cần đấu nối vào các terminal hiện có.
3. Sơ đồ điện rõ ràng hơn, thuận tiện cho việc lập **wiring diagram**, đánh số dây (wire numbering) và kiểm tra trong quá trình lắp ráp.

Đây cũng là cách phân phối nguồn phổ biến trong các tủ điều khiển công nghiệp sử dụng PLC theo tiêu chuẩn thực hành của nhiều nhà tích hợp hệ thống.



# Chapter 6. UPS Integration Design

---

# 6.1 Purpose

This chapter defines the integration of the Uninterruptible Power Supply (UPS) within the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the electrical architecture, backup strategy, operational behavior during power disturbances, monitoring interfaces, and maintenance requirements.

The objective is to ensure uninterrupted operation of critical subsystems and to protect hardware and data during utility power interruptions.

---

# 6.2 Design Objectives

The UPS integration shall:

- Maintain power to critical loads during utility outages.
- Protect against voltage disturbances.
- Enable controlled system shutdown.
- Support automatic recovery after power restoration.
- Provide monitoring and diagnostics.
- Facilitate maintenance and battery replacement.
- Improve overall system availability.

---

# 6.3 UPS Architecture

```
          Utility AC              │      Main Circuit Breaker              │             SPD              │             UPS      ┌───────┴────────┐      │                │ Protected AC      Bypass (Optional)      │  AC/DC Power Supply      │   DC Distribution      │Critical Electrical Loads
```

          Utility AC
              │
      Main Circuit Breaker
              │
             SPD
              │
             UPS
      ┌───────┴────────┐
      │                │

 Protected AC      Bypass (Optional)
      │
  AC/DC Power Supply
      │
   DC Distribution
      │
Critical Electrical Loads

The UPS shall be positioned upstream of all critical DC power conversion equipment.

---

# 6.4 Critical Loads

Only essential equipment shall remain powered during a utility outage.

| Equipment         | Backup Priority           |
| ----------------- | ------------------------- |
| Industrial PC     | Critical                  |
| PLC               | Critical                  |
| STM32 Controller  | Critical                  |
| Ethernet Switch   | Critical                  |
| Database Storage  | Critical                  |
| Camera (optional) | Configurable              |
| LED Lighting      | Low Priority              |
| Cooling Fans      | As required               |
| Solenoid Locks    | Controlled operation only |

Non-essential loads may be disconnected to maximize backup duration.

---

# 6.5 Backup Operating Modes

The system shall support multiple operating modes.

| Mode             | Description                   |
| ---------------- | ----------------------------- |
| Normal Operation | Utility power available       |
| Battery Backup   | Utility power unavailable     |
| Low Battery      | Controlled shutdown initiated |
| Recovery         | Utility power restored        |
| Maintenance      | UPS bypass or service mode    |

Each mode shall be clearly defined in system documentation.

---

# 6.6 Power Failure Sequence

```
Utility Failure↓UPS Battery Mode↓PLC Receives UPS Status↓Industrial PC Receives Event↓Save Database Transactions↓Suspend Non-Critical Services↓Safe Shutdown (if required)
```

Utility Failure

↓

UPS Battery Mode

↓

PLC Receives UPS Status

↓

Industrial PC Receives Event

↓

Save Database Transactions

↓

Suspend Non-Critical Services

↓

Safe Shutdown (if required)

Critical control functions shall continue operating until shutdown conditions are reached.

---

# 6.7 Power Recovery Sequence

```
Utility Restored↓UPS Stabilization↓24V Available↓PLC Startup↓STM32 Startup↓Network Switch↓Industrial PC Boot↓Database Recovery↓System Diagnostics↓Cabinet Ready
```

Utility Restored

↓

UPS Stabilization

↓

24V Available

↓

PLC Startup

↓

STM32 Startup

↓

Network Switch

↓

Industrial PC Boot

↓

Database Recovery

↓

System Diagnostics

↓

Cabinet Ready

The recovery sequence shall prevent uncontrolled startup of interconnected devices.

---

# 6.8 UPS Monitoring

The UPS shall provide status information, including:

- Utility power status.
- Battery mode.
- Battery capacity.
- Remaining runtime.
- Fault status.
- Output voltage.
- Alarm conditions.

Monitoring may be implemented using:

- USB.
- Ethernet (SNMP).
- Modbus TCP.
- Modbus RTU.
- Dry contacts.

The selected interface shall be compatible with the system architecture.

---

# 6.9 Battery Management

Battery management shall consider:

- Charging control.
- Temperature effects.
- Battery health.
- End-of-life replacement.
- Periodic self-testing.

Battery replacement procedures shall be documented.

---

# 6.10 Load Shedding Strategy

To maximize runtime, optional load shedding may be implemented.

```
Battery Mode↓Disable Decorative LEDs↓Disable Auxiliary Lighting↓Reduce Display Brightness↓Suspend AI Processing (Optional)↓Maintain PLC↓Maintain STM32↓Maintain Database
```

Battery Mode

↓

Disable Decorative LEDs

↓

Disable Auxiliary Lighting

↓

Reduce Display Brightness

↓

Suspend AI Processing (Optional)

↓

Maintain PLC

↓

Maintain STM32

↓

Maintain Database

Only non-essential functions shall be shed.

---

# 6.11 Communication with Control System

UPS status shall be available to the Industrial PC and PLC.

Example monitored signals include:

| Signal           | Purpose                  |
| ---------------- | ------------------------ |
| Utility Fail     | Detect power outage      |
| Battery Low      | Initiate safe shutdown   |
| UPS Fault        | Generate alarm           |
| Battery Capacity | Runtime estimation       |
| UPS Online       | Confirm normal operation |

UPS events shall be logged for maintenance and diagnostics.

---

# 6.12 Maintenance

UPS maintenance shall include:

- Battery inspection.
- Battery replacement.
- Self-test verification.
- Alarm testing.
- Firmware updates (if applicable).
- Connector inspection.

Maintenance intervals shall follow manufacturer recommendations.

---

# 6.13 Verification

| Verification Activity   | Objective                         |
| ----------------------- | --------------------------------- |
| Utility Power Loss Test | Verify transition to battery mode |
| Battery Runtime Test    | Confirm backup duration           |
| Safe Shutdown Test      | Validate shutdown sequence        |
| Recovery Test           | Verify automatic restart          |
| UPS Alarm Test          | Confirm monitoring functionality  |

---

# 6.14 Design Guidelines

The UPS integration shall:

- Supply only critical loads.
- Support graceful shutdown.
- Prevent abrupt power loss.
- Enable automatic recovery.
- Provide comprehensive status monitoring.
- Simplify maintenance.

---

# 6.15 Chapter Summary

This chapter defines the UPS integration strategy for the I-AMDC, including backup architecture, operating modes, power failure handling, recovery procedures, battery management, monitoring, maintenance, and verification. Proper UPS integration improves system availability and protects both hardware and data during power disturbances.

# Khuyến nghị kỹ thuật cho dự án của bạn

Dựa trên kiến trúc hiện tại (**Industrial PC + PLC + STM32 + HIS + Face Recognition**), tôi đề xuất **UPS không chỉ là nguồn dự phòng mà còn là một thành phần được giám sát bởi hệ thống**.

Kiến trúc đề xuất:

```
UPS│├── AC Output│      ││   AC/DC PSU│└── Status Interface (USB hoặc Modbus)       │Industrial PC       │   HIS Backend       │RabbitMQ Event Bus       │Notification Service
```

Khi UPS phát hiện mất điện:

1. **Industrial PC** nhận sự kiện từ UPS.
2. HIS ghi log sự kiện mất nguồn.
3. Notification Service gửi cảnh báo đến quản trị viên (nếu hệ thống mạng còn hoạt động).
4. PLC chuyển máy sang chế độ an toàn.
5. Nếu pin UPS xuống dưới ngưỡng cấu hình, Industrial PC thực hiện **graceful shutdown** để tránh hỏng cơ sở dữ liệu.
6. Khi điện lưới phục hồi, PLC khởi động trước, sau đó Industrial PC, rồi các dịch vụ HIS, cuối cùng hệ thống tự kiểm tra trạng thái trước khi cho phép tiếp tục cấp phát thuốc.

Đây là kiến trúc thường được sử dụng trong các hệ thống công nghiệp có máy tính điều khiển và giúp đảm bảo tính toàn vẹn dữ liệu cũng như khả năng phục hồi sau sự cố mất điện.



# Chapter 7. Power Protection Design

---

# 7.1 Purpose

This chapter defines the electrical protection strategy for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the protective devices, fault isolation methods, grounding strategy, and coordination principles required to protect personnel, equipment, and system operation.

The objective is to minimize the consequences of electrical faults while maintaining system safety and operational continuity.

---

# 7.2 Design Objectives

The power protection system shall:

- Protect personnel from electrical hazards.
- Protect equipment from electrical damage.
- Detect abnormal operating conditions.
- Isolate faulty circuits.
- Prevent fault propagation.
- Support safe maintenance.
- Improve overall system reliability.

---

# 7.3 Protection Architecture

```
Utility AC↓Main Disconnect↓MCB↓SPD↓UPS↓AC/DC Power Supply↓24V Distribution↓Branch Protection↓Electrical Loads
```

Utility AC

↓

Main Disconnect

↓

MCB

↓

SPD

↓

UPS

↓

AC/DC Power Supply

↓

24V Distribution

↓

Branch Protection

↓

Electrical Loads

Protection shall be layered so that faults are isolated as close as possible to their source.

---

# 7.4 Protection Levels

Electrical protection shall be implemented at multiple levels.

| Protection Level  | Typical Device                                   |
| ----------------- | ------------------------------------------------ |
| Utility Input     | Main MCB                                         |
| Surge Protection  | SPD                                              |
| UPS Protection    | Internal UPS protection                          |
| Power Supply      | Internal protection                              |
| DC Main Bus       | DC fuse or DC breaker                            |
| Individual Branch | Fuse, eFuse, or PTC                              |
| PCB Level         | Polyfuse, TVS diode, reverse-polarity protection |

Each level shall protect downstream equipment without unnecessarily interrupting unrelated circuits.

---

# 7.5 Overcurrent Protection

Overcurrent protection shall be provided for:

- AC input.
- DC distribution.
- Solenoid branches.
- Lighting circuits.
- Communication equipment.
- Embedded electronics.

Protection devices shall be coordinated with expected operating currents and startup conditions.

---

# 7.6 Short Circuit Protection

The system shall detect and isolate short circuits.

Typical fault locations include:

- Damaged cables.
- Connector failures.
- Solenoid coils.
- PCB faults.
- Power converters.

Fault isolation shall prevent damage to unaffected subsystems.

---

# 7.7 Overvoltage Protection

Protection against transient overvoltage shall include:

- Surge Protective Devices (SPD) at the AC input.
- TVS diodes on sensitive DC circuits.
- Appropriate insulation clearances.
- Shielding where required.

Component selection shall consider expected surge environments.

---

# 7.8 Reverse Polarity Protection

Reverse polarity protection shall be applied where accidental incorrect wiring is possible.

Suitable methods include:

| Method                 | Application                  |
| ---------------------- | ---------------------------- |
| Reverse-polarity diode | Low-current circuits         |
| MOSFET protection      | High-efficiency power paths  |
| Keyed connectors       | Prevent incorrect connection |

Protection shall minimize the risk of equipment damage during installation or maintenance.

---

# 7.9 Ground Fault Protection

Where applicable, the system shall support detection of earth leakage through appropriately selected protective devices.

Ground fault protection shall be coordinated with the installation environment and applicable electrical regulations.

---

# 7.10 Emergency Power Isolation

The cabinet shall support emergency electrical isolation.

```
Emergency Stop↓Control Circuit Disabled↓PLC Outputs De-energized↓Solenoid Drivers Disabled↓Actuators Safe
```

Utility AC

↓

Main Disconnect

↓

MCB

↓

SPD

↓

UPS

↓

AC/DC Power Supply

↓

24V Distribution

↓

Branch Protection

↓

Electrical Loads

Emergency isolation shall place the cabinet in a predefined safe state.

---

# 7.11 Protection Coordination

Protective devices shall be coordinated to ensure selective fault isolation.

```
Main MCB↓Branch Fuse↓PCB Protection
```

Main MCB

↓

Branch Fuse

↓

PCB Protection

Whenever practical, only the protective device closest to the fault should operate.

---

# 7.12 Alarm and Diagnostics

Electrical faults shall be reported to the control system.

Typical alarms include:

| Alarm                 | Description                |
| --------------------- | -------------------------- |
| AC Power Loss         | Utility failure            |
| UPS Fault             | UPS malfunction            |
| DC Supply Fault       | Power supply abnormal      |
| Branch Fuse Open      | Branch disconnected        |
| Overtemperature       | PSU or cabinet overheating |
| Emergency Stop Active | Safety function engaged    |

Fault information shall be logged for maintenance and diagnostics.

---

# 7.13 Verification

| Verification Activity       | Objective                 |
| --------------------------- | ------------------------- |
| Overcurrent Test            | Verify protective devices |
| Short Circuit Test          | Confirm fault isolation   |
| Surge Protection Inspection | Verify installation       |
| Earth Continuity Test       | Confirm grounding         |
| Emergency Stop Test         | Validate safe shutdown    |

Verification shall be performed on representative prototypes before production release.

---

# 7.14 Design Guidelines

The protection system shall:

- Employ layered protection.
- Minimize single points of failure.
- Facilitate maintenance.
- Support rapid fault localization.
- Avoid nuisance trips.
- Protect both personnel and equipment.

---

# 7.15 Chapter Summary

This chapter defines the electrical protection strategy for the I-AMDC, including overcurrent, short-circuit, overvoltage, reverse-polarity, and ground-fault protection, together with emergency isolation, protection coordination, diagnostics, and verification. These measures provide a comprehensive safety framework for the electrical subsystem.

# Kỹ thuật – Điều chỉnh cho hệ thống của bạn

Với dự án này, tôi khuyến nghị **không chỉ dựa vào MCB và fuse**, mà xây dựng **ba lớp bảo vệ**:

```
Layer 1 – Cabinet Protection• Main Disconnect Switch• Main MCB• SPD• UPS↓Layer 2 – Distribution Protection• DC Branch Fuses / eFuses• Terminal Blocks• Relay Isolation↓Layer 3 – Device Protection• TVS Diodes• Reverse-Polarity MOSFET• Polyfuse• ESD Protection
```

Đối với các nhánh quan trọng:

- **PLC**: cấp qua fuse riêng.
- **Industrial PC**: cấp qua fuse hoặc MCB riêng.
- **STM32**: nên có eFuse hoặc polyfuse và TVS trên đường cấp nguồn.
- **Solenoid lock**: cần diode flyback hoặc mạch dập xung để bảo vệ driver khi ngắt tải cảm ứng.
- **Relay coils**: cũng cần diode flyback (đối với DC) hoặc mạch snubber phù hợp.

Việc phân lớp bảo vệ này giúp tăng khả năng chịu lỗi của hệ thống, giảm nguy cơ một sự cố đơn lẻ làm ngừng toàn bộ tủ thuốc.



# Chapter 8. PLC I/O System Design

---

# 8.1 Purpose

This chapter defines the Programmable Logic Controller (PLC) input/output (I/O) architecture for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the allocation of digital and analog signals, interface principles, signal conditioning, and wiring requirements.

The PLC shall function as the primary real-time machine controller responsible for sequencing, safety interlocks, and coordination of cabinet operations.

---

# 8.2 Design Objectives

The PLC I/O system shall:

- Acquire machine status signals.
- Control electrical actuators.
- Coordinate cabinet operations.
- Support modular expansion.
- Simplify troubleshooting.
- Facilitate maintenance.
- Ensure deterministic machine behavior.

---

# 8.3 PLC Responsibilities

The PLC shall perform:

- Drawer sequencing.
- Lock control.
- Safety interlocks.
- Emergency stop processing.
- Cabinet status monitoring.
- Communication with Industrial PC.
- Communication with STM32.
- Alarm generation.

The PLC shall not execute AI inference or database operations.

---

# 8.4 PLC Architecture

```
Industrial PC      │Ethernet (Modbus TCP / OPC UA)      │     PLC CPU      │───────────────│      │      │DI     DO     AI/AO│      │Sensors Actuators
```

Industrial PC
      │
Ethernet (Modbus TCP / OPC UA)
      │
     PLC CPU
      │
───────────────
│      │      │
DI     DO     AI/AO
│      │
Sensors Actuators

The PLC shall remain the central controller for field-level automation.

---

# 8.5 Digital Inputs (DI)

Representative digital inputs include:

| Signal                 | Function               |
| ---------------------- | ---------------------- |
| Emergency Stop         | Safety input           |
| Door Closed            | Cabinet status         |
| Drawer Closed          | Drawer position        |
| Lock Feedback          | Lock status            |
| UPS Alarm              | Power monitoring       |
| Power Supply Fault     | Electrical diagnostics |
| Cabinet Service Switch | Maintenance mode       |

Digital inputs shall be electrically isolated where appropriate.

---

# 8.6 Digital Outputs (DO)

Representative digital outputs include:

| Output             | Function               |
| ------------------ | ---------------------- |
| Solenoid Lock      | Unlock drawer          |
| Alarm Buzzer       | Audible alarm          |
| Tower Light        | Machine status         |
| Cabinet Lighting   | Interior illumination  |
| Cooling Fan Enable | Thermal control        |
| System Ready Lamp  | Operational indication |

Outputs shall be protected against inductive loads.

---

# 8.7 Analog Inputs (AI)

Typical analog inputs include:

| Signal                | Purpose            |
| --------------------- | ------------------ |
| Temperature Sensor    | Cabinet monitoring |
| Power Supply Voltage  | Diagnostics        |
| Battery Voltage       | UPS monitoring     |
| Environmental Sensors | Optional expansion |

Load-cell signals shall normally be acquired by the STM32 or a dedicated weighing module rather than directly by the PLC, unless a high-resolution industrial weighing module is used.

---

# 8.8 Analog Outputs (AO)

Analog outputs are optional.

Possible applications include:

- Fan speed control.
- Variable LED brightness.
- Future expansion.

If not required, the PLC configuration may omit analog output modules.

---

# 8.9 PLC I/O Allocation

Example allocation:

| Module             | DI       | DO       | AI       | AO       |
| ------------------ | -------- | -------- | -------- | -------- |
| PLC CPU            | 16       | 16       | 0        | 0        |
| Expansion Module 1 | 16       | 16       | 4        | 0        |
| Expansion Module 2 | Reserved | Reserved | Reserved | Reserved |

Final allocation shall be confirmed after hardware selection.

---

# 8.10 Signal Classification

Signals shall be categorized as:

| Category        | Examples        |
| --------------- | --------------- |
| Safety          | Emergency Stop  |
| Machine Status  | Drawer Position |
| Process Control | Lock Control    |
| Diagnostics     | UPS Alarm       |
| Maintenance     | Service Switch  |

Signal categorization supports documentation and maintenance.

---

# 8.11 Signal Naming Convention

Each signal shall have a unique identifier.

Example:

| Signal               | Identifier |
| -------------------- | ---------- |
| Drawer Closed Sensor | DI-101     |
| Drawer Lock Feedback | DI-102     |
| Unlock Solenoid      | DO-201     |
| Cabinet Alarm        | DO-202     |
| Temperature Sensor   | AI-301     |

Signal names shall remain consistent across:

- PLC program.
- Wiring diagrams.
- Terminal drawings.
- HMI.
- Maintenance manuals.

---

# 8.12 Wiring Principles

PLC wiring shall:

- Separate digital and analog signals.
- Separate control wiring from power wiring.
- Use numbered conductors.
- Route cables through dedicated ducts.
- Terminate on labeled terminal blocks.

Shielded cables shall be used where required to reduce electrical noise.

---

# 8.13 Interlock Strategy

The PLC shall implement machine interlocks.

Example:

```
Doctor Verified↓Drawer Selected↓Drawer Closed↓No Alarm↓Unlock Drawer
```

Doctor Verified

↓

Drawer Selected

↓

Drawer Closed

↓

No Alarm

↓

Unlock Drawer

If any required condition is not satisfied, the unlock command shall be inhibited.

---

# 8.14 Communication Interfaces

The PLC shall communicate with:

| Device           | Interface                                    |
| ---------------- | -------------------------------------------- |
| Industrial PC    | Ethernet (OPC UA, Modbus TCP, or equivalent) |
| STM32 Controller | RS-485 (Modbus RTU), CAN, or Ethernet        |
| HMI              | Ethernet                                     |
| Remote I/O       | Industrial Ethernet                          |

Communication protocols shall be selected according to the final hardware platform.

---

# 8.15 Diagnostics

The PLC shall monitor:

- Input signal faults.
- Output overloads (if supported).
- Communication failures.
- Power supply status.
- Module health.

Diagnostic information shall be made available to the Industrial PC for logging and visualization.

---

# 8.16 Verification

| Verification Activity | Objective                     |
| --------------------- | ----------------------------- |
| I/O Point Test        | Verify all signals            |
| Interlock Test        | Confirm machine logic         |
| Wiring Inspection     | Verify electrical connections |
| Communication Test    | Validate interfaces           |
| Functional Test       | Confirm machine operation     |

---

# 8.17 Design Guidelines

The PLC I/O design shall:

- Maintain deterministic execution.
- Separate safety and process signals.
- Support modular expansion.
- Simplify maintenance.
- Minimize unnecessary field wiring.
- Standardize signal naming and documentation.

---

# 8.18 Chapter Summary

This chapter defines the PLC I/O architecture of the I-AMDC, including digital and analog signal allocation, wiring principles, communication interfaces, interlock strategies, diagnostics, and verification. The PLC serves as the deterministic machine controller coordinating all real-time cabinet operations while interfacing with higher-level computing systems.



# Kỹ thuật – Tôi đề xuất một thay đổi quan trọng

Dựa trên toàn bộ kiến trúc bạn đã xây dựng, tôi khuyến nghị **không đấu toàn bộ cảm biến trực tiếp vào PLC**. Thay vào đó, phân chia như sau:

```
                    Industrial PC                          │                    OPC UA / Modbus TCP                          │                         PLC                ┌─────────┴─────────┐                │                   │        Safety & Machine I/O     STM32 Gateway                │                   │      Door, E-stop, Locks      Load Cells                                Hall Sensors                                LEDs                                Drawer Sensors                                ADC
```

### 

                    Industrial PC
                          │
                    OPC UA / Modbus TCP
                          │
                         PLC
                ┌─────────┴─────────┐
                │                   │
        Safety & Machine I/O     STM32 Gateway
                │                   │
      Door, E-stop, Locks      Load Cells
                                Hall Sensors
                                LEDs
                                Drawer Sensors
                                ADC

### PLC nên xử lý

- Emergency Stop
- Door interlock
- Lock enable
- Lock feedback
- UPS status
- Power fault
- Fan enable
- Tower light
- Alarm buzzer

### STM32 nên xử lý

- Load cell (HX711 hoặc ADC độ phân giải cao)
- Hall sensor polling
- LED RGB/Pick-to-Light
- Nhiệt độ cục bộ
- Điều khiển PWM
- Debounce tín hiệu nhanh
- Thu thập dữ liệu cảm biến



# Chapter 9. STM32 Embedded I/O Design

---

# 9.1 Purpose

This chapter defines the embedded input/output (I/O) architecture of the STM32 controller used in the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the electrical interfaces, peripheral allocation, communication channels, and wiring principles for low-level sensing and actuator control.

The STM32 controller functions as an embedded device controller responsible for deterministic acquisition of sensor data and direct control of local peripherals.

---

# 9.2 Design Objectives

The STM32 subsystem shall:

- Acquire high-speed sensor data.
- Control local actuators.
- Execute deterministic embedded firmware.
- Reduce PLC I/O loading.
- Support modular expansion.
- Provide hardware diagnostics.
- Communicate reliably with the PLC.

---

# 9.3 Functional Responsibilities

The STM32 controller shall perform:

- Load-cell acquisition.
- Hall sensor monitoring.
- Drawer status monitoring.
- RGB LED control.
- PWM generation.
- Temperature acquisition.
- Local diagnostics.
- Communication with the PLC.

The STM32 shall not execute business logic, database operations, or AI inference.

---

# 9.4 Embedded Architecture

```
                    PLC                     │             RS-485 / CAN                     │                 STM32 MCU      ┌──────────┼───────────┐      │          │           │  Sensors      Drivers    Communication
```

                    PLC
                     │
             RS-485 / CAN
                     │
                 STM32 MCU
      ┌──────────┼───────────┐
      │          │           │

  Sensors      Drivers    Communication

The STM32 shall act as the embedded interface between field devices and the PLC.

---

# 9.5 Digital Inputs

Representative digital inputs include:

| Signal             | Function             |
| ------------------ | -------------------- |
| Hall Sensor        | Drawer position      |
| Door Switch        | Cabinet status       |
| Maintenance Switch | Service mode         |
| Lock Feedback      | Lock verification    |
| Limit Switch       | Mechanical reference |

Digital inputs shall include hardware debounce or firmware filtering where required.

---

# 9.6 Digital Outputs

Representative digital outputs include:

| Output                 | Function          |
| ---------------------- | ----------------- |
| RGB LEDs               | Drawer indication |
| Status LEDs            | Diagnostics       |
| Relay Driver           | Auxiliary devices |
| Solenoid Driver Enable | Local control     |
| Fan Control            | Cooling enable    |

Outputs driving inductive loads shall incorporate suitable suppression circuits.

---

# 9.7 Analog Inputs

Representative analog inputs include:

| Signal                    | Purpose            |
| ------------------------- | ------------------ |
| Load Cell                 | Medication weight  |
| Temperature Sensor        | Cabinet monitoring |
| Supply Voltage            | Power diagnostics  |
| Current Sensor (Optional) | Load monitoring    |

High-resolution external ADCs may be employed where measurement accuracy exceeds the capability of the integrated ADC.

---

# 9.8 Communication Interfaces

The STM32 shall support one or more of the following interfaces:

| Interface  | Purpose                      |
| ---------- | ---------------------------- |
| RS-485     | PLC communication            |
| CAN/CAN FD | Distributed embedded network |
| Ethernet   | Future expansion             |
| USB        | Firmware updates             |
| UART       | Debugging                    |
| SWD        | Programming and debugging    |

Interface selection shall be based on the final hardware architecture.

---

# 9.9 Peripheral Allocation

Example STM32 peripheral allocation:

| Peripheral | Function               |
| ---------- | ---------------------- |
| GPIO       | Digital I/O            |
| ADC        | Analog acquisition     |
| PWM Timer  | LED and fan control    |
| UART       | Debug interface        |
| RS-485     | PLC communication      |
| I²C        | Environmental sensors  |
| SPI        | External ADC / display |

Peripheral assignments shall be documented and maintained throughout development.

---

# 9.10 Firmware States

The firmware shall operate using a deterministic state machine.

```
Power On↓Hardware Initialization↓Self-Test↓Communication Ready↓Normal Operation↓Fault Handling↓Recovery
```

Power On

↓

Hardware Initialization

↓

Self-Test

↓

Communication Ready

↓

Normal Operation

↓

Fault Handling

↓

Recovery

Unexpected states shall transition to a predefined safe condition.

---

# 9.11 Diagnostics

The STM32 shall monitor:

- Sensor failures.
- ADC errors.
- Communication timeout.
- Supply voltage.
- Internal temperature.
- Watchdog events.

Diagnostic information shall be transmitted to the PLC.

---

# 9.12 Firmware Update

The embedded controller shall support firmware maintenance.

Possible update methods include:

- SWD programming.
- USB bootloader.
- UART bootloader.
- Ethernet update (future expansion).

Firmware integrity shall be verified before activation.

---

# 9.13 Wiring Principles

Embedded wiring shall:

- Separate analog and digital signals.
- Minimize sensor cable length.
- Use shielded wiring for low-level analog signals where appropriate.
- Maintain consistent connector orientation.
- Clearly identify all connectors.

---

# 9.14 Verification

| Verification Activity     | Objective                      |
| ------------------------- | ------------------------------ |
| GPIO Test                 | Verify digital I/O             |
| ADC Calibration           | Confirm measurement accuracy   |
| PWM Test                  | Verify actuator control        |
| Communication Test        | Validate PLC interface         |
| Watchdog Test             | Verify fault recovery          |
| Firmware Integration Test | Confirm complete functionality |

---

# 9.15 Design Guidelines

The STM32 subsystem shall:

- Execute deterministic firmware.
- Prioritize real-time responsiveness.
- Isolate low-level hardware control from high-level application logic.
- Support modular hardware expansion.
- Simplify firmware maintenance.
- Provide comprehensive diagnostics.

---

# 9.16 Chapter Summary

This chapter defines the STM32 embedded I/O architecture of the I-AMDC, including digital and analog interfaces, communication channels, peripheral allocation, firmware states, diagnostics, verification, and wiring practices. The STM32 functions as the dedicated embedded controller for sensor acquisition and local device control.



# Kiến nghị kỹ thuật cho dự án của bạn

Tôi đề xuất **không sử dụng một STM32 duy nhất cho toàn bộ tủ** nếu hệ thống có nhiều ngăn kéo. Thay vào đó, áp dụng kiến trúc phân tán:

```
                 PLC                  │              RS-485 Bus                  │      ┌───────────┼───────────┐      │           │           │   STM32 #1    STM32 #2    STM32 #3   Drawer 1-8  Drawer 9-16 Drawer 17-24
```

                 PLC
                  │
              RS-485 Bus
                  │
      ┌───────────┼───────────┐
      │           │           │

   STM32 #1    STM32 #2    STM32 #3
   Drawer 1-8  Drawer 9-16 Drawer 17-24

Ưu điểm của kiến trúc này:

- Giảm chiều dài dây tín hiệu từ cảm biến đến bộ điều khiển.
- Giảm tải xử lý trên một vi điều khiển.
- Dễ mở rộng khi tăng số lượng ngăn kéo.
- Khi một node STM32 gặp sự cố, các node khác vẫn tiếp tục hoạt động; PLC có thể phát hiện node mất kết nối và đưa hệ thống vào trạng thái an toàn phù hợp.

Đối với tủ quy mô nhỏ (ví dụ 8–16 ngăn kéo), một STM32 có thể đủ. Tuy nhiên, nếu mục tiêu của bạn là một nền tảng có khả năng mở rộng lên 24–48 ngăn hoặc nhiều hơn, kiến trúc **PLC + nhiều STM32 kết nối qua RS-485/CAN** sẽ linh hoạt và gần với cách triển khai trong các hệ thống tự động hóa công nghiệp.



# Chapter 10. Industrial PC Integration Design

---

# 10.1 Purpose

This chapter defines the integration of the Industrial Personal Computer (IPC) within the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the hardware interfaces, communication architecture, power requirements, startup sequence, diagnostics, and installation guidelines.

The Industrial PC serves as the high-level computing platform responsible for application services, artificial intelligence, database interaction, and communication with hospital information systems.

---

# 10.2 Design Objectives

The Industrial PC integration shall:

- Execute application software reliably.
- Host AI inference services.
- Interface with the PLC and STM32.
- Support communication with the HIS backend.
- Maintain system logs.
- Enable software maintenance.
- Support future software expansion.

---

# 10.3 Functional Responsibilities

The Industrial PC shall perform:

- HIS client/backend execution.
- Face recognition inference.
- User interface rendering.
- Database synchronization.
- Communication with the PLC.
- Communication with the STM32 (where required).
- Alarm management.
- Event logging.
- Software updates.

The Industrial PC shall not perform deterministic machine control functions assigned to the PLC.

---

# 10.4 System Architecture

                 HIS Server
                      │
                 Ethernet
                      │
              Industrial PC
          ┌───────────┼────────────┐
          │           │            │
      PLC Interface Camera      RFID Reader
          │
       Ethernet
          │
         PLC
          │
      STM32 NetworkThe Industrial PC shall act as the supervisory computing node within the cabinet.

---

# 10.5 Hardware Interfaces

Typical interfaces include:

| Interface              | Purpose                            |
| ---------------------- | ---------------------------------- |
| Gigabit Ethernet       | PLC communication                  |
| USB 3.0                | Camera                             |
| USB                    | RFID Reader                        |
| HDMI / DisplayPort     | Touchscreen                        |
| Serial Port (Optional) | Legacy devices                     |
| Audio                  | Buzzer or voice prompts (optional) |

Interface availability shall be confirmed during hardware selection.

---

# 10.6 Communication Interfaces

The Industrial PC shall support:

| Device               | Protocol                                |
| -------------------- | --------------------------------------- |
| PLC                  | OPC UA / Modbus TCP                     |
| STM32                | Modbus TCP, RS-485 Gateway, or Ethernet |
| HIS Backend          | REST API                                |
| Database             | PostgreSQL                              |
| Notification Service | RabbitMQ                                |
| Identity Service     | OAuth2 / JWT                            |

All communication channels shall support authentication and error handling where applicable.

---

# 10.7 Software Services

The Industrial PC may host:

- HIS Client.
- Face Recognition Service.
- Device Gateway.
- Local API.
- Event Logger.
- Monitoring Service.
- Configuration Manager.
- Diagnostic Service.

Services shall operate independently to improve maintainability and fault isolation.

---

# 10.8 Startup Sequence

```
Power Applied↓BIOS / UEFI↓Operating System↓Network Initialization↓Database Connectivity↓Microservices Startup↓PLC Communication↓Camera Initialization↓Face Recognition Ready↓System Ready
```

Power Applied

↓

BIOS / UEFI

↓

Operating System

↓

Network Initialization

↓

Database Connectivity

↓

Microservices Startup

↓

PLC Communication

↓

Camera Initialization

↓

Face Recognition Ready

↓

System Ready

The startup sequence shall ensure that dependent services are initialized in the correct order.

---

# 10.9 Shutdown Sequence

```
Shutdown Command↓Stop New Requests↓Save Active Transactions↓Close Database Connections↓Notify PLC↓Stop Application Services↓Operating System Shutdown
```

Shutdown Command

↓

Stop New Requests

↓

Save Active Transactions

↓

Close Database Connections

↓

Notify PLC

↓

Stop Application Services

↓

Operating System Shutdown

A controlled shutdown minimizes the risk of data corruption.

---

# 10.10 Diagnostics

The Industrial PC shall monitor:

- CPU utilization.
- Memory usage.
- Storage capacity.
- Network status.
- Camera status.
- RFID reader status.
- PLC connectivity.
- UPS status.
- Application health.

Diagnostic information shall be accessible through the maintenance interface.

---

# 10.11 Data Storage

The Industrial PC may store:

- Temporary transaction cache.
- System logs.
- Diagnostic logs.
- AI inference logs.
- Configuration files.

Persistent medical records shall remain under the control of the HIS database architecture.

---

# 10.12 Cybersecurity Considerations

The Industrial PC shall implement:

- Secure operating system configuration.
- User authentication.
- Role-based access control.
- Firewall configuration.
- Secure communication protocols.
- Software integrity verification.

Security controls shall align with the overall system cybersecurity strategy.

---

# 10.13 Maintenance

Maintenance activities include:

- Operating system updates.
- Application deployment.
- Log review.
- Hardware inspection.
- Storage health monitoring.
- Backup verification.

Maintenance procedures shall minimize system downtime.

---

# 10.14 Verification

| Verification Activity  | Objective                 |
| ---------------------- | ------------------------- |
| Boot Test              | Verify startup            |
| PLC Communication Test | Validate connectivity     |
| Camera Test            | Confirm image acquisition |
| Face Recognition Test  | Verify AI inference       |
| Database Test          | Validate data operations  |
| Shutdown Test          | Confirm graceful shutdown |

---

# 10.15 Design Guidelines

The Industrial PC integration shall:

- Separate application logic from machine control.
- Support modular software deployment.
- Maintain reliable communication.
- Facilitate diagnostics.
- Support future hardware upgrades.
- Enable remote software maintenance where permitted.

---

# 10.16 Chapter Summary

This chapter defines the integration of the Industrial PC within the I-AMDC, including hardware interfaces, communication architecture, software services, startup and shutdown procedures, diagnostics, cybersecurity considerations, maintenance, and verification. The Industrial PC functions as the supervisory computing platform while delegating deterministic control to the PLC and embedded hardware management to the STM32.

---

# Khuyến nghị kỹ thuật cho dự án của bạn

Với kiến trúc microservices mà bạn đã xây dựng, tôi đề xuất **không chạy tất cả dịch vụ trên IPC**.

Nên chia như sau:

```
Industrial PC│├── Device Gateway├── Face Recognition Service├── Local Cache├── Local Configuration├── Health Monitor└── Local API
```

Industrial PC
│
├── Device Gateway
├── Face Recognition Service
├── Local Cache
├── Local Configuration
├── Health Monitor
└── Local API

Trong khi đó, các dịch vụ nghiệp vụ chính như:

- Identity Service
- Medication Service
- Inventory Service
- Pharmacy Service
- Audit Service
- Notification Service

nên tiếp tục chạy trên **HIS Server** (hoặc cụm máy chủ của bệnh viện).

IPC chỉ nên giữ những thành phần cần phản hồi thời gian thực hoặc phải hoạt động cục bộ khi kết nối mạng bị gián đoạn. Kiến trúc này giúp giảm tải cho IPC, đơn giản hóa việc bảo trì và phù hợp với mô hình phân tầng giữa thiết bị hiện trường và hệ thống quản lý bệnh viện.





# Chapter 11. Sensor Interface & Wiring Design

---

# 11.1 Purpose

This chapter defines the electrical interfaces, wiring architecture, signal conditioning, and installation requirements for all sensors used in the Intelligent Automated Medication Dispensing Cabinet (I-AMDC).

The objective is to ensure accurate signal acquisition, reliable operation, and ease of maintenance while minimizing electrical noise and installation complexity.

---

# 11.2 Design Objectives

The sensor interface shall:

- Acquire reliable measurements.
- Minimize electrical interference.
- Standardize sensor connections.
- Support modular replacement.
- Simplify troubleshooting.
- Ensure long-term reliability.
- Support future expansion.

---

# 11.3 Sensor Categories

Sensors are grouped according to their function.

| Category               | Examples                                      |
| ---------------------- | --------------------------------------------- |
| Position Sensors       | Hall sensors, limit switches                  |
| Weight Sensors         | Load cells                                    |
| Environmental Sensors  | Temperature, humidity                         |
| Identification Sensors | RFID reader                                   |
| Safety Sensors         | Door switch, tamper switch                    |
| Vision Sensors         | Industrial camera (electrical interface only) |

---

# 11.4 Sensor Architecture

```
            Sensors                │     Signal Conditioning                │      STM32 / PLC Interface                │        Industrial PC
```

            Sensors
                │
     Signal Conditioning
                │
      STM32 / PLC Interface
                │
        Industrial PC

Low-level acquisition shall occur in the STM32 unless direct PLC acquisition is required by the application.

---

# 11.5 Digital Sensors

Typical digital sensors include:

| Sensor        | Interface |
| ------------- | --------- |
| Hall Sensor   | GPIO      |
| Door Switch   | GPIO      |
| Limit Switch  | GPIO      |
| Tamper Switch | GPIO      |

Digital inputs shall use appropriate pull-up or pull-down configurations and include debounce where required.

---

# 11.6 Analog Sensors

Typical analog sensors include:

| Sensor             | Interface                                                |
| ------------------ | -------------------------------------------------------- |
| Load Cell          | External ADC (e.g., HX711 or industrial weighing module) |
| Temperature Sensor | ADC or I²C                                               |
| Current Sensor     | ADC                                                      |

Analog signal conditioning shall be implemented where required to achieve the specified measurement accuracy.

---

# 11.7 Communication-Based Sensors

Some sensors communicate digitally.

| Sensor                     | Interface             |
| -------------------------- | --------------------- |
| RFID Reader                | UART / USB / Ethernet |
| Barcode Scanner (optional) | USB / Ethernet        |
| Smart Environmental Sensor | I²C / RS-485          |

Communication protocols shall be documented for each device.

---

# 11.8 Signal Conditioning

Where required, the sensor interface shall include:

- Filtering.
- Amplification.
- Isolation.
- Voltage level conversion.
- Protection against overvoltage and ESD.

Signal conditioning shall be appropriate for the sensor type and operating environment.

---

# 11.9 Wiring Principles

Sensor wiring shall:

- Separate analog and digital cables.
- Avoid routing alongside AC power cables.
- Use shielded cables for low-level analog signals.
- Minimize cable length where practical.
- Be clearly labeled at both ends.

---

# 11.10 Connector Standardization

Sensor connectors shall be standardized.

Each connector shall include:

- Power.
- Ground.
- Signal.
- Mechanical locking (where appropriate).

Standardization simplifies assembly and maintenance.

---

# 11.11 Cable Identification

Each cable shall have a unique identifier.

Example:

| Cable                | Identifier  |
| -------------------- | ----------- |
| Drawer 1 Hall Sensor | CBL-HALL-01 |
| Drawer 1 Load Cell   | CBL-LC-01   |
| Cabinet Door Switch  | CBL-DOOR-01 |

Cable identifiers shall correspond to wiring diagrams and maintenance documentation.

---

# 11.12 Noise Mitigation

Measures to reduce electrical noise include:

- Twisted-pair wiring for differential signals.
- Shielded cables for analog measurements.
- Proper grounding of cable shields.
- Physical separation from power cables.
- Filtering at sensor inputs where necessary.

---

# 11.13 Diagnostics

The system shall detect, where feasible:

- Sensor disconnection.
- Short circuits.
- Out-of-range measurements.
- Communication failures.
- Abnormal sensor values.

Detected faults shall be reported to the PLC and Industrial PC.

---

# 11.14 Verification

| Verification Activity  | Objective                      |
| ---------------------- | ------------------------------ |
| Wiring Inspection      | Verify cable routing           |
| Continuity Test        | Confirm electrical connections |
| Functional Sensor Test | Validate measurements          |
| Noise Evaluation       | Assess signal quality          |
| Fault Simulation       | Verify diagnostics             |

---

# 11.15 Design Guidelines

The sensor interface shall:

- Maintain measurement accuracy.
- Reduce susceptibility to electrical noise.
- Support modular replacement.
- Use standardized connectors.
- Simplify maintenance.
- Enable future sensor additions.

---

# 11.16 Chapter Summary

This chapter defines the sensor interface and wiring design of the I-AMDC, including sensor classification, electrical interfaces, signal conditioning, connector standardization, cable identification, diagnostics, and verification. The design supports reliable sensor operation and maintainable electrical integration.

---

# Kiến nghị kỹ thuật cho hệ thống của bạn

Đối với dự án này, tôi đề xuất **chuẩn hóa giao tiếp theo loại cảm biến**, thay vì mỗi cảm biến dùng một kiểu đấu nối khác nhau:

| Cảm biến         | Bộ điều khiển | Giao tiếp khuyến nghị    |
| ---------------- | ------------- | ------------------------ |
| Load Cell        | STM32         | HX711 hoặc ADC 24-bit    |
| Hall Sensor      | STM32         | GPIO                     |
| Door Switch      | PLC           | Digital Input 24 VDC     |
| RFID Reader      | Industrial PC | USB hoặc Ethernet        |
| Camera           | Industrial PC | GigE Vision hoặc USB 3.0 |
| Nhiệt độ / Độ ẩm | STM32         | I²C hoặc RS-485          |

Việc chuẩn hóa này giúp:

- Giảm số lượng loại cáp và đầu nối cần sử dụng.
- Đơn giản hóa firmware và sơ đồ điện.
- Dễ mở rộng khi bổ sung thêm ngăn kéo hoặc cảm biến.
- Tăng tính nhất quán giữa thiết kế điện, firmware và phần mềm.

Sau chương này, phần còn lại của Volume 3 sẽ tập trung vào **Actuator Wiring**, **Communication Network**, **Grounding & EMC**, **Electrical Cabinet Layout**, **Electrical Verification & Validation** và **Electrical FMEA**, hoàn thiện toàn bộ hồ sơ thiết kế điện của hệ thống.



# Chapter 12. Actuator Interface & Wiring Design

---

# 12.1 Purpose

This chapter defines the electrical interfaces, wiring architecture, power requirements, protection methods, and control strategies for all actuators used in the Intelligent Automated Medication Dispensing Cabinet (I-AMDC).

The objective is to ensure safe, reliable, and deterministic actuation while simplifying installation, maintenance, and future expansion.

---

# 12.2 Design Objectives

The actuator subsystem shall:

- Execute reliable physical operations.
- Respond deterministically to PLC commands.
- Protect switching devices from electrical stress.
- Support modular replacement.
- Simplify maintenance.
- Improve operational safety.
- Enable future actuator expansion.

---

# 12.3 Actuator Categories

The cabinet includes the following actuator types.

| Category                 | Examples                 |
| ------------------------ | ------------------------ |
| Locking Devices          | Solenoid Locks           |
| Indicators               | RGB LEDs, Status LEDs    |
| Audible Devices          | Buzzer                   |
| Cooling Devices          | DC Fans                  |
| Relay-Controlled Devices | Auxiliary outputs        |
| Future Expansion         | Motors, Linear Actuators |

---

# 12.4 Actuator Architecture

```
            PLC             │        Digital Outputs             │      Driver Circuits             │     Power Distribution             │         Actuators
```

            PLC
             │
        Digital Outputs
             │
      Driver Circuits
             │
     Power Distribution
             │
         Actuators

Power switching shall be performed through appropriate driver circuits rather than directly from controller outputs whenever required.

---

# 12.5 Solenoid Lock Interface

The solenoid lock subsystem shall include:

- 24 VDC power.
- Driver circuit.
- Flyback suppression.
- Lock status feedback.
- Fuse protection.

Typical control sequence:

```
PLC Unlock Command↓Driver ON↓Solenoid Energized↓Drawer Unlock↓Feedback Verification
```

PLC Unlock Command

↓

Driver ON

↓

Solenoid Energized

↓

Drawer Unlock

↓

Feedback Verification

---

# 12.6 LED Control

LED indicators shall provide visual feedback.

Typical indicators include:

| LED    | Function         |
| ------ | ---------------- |
| Green  | Ready            |
| Blue   | Drawer Selection |
| Yellow | Warning          |
| Red    | Fault            |

PWM dimming may be implemented where required.

---

# 12.7 Cooling Fan Interface

Cooling fans shall:

- Operate from a regulated DC supply.
- Be individually replaceable.
- Support fault monitoring where practical.
- Be protected against reverse polarity.

Fan operation may be continuous or temperature-controlled.

---

# 12.8 Audible Alarm

The audible alarm shall support:

- Fault notification.
- Maintenance alerts.
- User confirmation.
- Emergency indication.

Alarm patterns shall be defined by the system software.

---

# 12.9 Driver Circuits

Power actuators shall be controlled through dedicated driver circuits.

Typical driver technologies include:

| Driver                  | Application              |
| ----------------------- | ------------------------ |
| MOSFET                  | Solenoid, LEDs           |
| Relay Module            | Auxiliary AC/DC loads    |
| Solid-State Relay (SSR) | High switching frequency |
| Motor Driver            | Future expansion         |

Driver selection shall be based on electrical load characteristics.

---

# 12.10 Protection

Each actuator channel shall include appropriate protection.

Typical protection measures include:

- Flyback diode.
- TVS diode.
- Fuse or eFuse.
- Reverse polarity protection.
- Overcurrent protection.

Protection shall prevent damage to controllers and wiring.

---

# 12.11 Wiring Principles

Actuator wiring shall:

- Use appropriately sized conductors.
- Separate power and signal wiring.
- Minimize voltage drop.
- Be routed through cable ducts.
- Be clearly identified.

Inductive load wiring shall be routed to minimize electromagnetic interference.

---

# 12.12 Connector Standardization

Actuator connectors shall include:

- Power.
- Ground.
- Control signal.
- Mechanical locking.

Connector types shall be standardized across similar devices.

---

# 12.13 Diagnostics

The actuator subsystem may monitor:

- Lock feedback.
- Fan operation.
- Driver faults.
- Overcurrent.
- Open-circuit conditions.
- Communication failures (for smart actuators).

Faults shall be reported to the PLC.

---

# 12.14 Verification

| Verification Activity | Objective                     |
| --------------------- | ----------------------------- |
| Solenoid Test         | Verify unlocking operation    |
| LED Test              | Confirm visual indication     |
| Fan Test              | Verify cooling                |
| Driver Test           | Validate switching circuits   |
| Protection Test       | Confirm electrical protection |

---

# 12.15 Design Guidelines

The actuator subsystem shall:

- Minimize switching delays.
- Protect controller outputs.
- Support modular replacement.
- Standardize wiring.
- Facilitate diagnostics.
- Enable future expansion.

---

# 12.16 Chapter Summary

This chapter defines the actuator interface and wiring design for the I-AMDC, including locking devices, indicators, cooling devices, driver circuits, protection methods, diagnostics, and verification. The design provides reliable physical control while protecting the electrical subsystem.



# Kỹ thuật – Đề xuất kiến trúc Driver

Tôi khuyến nghị **không để PLC hoặc STM32 cấp dòng trực tiếp cho khóa điện (solenoid lock)**.

Thay vào đó:

```
PLC / STM32 GPIO        │        ▼   Opto-Isolation        │        ▼   MOSFET Driver        │        ▼    24V Solenoid        │        ├── Flyback Diode        └── Fuse
```

PLC / STM32 GPIO
        │
        ▼
   Opto-Isolation
        │
        ▼
   MOSFET Driver
        │
        ▼
    24V Solenoid
        │
        ├── Flyback Diode
        └── Fuse

Lợi ích:

- Cách ly mạch điều khiển với mạch công suất.
- Giảm nguy cơ hỏng PLC/STM32 do xung điện áp ngược.
- Dễ thay thế driver mà không ảnh hưởng bộ điều khiển.
- Cho phép mở rộng số lượng khóa điện mà không phải thay đổi kiến trúc điều khiển.

Đối với các tải công suất lớn hơn trong tương lai (ví dụ động cơ bước, servo hoặc cơ cấu truyền động), kiến trúc này cũng có thể mở rộng bằng cách thay MOSFET driver bằng driver chuyên dụng hoặc bộ điều khiển động cơ mà không thay đổi logic điều khiển của PLC.



# Chapter 13. Communication Network Design

---

# 13.1 Purpose

This chapter defines the communication network architecture for the Intelligent Automated Medication Dispensing Cabinet (I-AMDC). It specifies the communication topology, network segmentation, protocols, addressing principles, synchronization mechanisms, and cybersecurity considerations.

The objective is to ensure reliable, deterministic, and maintainable communication among all electrical and computing subsystems.

---

# 13.2 Design Objectives

The communication network shall:

- Provide reliable data exchange.
- Support deterministic machine control.
- Separate operational and information networks.
- Facilitate diagnostics.
- Support modular expansion.
- Improve maintainability.
- Ensure secure communication.

---

# 13.3 Communication Architecture

```
                    HIS Server                        │                  Hospital LAN                        │               Industrial Ethernet                        │                Industrial PC                        │          ┌─────────────┴─────────────┐          │                           │        PLC                    Network Switch          │                           │     RS-485 / CAN              Camera / RFID          │     STM32 Controllers
```

                    HIS Server
                        │
                  Hospital LAN
                        │
               Industrial Ethernet
                        │
                Industrial PC
                        │
          ┌─────────────┴─────────────┐
          │                           │
        PLC                    Network Switch
          │                           │
     RS-485 / CAN              Camera / RFID
          │
     STM32 Controllers

The communication architecture shall separate machine control from enterprise communication wherever practical.

---

# 13.4 Communication Layers

The system communication shall be organized into multiple layers.

| Layer             | Function                      |
| ----------------- | ----------------------------- |
| Enterprise Layer  | HIS, Database, Authentication |
| Supervisory Layer | Industrial PC                 |
| Control Layer     | PLC                           |
| Device Layer      | STM32                         |
| Field Layer       | Sensors and Actuators         |

Each layer shall communicate only with adjacent layers unless explicitly required.

---

# 13.5 Communication Protocols

Representative communication protocols include:

| Connection                  | Protocol                   |
| --------------------------- | -------------------------- |
| Industrial PC ↔ PLC         | OPC UA / Modbus TCP        |
| PLC ↔ STM32                 | Modbus RTU (RS-485) or CAN |
| Industrial PC ↔ HIS         | REST API (HTTPS)           |
| Industrial PC ↔ Database    | PostgreSQL                 |
| Industrial PC ↔ Camera      | GigE Vision / USB 3.0      |
| Industrial PC ↔ RFID Reader | USB, TCP/IP, or Serial     |
| Industrial PC ↔ UPS         | Modbus, SNMP, or USB       |

Protocol selection shall consider determinism, interoperability, and maintainability.

---

# 13.6 Network Topology

Recommended topology:

```
Industrial Ethernet            Switch      ┌─────┼─────┐      │     │     │     IPC   PLC   UPSPLC↓RS-485 Bus↓STM32 Node 1↓STM32 Node 2↓STM32 Node N
```

Industrial Ethernet

            Switch
    
      ┌─────┼─────┐
      │     │     │
     IPC   PLC   UPS

PLC

↓

RS-485 Bus

↓

STM32 Node 1

↓

STM32 Node 2

↓

STM32 Node N

The architecture minimizes Ethernet nodes at the device layer while simplifying field wiring.

---

# 13.7 Network Addressing

Each network device shall have a unique identifier.

Example:

| Device         | Address                 |
| -------------- | ----------------------- |
| Industrial PC  | Static IP               |
| PLC            | Static IP               |
| Managed Switch | Static IP               |
| Camera         | Static IP               |
| UPS            | Static IP               |
| STM32 Node     | Modbus Address / CAN ID |

Address assignments shall be documented and controlled.

---

# 13.8 Time Synchronization

System clocks should be synchronized to support:

- Event logging.
- Audit trails.
- Alarm correlation.
- Maintenance records.

Where applicable, synchronization may be achieved using NTP or an equivalent mechanism appropriate to the deployment.

---

# 13.9 Network Segmentation

The communication network should distinguish:

- Machine control traffic.
- Administrative traffic.
- Diagnostic traffic.
- Maintenance traffic.

Logical or physical segmentation may be implemented based on deployment requirements.

---

# 13.10 Communication Diagnostics

The system shall detect:

- Device offline.
- Communication timeout.
- Packet errors.
- Bus overload.
- Protocol exceptions.
- Duplicate addresses.

Communication faults shall generate alarms and diagnostic records.

---

# 13.11 Cybersecurity

Communication channels shall support:

- Authentication.
- Authorization.
- Encrypted communication where appropriate.
- Device identification.
- Secure configuration management.

Cybersecurity mechanisms shall align with the overall system security architecture.

---

# 13.12 Redundancy Considerations

Where high availability is required, redundancy may include:

- Dual Ethernet paths.
- Redundant network switches.
- Redundant PLC communication ports.
- Redundant power to networking equipment.

The level of redundancy shall be determined by system availability requirements.

---

# 13.13 Verification

| Verification Activity     | Objective                  |
| ------------------------- | -------------------------- |
| Network Connectivity Test | Verify communication       |
| Protocol Validation       | Confirm interoperability   |
| Latency Measurement       | Evaluate response time     |
| Failure Recovery Test     | Verify fault handling      |
| Address Conflict Test     | Validate addressing scheme |

---

# 13.14 Design Guidelines

The communication network shall:

- Minimize latency.
- Reduce unnecessary traffic.
- Separate machine and enterprise communications.
- Support diagnostics.
- Enable future expansion.
- Maintain deterministic control at the field level.

---

# 13.15 Chapter Summary

This chapter defines the communication network architecture of the I-AMDC, including communication layers, protocols, topology, addressing, diagnostics, cybersecurity, and verification. The network architecture supports reliable integration of industrial control, embedded systems, and hospital information systems.

---

# Kỹ thuật – Khuyến nghị cho dự án của bạn

Tôi đề xuất kiến trúc truyền thông phân tầng như sau:

```
                    HIS Cluster                        │                 HTTPS / REST API                        │                  Industrial PC                        │        ┌───────────────┴───────────────┐        │                               │   OPC UA / Modbus TCP            GigE Vision        │                               │       PLC                          Camera        │   RS-485 (Modbus RTU)        │  ┌─────┼─────────────┐  │     │             │STM32 STM32       STM32
```

                    HIS Cluster
                        │
                 HTTPS / REST API
                        │
                  Industrial PC
                        │
        ┌───────────────┴───────────────┐
        │                               │

   OPC UA / Modbus TCP            GigE Vision
        │                               │
       PLC                          Camera
        │
   RS-485 (Modbus RTU)
        │
  ┌─────┼─────────────┐
  │     │             │
STM32 STM32       STM32

Trong kiến trúc này:

- **Ethernet** chỉ dùng cho các thiết bị cần băng thông cao hoặc tích hợp hệ thống (IPC, PLC, camera, HIS).
- **RS-485/Modbus RTU** dùng cho các node STM32 vì chi phí thấp, chống nhiễu tốt và hỗ trợ nhiều node trên cùng một bus.
- **PLC** đóng vai trò cầu nối giữa tầng điều khiển thời gian thực và tầng ứng dụng.
- **Industrial PC** chịu trách nhiệm tích hợp với HIS, AI và các dịch vụ phần mềm.

Đối với một tủ thuốc thông minh trong bệnh viện, kiến trúc này cân bằng giữa hiệu năng, khả năng mở rộng, chi phí triển khai và khả năng bảo trì. Sau chương này, Volume 3 sẽ chuyển sang **Grounding & EMC Design**, tập trung vào chống nhiễu điện từ, nối đất bảo vệ và bố trí dây dẫn để đảm bảo độ tin cậy của toàn bộ hệ thống điện.


