import React, { createContext, useContext, useState } from 'react';
import type { ReactNode } from 'react';

// Define the type for the theme mode
type ThemeMode = 'light' | 'dark';

// Define the interface for the context value
interface ThemeContextType {
  mode: ThemeMode;
  toggleDarkMode: () => void;
}

// Create the ThemeContext with a default value of undefined
const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

// Custom hook to use the ThemeContext
export const useThemeContext = (): ThemeContextType => {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error('useThemeContext must be used within a ThemeProvider');
  }
  return context;
};

// Define the props interface for ThemeProvider
interface ThemeProviderProps {
  children: ReactNode;
}

// ThemeProvider component
export const ThemeProvider: React.FC<ThemeProviderProps> = ({ children }) => {
  const [mode, setMode] = useState<ThemeMode>('light');

  const toggleDarkMode = () => {
    setMode((prevMode) => (prevMode === 'light' ? 'dark' : 'light'));
  };

  return (
    <ThemeContext.Provider value={{ mode, toggleDarkMode }}>
      {children}
    </ThemeContext.Provider>
  );
};