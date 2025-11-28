import React from 'react';
import { Box, Divider, useTheme } from '@mui/material';
import SideBar from '../components/SideBar';
import NewChat from '../components/NewChat';
import Logo from '../components/Logo';
import ThemeSwitch from '../components/ThemeSwitch';
import MCPConfigOpener from '../components/MCPConfigOpener';
import AuthDialog from '../components/AuthDialog';
import type { Message, ChatHistoryItem } from '../types';

// Define interface for DrawerBar props
interface DrawerBarProps {
  handleNewChat: () => void;
  chatHistory?: ChatHistoryItem[];
  setChatHistory: React.Dispatch<React.SetStateAction<ChatHistoryItem[]>>;
  setMessages: React.Dispatch<React.SetStateAction<Message[]>>;
  loadChat?: (chatId: string | number) => void;
}

const DrawerBar: React.FC<DrawerBarProps> = ({ handleNewChat, chatHistory = [], setChatHistory, setMessages, loadChat }) => {
  const theme = useTheme();
  
  return (
    <Box
      sx={{
        background:
          theme.palette.mode === 'dark'
            ? 'linear-gradient(to bottom, #1c2526, #2e7d7b)'
            : 'linear-gradient(to bottom, #e0f7fa, #80deea)',
        padding: '8px 4px 4px 4px',
        textAlign: 'center',
        width: '50px',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'space-between', // quan trọng!
        overflow: 'hidden',
        height: '100vh', // đảm bảo full chiều cao màn hình
      }}
    >
      {/* Nội dung phía trên */}
      <Box display="flex" flexDirection="column" alignItems="center">
        <Logo />
        <ThemeSwitch title={theme.palette.mode === 'dark' ? 'Switch to Light' : 'Switch to Dark'} />
        <Divider />
        <SideBar onNewChat={handleNewChat} chatHistory={chatHistory} setMessages={setMessages} setChatHistory={setChatHistory} loadChat={loadChat} />
        <NewChat onNewChat={handleNewChat} />
        <MCPConfigOpener />
      </Box>

      {/* Nút Auth ở cuối */}
      <Box mb={1}>
        <AuthDialog />
      </Box>
    </Box>

  );
};

export default DrawerBar;