import { useEffect } from 'react';
import { useAuth } from '../context/AuthContext';

const useInitCurrentChat = () => {
  const { user, setCurrentChatId } = useAuth();

  useEffect(() => {
    const initChat = async () => {
      if (!user) return;

      try {
        // 1. Gọi API tạo chat mới
        await fetch('http://localhost:8000/chat/create', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: user.id, title: 'New chat' }),
        });

        // 2. Gọi API lấy danh sách chat
        const res = await fetch(`http://localhost:8000/chat/get_chat_user/${user.id}`);
        const chatList = await res.json();

        if (Array.isArray(chatList) && chatList.length > 0) {
          const latestChat = chatList[chatList.length - 1];
          setCurrentChatId(latestChat._id);
        }
      } catch (err) {
        console.error('Lỗi khi tạo và lấy chat:', err);
      }
    };

    initChat();
  }, [user, setCurrentChatId]);
};

export default useInitCurrentChat;
