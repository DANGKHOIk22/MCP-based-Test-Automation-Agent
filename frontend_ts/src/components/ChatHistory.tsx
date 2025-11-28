import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  Divider,
  List,
  ListItem,
  ListItemButton,
  Typography,
  useTheme,
  IconButton,
  Menu,
  MenuItem,
} from '@mui/material';
import MoreVertIcon from '@mui/icons-material/MoreVert';
import DeleteForeverOutlinedIcon from '@mui/icons-material/DeleteForeverOutlined';
import DriveFileRenameOutlineOutlinedIcon from '@mui/icons-material/DriveFileRenameOutlineOutlined';
import { useAuth } from '../context/AuthContext';
import type { Message, ChatHistoryItem } from '../types';

// Định nghĩa interface cho props của ChatHistory
interface ChatHistoryProps {
  chatHistory: ChatHistoryItem[];
  setChatHistory: React.Dispatch<React.SetStateAction<ChatHistoryItem[]>>;
  setMessages: React.Dispatch<React.SetStateAction<Message[]>>;
  onChatSelect: (chatId: string) => void;
}

const ChatHistory: React.FC<ChatHistoryProps> = ({
  chatHistory,
  setChatHistory,
  setMessages,
  onChatSelect,
}) => {
  const theme = useTheme();
  const { user, setCurrentChatId } = useAuth();
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [menuChatId, setMenuChatId] = useState<string>("");
  const menuChatIdRef = useRef<string>("")
  const [editingChatId, setEditingChatId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState<string>("");

  // Log chatHistory để kiểm tra trạng thái khi render
  useEffect(() => {
    // console.log("Current chatHistory:", chatHistory);
  }, [chatHistory]);

  // Xử lý khi click vào một chat trong lịch sử
  const handleClick = (chatId: string) => {
    console.log("Selected chatId:", chatId);
    onChatSelect(chatId);
    setCurrentChatId(chatId);
    setMenuChatId(chatId);
  };

  // Mở menu tùy chọn cho chat
  const handleMenuOpen = (event: React.MouseEvent<HTMLElement>, chatId: string) => {
    // console.log("Opening menu for chatId:", chatId);
    event.stopPropagation();
    setMenuChatId(chatId);
    menuChatIdRef.current = chatId;
    setAnchorEl(event.currentTarget);
  };

  // Đóng menu tùy chọn
  const handleMenuClose = () => {
    setAnchorEl(null);
    // setMenuChatId("");
  };

  // Xử lý xóa chat
  const handleDeleteChat = async () => {
    const targetId = menuChatIdRef.current;
    if (!targetId) {
      console.error("No menuChatId set for deletion");
      return;
    }
    handleMenuClose();
    // Xác nhận xóa chat
    const confirmDelete = window.confirm('Are you sure you want to delete this chat?');
    if (!confirmDelete) return;

    try {
      if (!user?.id) throw new Error('User not authenticated');

      // Log chatId đang được xóa
      console.log("Attempting to delete chatId:", targetId);

      // 1. Gửi yêu cầu xóa chat tới backend
      const res = await fetch(`http://localhost:8000/chat/delete/${targetId}`, {
        method: 'DELETE',
      });

      if (!res.ok) {
        const err = await res.json();
        console.error('Delete failed:', err);
        alert(err.detail || 'Delete failed');
        return;
      }

      // 2. Lấy danh sách chat mới từ API
      const chatRes = await fetch(`http://localhost:8000/chat/get_chat_user/${user.id}`);
      if (!chatRes.ok) {
        throw new Error('Failed to fetch updated chat list');
      }
      const chatData = await chatRes.json();
      // console.log("chat data in chat history", chatData);

      // 3. Sắp xếp chat theo created_at (mới nhất trước)
      const sortedChatData = chatData.sort((a: any, b: any) => {
        const timeA = new Date(a.created_at || 0).getTime();
        const timeB = new Date(b.created_at || 0).getTime();
        return timeB - timeA;
      });

      // 4. Cập nhật chatHistory với dữ liệu mới
      setChatHistory(sortedChatData);

      // 5. Xóa messages hiện tại và reset currentChatId
      setMessages([]);
      setCurrentChatId("");

      // 6. ĐÓNG MENU + clear id sau khi xóa xong
      handleMenuClose();
      setMenuChatId("");
      menuChatIdRef.current = "";
      
    } catch (err) {
      console.error('Error deleting chat:', err);
      alert('Error deleting chat');
    }
  };

  const handleStartRename = (event: React.MouseEvent<HTMLElement>, chatId: string, currentTitle: string) => {
    event.stopPropagation();
    setEditingChatId(chatId);
    setEditingTitle(currentTitle);
    handleMenuClose();
  };

  const handleRenameSubmit = async () => {
    if (!editingChatId || !editingTitle.trim()) {
      setEditingChatId(null);
      return;
    }

    try {
      const res = await fetch(`http://localhost:8000/chat/rename/${editingChatId}`, {
        method: "PUT", // hoặc PATCH nếu backend yêu cầu
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ new_title: editingTitle.trim() }),
      });

      if (!res.ok) {
        const err = await res.json();
        alert(err.detail || "Rename failed");
        return;
      }

      // Cập nhật trực tiếp state chatHistory
      setChatHistory(prev =>
        prev.map(chat =>
          chat._id === editingChatId ? { ...chat, title: editingTitle.trim() } : chat
        )
      );

      setEditingChatId(null);
    } catch (err) {
      console.error("Error renaming chat:", err);
      alert("Error renaming chat");
    }
  };

  return (
    <Box>
      <Divider sx={{ my: 1 }} />
      <Typography
        sx={{
          padding: '8px 16px 0px 0px',
          fontSize: '0.75rem',
          fontWeight: 500,
          color: 'text.secondary',
          pl: 2,
        }}
      >
        Recent
      </Typography>
      <List>
        {chatHistory.length > 0 ? (
          // Hiển thị danh sách chat từ chatHistory
          chatHistory.map((chat) => (
            <ListItem
              key={chat._id}
              disablePadding
              sx={{
                '&:hover .more-icon': { visibility: 'visible' },
              }}
            >
              <ListItemButton
                onClick={() => handleClick(chat._id)}
                sx={{ '&:hover': { backgroundColor: '#e0f7fa' }, pr: 4 }}
              >
                {editingChatId === chat._id ? (
                <input
                  value={editingTitle}
                  onChange={(e) => setEditingTitle(e.target.value)}
                  onBlur={handleRenameSubmit}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") handleRenameSubmit();
                    if (e.key === "Escape") setEditingChatId(null);
                  }}
                  autoFocus
                  style={{
                    width: "100%",
                    fontSize: "0.9em",
                    padding: "2px 4px",
                    borderRadius: "4px",
                    border: "1px solid #ccc",
                    outline: "none",
                  }}
                />
              ) : (
                <Typography
                  sx={{
                    color: theme.palette.mode === 'dark' ? '#ffffff' : '#110524',
                    fontWeight: 500,
                    fontSize: '0.9em',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                    width: '100%',
                  }}
                >
                  {chat.title || `Chat ${chat._id}`}
                </Typography>
              )}

                <IconButton
                  className="more-icon"
                  size="small"
                  sx={{
                    visibility: 'hidden',
                    position: 'absolute',
                    right: 4,
                    top: '50%',
                    transform: 'translateY(-50%)',
                  }}
                  onClick={(e) => handleMenuOpen(e, chat._id)}
                >
                  <MoreVertIcon fontSize="small" />
                </IconButton>
              </ListItemButton>
            </ListItem>
          ))
        ) : (
          <Typography
            sx={{
              textAlign: 'center',
              p: 1,
              fontStyle: 'italic',
            }}
          >
            No chat history
          </Typography>
        )}
      </List>

      <Menu anchorEl={anchorEl} open={Boolean(anchorEl)} onClose={handleMenuClose}>
        <MenuItem onClick={(e) => handleStartRename(e, menuChatId, chatHistory.find(c => c._id === menuChatId)?.title || "")}>
          <DriveFileRenameOutlineOutlinedIcon sx={{ mr: 1 }} fontSize="small" />
          Rename
        </MenuItem>
        <MenuItem onClick={handleDeleteChat}>
          <DeleteForeverOutlinedIcon sx={{ mr: 1 }} fontSize="small" />
          Delete
        </MenuItem>
      </Menu>
    </Box>
  );
};

export default ChatHistory;