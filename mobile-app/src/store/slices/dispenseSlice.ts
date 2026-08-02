import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { DispenseEvent, DispenseStartRequest, DispenseCompleteRequest } from '../../types';
import dispenseService from '../../services/dispense';

interface DispenseState {
  activeDispense: DispenseEvent | null;
  pendingVerifications: DispenseEvent[];
  isLoading: boolean;
  error: string | null;
  workflowStep: 'idle' | 'scanning' | 'confirming' | 'verifying' | 'completed' | 'failed';
  dispenseHistory: DispenseEvent[];
}

const initialState: DispenseState = {
  activeDispense: null,
  pendingVerifications: [],
  isLoading: false,
  error: null,
  workflowStep: 'idle',
  dispenseHistory: [],
};

export const startDispense = createAsyncThunk(
  'dispense/start',
  async (request: DispenseStartRequest, { rejectWithValue }) => {
    try {
      const dispense = await dispenseService.startDispense(request);
      return dispense;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.message || 'Failed to start dispense');
    }
  }
);

export const completeDispense = createAsyncThunk(
  'dispense/complete',
  async ({ dispenseId, request }: { dispenseId: string; request: DispenseCompleteRequest }, { rejectWithValue }) => {
    try {
      const dispense = await dispenseService.completeDispense(dispenseId, request);
      return dispense;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.message || 'Failed to complete dispense');
    }
  }
);

export const cancelDispense = createAsyncThunk(
  'dispense/cancel',
  async ({ dispenseId, reason }: { dispenseId: string; reason: string }, { rejectWithValue }) => {
    try {
      const dispense = await dispenseService.cancelDispense(dispenseId, reason);
      return dispense;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.message || 'Failed to cancel dispense');
    }
  }
);

export const verifyTwoPerson = createAsyncThunk(
  'dispense/verifyTwoPerson',
  async ({ dispenseId, verifierId }: { dispenseId: string; verifierId: string }, { rejectWithValue }) => {
    try {
      const dispense = await dispenseService.verifyTwoPerson(dispenseId, verifierId);
      return dispense;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.message || 'Verification failed');
    }
  }
);

export const fetchPendingVerifications = createAsyncThunk(
  'dispense/fetchPendingVerifications',
  async (_, { rejectWithValue }) => {
    try {
      const verifications = await dispenseService.getPendingVerifications();
      return verifications;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.message || 'Failed to fetch verifications');
    }
  }
);

export const fetchActiveDispense = createAsyncThunk(
  'dispense/fetchActive',
  async (_, { rejectWithValue }) => {
    try {
      const dispense = await dispenseService.getActiveDispense();
      return dispense;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.message || 'Failed to fetch active dispense');
    }
  }
);

const dispenseSlice = createSlice({
  name: 'dispense',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
    setWorkflowStep: (state, action: PayloadAction<DispenseState['workflowStep']>) => {
      state.workflowStep = action.payload;
    },
    resetDispense: (state) => {
      state.activeDispense = null;
      state.error = null;
      state.workflowStep = 'idle';
    },
    addToHistory: (state, action: PayloadAction<DispenseEvent>) => {
      state.dispenseHistory.unshift(action.payload);
      if (state.dispenseHistory.length > 50) {
        state.dispenseHistory.pop();
      }
    },
  },
  extraReducers: (builder) => {
    builder
      // Start Dispense
      .addCase(startDispense.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(startDispense.fulfilled, (state, action) => {
        state.isLoading = false;
        state.activeDispense = action.payload;
        state.workflowStep = action.payload.twoPersonVerified ? 'completed' : 'verifying';
      })
      .addCase(startDispense.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
        state.workflowStep = 'failed';
      })
      // Complete Dispense
      .addCase(completeDispense.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(completeDispense.fulfilled, (state, action) => {
        state.isLoading = false;
        state.activeDispense = action.payload;
        state.workflowStep = 'completed';
        state.dispenseHistory.unshift(action.payload);
      })
      .addCase(completeDispense.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Cancel Dispense
      .addCase(cancelDispense.fulfilled, (state) => {
        state.activeDispense = null;
        state.workflowStep = 'idle';
      })
      // Verify Two Person
      .addCase(verifyTwoPerson.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(verifyTwoPerson.fulfilled, (state, action) => {
        state.isLoading = false;
        state.activeDispense = action.payload;
        if (action.payload.status === 'completed') {
          state.workflowStep = 'completed';
        }
      })
      .addCase(verifyTwoPerson.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Fetch Pending Verifications
      .addCase(fetchPendingVerifications.fulfilled, (state, action) => {
        state.pendingVerifications = action.payload;
      })
      // Fetch Active Dispense
      .addCase(fetchActiveDispense.fulfilled, (state, action) => {
        state.activeDispense = action.payload;
        if (action.payload) {
          state.workflowStep = action.payload.status === 'in_progress' ? 'confirming' : 'completed';
        }
      });
  },
});

export const { clearError, setWorkflowStep, resetDispense, addToHistory } = dispenseSlice.actions;
export default dispenseSlice.reducer;
