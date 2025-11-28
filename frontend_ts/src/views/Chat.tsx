import React from 'react';
import ChatWindow from '../components/ChatWindow';
import type { Message } from '../types';

// Define interface for Chat props
interface ChatProps {
  messages: Message[];
  setMessages: React.Dispatch<React.SetStateAction<Message[]>>;
  threadId: string;
}

const Chat: React.FC<ChatProps> = ({ messages, setMessages, threadId }) => {
  return (
    <ChatWindow
      messages={messages}
      setMessages={setMessages}
      threadId={threadId}
    />
  );
};

export default Chat;
