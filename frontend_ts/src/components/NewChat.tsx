import React from 'react';
import { IconButton, Tooltip } from '@mui/material';
import AddToQueueRoundedIcon from '@mui/icons-material/AddToQueueRounded';
import { useTheme } from '@mui/material/styles';

interface NewChatProps {
  onNewChat: () => void;
}

const NewChat: React.FC<NewChatProps> = ({ onNewChat }) => {
  const theme = useTheme();

  const handleNewChat = async () => {
    onNewChat?.();
  };

  return (
    <Tooltip title="New Chat" placement="right-end">
      <IconButton
        onClick={handleNewChat}
        sx={{
          color: theme.palette.mode === 'light' ? 'default' : '#fff',
          transition: 'background-color 0.3s ease',
        }}
      >
        <AddToQueueRoundedIcon />
      </IconButton>
    </Tooltip>
  );
};

export default NewChat;
