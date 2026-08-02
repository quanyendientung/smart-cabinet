import { io, Socket } from 'socket.io-client';
import { WebSocketMessage } from '../types';

type MessageHandler = (message: WebSocketMessage) => void;
type ConnectionHandler = () => void;

class WebSocketService {
  private socket: Socket | null = null;
  private messageHandlers: Map<string, Set<MessageHandler>> = new Map();
  private connectionHandlers: Set<ConnectionHandler> = new Set();
  private disconnectionHandlers: Set<ConnectionHandler> = new Set();
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;
  private token: string | null = null;
  private isConnecting = false;

  connect(token: string): void {
    if (this.socket?.connected) {
      return;
    }

    this.token = token;
    const wsUrl = process.env.WS_URL || 'ws://localhost:8000';

    this.socket = io(wsUrl, {
      path: '/ws',
      auth: { token },
      transports: ['websocket'],
      reconnection: true,
      reconnectionAttempts: this.maxReconnectAttempts,
      reconnectionDelay: this.reconnectDelay,
      reconnectionDelayMax: 5000,
      timeout: 10000,
    });

    this.setupSocketListeners();
  }

  private setupSocketListeners(): void {
    if (!this.socket) return;

    this.socket.on('connect', () => {
      console.log('WebSocket connected');
      this.reconnectAttempts = 0;
      this.connectionHandlers.forEach((handler) => handler());
    });

    this.socket.on('disconnect', (reason) => {
      console.log('WebSocket disconnected:', reason);
      this.disconnectionHandlers.forEach((handler) => handler());
    });

    this.socket.on('connect_error', (error) => {
      console.error('WebSocket connection error:', error);
      this.reconnectAttempts++;

      if (this.reconnectAttempts >= this.maxReconnectAttempts) {
        this.disconnect();
      }
    });

    // Handle specific message types
    this.socket.on('order:new', (data) => {
      this.handleMessage('order:new', data);
    });

    this.socket.on('order:updated', (data) => {
      this.handleMessage('order:updated', data);
    });

    this.socket.on('order:cancelled', (data) => {
      this.handleMessage('order:cancelled', data);
    });

    this.socket.on('dispense:started', (data) => {
      this.handleMessage('dispense:started', data);
    });

    this.socket.on('dispense:completed', (data) => {
      this.handleMessage('dispense:completed', data);
    });

    this.socket.on('dispense:failed', (data) => {
      this.handleMessage('dispense:failed', data);
    });

    this.socket.on('device:sync', (data) => {
      this.handleMessage('device:sync', data);
    });

    this.socket.on('device:status', (data) => {
      this.handleMessage('device:status', data);
    });

    this.socket.on('inventory:updated', (data) => {
      this.handleMessage('inventory:updated', data);
    });

    this.socket.on('alert:critical', (data) => {
      this.handleMessage('alert:critical', data);
    });

    this.socket.on('notification', (data) => {
      this.handleMessage('notification', data);
    });

    this.socket.on('ping', () => {
      this.socket?.emit('pong');
    });
  }

  private handleMessage(type: string, data: unknown): void {
    const message: WebSocketMessage = {
      type,
      data,
      timestamp: new Date().toISOString(),
    };

    const handlers = this.messageHandlers.get(type);
    if (handlers) {
      handlers.forEach((handler) => handler(message));
    }

    // Also notify wildcard handlers
    const wildcardHandlers = this.messageHandlers.get('*');
    if (wildcardHandlers) {
      wildcardHandlers.forEach((handler) => handler(message));
    }
  }

  disconnect(): void {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
    }
    this.token = null;
  }

  isConnected(): boolean {
    return this.socket?.connected ?? false;
  }

  // Subscribe to specific event types
  subscribe(type: string, handler: MessageHandler): () => void {
    if (!this.messageHandlers.has(type)) {
      this.messageHandlers.set(type, new Set());
    }
    this.messageHandlers.get(type)!.add(handler);

    // Return unsubscribe function
    return () => {
      const handlers = this.messageHandlers.get(type);
      if (handlers) {
        handlers.delete(handler);
        if (handlers.size === 0) {
          this.messageHandlers.delete(type);
        }
      }
    };
  }

  // Subscribe to all messages
  subscribeAll(handler: MessageHandler): () => void {
    return this.subscribe('*', handler);
  }

  // Connection state handlers
  onConnect(handler: ConnectionHandler): () => void {
    this.connectionHandlers.add(handler);
    return () => {
      this.connectionHandlers.delete(handler);
    };
  }

  onDisconnect(handler: ConnectionHandler): () => void {
    this.disconnectionHandlers.add(handler);
    return () => {
      this.disconnectionHandlers.delete(handler);
    };
  }

  // Emit custom events
  emit(event: string, data?: unknown): void {
    if (this.socket?.connected) {
      this.socket.emit(event, data);
    }
  }

  // Request data sync
  requestSync(entityType: string): void {
    this.emit('sync:request', { type: entityType });
  }

  // Send typing indicator (for future chat features)
  sendTypingIndicator(roomId: string): void {
    this.emit('typing', { roomId });
  }
}

export const wsService = new WebSocketService();
export default wsService;
