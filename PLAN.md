# Smart Cabinet - Official Project Plan

**Version:** 1.0.0  
**Date:** July 31, 2026  
**Status:** Active  
**Classification:** Project Documentation

---

## 1. Executive Summary

The **Intelligent Automated Medication Dispensing Cabinet (I-AMDC)** is a cyber-physical medical device designed to automate medication storage, inventory management, user authentication, and controlled medication dispensing within hospital environments.

This project unifies and extends the existing **Face Recognition** edge controller and **HIS System** into a cohesive, production-ready smart cabinet solution.

### 1.1 Project Goals

1. **Unified System** - Integrate Face Recognition (Python edge) with HIS backend (Java)
2. **Production-Ready** - Transition from prototype to hospital-grade deployment
3. **Complete Workflow** - Full medication dispensing lifecycle management
4. **Compliance** - Meet medical device regulatory requirements

### 1.2 Technology Stack

| Layer | Technology | Based On |
|-------|------------|----------|
| Edge Controller | Python 3.11+ / PySide6 | Face Recognition app |
| Backend Services | Java 17 / Spring Boot 3.x | HIS System |
| Frontend | React 18 / TypeScript / MUI | HIS Frontend |
| Database | SQLCipher (edge) / PostgreSQL (backend) | Existing |
| AI Inference | ONNX Runtime | Face Recognition |
| Communication | REST API / HL7 / FHIR | HIS Integration |

---

## 2. System Architecture

### 2.1 High-Level Architecture

```mermaid
flowchart TB
    subgraph Hospital["Hospital Network"]
        HIS["Hospital Information System"]
        EMR["EMR / Pharmacy"]
    end
    
    subgraph Cabinet["Smart Cabinet Device"]
        IPC["Industrial PC"]
        STM["STM32 Controller"]
        
        subgraph IPC
            UI["PySide6 UI"]
            PythonApp["Python Edge Application"]
            AILayer["AI Engine (ONNX)"]
            HAL["Hardware Abstraction Layer"]
            SQLite["SQLCipher DB"]
        end
        
        subgraph STM
            DrawerCtrl["Drawer Control"]
            LockCtrl["Lock Control"]
            SensorMgr["Sensor Manager"]
        end
        
        subgraph Hardware
            Camera["Face Camera"]
            RFID["RFID Reader"]
            Barcode["Barcode Scanner"]
            Relays["Solenoid Locks"]
            Sensors["Load Cells / IR"]
        end
    end
    
    subgraph Backend["Backend Services (Java)"]
        Gateway["API Gateway"]
        Identity["Identity Service"]
        Medication["Medication Service"]
        Inventory["Inventory Service"]
        Audit["Audit Service"]
        Notification["Notification Service"]
    end
    
    UI --> PythonApp
    PythonApp --> AILayer
    PythonApp --> HAL
    PythonApp --> SQLite
    
    HAL --> STM
    STM --> Hardware
    
    PythonApp <--> Gateway
    Gateway <--> Identity
    Gateway <--> Medication
    Gateway <--> Inventory
    Gateway <--> Audit
    
    HIS <--> Gateway
    EMR <--> Medication
```

### 2.2 Dual-Stack Architecture

| Component | Platform | Purpose |
|-----------|----------|---------|
| Edge Controller | Python/PySide6 | Local AI, hardware control, offline operation |
| API Gateway | Java/Spring Cloud | Routing, auth, rate limiting |
| Identity Service | Java/Spring Boot | User management, SSO, RBAC |
| Medication Service | Java/Spring Boot | Prescription management |
| Inventory Service | Java/Spring Boot | Stock management |
| Audit Service | Java/Spring Boot | Compliance logging |
| Frontend | React/TypeScript | Hospital staff UI |

### 2.3 Offline-First Design

The edge controller maintains full functionality during network outages:

```
┌─────────────────────────────────────────┐
│           Network Available             │
│  ┌─────────────┐      ┌─────────────┐  │
│  │   HIS Sync  │ ←──→ │ Local Cache │  │
│  └─────────────┘      └─────────────┘  │
└─────────────────────────────────────────┘
                  ↓ Disconnect
┌─────────────────────────────────────────┐
│          Network Unavailable            │
│  ┌─────────────────────────────────┐    │
│  │      Full Local Operation       │    │
│  │  - Authentication (cached)     │    │
│  │  - Dispensing (local auth)     │    │
│  │  - Inventory (local)           │    │
│  │  - Audit (local + queue)      │    │
│  └─────────────────────────────────┘    │
└─────────────────────────────────────────┘
                  ↓ Reconnect
┌─────────────────────────────────────────┐
│         Automatic Synchronization        │
└─────────────────────────────────────────┘
```

---

## 3. Functional Scope

### 3.1 Phase 1: Core Foundation (This Implementation)

| Module | Description | Priority |
|--------|-------------|----------|
| User Authentication | Face + RFID + Password | Critical |
| Cabinet Control | Drawer lock/unlock, status monitoring | Critical |
| Basic Inventory | Medication location, quantity tracking | High |
| Audit Logging | Immutable event records | Critical |
| HIS Integration | Order retrieval, transaction upload | High |
| Session Management | Role-based access, timeouts | Critical |

### 3.2 Phase 2: Advanced Features

| Module | Description | Priority |
|--------|-------------|----------|
| Two-Person Rule | Controlled substance dual authorization | High |
| Shift Handover | Dual-signature shift change | Medium |
| Emergency Override | Hardware bypass with audit | High |
| Inventory Verification | AI-assisted stock checking | Medium |
| Degraded Mode | Operation during component failure | Medium |

### 3.3 Phase 3: Future Enhancements

| Module | Description | Priority |
|--------|-------------|----------|
| Drug Recognition | AI visual verification | Low |
| Predictive Analytics | Usage forecasting | Low |
| Voice Assistant | Hands-free operation | Low |

---

## 4. Technical Specifications

### 4.1 Edge Controller (Python)

| Specification | Value |
|---------------|-------|
| Language | Python 3.11+ |
| GUI Framework | PySide6 |
| AI Runtime | ONNX Runtime |
| Database | SQLite + SQLCipher |
| Architecture | Clean Architecture |
| Authentication | Face + RFID + Password |
| Liveness Detection | Passive (MiniFASNet) |
| Face Recognition | ArcFace (SCRFD detection) |

### 4.2 Backend Services (Java)

| Specification | Value |
|---------------|-------|
| Language | Java 17 |
| Framework | Spring Boot 3.x |
| API | REST + GraphQL |
| Database | PostgreSQL 15+ |
| Cache | Redis |
| Message Queue | RabbitMQ |
| Service Mesh | Spring Cloud |

### 4.3 Frontend (React)

| Specification | Value |
|---------------|-------|
| Framework | React 18 |
| Language | TypeScript |
| UI Library | MUI v6 |
| State Management | Zustand |
| Data Fetching | TanStack Query |
| Build Tool | Vite |

---

## 5. Module Breakdown

### 5.1 Edge Controller Modules

```
smart_cabinet_edge/
├── domain/                 # Domain entities (framework-agnostic)
│   ├── entities/
│   │   ├── user.py
│   │   ├── medication_bin.py
│   │   ├── authentication_session.py
│   │   └── audit_record.py
│   ├── enums/
│   │   ├── system_state.py
│   │   ├── user_role.py
│   │   └── controlled_level.py
│   ├── repositories/       # Repository interfaces
│   │   ├── user_repository.py
│   │   ├── audit_repository.py
│   │   └── inventory_repository.py
│   └── services/           # Domain services
│
├── application/           # Use cases & orchestration
│   ├── authentication/
│   │   ├── authenticate_use_case.py
│   │   └── enrollment_use_case.py
│   ├── dispensing/
│   │   ├── dispense_medication_use_case.py
│   │   └── two_person_rule_service.py
│   ├── inventory/
│   │   ├── check_stock_use_case.py
│   │   └── update_inventory_use_case.py
│   └── audit/
│       └── record_event_use_case.py
│
├── infrastructure/        # Technical implementations
│   ├── database/
│   │   ├── connection.py
│   │   └── repositories/
│   ├── encryption/
│   │   └── aes_encryption.py
│   ├── tpm/
│   │   └── tpm_manager.py
│   └── api/
│       └── his_client.py
│
├── hardware/              # Hardware Abstraction Layer
│   ├── interfaces.py
│   ├── camera/
│   ├── rfid/
│   ├── relay/
│   ├── buzzer/
│   └── emergency/
│
├── ai/                   # AI Components
│   ├── detector/          # SCRFD face detection
│   ├── liveness/         # MiniFASNet anti-spoof
│   ├── recognizer/       # ArcFace embedding
│   └── matcher/          # Cosine similarity
│
├── ui/                   # PySide6 Interface
│   ├── windows/
│   ├── widgets/
│   └── dialogs/
│
└── run_app.py            # Entry point
```

### 5.2 Backend Service Modules

```
smart-cabinet-backend/
├── api-gateway/          # Spring Cloud Gateway
├── identity-service/     # User & authentication
├── medication-service/   # Prescription management
├── inventory-service/    # Stock management
├── audit-service/        # Compliance logging
├── device-service/       # Cabinet registration
├── notification-service/ # Alerts & notifications
└── integration-service/ # HIS/FHIR integration
```

---

## 6. Integration Points

### 6.1 HIS Integration

| Direction | Protocol | Data |
|-----------|----------|------|
| Orders Download | HL7 v2 / FHIR | Medication orders |
| Dispense Upload | REST / FHIR | Dispensing events |
| User Sync | REST | Personnel data |
| Inventory Sync | REST | Stock levels |
| Audit Upload | REST | Security events |

### 6.2 Edge-Backend Communication

```
Edge Controller                    Backend
     │                                │
     │  ┌─────────────────────────┐   │
     │  │ REST API / TLS 1.3     │   │
     │  │ JWT Authentication     │   │
     │  └─────────────────────────┘   │
     │                                │
     ├─ POST /api/v1/dispense ────────►
     ├─ GET  /api/v1/orders ──────────►
     ├─ POST /api/v1/sync ────────────►
     ├─ POST /api/v1/audit ───────────►
     │                                │
     │  ◄── Drug Orders ──────────────┤
     │  ◄── User Cache ───────────────┤
     │  ◄── Inventory Update ──────────┤
```

---

## 7. Security Architecture

### 7.1 Defense in Depth

```
Layer 1: Physical Security
         ↓
Layer 2: RFID Authentication
         ↓
Layer 3: Face Verification + Liveness
         ↓
Layer 4: RBAC Authorization
         ↓
Layer 5: Audit Trail
         ↓
Layer 6: Hardware Control
```

### 7.2 Security Controls

| Control | Implementation |
|---------|----------------|
| Encryption at Rest | AES-256 + SQLCipher (edge), PostgreSQL TDE (backend) |
| Encryption in Transit | TLS 1.3 |
| Authentication | Face + RFID + Password + JWT |
| Authorization | RBAC with role hierarchy |
| Audit | Immutable SHA-256 hash chain |
| Key Management | TPM 2.0 (production), Software (dev) |
| Session | 30-second timeout, auto-lock |

---

## 8. Implementation Phases

### Phase 1: Foundation (Months 1-3)

- [ ] Edge controller core architecture
- [ ] Hardware abstraction layer
- [ ] Face recognition pipeline
- [ ] Basic authentication (Face + RFID)
- [ ] Drawer control system
- [ ] Local database with encryption
- [ ] Audit logging foundation

### Phase 2: Backend Integration (Months 4-6)

- [ ] Backend microservices setup
- [ ] REST API design & implementation
- [ ] Edge-Backend sync mechanism
- [ ] HIS integration (orders, upload)
- [ ] User management integration
- [ ] Inventory synchronization

### Phase 3: Advanced Features (Months 7-9)

- [ ] Two-Person Rule implementation
- [ ] Shift handover workflow
- [ ] Emergency override system
- [ ] Degraded mode handling
- [ ] Notification service

### Phase 4: Validation & Deployment (Months 10-12)

- [ ] System integration testing
- [ ] Performance benchmarking
- [ ] Security audit
- [ ] User acceptance testing
- [ ] Documentation & training
- [ ] Production deployment

---

## 9. Success Criteria

### 9.1 Functional Criteria

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| User Authentication | < 2 seconds | End-to-end timing |
| Drawer Unlock | < 1 second | Hardware response |
| Inventory Update | < 1 second | Database write |
| Offline Operation | 8+ hours | Network disconnection test |
| Audit Immutability | 100% | Hash chain verification |

### 9.2 Non-Functional Criteria

| Requirement | Target |
|-------------|--------|
| Availability | >= 99.9% |
| Mean Time Between Failures | > 30 days |
| Recovery Time | < 5 minutes |
| Concurrent Users | 10 per cabinet |
| Data Retention | 7 years |

---

## 10. Related Documents

| Document | Location |
|----------|----------|
| Volume 0 - PES | `D:\Code\Summertime\Smart Cabinet\Volume 0 - PES.md` |
| Volume 1 - System Architecture | `D:\Code\Summertime\Smart Cabinet\Volume 1 - System Architecture.md` |
| Face Recognition Plan | `D:\Code\Summertime\Face Recognition\plan\` |
| HIS Backend | `D:\Code\Summertime\HIS\smart-adc-backend\` |
| HIS Frontend | `D:\Code\Summertime\HIS\smart-adc-frontend\` |
| Face Recognition App | `D:\Code\Summertime\Face Recognition\smart_adc\` |

---

## 11. Revision History

| Version | Date | Author | Description |
|---------|------|--------|-------------|
| 1.0.0 | 2026-07-31 | Project Team | Initial consolidated plan |
