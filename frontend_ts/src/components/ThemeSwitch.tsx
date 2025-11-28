import React from 'react';
import { Box, FormControlLabel, Switch, Tooltip } from '@mui/material';
import { useThemeContext } from '../context/ThemeContext';
import type { MouseEvent } from 'react';

interface ThemeSwitchProps {
  title?: string;
}

const ThemeSwitch: React.FC<ThemeSwitchProps> = ({ title }) => {
  const { mode, toggleDarkMode } = useThemeContext();

  const handleSwitchChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    event.stopPropagation();
    toggleDarkMode();
  };

  const handleBoxClick = (event: MouseEvent<HTMLDivElement>) => {
    event.stopPropagation();
  };

  return (
    <Tooltip title={title} placement="right-end">
      <Box
        onClick={handleBoxClick}
        sx={{
          width: '100%',
          display: 'flex',
          justifyContent: 'center',
          padding: '12px 8px 6px 8px',
        }}
      >
        <FormControlLabel
          control={
            <Switch
              checked={mode === 'dark'}
              onChange={handleSwitchChange}
              size="small"
              sx={{ transform: 'scale(1)' }}
            />
          }
          label=""
          sx={{
            m: 0,
            color: 'text.primary',
          }}
        />
      </Box>
    </Tooltip>
  );
};

export default ThemeSwitch;
