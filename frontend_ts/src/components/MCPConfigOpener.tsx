import React from 'react';
import { Tooltip, IconButton } from '@mui/material';
import SettingsSuggestRoundedIcon from '@mui/icons-material/SettingsSuggestRounded';

// @ts-ignore
const electronAPI = window.electronAPI;

const MCPConfigOpener: React.FC = () => {
  const handleClick = () => {
    if (electronAPI?.openMCPConfigFolder) {
      electronAPI.openMCPConfigFolder();
    } else {
      console.error('openMCPConfigFolder not available');
    }
  };

  return (
    <Tooltip title="Open MCP Config Folder">
      <IconButton onClick={handleClick}>
        <SettingsSuggestRoundedIcon />
      </IconButton>
    </Tooltip>
  );
};

export default MCPConfigOpener;
