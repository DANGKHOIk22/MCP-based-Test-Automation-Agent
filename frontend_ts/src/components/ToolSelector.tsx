import React, { useState, useEffect } from 'react';
import {
  Box,
  IconButton,
  MenuItem,
  Typography,
  useMediaQuery,
  Menu,
} from '@mui/material';
import { useTheme } from '@mui/material/styles';
import ToggleOnIcon from '@mui/icons-material/ToggleOn';
import ToggleOffIcon from '@mui/icons-material/ToggleOff';
import TuneIcon from '@mui/icons-material/Tune';
import { useToolContext } from '../context/ToolContext';

const ToolSelector: React.FC = () => {
  const theme = useTheme();
  const isSmallScreen = useMediaQuery(theme.breakpoints.down('sm'));

  const [selectedServer, setSelectedServer] = useState<string | null>(null);
  const { toolStatus, setToolStatus } = useToolContext();

  const [mcpServers, setMcpServers] = useState<
    { name: string; tools: { name: string }[] }[]
  >([]);

  // Anchors for two menus
  const [anchorElServer, setAnchorElServer] = useState<null | HTMLElement>(null);
  const [anchorElTools, setAnchorElTools] = useState<null | HTMLElement>(null);
  const toolsAnchorRef = React.useRef<HTMLElement | null>(null);


  const isServerMenuOpen = Boolean(anchorElServer);
  const isToolsMenuOpen = Boolean(anchorElTools);

  useEffect(() => {
    let isMounted = true;

    const fetchToolMap = async () => {
      // @ts-ignore
      const electronAPI = window.electronAPI;
      if (electronAPI && electronAPI.getToolMapServer) {
        const map: Record<string, { tools: { name: string }[] }> =
          await electronAPI.getToolMapServer();
        if (!map || typeof map !== 'object') return;

        if (isMounted) {
          const serverList = Object.entries(map).map(([name, value]) => ({
            name,
            tools: value.tools || [],
          }));

          setMcpServers(serverList);

          const updatedStatus = { ...toolStatus };
          serverList.forEach((server) => {
            if (!updatedStatus[server.name]) {
              updatedStatus[server.name] = {};
            }
            server.tools.forEach((tool) => {
              if (!(tool.name in updatedStatus[server.name])) {
                updatedStatus[server.name][tool.name] = true;
              }
            });
          });

          setToolStatus(updatedStatus);
        }
      }
    };

    fetchToolMap();

    return () => {
      isMounted = false;
    };
  }, []);

  const handleToggleTool = (serverName: string, toolName: string) => {
    const updated = { ...toolStatus };
    updated[serverName][toolName] = !toolStatus[serverName][toolName];
    setToolStatus(updated);
  };

  const handleToggleServer = (serverName: string) => {
    const server = mcpServers.find((s) => s.name === serverName);
    if (!server) return;

    const currentStatus = toolStatus[serverName] || {};
    const shouldEnable = server.tools.some((t) => !currentStatus[t.name]);

    const updated = { ...toolStatus };
    updated[serverName] = { ...currentStatus };
    server.tools.forEach((t) => {
      updated[serverName][t.name] = shouldEnable;
    });

    setToolStatus(updated);
  };

  const selectedTools =
    mcpServers.find((server) => server.name === selectedServer)?.tools ?? [];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
      {/* Button to open server menu */}
      <Box
        ref={toolsAnchorRef}
        onClick={(e) => setAnchorElServer(e.currentTarget)}
        sx={{
          cursor: 'pointer',
          display: 'inline-flex',
          alignItems: 'center',
          padding: '4px 8px',
          borderRadius: 2,
          // backgroundColor: 'action.hover',
          width: 'fit-content',
          '&:hover': {
            backgroundColor: 'action.selected',
          },
        }}
      >
        <TuneIcon fontSize="small" sx={{ mr: 1 }} />
        <Typography fontSize="0.9rem">{isSmallScreen ? '' : 'Tools'}</Typography>
      </Box>

      {/* Menu 1: Select Server */}
      <Menu
        anchorEl={anchorElServer}
        open={isServerMenuOpen}
        onClose={() => setAnchorElServer(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'left' }}
        transformOrigin={{ vertical: 'top', horizontal: 'left' }}
      >
        {mcpServers.map((server) => {
          const anyEnabled =
            toolStatus[server.name] &&
            server.tools.some((tool) => toolStatus[server.name][tool.name]);
          return (
            <MenuItem
              key={server.name}
              onClick={() => {
                setSelectedServer(server.name);
                setAnchorElServer(null);

                // Delay để đảm bảo render ổn định
                setTimeout(() => {
                  if (toolsAnchorRef.current) {
                    setAnchorElTools(toolsAnchorRef.current);
                  }
                }, 0);
              }}
            >
              <Box sx={{ display: 'flex', alignItems: 'center', width: '100%' }}>
                <Typography sx={{ flexGrow: 1 }}>{server.name}</Typography>
                <IconButton
                  size="small"
                  onClick={(e) => {
                    e.stopPropagation();
                    handleToggleServer(server.name);
                  }}
                >
                  {anyEnabled ? <ToggleOnIcon /> : <ToggleOffIcon />}
                </IconButton>
              </Box>
            </MenuItem>
          );
        })}
      </Menu>

      {/* Menu 2: Tools in Selected Server */}
      <Menu
        anchorEl={anchorElTools}
        open={isToolsMenuOpen}
        onClose={() => {
          setAnchorElTools(null);
          setSelectedServer(null);
        }}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'left' }}
        transformOrigin={{ vertical: 'top', horizontal: 'left' }}
      >
        {selectedTools.length > 0 ? (
          selectedTools.map((tool) => (
            <MenuItem
              key={tool.name}
              sx={{
                opacity: toolStatus[selectedServer!]?.[tool.name] ? 1 : 0.5,
              }}
              onClick={(e) => {
                e.stopPropagation();
                handleToggleTool(selectedServer!, tool.name);
              }}
            >
              <IconButton size="small" sx={{ mr: 1 }}>
                {toolStatus[selectedServer!]?.[tool.name] ? (
                  <ToggleOnIcon />
                ) : (
                  <ToggleOffIcon />
                )}
              </IconButton>
              {tool.name}
            </MenuItem>
          ))
        ) : (
          <MenuItem disabled>No tools</MenuItem>
        )}
      </Menu>
    </Box>
  );
};

export default ToolSelector;
