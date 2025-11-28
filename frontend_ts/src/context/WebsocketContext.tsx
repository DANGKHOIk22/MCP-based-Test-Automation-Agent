import React, { createContext, useContext, useEffect, useRef } from 'react';
import type { Message } from '../types';

type Callback = (data: any) => void;

interface WebSocketContextType {
  sendMessage: (msg: Message, onResponse: Callback) => void;
  sendToolResult: (toolResult: any, tool_call_id: string) => void;
  socketReady: boolean;
}

const WebSocketContext = createContext<WebSocketContextType>({
  sendMessage: () => {},
  sendToolResult: () => {},
  socketReady: false,
});

export const WebSocketProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const socketRef = useRef<WebSocket | null>(null);
  const listenersRef = useRef<Map<string, Callback[]>>(new Map());
  const readyRef = useRef(false);

  useEffect(() => {
    socketRef.current = new WebSocket('ws://localhost:8000/ws/invoke');
  
    socketRef.current.onopen = async () => {
      console.log('[WebSocket] Connected');
      readyRef.current = true;
  
      // Gửi toolMap lên server sau khi WebSocket kết nối
      try {
        const toolMap = await (window as any).electronAPI.getToolMapServer();
        // console.log('[WebSocket] toolMap:', toolMap);
  
        const res = await fetch("http://localhost:8000/toolmap/upload", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(toolMap),
        });
        if (!res) console.log("Error in upload tool");
      } catch (err) {
        console.error("[WebSocket] Lỗi gửi toolMap:", err);
      }
    };
  
    socketRef.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        const id = data.message_id;
    
        if (!id) {
          console.warn('[WebSocket] Response missing ID:', data);
          return;
        }
    
        const callbacks = listenersRef.current.get(id);
        if (callbacks && callbacks.length > 0) {
          callbacks.forEach((cb) => cb(data));
    
          // Nếu bạn chỉ muốn callback 1 lần, thì bỏ comment dưới
          // listenersRef.current.delete(id);
        }
      } catch (err) {
        console.error('[WebSocket] Invalid JSON or error:', err);
      }
    };
    
  
    socketRef.current.onclose = () => {
      console.warn('[WebSocket] Closed');
      readyRef.current = false;
    };
  
    socketRef.current.onerror = (err) => {
      console.error('[WebSocket] Error:', err);
      readyRef.current = false;
    };
  
    return () => {
      socketRef.current?.close();
    };
  }, []);
  
  const sendMessage = (msg: Message, onResponse: Callback) => {
    if (socketRef.current?.readyState === WebSocket.OPEN) {
      // const messageId = crypto.randomUUID();
      // const payload = {
      //   type: 'user_prompt',
      //   message_id: messageId,
      //   text: msg,
      // };
      // socketRef.current.send(JSON.stringify(payload));
      socketRef.current.send(JSON.stringify(msg));
  
      // Tạm thời đợi backend phản hồi lại message_id với tool_call_id
      if (msg.message_id) {
        if (!listenersRef.current.has(msg.message_id)) {
          listenersRef.current.set(msg.message_id, []);
        }
        listenersRef.current.get(msg.message_id)?.push(onResponse);
      } else {
        console.warn('[WebSocket] Missing message_id in msg:', msg);
      }
    } else {
      console.warn('[WebSocket] Not ready');
      onResponse({ error: 'WebSocket not connected' });
    }
  };
  
  const sendToolResult = (toolResult: any, tool_call_id: string) => {
    if (socketRef.current?.readyState === WebSocket.OPEN) {
      const message = JSON.stringify({
        type: 'tool_result',
        payload: toolResult,
        tool_call_id: tool_call_id 
      });
      socketRef.current.send(message);
      console.log('[WebSocket] Sent tool result:', message);
    } else {
      console.warn('[WebSocket] Not ready to send tool result');
    }
  };


  const contextValue: WebSocketContextType = {
    sendMessage,
    sendToolResult,
    socketReady: readyRef.current,
  };

  return (
    <WebSocketContext.Provider value={contextValue}>
      {children}
    </WebSocketContext.Provider>
  );
};

export const useWebSocket = () => useContext(WebSocketContext);
