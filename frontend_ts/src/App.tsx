import React from 'react';
import ThemeProviderWrapper from './components/ThemeProvider';
import { ToolProvider } from './context/ToolContext';
import { WebSocketProvider } from './context/WebsocketContext';
import { AuthProvider } from './context/AuthContext';
import MainView from './views/MainView';

const App: React.FC = () => {
  return (
    <AuthProvider>
      <WebSocketProvider>
        <ThemeProviderWrapper>
          <ToolProvider>
            <MainView/>
          </ToolProvider>
        </ThemeProviderWrapper>
      </WebSocketProvider> 
    </AuthProvider>
  );
};

export default App;
