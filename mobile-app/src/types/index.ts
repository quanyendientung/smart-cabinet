// User & Authentication Types
export type UserRole = 'administrator' | 'pharmacist' | 'nurse' | 'technician';

export interface User {
  id: string;
  username: string;
  employeeCode: string;
  email: string;
  fullName: string;
  role: UserRole;
  status: 'active' | 'inactive' | 'locked' | 'pending';
  avatar?: string;
  department?: string;
  createdAt: string;
  updatedAt: string;
}

export interface AuthTokens {
  accessToken: string;
  refreshToken: string;
  expiresIn: number;
}

export interface LoginCredentials {
  username: string;
  password: string;
}

export interface BiometricAuthResult {
  success: boolean;
  error?: string;
}

// Order Types
export type OrderStatus = 'pending' | 'in_progress' | 'dispensed' | 'partially_dispensed' | 'cancelled' | 'expired';
export type ControlledLevel = 'none' | 'schedule_1' | 'schedule_2' | 'schedule_3' | 'schedule_4' | 'schedule_5';

export interface Order {
  id: string;
  orderNumber: string;
  patientId: string;
  patientName: string;
  drugCode: string;
  drugName: string;
  dosage: string;
  quantityOrdered: number;
  quantityDispensed: number;
  controlledLevel: ControlledLevel;
  status: OrderStatus;
  priority: 'normal' | 'urgent' | 'stat';
  instructions?: string;
  prescriber?: string;
  deviceId?: string;
  deviceName?: string;
  createdBy: string;
  createdAt: string;
  updatedAt: string;
  expiresAt?: string;
}

export interface OrderListParams {
  status?: OrderStatus;
  priority?: string;
  deviceId?: string;
  patientId?: string;
  startDate?: string;
  endDate?: string;
  search?: string;
  page?: number;
  limit?: number;
}

// Dispense Types
export type DispenseStatus = 'pending' | 'in_progress' | 'completed' | 'failed' | 'cancelled';

export interface DispenseEvent {
  id: string;
  orderId: string;
  userId: string;
  userName: string;
  quantity: number;
  actualQuantity?: number;
  status: DispenseStatus;
  twoPersonVerified: boolean;
  secondVerifierId?: string;
  secondVerifierName?: string;
  notes?: string;
  startedAt: string;
  completedAt?: string;
  reason?: string;
}

export interface DispenseStartRequest {
  orderId: string;
  quantity: number;
}

export interface DispenseCompleteRequest {
  actualQuantity: number;
  notes?: string;
  secondVerifierId?: string;
}

// Patient Types
export interface Patient {
  id: string;
  patientId: string;
  patientName: string;
  dateOfBirth: string;
  gender: 'M' | 'F' | 'O';
  allergies?: string[];
  conditions?: string[];
  devices: string[];
  enrolledAt: string;
  status: 'active' | 'inactive';
}

export interface PatientEnrollmentRequest {
  patientId: string;
  patientName: string;
  dateOfBirth: string;
  gender: 'M' | 'F' | 'O';
  deviceId: string;
}

// Device Types
export type DeviceStatus = 'active' | 'inactive' | 'maintenance' | 'error';

export interface Device {
  id: string;
  deviceName: string;
  deviceType: string;
  location: string;
  binCount: number;
  status: DeviceStatus;
  lastSync?: string;
  firmware?: string;
}

export interface BinInfo {
  binId: string;
  drugCode?: string;
  drugName?: string;
  quantity?: number;
  maxQuantity?: number;
  weight?: number;
  status: 'normal' | 'low' | 'empty' | 'error';
}

// Inventory Types
export interface InventoryItem {
  id: string;
  drugCode: string;
  drugName: string;
  quantity: number;
  minQuantity: number;
  maxQuantity: number;
  location: string;
  expiryDate?: string;
  batchNumber?: string;
  status: 'in_stock' | 'low_stock' | 'out_of_stock' | 'expired';
}

// Audit Types
export type AuditSeverity = 'debug' | 'info' | 'warning' | 'error' | 'critical';
export type AuditEventType = 
  | 'login' 
  | 'logout' 
  | 'order_created' 
  | 'order_updated'
  | 'dispense_started'
  | 'dispense_completed'
  | 'dispense_cancelled'
  | 'patient_enrolled'
  | 'inventory_check'
  | 'sync_completed'
  | 'biometric_used'
  | 'two_person_verification';

export interface AuditEvent {
  id: string;
  eventType: AuditEventType;
  severity: AuditSeverity;
  userId: string;
  userName: string;
  deviceId?: string;
  deviceName?: string;
  orderId?: string;
  patientId?: string;
  details?: Record<string, unknown>;
  ipAddress?: string;
  timestamp: string;
}

export interface AuditListParams {
  eventType?: AuditEventType;
  severity?: AuditSeverity;
  userId?: string;
  deviceId?: string;
  orderId?: string;
  patientId?: string;
  startDate?: string;
  endDate?: string;
  page?: number;
  limit?: number;
}

// Notification Types
export interface Notification {
  id: string;
  type: 'order' | 'alert' | 'system' | 'inventory';
  title: string;
  message: string;
  data?: Record<string, unknown>;
  read: boolean;
  createdAt: string;
}

// Sync Types
export interface SyncStatus {
  lastSync: string;
  pendingChanges: number;
  status: 'synced' | 'pending' | 'error';
  error?: string;
}

export interface OfflineAction {
  id: string;
  type: string;
  payload: Record<string, unknown>;
  timestamp: string;
  retryCount: number;
}

// API Response Types
export interface ApiResponse<T> {
  data: T;
  message?: string;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  limit: number;
  totalPages: number;
}

export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, string[]>;
}

// WebSocket Types
export interface WebSocketMessage {
  type: string;
  data?: unknown;
  timestamp: string;
}

// Navigation Types
export type RootStackParamList = {
  Splash: undefined;
  Login: undefined;
  BiometricPrompt: { returnTo: string };
  Main: undefined;
  OrderDetail: { orderId: string };
  PatientDetail: { patientId: string };
  DispenseWorkflow: { orderId: string };
  TwoPersonVerification: { orderId: string; action: string };
  BarcodeScanner: { onScan: (barcode: string) => void };
  Settings: undefined;
  Profile: undefined;
  NotificationList: undefined;
};

export type MainTabParamList = {
  Home: undefined;
  Orders: undefined;
  Patients: undefined;
  Inventory: undefined;
  More: undefined;
};

// Form Types
export interface FormField {
  name: string;
  label: string;
  type: 'text' | 'number' | 'select' | 'date' | 'search';
  required?: boolean;
  validation?: (value: unknown) => string | null;
  options?: { label: string; value: string }[];
}

// App State Types
export interface AppSettings {
  notifications: boolean;
  biometricAuth: boolean;
  offlineMode: boolean;
  autoSync: boolean;
  syncInterval: number; // in minutes
  theme: 'light' | 'dark' | 'system';
  language: string;
}

// Search Types
export interface SearchResult {
  type: 'order' | 'patient' | 'inventory';
  id: string;
  title: string;
  subtitle: string;
}
