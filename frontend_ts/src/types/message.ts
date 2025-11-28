// Define interface for message
export interface Message {
  id: string;
  chat_id: string;
  text: string;
  sender: 'user' | 'bot';
  model?: string;
  codegen?: Array<{ content: string; fileName: string }>;
  codegen_headless?: Array<{ content: string; fileName: string }>;
  code: {
    fileName: string;
    content: string;
  } | null,
  generative_ui?: unknown;
  tool_calls?: unknown;
  created_at?: string;
  is_final?: boolean;
  type?: string;
  message_id?: string;
  fileName?: string;
  fileType?: string;
  fileContent?: string;
}

export interface ChatHistoryItem {
  _id: string;
  title: string;
  messages: Message[];
  created_at: string;
}