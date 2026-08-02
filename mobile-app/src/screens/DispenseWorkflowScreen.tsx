import React, { useState, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Alert,
  ActivityIndicator,
  ScrollView,
  TextInput,
} from 'react-native';
import { useDispatch, useSelector } from 'react-redux';
import { NativeStackScreenProps } from '@react-navigation/native-stack';
import * as Haptics from 'expo-haptics';
import { RootStackParamList } from '../types';
import { RootState, AppDispatch } from '../store';
import {
  startDispense,
  completeDispense,
  cancelDispense,
  resetDispense,
} from '../store/slices/dispenseSlice';
import { updateOrderInList } from '../store/slices/orderSlice';

type Props = NativeStackScreenProps<RootStackParamList, 'DispenseWorkflow'>;

const DispenseWorkflowScreen: React.FC<Props> = ({ navigation, route }) => {
  const { orderId } = route.params;
  const dispatch = useDispatch<AppDispatch>();
  
  const { activeDispense, isLoading, workflowStep, error } = useSelector(
    (state: RootState) => state.dispense
  );
  const { selectedOrder, orders } = useSelector((state: RootState) => state.orders);
  const { user } = useSelector((state: RootState) => state.auth);

  const [quantity, setQuantity] = useState('');
  const [notes, setNotes] = useState('');

  const order = selectedOrder || orders.find((o) => o.id === orderId);

  const handleStartDispense = useCallback(async () => {
    if (!order) return;

    const qty = parseInt(quantity, 10);
    if (isNaN(qty) || qty <= 0) {
      Alert.alert('Invalid Quantity', 'Please enter a valid quantity');
      return;
    }

    if (qty > order.quantityOrdered) {
      Alert.alert('Invalid Quantity', 'Cannot dispense more than ordered');
      return;
    }

    await Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    
    try {
      await dispatch(startDispense({ orderId: order.id, quantity: qty })).unwrap();
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    } catch (err) {
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      Alert.alert('Error', typeof err === 'string' ? err : 'Failed to start dispense');
    }
  }, [dispatch, order, quantity]);

  const handleCompleteDispense = useCallback(async () => {
    if (!activeDispense) return;

    const qty = parseInt(quantity, 10) || activeDispense.quantity;

    await Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    
    try {
      const result = await dispatch(
        completeDispense({
          dispenseId: activeDispense.id,
          request: {
            actualQuantity: qty,
            notes: notes || undefined,
          },
        })
      ).unwrap();

      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      
      // Update the order in the list
      if (result) {
        dispatch(updateOrderInList({
          ...order!,
          status: 'dispensed',
          quantityDispensed: qty,
        } as never));
      }

      Alert.alert(
        'Success',
        'Dispense completed successfully',
        [
          {
            text: 'OK',
            onPress: () => {
              dispatch(resetDispense());
              navigation.goBack();
            },
          },
        ]
      );
    } catch (err) {
      await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      Alert.alert('Error', typeof err === 'string' ? err : 'Failed to complete dispense');
    }
  }, [dispatch, activeDispense, quantity, notes, navigation, order]);

  const handleCancelDispense = useCallback(() => {
    if (!activeDispense) return;

    Alert.alert(
      'Cancel Dispense',
      'Are you sure you want to cancel this dispense?',
      [
        { text: 'No', style: 'cancel' },
        {
          text: 'Yes, Cancel',
          style: 'destructive',
          onPress: async () => {
            await Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
            try {
              await dispatch(
                cancelDispense({
                  dispenseId: activeDispense.id,
                  reason: notes || 'Cancelled by user',
                })
              ).unwrap();
              dispatch(resetDispense());
              navigation.goBack();
            } catch (err) {
              Alert.alert('Error', 'Failed to cancel dispense');
            }
          },
        },
      ]
    );
  }, [dispatch, activeDispense, notes, navigation]);

  const handleWeightConfirmation = () => {
    // In real app, this would check actual weight from scale
    Alert.alert(
      'Confirm Weight',
      'Does the medication weight match the expected weight?',
      [
        { text: 'No', style: 'cancel' },
        { text: 'Yes', onPress: () => setWorkflowStep('confirming') },
      ]
    );
  };

  if (!order) {
    return (
      <View style={styles.centerContainer}>
        <Text style={styles.errorText}>Order not found</Text>
        <TouchableOpacity
          style={styles.backButton}
          onPress={() => navigation.goBack()}
        >
          <Text style={styles.backButtonText}>Go Back</Text>
        </TouchableOpacity>
      </View>
    );
  }

  const isControlled = order.controlledLevel !== 'none';

  const renderIdleState = () => (
    <View style={styles.stepContainer}>
      {/* Order Info */}
      <View style={styles.orderInfoCard}>
        <Text style={styles.orderNumber}>{order.orderNumber}</Text>
        
        <View style={styles.drugInfo}>
          <Text style={styles.drugName}>{order.drugName}</Text>
          <Text style={styles.drugCode}>{order.drugCode}</Text>
        </View>

        <View style={styles.patientInfo}>
          <Text style={styles.label}>Patient</Text>
          <Text style={styles.value}>{order.patientName}</Text>
          <Text style={styles.patientId}>{order.patientId}</Text>
        </View>

        <View style={styles.quantityRow}>
          <View style={styles.quantityItem}>
            <Text style={styles.label}>Ordered</Text>
            <Text style={styles.quantityValue}>{order.quantityOrdered}</Text>
          </View>
          <View style={styles.quantityItem}>
            <Text style={styles.label}>Dispensed</Text>
            <Text style={styles.quantityValue}>{order.quantityDispensed}</Text>
          </View>
        </View>

        {isControlled && (
          <View style={styles.controlledAlert}>
            <Text style={styles.controlledIcon}>🔒</Text>
            <Text style={styles.controlledTitle}>Controlled Substance</Text>
            <Text style={styles.controlledSubtitle}>
              Schedule {order.controlledLevel.replace('schedule_', '')} - Requires two-person verification
            </Text>
          </View>
        )}
      </View>

      {/* Quantity Input */}
      <View style={styles.inputSection}>
        <Text style={styles.inputLabel}>Quantity to Dispense</Text>
        <TextInput
          style={styles.quantityInput}
          value={quantity}
          onChangeText={setQuantity}
          placeholder={String(order.quantityOrdered - order.quantityDispensed)}
          keyboardType="number-pad"
          maxLength={3}
        />
        <Text style={styles.inputHint}>
          Remaining: {order.quantityOrdered - order.quantityDispensed}
        </Text>
      </View>

      {/* Notes */}
      <View style={styles.inputSection}>
        <Text style={styles.inputLabel}>Notes (Optional)</Text>
        <TextInput
          style={styles.notesInput}
          value={notes}
          onChangeText={setNotes}
          placeholder="Add any notes about this dispense..."
          multiline
          numberOfLines={3}
        />
      </View>

      {/* Action Buttons */}
      <View style={styles.actionButtons}>
        <TouchableOpacity
          style={styles.cancelButton}
          onPress={() => navigation.goBack()}
        >
          <Text style={styles.cancelButtonText}>Cancel</Text>
        </TouchableOpacity>
        
        <TouchableOpacity
          style={[styles.startButton, isLoading && styles.buttonDisabled]}
          onPress={handleStartDispense}
          disabled={isLoading}
        >
          {isLoading ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <Text style={styles.startButtonText}>Start Dispense</Text>
          )}
        </TouchableOpacity>
      </View>
    </View>
  );

  const renderScanningState = () => (
    <View style={styles.stepContainer}>
      <View style={styles.scanPrompt}>
        <Text style={styles.scanIcon}>📷</Text>
        <Text style={styles.scanTitle}>Scan Medication</Text>
        <Text style={styles.scanInstructions}>
          Please scan the barcode on the medication package to verify
        </Text>
      </View>

      <TouchableOpacity
        style={styles.simulateScanButton}
        onPress={() => {
          // In real app, this would be triggered by barcode scanner
          Alert.alert('Simulate Scan', 'Barcode scanned successfully', [
            { text: 'OK', onPress: () => {} },
          ]);
        }}
      >
        <Text style={styles.simulateScanText}>Simulate Scan (Demo)</Text>
      </TouchableOpacity>

      <TouchableOpacity
        style={styles.cancelButton}
        onPress={handleCancelDispense}
      >
        <Text style={styles.cancelButtonText}>Cancel</Text>
      </TouchableOpacity>
    </View>
  );

  const renderConfirmingState = () => (
    <View style={styles.stepContainer}>
      <View style={styles.confirmCard}>
        <Text style={styles.confirmIcon}>✓</Text>
        <Text style={styles.confirmTitle}>Confirm Dispense</Text>
        
        <View style={styles.confirmDetails}>
          <Text style={styles.confirmDrug}>{order.drugName}</Text>
          <Text style={styles.confirmQuantity}>
            Quantity: {activeDispense?.quantity || quantity}
          </Text>
          <Text style={styles.confirmPatient}>
            Patient: {order.patientName}
          </Text>
        </View>

        {isControlled && (
          <View style={styles.twoPersonAlert}>
            <Text style={styles.twoPersonIcon}>👥</Text>
            <Text style={styles.twoPersonText}>
              Two-person verification required for controlled substances
            </Text>
          </View>
        )}
      </View>

      <View style={styles.actionButtons}>
        <TouchableOpacity
          style={styles.cancelButton}
          onPress={handleCancelDispense}
        >
          <Text style={styles.cancelButtonText}>Cancel</Text>
        </TouchableOpacity>
        
        <TouchableOpacity
          style={[styles.confirmButton, isLoading && styles.buttonDisabled]}
          onPress={handleCompleteDispense}
          disabled={isLoading}
        >
          {isLoading ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <Text style={styles.confirmButtonText}>Confirm & Complete</Text>
          )}
        </TouchableOpacity>
      </View>
    </View>
  );

  const renderCompletedState = () => (
    <View style={styles.stepContainer}>
      <View style={styles.completedCard}>
        <Text style={styles.completedIcon}>✅</Text>
        <Text style={styles.completedTitle}>Dispense Complete</Text>
        <Text style={styles.completedSubtitle}>
          The medication has been successfully dispensed
        </Text>

        <View style={styles.completedDetails}>
          <Text style={styles.completedDrug}>{order.drugName}</Text>
          <Text style={styles.completedQuantity}>
            Quantity: {activeDispense?.actualQuantity || quantity}
          </Text>
          <Text style={styles.completedPatient}>
            Dispensed to: {order.patientName}
          </Text>
          <Text style={styles.completedBy}>
            By: {user?.fullName || 'Staff'}
          </Text>
        </View>
      </View>

      <TouchableOpacity
        style={styles.doneButton}
        onPress={() => {
          dispatch(resetDispense());
          navigation.goBack();
        }}
      >
        <Text style={styles.doneButtonText}>Done</Text>
      </TouchableOpacity>
    </View>
  );

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      {/* Header */}
      <View style={styles.header}>
        <TouchableOpacity
          style={styles.backArrow}
          onPress={() => navigation.goBack()}
        >
          <Text style={styles.backArrowText}>←</Text>
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Dispense Medication</Text>
      </View>

      {/* Progress Steps */}
      <View style={styles.progressContainer}>
        <View style={[styles.progressStep, styles.progressActive]}>
          <Text style={styles.progressNumber}>1</Text>
          <Text style={styles.progressLabel}>Start</Text>
        </View>
        <View style={styles.progressLine} />
        <View style={[styles.progressStep, workflowStep !== 'idle' && styles.progressActive]}>
          <Text style={styles.progressNumber}>2</Text>
          <Text style={styles.progressLabel}>Scan</Text>
        </View>
        <View style={styles.progressLine} />
        <View style={[styles.progressStep, workflowStep === 'confirming' && styles.progressActive]}>
          <Text style={styles.progressNumber}>3</Text>
          <Text style={styles.progressLabel}>Confirm</Text>
        </View>
      </View>

      {/* Step Content */}
      {workflowStep === 'idle' && renderIdleState()}
      {workflowStep === 'scanning' && renderScanningState()}
      {workflowStep === 'confirming' && renderConfirmingState()}
      {workflowStep === 'completed' && renderCompletedState()}

      {error && (
        <View style={styles.errorBanner}>
          <Text style={styles.errorBannerText}>{error}</Text>
        </View>
      )}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  content: {
    paddingBottom: 40,
  },
  centerContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingTop: 60,
    paddingHorizontal: 20,
    paddingBottom: 20,
    backgroundColor: '#1E3A5F',
  },
  backArrow: {
    padding: 8,
    marginRight: 12,
  },
  backArrowText: {
    fontSize: 24,
    color: '#fff',
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: '600',
    color: '#fff',
  },
  progressContainer: {
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: 24,
    backgroundColor: '#fff',
    marginBottom: 20,
  },
  progressStep: {
    alignItems: 'center',
    opacity: 0.4,
  },
  progressActive: {
    opacity: 1,
  },
  progressNumber: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#E0E0E0',
    textAlign: 'center',
    lineHeight: 32,
    fontSize: 14,
    fontWeight: 'bold',
    color: '#fff',
    overflow: 'hidden',
  },
  progressLabel: {
    marginTop: 4,
    fontSize: 12,
    color: '#666',
  },
  progressLine: {
    width: 40,
    height: 2,
    backgroundColor: '#E0E0E0',
    marginHorizontal: 8,
    marginBottom: 20,
  },
  stepContainer: {
    paddingHorizontal: 20,
  },
  orderInfoCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 20,
    marginBottom: 20,
  },
  orderNumber: {
    fontSize: 14,
    color: '#666',
    marginBottom: 12,
  },
  drugInfo: {
    marginBottom: 16,
  },
  drugName: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
  },
  drugCode: {
    fontSize: 14,
    color: '#666',
  },
  patientInfo: {
    marginBottom: 16,
    paddingBottom: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#F0F0F0',
  },
  label: {
    fontSize: 12,
    color: '#999',
    textTransform: 'uppercase',
    marginBottom: 4,
  },
  value: {
    fontSize: 16,
    color: '#333',
    fontWeight: '500',
  },
  patientId: {
    fontSize: 12,
    color: '#666',
    marginTop: 2,
  },
  quantityRow: {
    flexDirection: 'row',
  },
  quantityItem: {
    flex: 1,
  },
  quantityValue: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#1E3A5F',
  },
  controlledAlert: {
    backgroundColor: '#FFF3E0',
    borderRadius: 12,
    padding: 16,
    marginTop: 16,
    alignItems: 'center',
  },
  controlledIcon: {
    fontSize: 24,
    marginBottom: 8,
  },
  controlledTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#E65100',
    marginBottom: 4,
  },
  controlledSubtitle: {
    fontSize: 12,
    color: '#BF360C',
    textAlign: 'center',
  },
  inputSection: {
    marginBottom: 20,
  },
  inputLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
    marginBottom: 8,
  },
  quantityInput: {
    backgroundColor: '#fff',
    borderRadius: 12,
    paddingHorizontal: 16,
    paddingVertical: 14,
    fontSize: 24,
    fontWeight: 'bold',
    textAlign: 'center',
    borderWidth: 2,
    borderColor: '#1E3A5F',
  },
  inputHint: {
    fontSize: 12,
    color: '#666',
    textAlign: 'center',
    marginTop: 8,
  },
  notesInput: {
    backgroundColor: '#fff',
    borderRadius: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
    fontSize: 16,
    minHeight: 80,
    textAlignVertical: 'top',
  },
  actionButtons: {
    flexDirection: 'row',
    gap: 12,
  },
  cancelButton: {
    flex: 1,
    backgroundColor: '#fff',
    borderRadius: 12,
    paddingVertical: 16,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#E0E0E0',
  },
  cancelButtonText: {
    color: '#666',
    fontSize: 16,
    fontWeight: '600',
  },
  startButton: {
    flex: 2,
    backgroundColor: '#1E3A5F',
    borderRadius: 12,
    paddingVertical: 16,
    alignItems: 'center',
  },
  buttonDisabled: {
    opacity: 0.6,
  },
  startButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  scanPrompt: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 40,
    alignItems: 'center',
    marginBottom: 20,
  },
  scanIcon: {
    fontSize: 64,
    marginBottom: 16,
  },
  scanTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 8,
  },
  scanInstructions: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
  },
  simulateScanButton: {
    backgroundColor: '#E3F2FD',
    borderRadius: 12,
    paddingVertical: 16,
    alignItems: 'center',
    marginBottom: 20,
  },
  simulateScanText: {
    color: '#1976D2',
    fontSize: 16,
    fontWeight: '500',
  },
  confirmCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 24,
    alignItems: 'center',
    marginBottom: 20,
  },
  confirmIcon: {
    fontSize: 48,
    marginBottom: 16,
  },
  confirmTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 16,
  },
  confirmDetails: {
    width: '100%',
  },
  confirmDrug: {
    fontSize: 18,
    fontWeight: '600',
    color: '#333',
    textAlign: 'center',
    marginBottom: 8,
  },
  confirmQuantity: {
    fontSize: 16,
    color: '#666',
    textAlign: 'center',
    marginBottom: 4,
  },
  confirmPatient: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
  },
  twoPersonAlert: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFF3E0',
    borderRadius: 8,
    padding: 12,
    marginTop: 16,
  },
  twoPersonIcon: {
    fontSize: 20,
    marginRight: 8,
  },
  twoPersonText: {
    fontSize: 12,
    color: '#E65100',
    flex: 1,
  },
  confirmButton: {
    flex: 2,
    backgroundColor: '#4CAF50',
    borderRadius: 12,
    paddingVertical: 16,
    alignItems: 'center',
  },
  confirmButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  completedCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 32,
    alignItems: 'center',
    marginBottom: 20,
  },
  completedIcon: {
    fontSize: 64,
    marginBottom: 16,
  },
  completedTitle: {
    fontSize: 22,
    fontWeight: 'bold',
    color: '#4CAF50',
    marginBottom: 8,
  },
  completedSubtitle: {
    fontSize: 14,
    color: '#666',
    marginBottom: 24,
  },
  completedDetails: {
    width: '100%',
    padding: 16,
    backgroundColor: '#F5F5F5',
    borderRadius: 12,
  },
  completedDrug: {
    fontSize: 18,
    fontWeight: '600',
    color: '#333',
    textAlign: 'center',
    marginBottom: 8,
  },
  completedQuantity: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
  },
  completedPatient: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
  },
  completedBy: {
    fontSize: 12,
    color: '#999',
    textAlign: 'center',
    marginTop: 8,
  },
  doneButton: {
    backgroundColor: '#1E3A5F',
    borderRadius: 12,
    paddingVertical: 16,
    alignItems: 'center',
  },
  doneButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  errorText: {
    fontSize: 16,
    color: '#E53935',
    marginBottom: 16,
  },
  backButton: {
    backgroundColor: '#1E3A5F',
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8,
  },
  backButtonText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '600',
  },
  errorBanner: {
    backgroundColor: '#FFEBEE',
    padding: 12,
    marginHorizontal: 20,
    marginTop: 16,
    borderRadius: 8,
  },
  errorBannerText: {
    color: '#E53935',
    fontSize: 14,
    textAlign: 'center',
  },
});

export default DispenseWorkflowScreen;
