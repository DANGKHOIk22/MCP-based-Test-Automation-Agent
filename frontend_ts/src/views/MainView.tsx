import { useState, useEffect } from 'react';
import { Box, useMediaQuery, useTheme } from '@mui/material';
import { v4 as uuidv4 } from 'uuid';
import Chat from './Chat';
import DrawerBar from './DrawerBar';
import SideBar from '../components/SideBar';
import { useAuth } from '../context/AuthContext';
import type { Message, ChatHistoryItem } from '../types';

const MainView = () => {
  const { user, currentChatId , fetchAndUpdateLatestChatId } = useAuth();
  const [messages, setMessages] = useState<Message[]>([]);
  const [chatHistory, setChatHistory] = useState<ChatHistoryItem[]>([]);
  const [threadId, setThreadId] = useState<string>('');
  const [reloadTrigger, setReloadTrigger] = useState<number>(Date.now());
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'));

  useEffect(() => {
    setThreadId(uuidv4());
  }, []);
  useEffect(() => {
    const handleLoad = () => {
      setReloadTrigger(Date.now());
    };

    window.addEventListener('load', handleLoad);

    return () => {
      window.removeEventListener('load', handleLoad);
    };
  }, []);

  // Gọi API để lấy lịch sử chat
  useEffect(() => {
    const fetchChatHistory = async () => {
      // console.log(">>>user", user);
      if (!user?.id) return;
  
      try {
        const chatRes = await fetch(`http://localhost:8000/chat/get_chat_user/${user.id}`);
        const chatData = await chatRes.json();
  
        const msgRes = await fetch(`http://localhost:8000/message/by_user/${user.id}`);
        const msgData = await msgRes.json();
  
        const chatMap: Record<string, ChatHistoryItem & { created_at?: string }> = {};
  
        chatData.forEach((chat: any) => {
          chatMap[chat._id] = {
            _id: chat._id,
            title: chat.title,
            messages: [],
            created_at: chat.created_at || null, // optional fallback
          };
        });
  
        msgData.forEach((msg: any) => {
          const message: Message = {
            id: msg._id,
            text: msg.text,
            sender: msg.sender,
            model: msg.model,
            codegen: msg.codegen ?? [],
            code: msg.code,
            chat_id: msg.chat_id,
            generative_ui: msg.generative_ui,
            tool_calls: msg.tool_calls,
            created_at: msg.created_at || null,
            is_final: msg.is_final,
          };
  
          if (chatMap[message.chat_id]) {
            chatMap[message.chat_id].messages.push(message);
          }
        });
  
        // Sắp xếp message theo created_at tăng dần
        Object.values(chatMap).forEach((chat) => {
          chat.messages.sort((a, b) => {
            const timeA = new Date(a.created_at || 0).getTime();
            const timeB = new Date(b.created_at || 0).getTime();
            return timeA - timeB;
          });
  
        });
  
        // 👉 Sắp xếp chat theo created_at giảm dần
        const sortedChats = Object.values(chatMap).sort((a, b) => {
          const timeA = new Date(a.created_at || 0).getTime();
          const timeB = new Date(b.created_at || 0).getTime();
          return timeB - timeA;
        });
  
        setChatHistory(sortedChats);
      } catch (err) {
        console.error("Lỗi khi fetch lịch sử chat:", err);
      }
    };

    fetchChatHistory();
    if (currentChatId) {
      loadChat(currentChatId);
    }
  }, [user, currentChatId]);
  
  // Tạo một chat mới mỗi khi app được load 
  useEffect(() => {
    const createNewChatOnLoad = async () => {
      if (!user?.id) return; // Kiểm tra xem người dùng có đăng nhập không
      try {
        const createRes = await fetch(`http://localhost:8000/chat/create`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            user_id: user.id,
            title: 'New Chat on Load',
          }),
        });

        if (!createRes.ok) throw new Error('Không thể tạo chat mới');

        const newChat = await createRes.json();
        if (newChat.id) {
          setMessages([]);
          setThreadId(uuidv4()); 
          fetchAndUpdateLatestChatId();
          setChatHistory((prev) => [
            {
              _id: newChat._id,
              title: newChat.title || 'New Chat on Load',
              messages: [],
              created_at: newChat.created_at || new Date().toISOString(),
            },
            ...prev,
          ]);
        } else {
          console.error('Không nhận được ID chat mới');
        }
      } catch (err) {
        console.error('Lỗi khi tạo chat mới lúc tải ứng dụng:', err);
      }
    };

    createNewChatOnLoad();
  }, [reloadTrigger]);

  const loadChat = async (chatId: number | string) => {
    try {
      const res = await fetch(`http://localhost:8000/message/by_chat/${chatId}`);
      if (!res.ok) {
        throw new Error('Failed to fetch messages for chat');
      }
  
      const data = await res.json();
  
      // Optional: Sort messages by created_at tăng dần
      const sortedMessages = data.sort((a: any, b: any) => {
        const timeA = new Date(a.created_at || 0).getTime();
        const timeB = new Date(b.created_at || 0).getTime();
        return timeA - timeB;
      });
  
      setMessages(sortedMessages);
      // console.log("message in loadchat", sortedMessages);
    } catch (err) {
      console.error('❌ Lỗi khi load chat:', err);
    }
  };

  const handleNewChat = async () => {
    try {
      if (!user?.id) return;
  
      // 🧠 1. Gọi API tạo chat mới
      const createRes = await fetch(`http://localhost:8000/chat/create`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          user_id: user.id,
          title: 'New Chat from mainView',
        }),
      });
  
      if (!createRes.ok) throw new Error('Failed to create chat');
  
      // 🧠 2. Gọi lại API để lấy danh sách chat mới
      const chatRes = await fetch(`http://localhost:8000/chat/get_chat_user/${user.id}`);
      const chatData = await chatRes.json();
  
      // 🧠 3. Sắp xếp chat theo created_at mới nhất và cập nhật vào chatHistory
      const sortedChats = chatData.sort((a: any, b: any) => {
        const timeA = new Date(a.created_at || 0).getTime();
        const timeB = new Date(b.created_at || 0).getTime();
        return timeB - timeA;
      });

      
  
      setChatHistory(() => {
        return sortedChats.map((chat: any) => ({
          id: chat._id,
          title: chat.title,
          messages: [],
          created_at: chat.created_at || '',
        }));
      });

      fetchAndUpdateLatestChatId();
      setMessages([]);
    } catch (err) {
      console.error('Lỗi khi tạo chat mới:', err);
    }
  };



  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        height: '100vh',
        backgroundColor: 'background.default',
      }}
    >
      {!isMobile ? (
        <Box sx={{ display: 'flex', flex: 1 }}>
          <Box
            sx={{
              position: 'fixed',
              top: 0,
              left: 0,
              height: '100vh',
              width: '50px',
              zIndex: 1000,
              overflowY: 'auto',
            }}
          >
            <DrawerBar handleNewChat={handleNewChat} chatHistory={chatHistory} setChatHistory={setChatHistory} setMessages={setMessages} loadChat={loadChat} />
          </Box>
          <Box sx={{ flex: 1, marginLeft: '50px' }}>
            <Chat
              messages={messages}
              setMessages={setMessages}
              threadId={threadId}
            />
          </Box>
        </Box>
      ) : (
        <>
          <Box
            sx={{
              backgroundColor: '#e6f0fa',
              zIndex: 10,
              borderBottom: 'none',
              boxShadow: 'none',
            }}
          >
            <SideBar onNewChat={handleNewChat} chatHistory={chatHistory} setChatHistory={setChatHistory} setMessages={setMessages} loadChat={loadChat} />
          </Box>
          <Box sx={{ flex: 1, overflow: 'auto' }}>
            <Chat
              messages={messages}
              setMessages={setMessages}
              threadId={threadId}
            />
          </Box>
        </>
      )}
    </Box>
  );
};

export default MainView;
