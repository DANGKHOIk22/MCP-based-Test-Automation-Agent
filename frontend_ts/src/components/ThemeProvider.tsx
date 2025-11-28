import React from 'react';
import { ThemeProvider as MuiThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
// import { ThemeProvider , useThemeContext } from '../context/ThemeContext';
import { useThemeContext, ThemeProvider } from '../context/ThemeContext';
import type { ReactNode } from 'react';

interface Props {
  children: ReactNode;
}

const ThemeProviderWrapper: React.FC<Props> = ({ children }) => {
  return (
    <ThemeProvider>
      <ThemeProviderContent>{children}</ThemeProviderContent>
    </ThemeProvider>
  );
};

const ThemeProviderContent: React.FC<Props> = ({ children }) => {
  const { mode } = useThemeContext();

  const theme = createTheme({
    palette: {
      mode,
      ...(mode === 'light'
        ? {
            primary: { main: '#1976d2' },
            background: {
              default: '#E6F0FA',
              paper: '#ffffff',
            },
            text: {
              primary: '#000000',
              secondary: '#666666',
            },
          }
        : {
            primary: { main: '#90caf9' },
            background: {
              default: '#000000',
              paper: '#1e1e1e',
            },
            text: {
              primary: '#ffffff',
              secondary: '#bbbbbb',
            },
          }),
    },
  });

  return (
    <MuiThemeProvider theme={theme}>
      <CssBaseline />
      {children}
    </MuiThemeProvider>
  );
};

export default ThemeProviderWrapper;
