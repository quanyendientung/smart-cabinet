import { apiClient } from './api';
import { DispenseEvent, DispenseStartRequest, DispenseCompleteRequest } from '../types';

class DispenseService {
  async startDispense(request: DispenseStartRequest): Promise<DispenseEvent> {
    return apiClient.post<DispenseEvent>('/dispense/start', request);
  }

  async completeDispense(
    dispenseId: string,
    request: DispenseCompleteRequest
  ): Promise<DispenseEvent> {
    return apiClient.post<DispenseEvent>(`/dispense/complete/${dispenseId}`, request);
  }

  async cancelDispense(dispenseId: string, reason: string): Promise<DispenseEvent> {
    return apiClient.post<DispenseEvent>(`/dispense/cancel/${dispenseId}`, { reason });
  }

  async getDispenseEvent(dispenseId: string): Promise<DispenseEvent> {
    return apiClient.get<DispenseEvent>(`/dispense/${dispenseId}`);
  }

  async getDispenseEventsByOrder(orderId: string): Promise<DispenseEvent[]> {
    return apiClient.get<DispenseEvent[]>(`/dispense/order/${orderId}`);
  }

  async getDispenseEventsByUser(userId: string, limit = 50): Promise<DispenseEvent[]> {
    return apiClient.get<DispenseEvent[]>(`/dispense/user/${userId}`, { limit });
  }

  async verifyTwoPerson(dispenseId: string, verifierId: string): Promise<DispenseEvent> {
    return apiClient.post<DispenseEvent>(`/dispense/two-person-verify/${dispenseId}`, {
      verifierId,
    });
  }

  async getPendingVerifications(): Promise<DispenseEvent[]> {
    return apiClient.get<DispenseEvent[]>('/dispense/pending-verification');
  }

  async getActiveDispense(): Promise<DispenseEvent | null> {
    try {
      return await apiClient.get<DispenseEvent>('/dispense/active');
    } catch {
      return null;
    }
  }

  async getDispenseStats(): Promise<{
    total: number;
    completed: number;
    failed: number;
    pendingVerification: number;
  }> {
    return apiClient.get('/dispense/stats');
  }

  async recordWeightCheck(
    dispenseId: string,
    binId: string,
    expectedWeight: number,
    actualWeight: number
  ): Promise<void> {
    await apiClient.post(`/dispense/${dispenseId}/weight-check`, {
      binId,
      expectedWeight,
      actualWeight,
    });
  }

  async addDispenseNote(dispenseId: string, note: string): Promise<DispenseEvent> {
    return apiClient.post<DispenseEvent>(`/dispense/${dispenseId}/notes`, { note });
  }
}

export const dispenseService = new DispenseService();
export default dispenseService;
