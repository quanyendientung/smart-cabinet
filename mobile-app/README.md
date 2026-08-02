# Smart Cabinet Mobile App

Staff companion app for Smart Cabinet medication management system.

## Features

- **Authentication** - Secure login with username/password and biometric support
- **Dashboard** - Quick overview of pending orders, stats, and today's summary
- **Order Management** - View, search, and filter medication orders
- **Dispense Workflow** - Complete medication dispensing with barcode scanning
- **Two-Person Verification** - Required for controlled substances
- **Real-time Updates** - WebSocket notifications for new orders
- **Offline Support** - Work offline with automatic sync when connected

## Tech Stack

- **Framework**: React Native with Expo
- **Navigation**: React Navigation 6
- **State Management**: Redux Toolkit + Redux Persist
- **API Client**: Axios
- **Real-time**: Socket.io
- **Storage**: AsyncStorage + SecureStore
- **UI Components**: React Native Paper

## Project Structure

```
mobile-app/
├── src/
│   ├── components/          # Reusable UI components
│   ├── screens/             # Screen components
│   ├── services/            # API and business logic services
│   ├── store/               # Redux store and slices
│   │   └── slices/         # Redux state slices
│   ├── hooks/               # Custom React hooks
│   ├── navigation/          # Navigation configuration
│   ├── types/               # TypeScript type definitions
│   └── utils/               # Utility functions
├── assets/                  # Images, fonts, icons
├── App.tsx                  # App entry point
├── app.json                 # Expo configuration
└── package.json             # Dependencies
```

## Setup

### Prerequisites

- Node.js 18+
- npm or yarn
- Expo CLI
- iOS Simulator / Android Emulator (or Expo Go app)

### Installation

```bash
# Install dependencies
npm install

# Start development server
npm start

# Run on iOS
npm run ios

# Run on Android
npm run android
```

### Environment Configuration

Create `.env` file:

```env
API_URL=http://localhost:8000/api/v1
WS_URL=ws://localhost:8000
```

## Key Screens

| Screen | Description |
|--------|-------------|
| Login | Authentication with biometric support |
| Home | Dashboard with stats and quick actions |
| Orders | List and filter medication orders |
| Order Detail | View order details and start dispense |
| Dispense Workflow | Multi-step dispensing process |
| Two-Person Verify | Controlled substance verification |

## State Management

Redux slices:
- `auth` - User authentication state
- `orders` - Order list and filters
- `dispense` - Active dispense workflow
- `patients` - Patient management
- `notifications` - Push notifications
- `sync` - Offline sync status
- `settings` - App preferences

## API Services

- `auth.ts` - Login, logout, token management
- `order.ts` - Order CRUD operations
- `dispense.ts` - Dispense workflow
- `websocket.ts` - Real-time updates
- `api.ts` - HTTP client with interceptors

## Offline Support

The app supports offline operation:
1. Redux Persist stores critical data locally
2. Actions are queued when offline
3. Automatic sync when connection restored
4. Visual indicators for sync status

## Security Features

- Secure token storage (Keychain/Keystore)
- Biometric authentication (Face ID, Fingerprint)
- Session timeout
- Data encryption at rest
- Certificate pinning (production)

## Building for Production

### iOS

```bash
# Configure app.json for iOS
eas build -p ios --profile preview
```

### Android

```bash
# Configure app.json for Android
eas build -p android --profile preview
```

## Testing

```bash
# Run tests
npm test

# Run with coverage
npm test -- --coverage
```

## License

Proprietary - Hospital Internal Use Only
