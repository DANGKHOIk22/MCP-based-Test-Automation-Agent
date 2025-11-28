import React from 'react';
import Typewriter from 'typewriter-effect';

interface ChatTypingProps {
  content: string;
  onTypingComplete?: () => void; // Optional callback when typing is done
}

const ChatTyping: React.FC<ChatTypingProps> = ({ content, onTypingComplete }) => {
  return (
    <Typewriter
      onInit={(typewriter) => {
        typewriter
          .typeString(content)
          .callFunction(() => {
            // Hide cursor and call callback when typing is complete
            typewriter.changeDeleteSpeed(1).deleteAll(1);
            if (onTypingComplete) {
              onTypingComplete();
            }
          })
          .start();
      }}
      options={{
        delay: 10,
        cursor: '|', // Show cursor while typing
      }}
    />
  );
};

export default ChatTyping;