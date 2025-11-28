import * as React from 'react';
import { Box, Drawer, Button, Divider, Typography, IconButton, List, ListItemButton, ListItem, Tooltip, useTheme } from '@mui/material';
import DensityMediumSharpIcon from '@mui/icons-material/DensityMediumSharp';
import AddToQueueRoundedIcon from '@mui/icons-material/AddToQueueRounded';
import ChatHistory from './ChatHistory';
import Logo from './Logo';
import ThemeSwitch from './ThemeSwitch';
import { useAuth } from '../context/AuthContext';
import type { Message, ChatHistoryItem } from '../types';

// Define interface for SideBar props
interface SideBarProps {
  onNewChat?: () => void;
  chatHistory?: ChatHistoryItem[];
  setChatHistory: React.Dispatch<React.SetStateAction<ChatHistoryItem[]>>;
  setMessages: React.Dispatch<React.SetStateAction<Message[]>>;
  loadChat?: (chatId: string | number) => void;
}

const SideBar: React.FC<SideBarProps> = ({ onNewChat, chatHistory = [], setChatHistory, setMessages, loadChat }) => {
  const [open, setOpen] = React.useState<boolean>(false);
  const theme = useTheme();
  const mode = theme.palette.mode;
  const { setCurrentChatId} = useAuth();

  const toggleDrawer = (newOpen: boolean) => () => {
    setOpen(newOpen);
  };

  const handleNewChat = () => {
    if (onNewChat) {
      onNewChat();
    }
    toggleDrawer(false)();
  };

  const handleChatSelect = (chatId: string) => {
    if (loadChat) {
      loadChat(chatId);
    }
    setCurrentChatId(chatId);
    // console.log("current chat id from sidebar", currentChatId);
    setOpen(false);
  };

  const DrawerList = (
    <Box
      sx={{
        width: 250,
        height: '100%',
        overflowY: 'auto',
        background: theme.palette.mode === 'dark'
          ? 'linear-gradient(to bottom, #1c2526, #2e7d7b)'
          : 'linear-gradient(to bottom, #e0f7fa, #80deea)',
        '&::-webkit-scrollbar': {
          width: '6px',
        },
        '&::-webkit-scrollbar-track': {
          background: theme.palette.mode === 'dark' ? '#1c2526' : '#e0f7fa',
          borderRadius: '4px',
        },
        '&::-webkit-scrollbar-thumb': {
          backgroundColor: theme.palette.mode === 'dark' ? '#4a7e7c' : '#4dd0e1',
          borderRadius: '4px',
          '&:hover': {
            backgroundColor: theme.palette.mode === 'dark' ? '#5a8e8c' : '#26c6da',
          },
        },
      }}
      role="presentation"
      onClick={toggleDrawer(false)}
    >
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          pt: 2,
          pb: 1,
          gap: 1.5,
        }}
      >
        <Box sx={{ width: 32, height: 32 }}>
          <Logo />
        </Box>
        <Typography
          variant="h6"
          sx={{
            fontWeight: 'bold',
            color: theme.palette.mode === 'dark' ? '#a66bff' : '#160b8c',
            fontSize: '1.1rem',
          }}
        >
          Chatbot Hwi.n
        </Typography>
      </Box>
      <Divider />
      <List>
        <ListItem disablePadding>
          <ListItemButton onClick={handleNewChat}>
            <Button
              startIcon={<AddToQueueRoundedIcon />}
              color="primary"
              sx={{ fontWeight: 500 }}
            >
              <Typography
                variant="h6"
                sx={{
                  fontWeight: 'bold',
                  fontSize: '0.9rem',
                  color: theme.palette.mode === 'dark' ? '#ffffff' : '#000000',
                }}
              >
                New Chat
              </Typography>
            </Button>
          </ListItemButton>
        </ListItem>

        <ChatHistory chatHistory={chatHistory} setChatHistory={setChatHistory} setMessages={setMessages} onChatSelect={handleChatSelect} />
      </List>
      <Box
        sx={{
          position: 'absolute',
          bottom: 10,
          right: 10,
          p: 1,
        }}
      >
        <ThemeSwitch title={mode === 'dark' ? 'Switch to Light' : 'Switch to Dark'} />
      </Box>
    </Box>
  );

  return (
    <div>
      <Tooltip title="Menu" placement="right-end">
        <IconButton onClick={toggleDrawer(true)}>
          <DensityMediumSharpIcon />
        </IconButton>
      </Tooltip>

      <Drawer open={open} onClose={toggleDrawer(false)}>
        {DrawerList}
      </Drawer>
    </div>
  );
};

export default SideBar;