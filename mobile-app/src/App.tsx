import React, { useEffect } from 'react';
import { StatusBar, LogBox } from 'react-native';
import { Provider } from 'react-redux';
import { PersistGate } from 'redux-persist/integration/react';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { store, persistor } from './store';
import AppNavigator from './navigation/AppNavigator';
import { checkAuth, checkBiometric } from './store/slices/authSlice';
import { wsService } from './services/websocket';

// Ignore specific warnings in development
LogBox.ignoreLogs([
  'Non-serializable values were found in the navigation state',
  'ViewPropTypes will be removed',
]);

const AppContent: React.FC = () => {
  useEffect(() => {
    // Initialize app
    const initializeApp = async () => {
      // Check authentication status
      store.dispatch(checkAuth());
      
      // Check biometric availability
      store.dispatch(checkBiometric());
    };

    initializeApp();

    // Cleanup on unmount
    return () => {
      wsService.disconnect();
    };
  }, []);

  // Connect WebSocket when authenticated
  useEffect(() => {
    const state = store.getState();
    if (state.auth.isAuthenticated) {
      const token = state.auth.user?.id; // In real app, get actual token
      if (token) {
        wsService.connect(token);
      }
    }
  }, []);

  return (
    <>
      <StatusBar barStyle="dark-content" backgroundColor="#fff" />
      <AppNavigator />
    </>
  );
};

const App: React.FC = () => {
  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaProvider>
        <Provider store={store}>
          <PersistGate loading={null} persistor={persistor}>
            <AppContent />
          </PersistGate>
        </Provider>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
};

export default App;
