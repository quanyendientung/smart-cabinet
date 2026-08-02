# Smart Cabinet Security Policy

**Version:** 1.0  
**Last Updated:** July 2026  
**Classification:** Internal - Confidential

---

## 1. Overview

This document defines the security policy for the Smart Cabinet Medication Management System. It covers authentication, authorization, data protection, network security, and compliance requirements.

## 2. Authentication

### 2.1 User Authentication

| Requirement | Implementation |
|-------------|----------------|
| MFA Required | TOTP (Time-based One-Time Password) for all users |
| Session Timeout | 30 minutes of inactivity |
| Password Policy | Minimum 12 characters, complexity requirements |
| Password History | Last 10 passwords cannot be reused |
| Failed Login Lockout | 5 attempts, 30-minute lockout |
| Token Expiry | Access: 1 hour, Refresh: 7 days |

### 2.2 Password Requirements

```
Must contain:
- At least 12 characters
- At least 1 uppercase letter (A-Z)
- At least 1 lowercase letter (a-z)
- At least 1 number (0-9)
- At least 1 special character (!@#$%^&*)
- Cannot contain username or employee code
```

### 2.3 Authentication Flow

```
User Login Flow:
┌─────────────┐
│  Username   │
│  + Password │
└──────┬──────┘
       │
       ▼
┌──────────────┐
│ Validate     │
│ Credentials  │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ Generate     │
│ MFA Challenge│
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ Verify MFA   │◄─── TOTP Code
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ Issue JWT    │
│ + Refresh   │
└──────────────┘
```

### 2.4 JWT Token Structure

**Access Token Claims:**
```json
{
  "sub": "user_id",
  "username": "nurse001",
  "role": "nurse",
  "permissions": ["dispense:read", "dispense:write"],
  "exp": 1705334400,
  "iat": 1705330800,
  "jti": "unique-token-id"
}
```

**Refresh Token Claims:**
```json
{
  "sub": "user_id",
  "type": "refresh",
  "exp": 1705939200,
  "iat": 1705334400,
  "jti": "unique-refresh-id"
}
```

---

## 3. Authorization

### 3.1 Role-Based Access Control (RBAC)

| Role | Permissions |
|------|-------------|
| **Administrator** | Full system access, user management, configuration |
| **Pharmacist** | Medication management, inventory, reports |
| **Nurse** | Patient care, dispensing, order viewing |
| **Technician** | Device maintenance, support tickets |

### 3.2 Permission Matrix

| Resource | Administrator | Pharmacist | Nurse | Technician |
|----------|---------------|------------|-------|-----------|
| Users | CRUD | Read | Read (self) | - |
| Orders | CRUD | CRUD | Read/Create | - |
| Dispense | CRUD | CRUD | CRUD | - |
| Patients | CRUD | CRUD | Read | - |
| Inventory | CRUD | CRUD | Read | Read |
| Devices | CRUD | Read | Read | CRUD |
| Audit Logs | Read | Read | Read | - |
| Reports | CRUD | CRUD | Read | - |
| Settings | CRUD | - | - | Read |

### 3.3 Two-Person Authorization

Required for controlled substances (Schedule II-V):
1. **Primary Dispenser**: Initiates dispense, scans medication
2. **Verifier**: Reviews and approves within 5 minutes
3. **Audit Trail**: Both parties' identities recorded

---

## 4. Data Protection

### 4.1 Encryption Standards

| Data Type | At Rest | In Transit |
|-----------|---------|-----------|
| PHI (Patient Health Info) | AES-256-GCM | TLS 1.3 |
| Authentication Data | bcrypt (passwords) | TLS 1.3 |
| JWT Tokens | - | TLS 1.3 |
| Database Backups | AES-256-GCM | TLS 1.3 |

### 4.2 Data Classification

| Classification | Examples | Handling |
|----------------|----------|----------|
| **Critical** | PHI, SSN, Payment | Encrypted, Access logged |
| **Restricted** | User credentials, API keys | Encrypted, Limited access |
| **Confidential** | Audit logs, Reports | Encrypted at rest |
| **Internal** | Config files, docs | Standard protection |
| **Public** | Marketing materials | No restrictions |

### 4.3 PHI Protection

```
PHI Elements (HIPAA):
- Patient names
- Dates of birth, admission, discharge
- Geographic data
- Phone numbers, email addresses
- Social Security numbers
- Medical record numbers
- Health plan numbers
- Account numbers
- Certificate/license numbers
- Device identifiers
- Web URLs, IP addresses
- Biometric identifiers
- Full face photos
- Any unique identifying number
```

### 4.4 Data Retention

| Data Type | Retention Period | Disposal Method |
|-----------|------------------|-----------------|
| Audit Logs | 7 years | Secure delete |
| Dispense Records | 7 years | Secure delete |
| Patient Records | 7 years after discharge | Secure delete |
| System Logs | 1 year | Standard delete |
| Backups | 90 days rolling | Secure delete |

---

## 5. Network Security

### 5.1 Network Architecture

```
Internet
    │
    ▼
┌─────────────────┐
│  WAF / CDN      │  (Cloudflare/AWS Shield)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Load Balancer  │  (SSL Termination)
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌───────┐ ┌───────┐
│ API   │ │ Web   │
│ Server│ │ Server│
└───┬───┘ └───┬───┘
    │         │
    ▼         ▼
┌─────────────────┐
│  Database       │
│  (VPC Private)  │
└─────────────────┘
```

### 5.2 Port Configuration

| Port | Service | Access |
|------|---------|--------|
| 443 | HTTPS | Public |
| 22 | SSH | VPN only |
| 5432 | PostgreSQL | Internal only |
| 6379 | Redis | Internal only |

### 5.3 Allowed Network Paths

```
Source          Destination       Ports   Protocol
────────────────────────────────────────────────────
Internet        WAF/Load Balancer 443    TCP
WAF             API Servers       8000   TCP
API Server      PostgreSQL        5432   TCP
API Server      Redis             6379   TCP
Admin Network   API Servers       443    TCP
Mobile App      API Servers       443    TCP
```

---

## 6. API Security

### 6.1 Rate Limiting

| Endpoint Type | Limit | Window |
|---------------|-------|--------|
| Authentication | 10 requests | Per minute |
| Read operations | 1000 requests | Per minute |
| Write operations | 100 requests | Per minute |
| Dispense operations | 50 requests | Per minute |

### 6.2 Request Validation

```
All API requests must include:
- Content-Type: application/json
- Authorization: Bearer <token>
- X-Request-ID: <unique-id>
- X-API-Version: <version>

Maximum request sizes:
- Request body: 1MB
- File uploads: 10MB
- Query parameters: 2KB
```

### 6.3 Sensitive Data Handling

```
Headers NOT logged:
- Authorization
- X-API-Key
- X-Refresh-Token
- Cookie

Headers masked in logs:
- X-Patient-Id: "PAT***"
- SSN: "***-**-1234"
```

---

## 7. Compliance Requirements

### 7.1 HIPAA Compliance

| Requirement | Implementation |
|-------------|----------------|
| Administrative Safeguards | Security officer, workforce training |
| Physical Safeguards | Data center security, device controls |
| Technical Safeguards | Encryption, access controls, audit trails |
| Organizational Requirements | Business Associate Agreements |
| Policies and Procedures | Documented security policies |

### 7.2 Audit Requirements

| Event Type | Logged | Retention |
|------------|--------|-----------|
| Authentication success | Yes | 7 years |
| Authentication failure | Yes | 7 years |
| Authorization failure | Yes | 7 years |
| PHI access | Yes | 7 years |
| PHI modification | Yes | 7 years |
| Data export | Yes | 7 years |
| System configuration | Yes | 7 years |
| Dispense operations | Yes | 7 years |

### 7.3 Incident Response

```
Incident Classification:
┌─────────────────────────────────────────┐
│ Level 1: Minor                          │
│ - Single user affected                  │
│ - No PHI exposed                        │
│ - Resolution: < 24 hours                │
├─────────────────────────────────────────┤
│ Level 2: Moderate                       │
│ - Multiple users affected               │
│ - Potential PHI exposure                │
│ - Resolution: < 8 hours                 │
├─────────────────────────────────────────┤
│ Level 3: Critical                       │
│ - PHI confirmed exposed                 │
│ - System-wide impact                    │
│ - Resolution: < 4 hours                 │
│ - HIPAA notification required            │
├─────────────────────────────────────────┤
│ Level 4: Breach                         │
│ - Major PHI breach                      │
│ - Regulatory notification required      │
│ - 72-hour HHS notification             │
└─────────────────────────────────────────┘
```

---

## 8. Security Monitoring

### 8.1 Alert Thresholds

| Event | Alert Level | Threshold |
|-------|-------------|-----------|
| Failed login attempts | Warning | > 3 in 5 min |
| Unauthorized access | Critical | Any |
| Unusual API patterns | Warning | > 1000 req/min |
| PHI bulk export | Critical | Any |
| After-hours access | Info | Any |
| Role changes | Warning | Any |

### 8.2 Security Metrics

```
Monthly Security KPIs:
- Mean Time to Detect (MTTD): < 1 hour
- Mean Time to Respond (MTTR): < 4 hours
- Patch compliance: 100% within 30 days
- User training completion: 95%
- Incident resolution rate: 100%
```

---

## 9. Security Training

### 9.1 Required Training

| Role | Initial | Annual |
|------|---------|--------|
| All Staff | HIPAA Security | HIPAA refresher |
| Developers | Secure coding | Secure coding update |
| Admins | Advanced security | Advanced security |
| Managers | Security awareness | Security awareness |

### 9.2 Phishing Testing

- Quarterly simulated phishing campaigns
- Minimum 90% click rate threshold
- Failed users receive immediate training

---

## 10. Vendor Security

### 10.1 Third-Party Requirements

```
All vendors must provide:
- SOC 2 Type II certification
- Security questionnaire (annually)
- Penetration test results (annually)
- Data Processing Agreement
- Business Continuity Plan
```

### 10.2 API Integration Security

```
Third-party API access:
- OAuth 2.0 with scope restrictions
- IP whitelist for server-to-server
- Monthly usage review
- Automatic revocation on termination
```

---

## 11. Disaster Recovery

### 11.1 Backup Requirements

```
Backup Schedule:
- Full backup: Daily at 02:00 UTC
- Incremental: Every 6 hours
- Transaction logs: Every 15 minutes
- Off-site replication: Real-time

Recovery Objectives:
- RPO: 15 minutes (max data loss)
- RTO: 4 hours (max downtime)
- Backup verification: Weekly
```

---

## 12. Security Review Schedule

| Review Type | Frequency | Owner |
|-------------|-----------|-------|
| Code security review | Per PR | Security Team |
| Penetration testing | Annual | External vendor |
| Vulnerability scan | Weekly | Security Team |
| Access audit | Monthly | Compliance |
| Policy review | Annual | Security Officer |
| Incident response drill | Quarterly | Security Team |

---

## 13. Contacts

| Role | Contact |
|------|---------|
| Security Officer | security@smartcabinet.local |
| HIPAA Compliance | hipaa@smartcabinet.local |
| Incident Response | incident@smartcabinet.local |
| Bug Bounty | security@smartcabinet.local |

---

**Document Control:**
- Owner: Security Team
- Review Cycle: Annual
- Classification: Confidential
