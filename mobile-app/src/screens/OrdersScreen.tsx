import React, { useState, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  TextInput,
  RefreshControl,
  ActivityIndicator,
} from 'react-native';
import { useDispatch, useSelector } from 'react-redux';
import { useFocusEffect } from '@react-navigation/native';
import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { RootStackParamList, Order, OrderStatus } from '../types';
import { RootState, AppDispatch } from '../store';
import { fetchOrders, setFilters, resetPagination } from '../store/slices/orderSlice';

type Props = NativeStackScreenProps<RootStackParamList, 'Main'>;

const TABS: { key: string; label: string }[] = [
  { key: 'pending', label: 'Pending' },
  { key: 'in_progress', label: 'In Progress' },
  { key: 'dispensed', label: 'Completed' },
  { key: 'all', label: 'All' },
];

const OrdersScreen: React.FC<Props> = ({ navigation }) => {
  const dispatch = useDispatch<AppDispatch>();
  const { orders, isLoading, isRefreshing, pagination, filters } = useSelector(
    (state: RootState) => state.orders
  );
  const [activeTab, setActiveTab] = useState<string>('pending');
  const [searchQuery, setSearchQuery] = useState('');
  const [refreshing, setRefreshing] = useState(false);

  const loadOrders = useCallback(
    (status?: string) => {
      const params = {
        status: status !== 'all' ? (status as OrderStatus) : undefined,
        search: searchQuery || undefined,
        page: 1,
        limit: 20,
      };
      dispatch(resetPagination());
      dispatch(fetchOrders(params));
    },
    [dispatch, searchQuery]
  );

  useFocusEffect(
    useCallback(() => {
      loadOrders(activeTab);
    }, [loadOrders, activeTab])
  );

  const onRefresh = async () => {
    setRefreshing(true);
    await dispatch(fetchOrders({ status: activeTab as OrderStatus, page: 1 }));
    setRefreshing(false);
  };

  const handleTabChange = (tab: string) => {
    setActiveTab(tab);
    loadOrders(tab);
  };

  const handleSearch = () => {
    loadOrders(activeTab);
  };

  const loadMore = () => {
    if (!isLoading && pagination.page < pagination.totalPages) {
      dispatch(
        fetchOrders({
          status: activeTab as OrderStatus,
          page: pagination.page + 1,
          search: searchQuery || undefined,
        })
      );
    }
  };

  const getPriorityColor = (priority: Order['priority']) => {
    switch (priority) {
      case 'stat':
        return '#E53935';
      case 'urgent':
        return '#FB8C00';
      default:
        return '#1E3A5F';
    }
  };

  const getStatusColor = (status: OrderStatus) => {
    switch (status) {
      case 'pending':
        return '#FB8C00';
      case 'in_progress':
        return '#2196F3';
      case 'dispensed':
        return '#4CAF50';
      case 'cancelled':
        return '#9E9E9E';
      default:
        return '#666';
    }
  };

  const renderOrder = ({ item }: { item: Order }) => (
    <TouchableOpacity
      style={styles.orderCard}
      onPress={() => navigation.navigate('OrderDetail', { orderId: item.id })}
    >
      <View style={styles.orderHeader}>
        <View style={styles.orderHeaderLeft}>
          <View
            style={[
              styles.priorityIndicator,
              { backgroundColor: getPriorityColor(item.priority) },
            ]}
          />
          <View>
            <Text style={styles.orderNumber}>{item.orderNumber}</Text>
            <Text style={styles.orderTime}>
              {new Date(item.createdAt).toLocaleString()}
            </Text>
          </View>
        </View>
        <View
          style={[
            styles.statusBadge,
            { backgroundColor: getStatusColor(item.status) + '20' },
          ]}
        >
          <Text style={[styles.statusText, { color: getStatusColor(item.status) }]}>
            {item.status.replace('_', ' ')}
          </Text>
        </View>
      </View>

      <View style={styles.orderBody}>
        <Text style={styles.drugName}>{item.drugName}</Text>
        <Text style={styles.drugCode}>{item.drugCode}</Text>

        <View style={styles.orderDetails}>
          <View style={styles.detailItem}>
            <Text style={styles.detailLabel}>Patient</Text>
            <Text style={styles.detailValue}>{item.patientName}</Text>
          </View>
          <View style={styles.detailItem}>
            <Text style={styles.detailLabel}>Qty</Text>
            <Text style={styles.detailValue}>
              {item.quantityDispensed > 0
                ? `${item.quantityDispensed}/${item.quantityOrdered}`
                : item.quantityOrdered}
            </Text>
          </View>
          {item.deviceName && (
            <View style={styles.detailItem}>
              <Text style={styles.detailLabel}>Device</Text>
              <Text style={styles.detailValue}>{item.deviceName}</Text>
            </View>
          )}
        </View>
      </View>

      {item.controlledLevel !== 'none' && (
        <View style={styles.controlledContainer}>
          <View style={styles.controlledBadge}>
            <Text style={styles.controlledIcon}>🔒</Text>
            <Text style={styles.controlledText}>
              Schedule {item.controlledLevel.replace('schedule_', '')}
            </Text>
          </View>
          {item.status === 'pending' && (
            <TouchableOpacity
              style={styles.verifyButton}
              onPress={() =>
                navigation.navigate('TwoPersonVerification', {
                  orderId: item.id,
                  action: 'verify',
                })
              }
            >
              <Text style={styles.verifyButtonText}>Two-Person Verify</Text>
            </TouchableOpacity>
          )}
        </View>
      )}

      {item.priority === 'stat' && (
        <View style={styles.statBanner}>
          <Text style={styles.statBannerText}>⚡ STAT ORDER</Text>
        </View>
      )}
    </TouchableOpacity>
  );

  const renderEmpty = () => (
    <View style={styles.emptyState}>
      <Text style={styles.emptyIcon}>📋</Text>
      <Text style={styles.emptyTitle}>No Orders Found</Text>
      <Text style={styles.emptySubtitle}>
        {searchQuery
          ? 'No orders match your search'
          : `No ${activeTab.replace('_', ' ')} orders at the moment`}
      </Text>
      {searchQuery && (
        <TouchableOpacity
          style={styles.clearSearchButton}
          onPress={() => {
            setSearchQuery('');
            loadOrders(activeTab);
          }}
        >
          <Text style={styles.clearSearchText}>Clear Search</Text>
        </TouchableOpacity>
      )}
    </View>
  );

  const renderFooter = () => {
    if (!isLoading || orders.length === 0) return null;
    return (
      <View style={styles.footer}>
        <ActivityIndicator size="small" color="#1E3A5F" />
      </View>
    );
  };

  return (
    <View style={styles.container}>
      {/* Search Bar */}
      <View style={styles.searchContainer}>
        <View style={styles.searchInputContainer}>
          <Text style={styles.searchIcon}>🔍</Text>
          <TextInput
            style={styles.searchInput}
            placeholder="Search orders, patients, drugs..."
            placeholderTextColor="#999"
            value={searchQuery}
            onChangeText={setSearchQuery}
            onSubmitEditing={handleSearch}
            returnKeyType="search"
          />
          {searchQuery.length > 0 && (
            <TouchableOpacity
              style={styles.clearButton}
              onPress={() => {
                setSearchQuery('');
                loadOrders(activeTab);
              }}
            >
              <Text style={styles.clearButtonText}>✕</Text>
            </TouchableOpacity>
          )}
        </View>
      </View>

      {/* Tabs */}
      <View style={styles.tabsContainer}>
        {TABS.map((tab) => (
          <TouchableOpacity
            key={tab.key}
            style={[styles.tab, activeTab === tab.key && styles.tabActive]}
            onPress={() => handleTabChange(tab.key)}
          >
            <Text
              style={[styles.tabText, activeTab === tab.key && styles.tabTextActive]}
            >
              {tab.label}
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      {/* Order List */}
      <FlatList
        data={orders}
        renderItem={renderOrder}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
        }
        onEndReached={loadMore}
        onEndReachedThreshold={0.5}
        ListEmptyComponent={!isLoading ? renderEmpty : null}
        ListFooterComponent={renderFooter}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  searchContainer: {
    paddingHorizontal: 16,
    paddingTop: 60,
    paddingBottom: 12,
    backgroundColor: '#fff',
  },
  searchInputContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#F5F5F5',
    borderRadius: 12,
    paddingHorizontal: 12,
  },
  searchIcon: {
    fontSize: 16,
    marginRight: 8,
  },
  searchInput: {
    flex: 1,
    paddingVertical: 12,
    fontSize: 16,
    color: '#333',
  },
  clearButton: {
    padding: 4,
  },
  clearButtonText: {
    fontSize: 16,
    color: '#999',
  },
  tabsContainer: {
    flexDirection: 'row',
    backgroundColor: '#fff',
    paddingHorizontal: 16,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#F0F0F0',
  },
  tab: {
    paddingVertical: 8,
    paddingHorizontal: 16,
    marginRight: 8,
    borderRadius: 20,
    backgroundColor: '#F5F5F5',
  },
  tabActive: {
    backgroundColor: '#1E3A5F',
  },
  tabText: {
    fontSize: 14,
    color: '#666',
    fontWeight: '500',
  },
  tabTextActive: {
    color: '#fff',
  },
  listContent: {
    padding: 16,
    paddingBottom: 100,
  },
  orderCard: {
    backgroundColor: '#fff',
    borderRadius: 16,
    marginBottom: 12,
    overflow: 'hidden',
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 4,
  },
  orderHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    paddingBottom: 12,
  },
  orderHeaderLeft: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  priorityIndicator: {
    width: 4,
    height: 40,
    borderRadius: 2,
    marginRight: 12,
  },
  orderNumber: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
  },
  orderTime: {
    fontSize: 12,
    color: '#999',
    marginTop: 2,
  },
  statusBadge: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 12,
  },
  statusText: {
    fontSize: 12,
    fontWeight: '600',
    textTransform: 'capitalize',
  },
  orderBody: {
    paddingHorizontal: 16,
    paddingBottom: 16,
  },
  drugName: {
    fontSize: 18,
    fontWeight: '600',
    color: '#333',
    marginBottom: 4,
  },
  drugCode: {
    fontSize: 14,
    color: '#666',
    marginBottom: 12,
  },
  orderDetails: {
    flexDirection: 'row',
    flexWrap: 'wrap',
  },
  detailItem: {
    marginRight: 20,
    marginBottom: 8,
  },
  detailLabel: {
    fontSize: 11,
    color: '#999',
    textTransform: 'uppercase',
  },
  detailValue: {
    fontSize: 14,
    color: '#333',
    fontWeight: '500',
  },
  controlledContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 12,
    backgroundColor: '#FFF3E0',
    borderTopWidth: 1,
    borderTopColor: '#FFE0B2',
  },
  controlledBadge: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  controlledIcon: {
    fontSize: 14,
    marginRight: 6,
  },
  controlledText: {
    fontSize: 12,
    color: '#E65100',
    fontWeight: '600',
  },
  verifyButton: {
    backgroundColor: '#1E3A5F',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
  },
  verifyButtonText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: '600',
  },
  statBanner: {
    backgroundColor: '#E53935',
    paddingVertical: 8,
    alignItems: 'center',
  },
  statBannerText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: 'bold',
    letterSpacing: 1,
  },
  emptyState: {
    alignItems: 'center',
    paddingVertical: 60,
  },
  emptyIcon: {
    fontSize: 48,
    marginBottom: 16,
  },
  emptyTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#333',
    marginBottom: 8,
  },
  emptySubtitle: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
  },
  clearSearchButton: {
    marginTop: 16,
    paddingHorizontal: 20,
    paddingVertical: 10,
    backgroundColor: '#1E3A5F',
    borderRadius: 8,
  },
  clearSearchText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '500',
  },
  footer: {
    paddingVertical: 20,
    alignItems: 'center',
  },
});

export default OrdersScreen;
