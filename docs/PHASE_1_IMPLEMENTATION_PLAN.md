# Phase 1 Implementation Plan - Smart Cabinet Edge Controller

**Version:** 1.0.0  
**Date:** July 31, 2026  
**Phase:** Foundation (Months 1-3)  
**Status:** Ready for Implementation

---

## 1. Phase Overview

Phase 1 establishes the core edge controller foundation for the Smart Cabinet. This phase focuses on:

1. **Unified Architecture** - Combine Face Recognition app structure with Smart Cabinet requirements
2. **Core Components** - Build essential modules: Authentication, Hardware Control, Database
3. **Integration Ready** - Design interfaces for future backend connection

### 1.1 Deliverables

| # | Deliverable | Description |
|---|-------------|-------------|
| 1 | Project Structure | Clean Architecture folder layout |
| 2 | Domain Entities | User, MedicationBin, AuthSession, AuditRecord |
| 3 | HAL Framework | Camera, RFID, Relay, Buzzer interfaces |
| 4 | AI Pipeline | Face detection, liveness, recognition |
| 5 | Authentication | Face + RFID + Password flow |
| 6 | Cabinet Control | Drawer lock/unlock, status monitoring |
| 7 | Database Layer | SQLCipher with encryption |
| 8 | Audit System | Immutable hash chain logging |
| 9 | UI Shell | Basic PySide6 interface structure |

---

## 2. Project Structure

### 2.1 Target Directory

```
D:\Code\Summertime\Smart Cabinet\smart_cabinet_edge\
```

### 2.2 Clean Architecture Layout

```
smart_cabinet_edge/
├── domain/                    # Core business logic (no dependencies)
│   ├── __init__.py
│   ├── entities/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── medication_bin.py
│   │   ├── authentication_session.py
│   │   └── audit_record.py
│   ├── enums/
│   │   ├── __init__.py
│   │   ├── system_state.py
│   │   ├── user_role.py
│   │   ├── controlled_level.py
│   │   └── bin_state.py
│   ├── repositories/          # Repository interfaces
│   │   ├── __init__.py
│   │   ├── user_repository.py
│   │   ├── audit_repository.py
│   │   ├── bin_repository.py
│   │   └── session_repository.py
│   └── services/
│       ├── __init__.py
│       └── rbac_policy.py
│
├── application/              # Use cases
│   ├── __init__.py
│   ├── exceptions.py
│   ├── authentication/
│   │   ├── __init__.py
│   │   ├── authenticate_use_case.py
│   │   └── enrollment_use_case.py
│   ├── dispensing/
│   │   ├── __init__.py
│   │   ├── dispense_use_case.py
│   │   └── two_person_rule.py
│   ├── inventory/
│   │   ├── __init__.py
│   │   ├── check_stock_use_case.py
│   │   └── update_inventory_use_case.py
│   └── audit/
│       ├── __init__.py
│       └── record_event_use_case.py
│
├── infrastructure/           # Technical implementations
│   ├── __init__.py
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   ├── migrations/
│   │   │   └── 001_initial_schema.sql
│   │   └── repositories/
│   │       ├── __init__.py
│   │       ├── user_repository_impl.py
│   │       ├── audit_repository_impl.py
│   │       └── bin_repository_impl.py
│   ├── encryption/
│   │   ├── __init__.py
│   │   └── aes_encryption.py
│   ├── tpm/
│   │   ├── __init__.py
│   │   └── tpm_manager.py
│   └── api/
│       ├── __init__.py
│       └── his_client.py
│
├── hardware/                  # Hardware Abstraction Layer
│   ├── __init__.py
│   ├── interfaces.py
│   ├── hal_manager.py
│   ├── camera/
│   │   ├── __init__.py
│   │   ├── camera_interface.py
│   │   ├── opencv_camera.py
│   │   └── mock_camera.py
│   ├── rfid/
│   │   ├── __init__.py
│   │   ├── rfid_interface.py
│   │   ├── usb_rfid_adapter.py
│   │   └── mock_rfid.py
│   ├── relay/
│   │   ├── __init__.py
│   │   ├── relay_interface.py
│   │   ├── gpio_relay.py
│   │   └── mock_relay.py
│   ├── buzzer/
│   │   ├── __init__.py
│   │   ├── buzzer_interface.py
│   │   └── mock_buzzer.py
│   └── emergency/
│       ├── __init__.py
│       └── emergency_handler.py
│
├── ai/                        # AI Components
│   ├── __init__.py
│   ├── face_detector.py
│   ├── liveness_detector.py
│   ├── face_recognizer.py
│   ├── face_matcher.py
│   ├── pipeline.py
│   └── models/
│       └── __init__.py
│
├── ui/                        # PySide6 Interface
│   ├── __init__.py
│   ├── main_window.py
│   ├── login_screen.py
│   ├── dashboard.py
│   ├── enrollment_dialog.py
│   ├── widgets/
│   │   ├── __init__.py
│   │   ├── camera_preview.py
│   │   ├── status_indicator.py
│   │   └── medication_list.py
│   └── styles/
│       ├── __init__.py
│       └── theme.py
│
├── config/
│   ├── __init__.py
│   ├── config_loader.py
│   ├── app.yaml
│   ├── hardware.yaml
│   ├── ai.yaml
│   └── security.yaml
│
├── logs/
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_domain.py
│   ├── test_authentication.py
│   ├── test_hal.py
│   └── test_audit.py
│
├── run_app.py                  # Entry point
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
└── README.md
```

---

## 3. Implementation Tasks

### 3.1 Task Group: Project Foundation

| Task | Description | Files |
|------|-------------|-------|
| T1.1 | Create directory structure | All folders |
| T1.2 | Create `__init__.py` files | All `__init__.py` |
| T1.3 | Create `requirements.txt` | dependencies |
| T1.4 | Create `pytest.ini` | test config |
| T1.5 | Create configuration files | `config/*.yaml` |

### 3.2 Task Group: Domain Layer

| Task | Description | Files |
|------|-------------|-------|
| T2.1 | Create enums | `domain/enums/*.py` |
| T2.2 | Create User entity | `domain/entities/user.py` |
| T2.3 | Create MedicationBin entity | `domain/entities/medication_bin.py` |
| T2.4 | Create AuthSession entity | `domain/entities/authentication_session.py` |
| T2.5 | Create AuditRecord entity | `domain/entities/audit_record.py` |
| T2.6 | Create repository interfaces | `domain/repositories/*.py` |
| T2.7 | Create RBAC policy | `domain/services/rbac_policy.py` |

### 3.3 Task Group: Hardware Abstraction Layer

| Task | Description | Files |
|------|-------------|-------|
| T3.1 | Create HAL interfaces | `hardware/interfaces.py` |
| T3.2 | Create HAL manager | `hardware/hal_manager.py` |
| T3.3 | Implement Camera adapters | `hardware/camera/*.py` |
| T3.4 | Implement RFID adapters | `hardware/rfid/*.py` |
| T3.5 | Implement Relay adapters | `hardware/relay/*.py` |
| T3.6 | Implement Buzzer adapters | `hardware/buzzer/*.py` |
| T3.7 | Implement Emergency handler | `hardware/emergency/*.py` |

### 3.4 Task Group: AI Components

| Task | Description | Files |
|------|-------------|-------|
| T4.1 | Create face detector interface | `ai/face_detector.py` |
| T4.2 | Create liveness detector interface | `ai/liveness_detector.py` |
| T4.3 | Create face recognizer interface | `ai/face_recognizer.py` |
| T4.4 | Create face matcher interface | `ai/face_matcher.py` |
| T4.5 | Implement AI pipeline | `ai/pipeline.py` |
| T4.6 | Create ONNX model loader | `ai/models/__init__.py` |

### 3.5 Task Group: Infrastructure Layer

| Task | Description | Files |
|------|-------------|-------|
| T5.1 | Create database connection | `infrastructure/database/connection.py` |
| T5.2 | Create SQL migration | `infrastructure/database/migrations/*.sql` |
| T5.3 | Implement User repository | `infrastructure/database/repositories/*.py` |
| T5.4 | Implement Audit repository | `infrastructure/database/repositories/*.py` |
| T5.5 | Implement Bin repository | `infrastructure/database/repositories/*.py` |
| T5.6 | Create encryption service | `infrastructure/encryption/*.py` |
| T5.7 | Create TPM manager | `infrastructure/tpm/*.py` |

### 3.6 Task Group: Application Layer

| Task | Description | Files |
|------|-------------|-------|
| T6.1 | Create exceptions | `application/exceptions.py` |
| T6.2 | Create Authentication use case | `application/authentication/*.py` |
| T6.3 | Create Enrollment use case | `application/authentication/enrollment_use_case.py` |
| T6.4 | Create Dispense use case | `application/dispensing/dispense_use_case.py` |
| T6.5 | Create Two-Person Rule | `application/dispensing/two_person_rule.py` |
| T6.6 | Create Inventory use cases | `application/inventory/*.py` |
| T6.7 | Create Audit use case | `application/audit/*.py` |

### 3.7 Task Group: UI Layer

| Task | Description | Files |
|------|-------------|-------|
| T7.1 | Create main window | `ui/main_window.py` |
| T7.2 | Create login screen | `ui/login_screen.py` |
| T7.3 | Create dashboard | `ui/dashboard.py` |
| T7.4 | Create enrollment dialog | `ui/enrollment_dialog.py` |
| T7.5 | Create camera preview widget | `ui/widgets/camera_preview.py` |
| T7.6 | Create status indicator widget | `ui/widgets/status_indicator.py` |
| T7.7 | Create theme/styles | `ui/styles/theme.py` |

### 3.8 Task Group: Application Entry Point

| Task | Description | Files |
|------|-------------|-------|
| T8.1 | Create `run_app.py` | Root entry point |
| T8.2 | Create `__main__.py` | Module entry point |
| T8.3 | Create DI bootstrap | Dependency injection setup |
| T8.4 | Create health check | System diagnostics |

---

## 4. Priority Implementation Order

### Sprint 1: Core Infrastructure (Week 1-2)

```
1. Create project structure (T1.1 - T1.5)
2. Implement Domain entities (T2.1 - T2.7)
3. Create HAL interfaces (T3.1 - T3.2)
4. Create mock adapters for testing (T3.3 - T3.7)
```

### Sprint 2: AI & Authentication (Week 3-4)

```
5. Implement AI interfaces (T4.1 - T4.6)
6. Implement Infrastructure - Database (T5.1 - T5.7)
7. Implement Authentication use case (T6.1 - T6.3)
```

### Sprint 3: Core Features (Week 5-6)

```
8. Implement Dispensing use cases (T6.4 - T6.5)
9. Implement Inventory use cases (T6.6 - T6.7)
10. Implement Audit system
```

### Sprint 4: UI & Integration (Week 7-8)

```
11. Build UI components (T7.1 - T7.7)
12. Wire up application entry point (T8.1 - T8.4)
13. Create backend client stubs (T5.7)
14. Write unit tests
```

---

## 5. Key Code Specifications

### 5.1 Domain Entities

#### User Entity

```python
@dataclass
class User:
    user_id: str
    employee_code: str
    full_name: str
    role: UserRole
    rfid_uid: Optional[str]
    embedding: Optional[bytes]  # AES-encrypted
    status: EntityStatus
    can_authorize_controlled: bool
    created_at: datetime
    updated_at: datetime
```

#### MedicationBin Entity

```python
@dataclass
class MedicationBin:
    bin_id: str
    cabinet_id: str
    drug_code: str
    drug_name: str
    quantity: int
    max_quantity: int
    controlled_level: ControlledLevel
    expiration_date: Optional[date]
    lock_state: BinState
    relay_channel: int
```

### 5.2 HAL Interfaces

```python
class ICamera(ABC):
    @abstractmethod
    def open(self) -> bool: ...
    
    @abstractmethod
    def read_frame(self) -> Optional[np.ndarray]: ...
    
    @abstractmethod
    def close(self) -> None: ...

class IRFIDReader(ABC):
    @abstractmethod
    def connect(self) -> bool: ...
    
    @abstractmethod
    def read_uid(self) -> Optional[str]: ...
    
    @abstractmethod
    def disconnect(self) -> None: ...

class IRelayController(ABC):
    @abstractmethod
    def unlock(self, channel: int, duration: float) -> bool: ...
    
    @abstractmethod
    def lock(self, channel: int) -> bool: ...
    
    @abstractmethod
    def get_status(self, channel: int) -> RelayStatus: ...
```

### 5.3 Repository Interfaces

```python
class IUserRepository(ABC):
    @abstractmethod
    def find_by_rfid(self, uid: str) -> Optional[User]: ...
    
    @abstractmethod
    def find_by_id(self, user_id: str) -> Optional[User]: ...
    
    @abstractmethod
    def save(self, user: User) -> None: ...
    
    @abstractmethod
    def update_embedding(self, user_id: str, embedding: bytes) -> None: ...

class IAuditRepository(ABC):
    @abstractmethod
    def append(self, record: AuditRecord) -> None: ...
    
    @abstractmethod
    def get_all(self) -> List[AuditRecord]: ...
    
    @abstractmethod
    def verify_integrity(self) -> bool: ...
```

---

## 6. Dependencies

### 6.1 Production Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| numpy | >=1.24 | Array operations |
| opencv-python | >=4.8 | Camera capture, image processing |
| onnxruntime | >=1.16 | AI inference |
| insightface | >=0.7 | Face analysis (optional) |
| pyside6 | >=6.5 | GUI framework |
| sqlalchemy | >=2.0 | ORM |
| pysqlcipher3 | >=1.0.4 | Encrypted SQLite |
| pyyaml | >=6.0 | Configuration |
| python-dotenv | >=1.0 | Environment variables |
| cryptography | >=41.0 | AES encryption |
| paho-mqtt | >=1.6 | MQTT communication |
| aiohttp | >=3.9 | Async HTTP client |

### 6.2 Development Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| pytest | >=7.4 | Testing |
| pytest-asyncio | >=0.21 | Async tests |
| pytest-cov | >=4.1 | Coverage |
| ruff | >=0.1 | Linting |
| black | >=23.7 | Formatting |
| mypy | >=1.5 | Type checking |

---

## 7. Configuration Specification

### 7.1 app.yaml

```yaml
application:
  name: "Smart Cabinet Edge"
  version: "1.0.0"
  device_id: "CABINET-001"
  log_level: "INFO"

authentication:
  session_timeout: 30
  max_retry: 3
  similarity_threshold: 0.58
  liveness_threshold: 0.85

relay:
  unlock_duration: 3.0
  default_channel: 1

database:
  path: "/var/lib/smart_cabinet/cabinet.db"
  backup_path: "/var/lib/smart_cabinet/backups"
  backup_interval: 3600
```

### 7.2 hardware.yaml

```yaml
camera:
  type: "opencv"  # opencv, picamera, mock
  device_id: 0
  width: 640
  height: 480
  fps: 30

rfid:
  type: "usb"  # usb, serial, mock
  port: "COM3"
  baudrate: 9600

relay:
  type: "gpio"  # gpio, mock
  pins:
    default: 18
    controlled: [16, 17, 19, 20]

buzzer:
  enabled: true
  pin: 27
```

### 7.3 ai.yaml

```yaml
models:
  detector:
    name: "scrfd"
    path: "models/scrfd.onnx"
    conf_threshold: 0.5
  liveness:
    name: "minifasnet"
    path: "models/minifasnet.onnx"
    threshold: 0.85
  recognizer:
    name: "arcface"
    path: "models/arcface.onnx"
    embedding_size: 512
```

### 7.4 security.yaml

```yaml
encryption:
  algorithm: "AES-256-GCM"
  key_derivation: "PBKDF2"
  iterations: 100000

tpm:
  enabled: false  # Enable in production
  slot: 0

audit:
  hash_algorithm: "SHA-256"
  genesis_hash: "0" * 64
```

---

## 8. Database Schema

### 8.1 Core Tables

```sql
-- Users table
CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    employee_code TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL,
    rfid_uid TEXT UNIQUE,
    embedding BLOB,
    status TEXT DEFAULT 'active',
    can_authorize_controlled INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Medication bins table
CREATE TABLE medication_bins (
    bin_id TEXT PRIMARY KEY,
    cabinet_id TEXT NOT NULL,
    drug_code TEXT NOT NULL,
    drug_name TEXT NOT NULL,
    quantity INTEGER DEFAULT 0,
    max_quantity INTEGER NOT NULL,
    controlled_level TEXT NOT NULL,
    expiration_date TEXT,
    lock_state TEXT DEFAULT 'locked',
    relay_channel INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Authentication sessions table
CREATE TABLE auth_sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT,
    state TEXT NOT NULL,
    similarity_score REAL,
    liveness_score REAL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- Audit log table (append-only)
CREATE TABLE audit_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    operator_id TEXT,
    action TEXT NOT NULL,
    result TEXT NOT NULL,
    details TEXT,
    previous_hash TEXT NOT NULL,
    hash TEXT NOT NULL
);

-- System events table
CREATE TABLE system_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    source TEXT NOT NULL,
    message TEXT NOT NULL
);
```

### 8.2 Triggers (Immutability)

```sql
-- Prevent UPDATE on audit_log
CREATE TRIGGER prevent_audit_update
BEFORE UPDATE ON audit_log
BEGIN
    SELECT RAISE(ABORT, 'Audit records are immutable');
END;

-- Prevent DELETE on audit_log
CREATE TRIGGER prevent_audit_delete
BEFORE DELETE ON audit_log
BEGIN
    SELECT RAISE(ABORT, 'Audit records cannot be deleted');
END;
```

---

## 9. Acceptance Criteria

### 9.1 Phase 1 Completion Gates

| Gate | Criteria | Test Method |
|------|----------|-------------|
| G1 | Project compiles without errors | `python -m py_compile` |
| G2 | All unit tests pass | `pytest tests/ -v` |
| G3 | Mock hardware passes health check | `python run_app.py --health-check` |
| G4 | Authentication completes in < 2s | Timed test |
| G5 | Audit hash chain is verifiable | `verify_integrity()` |
| G6 | UI launches without errors | Manual test |

### 9.2 Code Quality Gates

| Gate | Criteria | Tool |
|------|----------|------|
| Q1 | No linting errors | `ruff check .` |
| Q2 | Code formatted correctly | `black --check .` |
| Q3 | Type annotations complete | `mypy .` |
| Q4 | Test coverage > 80% | `pytest --cov` |

---

## 10. Next Steps

After Phase 1 completion:

1. **Phase 2**: Backend Integration
   - Set up Spring Boot microservices
   - Implement REST API endpoints
   - Create sync mechanism

2. **Phase 3**: Advanced Features
   - Two-Person Rule
   - Shift Handover
   - Emergency Override

3. **Phase 4**: Validation
   - Integration testing
   - Security audit
   - Performance testing
