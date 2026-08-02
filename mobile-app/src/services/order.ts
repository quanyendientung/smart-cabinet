import { apiClient } from './api';
import { Order, OrderListParams, PaginatedResponse } from '../types';

class OrderService {
  async getOrders(params: OrderListParams = {}): Promise<PaginatedResponse<Order>> {
    return apiClient.get<PaginatedResponse<Order>>('/orders', params);
  }

  async getOrder(orderId: string): Promise<Order> {
    return apiClient.get<Order>(`/orders/${orderId}`);
  }

  async getActiveOrders(): Promise<Order[]> {
    return apiClient.get<Order[]>('/orders/active');
  }

  async getPendingOrders(deviceId?: string): Promise<Order[]> {
    const params = deviceId ? { deviceId, status: 'pending' } : { status: 'pending' };
    return apiClient.get<Order[]>('/orders', params);
  }

  async getUrgentOrders(): Promise<Order[]> {
    return apiClient.get<Order[]>('/orders/urgent');
  }

  async createOrder(orderData: Partial<Order>): Promise<Order> {
    return apiClient.post<Order>('/orders', orderData);
  }

  async updateOrder(orderId: string, orderData: Partial<Order>): Promise<Order> {
    return apiClient.patch<Order>(`/orders/${orderId}`, orderData);
  }

  async cancelOrder(orderId: string, reason: string): Promise<Order> {
    return apiClient.post<Order>(`/orders/${orderId}/cancel`, { reason });
  }

  async verifyOrder(orderId: string): Promise<Order> {
    return apiClient.post<Order>(`/orders/${orderId}/verify`, {});
  }

  async getOrderHistory(orderId: string): Promise<Order[]> {
    return apiClient.get<Order[]>(`/orders/${orderId}/history`);
  }

  async searchOrders(query: string, limit = 20): Promise<Order[]> {
    return apiClient.get<Order[]>('/orders/search', { query, limit });
  }

  async getOrderStats(): Promise<{
    pending: number;
    inProgress: number;
    completed: number;
    urgent: number;
  }> {
    return apiClient.get('/orders/stats');
  }
}

export const orderService = new OrderService();
export default orderService;
