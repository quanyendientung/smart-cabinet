# Smart Cabinet Admin Dashboard

A comprehensive web-based administration panel for the Smart Cabinet Medication Management System.

## Features

- **Dashboard** - Real-time overview with key metrics and charts
- **User Management** - Manage users, roles, and permissions
- **Patient Management** - View and manage patient records
- **Inventory Management** - Monitor medication stock levels
- **Device Management** - Track smart cabinet devices
- **Audit Logs** - HIPAA-compliant audit trail viewer
- **Reports** - Generate PDF/Excel reports
- **Settings** - System configuration

## Tech Stack

- React 18
- TypeScript
- Vite
- Tailwind CSS
- React Router
- TanStack Query
- Recharts
- Zustand (State Management)

## Getting Started

### Prerequisites

- Node.js 18+
- npm or yarn

### Installation

```bash
cd admin-dashboard
npm install
```

### Development

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Build

```bash
npm run build
```

## Demo Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `Admin123!@#` |

## Project Structure

```
admin-dashboard/
├── src/
│   ├── components/
│   │   ├── layout/      # Layout components (Sidebar, Header)
│   │   └── common/      # Shared components
│   ├── pages/
│   │   ├── auth/        # Authentication pages
│   │   ├── dashboard/    # Dashboard page
│   │   ├── users/       # User management
│   │   ├── patients/     # Patient management
│   │   ├── inventory/   # Inventory management
│   │   ├── devices/     # Device management
│   │   ├── audit/       # Audit logs
│   │   └── reports/      # Reports
│   ├── store/           # Zustand stores
│   ├── hooks/           # Custom React hooks
│   ├── services/        # API services
│   └── utils/           # Utility functions
├── public/
└── package.json
```

## API Integration

The dashboard expects the backend API to be running at `http://localhost:8000`. Configure the proxy in `vite.config.ts` if needed.

## Features Overview

### Dashboard
- Real-time statistics cards
- Dispense activity chart
- Inventory levels visualization
- Recent activity feed
- Pending orders table

### User Management
- User listing with search and filters
- Role-based badges
- MFA status indicators
- User detail pages

### Patient Management
- Patient cards with key info
- Allergy alerts
- Admission details
- Medication history

### Inventory Management
- Stock level monitoring
- Low stock alerts
- Expiration tracking
- Device sync status

### Device Management
- Device status monitoring
- Online/offline indicators
- Sync history
- Configuration

### Audit Logs
- HIPAA-compliant audit trail
- Event type filtering
- Severity filtering
- Expandable detail rows

### Reports
- Multiple report types
- PDF and Excel export
- Date range selection
- Preview functionality
