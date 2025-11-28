import React, { useState, useEffect, useRef } from 'react';
import { Box, Fade, List, ListItem, Typography, useTheme, useMediaQuery, IconButton, Tooltip } from '@mui/material';
import { motion, AnimatePresence } from 'framer-motion';
import { v4 as uuidv4 } from 'uuid';
import ChatInput from './ChatInput';
import Logo from './Logo';
import CodeBlock from './CodeBlock';
import CodeTag from './CodeTag';
import ClearRoundedIcon from '@mui/icons-material/ClearRounded';
import type { SelectChangeEvent } from '@mui/material';
import Typewriter from 'typewriter-effect';
import CodegenDialog from './CodeGenDialog';
import UploadedFileTag from './UploadedFileTag';
import { useToolContext } from '../context/ToolContext';
import FullscreenCodeViewer from './FullScreenCodeViewer';
import { useWebSocket } from '../context/WebsocketContext';
import TypingIndicator from './TypingIndicator';
import { PanelGroup, Panel, PanelResizeHandle } from 'react-resizable-panels';
import { useAuth } from '../context/AuthContext';
import type { Message } from '../types';

// Define interface for codegen block
interface CodegenBlock {
  content: string;
  fileName: string;
  config?: string;
}

// Define interface for code block
interface CodeBlock {
  content: string;
  fileName: string;
}

// Define interface for props of ChatWindow
interface ChatWindowProps {
  messages: Message[];
  setMessages: React.Dispatch<React.SetStateAction<Message[]>>;
  threadId: string;
}

// Define interface for data in handleSend
interface SendData {
  fileName?: string;
  fileType?: string;
  fileContent?: string;
  text?: string;
}

const ChatWindow: React.FC<ChatWindowProps> = ({ messages, setMessages, threadId }) => {
  const [input, setInput] = useState<string>('');
  const chatEndRef = useRef<HTMLDivElement>(null);
  const codeEndRef = useRef<HTMLDivElement>(null);
  const [selectedModel, setSelectedModel] = useState<string>("");
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'));
  const [showCodePanel, setShowCodePanel] = useState<boolean>(false);
  const [selectedMessageIndex, setSelectedMessageIndex] = useState<number | null>(null);
  const [showCodegenDialog, setShowCodegenDialog] = useState(false);
  const [codegenDialogBlock, setCodegenDialogBlock] = useState<CodegenBlock | null>(null);
  const [codegenDialogQueue, setCodegenDialogQueue] = useState<CodegenBlock[]>([]);
  const { toolStatus } = useToolContext();
  const [fullscreenCodeBlock, setFullscreenCodeBlock] = useState<CodegenBlock | null>(null);
  const { sendMessage, sendToolResult } = useWebSocket();
  const [toolID, setToolID] = useState("");
  const hasCode = messages.some((msg) => msg.sender === 'bot' && msg.code?.content?.trim());
  const { user, currentChatId, setCurrentChatId } = useAuth();
  const alwaysAcceptRef = useRef<boolean>(localStorage.getItem("alwaysAccept") === "true");
  // const [alwaysAccept, setAlwaysAccept] = useState<boolean>(alwaysAcceptRef.current);


  // Get latest chat when user changes
  useEffect(() => {
    const createAndFetchLatestChat = async () => {
      if (!user) return;
      try {
        const res = await fetch(`http://localhost:8000/chat/get_chat_user/${user.id}`);
        const data = await res.json();

        if (Array.isArray(data) && data.length > 0) {
          const latestChat = data[data.length - 1];
          setCurrentChatId(latestChat._id);
        }
      } catch (err) {
        console.error("Error when getting chat:", err);
      }
    };

    createAndFetchLatestChat();
  }, [user]);

  // Handle fullscreen code block event
  useEffect(() => {
    const handleFullscreenEvent = (e: any) => {
      const block = e.detail;
      setFullscreenCodeBlock(block);
    };

    window.addEventListener('open-fullscreen-codeblock', handleFullscreenEvent);
    return () => {
      window.removeEventListener('open-fullscreen-codeblock', handleFullscreenEvent);
    };
  }, []);

  // Reset code panel state when messages are empty
  useEffect(() => {
    if (messages.length === 0) {
      setShowCodePanel(false);
      setSelectedMessageIndex(null);
    }
  }, [messages]);

  // Select the latest message with code as default
  useEffect(() => {
    if (hasCode ) {
      for (let i = messages.length - 1; i >= 0; i--) {
        if (messages[i].sender === 'bot' && messages[i].code?.content?.trim()) {
          setSelectedMessageIndex(i);
          setShowCodePanel(true);
          break;
        }
      }
    }
  }, [messages]);


  // Scroll to bottom of chat list
  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // delay to ensure DOM rendered
  useEffect(() => {
    const timeout = setTimeout(() => {
      scrollToBottom();
    }, 100); 
    return () => clearTimeout(timeout);
  }, [messages, currentChatId])

  // Scroll to bottom when messages change
  useEffect(() => {
    scrollToBottom();
  }, [messages, currentChatId]);

  // Scroll to bottom of code panel when hasCode changes
  useEffect(() => {
    if (hasCode) {
      const timeout = setTimeout(() => {
        if (codeEndRef.current) {
          codeEndRef.current.scrollIntoView({ behavior: 'smooth' });
        }
      }, 400);
      return () => clearTimeout(timeout);
    }
  }, [hasCode, currentChatId]);

  // Show dialog for next codegen block in queue
  useEffect(() => {
    if (!showCodegenDialog && codegenDialogQueue.length > 0) {
      const nextBlock = codegenDialogQueue[0];
      setCodegenDialogBlock(nextBlock);
      setShowCodegenDialog(true);
    }
  }, [codegenDialogQueue, showCodegenDialog]);

  const botResponseCacheRef = useRef<{
    [message_id: string]: {
      text: string;
      codegen: CodegenBlock[];
      code: CodeBlock | null;
      model?: string;
    };
  }>({});

  // Handle sending user message
  const handleSend = async (data: SendData) => {
    console.log(">>> request", data);
    const prompt = input.trim();
    if (!prompt) return;

    setInput('');
    const userMsgId = uuidv4();

    const userMessage: Message = {
      type: "prompt",
      id: uuidv4(),
      message_id: userMsgId,
      chat_id: currentChatId,
      text: prompt,
      sender: 'user',
      fileName: data.fileName,
      fileType: data.fileType,
      fileContent: data.fileContent,
      is_final: false,
      code: null,
    };

    setMessages((prev) => [...prev, userMessage]);

    // 1. Gửi message user tới backend
    if (user && currentChatId) {
      try {
        await fetch("http://localhost:8000/message/send", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            chat_id: currentChatId,
            sender: "user",
            text: prompt,
            model: selectedModel || null,
            codegen: [],
            code: null,
          }),
        });
      } catch (err) {
        console.error("Gửi message đến backend thất bại:", err);
      }
    }

    const handleError = (message: string) => {
      const errorMsg: Message = {
        id: uuidv4(),
        type: "error",
        message_id: userMsgId,
        text: message,
        sender: 'bot',
        codegen: [],
        code: null,
        chat_id: currentChatId,

      };
      setMessages((prev) => [...prev, errorMsg]);
    };

    sendMessage(userMessage, async (response) => {
      if (response.error) {
        console.error('[WebSocket] Error from server:', response.error);
        handleError(`Error: ${response.error}`);
        return;
      }
      console.log(">>> response", response);

      const botMsgId = userMsgId;
      const newText = response.text || '';
      const newCodegen = response.codegen || [];
      const codegen_headless = response.codegen_headless || [];
      const newCode = response.code;

      setToolID(response.tool_call_id);

      // === 1 Cập nhật vào cache theo message_id ===
      const existing = botResponseCacheRef
      .current[botMsgId] || {
        text: '',
        codegen: [],
        code: null,
        model: response.model || selectedModel,
      };

      // const combinedText = existing.text + (existing.text ? '\n' : '') + newText;
      const combinedText = existing.text + newText;
      const combinedCodegen = [...existing.codegen, ...newCodegen];
      const combinedCode = newCode || existing.code;

      botResponseCacheRef.current[botMsgId] = {
        text: combinedText,
        codegen: combinedCodegen,
        code: combinedCode,
        model: response.model || selectedModel,
      };

      // === 2 Cập nhật UI messages state ===
      setMessages((prev) => {
        const updated = [...prev];
        const index = updated.findIndex(
          (msg) => msg.sender === 'bot' && msg.message_id === botMsgId
        );

        if (index !== -1) {
          updated[index] = {
            ...updated[index],
            text: combinedText,
            codegen: combinedCodegen,
            code: combinedCode,
            model: response.model || updated[index].model,
            is_final: response.is_final || false,
          };
        } else {
          updated.push({
            type: "response",
            id: uuidv4(),
            message_id: botMsgId,
            sender: 'bot',
            text: newText,
            codegen: newCodegen,
            code: newCode,
            model: response.model || selectedModel,
            is_final: response.is_final || false,
            chat_id: currentChatId,
          });
        }

        return updated;
      });

      // === 3 Xử lý codegen block ===
      if (alwaysAcceptRef.current) {
        for (const block of newCodegen) {
          await autoRunBlock(block, response.tool_call_id);
        }
      } else {
        for (const block of newCodegen) {
          setCodegenDialogQueue((prev) => [...prev, block]);
        }
      }

      for (const block of codegen_headless) {
        try {
          const parsed = JSON.parse(block.content);
          const electronAPI = (window as any).electronAPI;
          if (!electronAPI?.runToolViaMCP) throw new Error('Electron API not available');

          const result = await electronAPI.runToolViaMCP(parsed.tool, parsed.args, toolStatus, parsed.config);
          
          // if (parsed.tool == "start_codegen_session" || parsed.tool == "end_codegen_session") {
            // console.log('[AutoRun] Run result:', result);
            sendToolResult({ tool: parsed.tool, args: parsed.args, result }, response.tool_call_id);
          // }
          
        } catch (err) {
          console.error('[AutoRun] Error:', err);
          sendToolResult({ error: String(err) }, response.tool_call_id);
        }
      }

      // === 4 Nếu is_final, gửi toàn bộ dữ liệu tích lũy về backend ===
      if (response.is_final) {
        const finalData = botResponseCacheRef.current[botMsgId];

        try {
          console.log("💾 Sending final bot response to API:", finalData);

          await fetch("http://localhost:8000/message/send", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              chat_id: currentChatId,
              sender: "bot",
              text: finalData.text,
              model: finalData.model || selectedModel || null,
              codegen: finalData.codegen,
              code: finalData.code,
            }),
          });

          // Xoá cache sau khi gửi
          delete botResponseCacheRef.current[botMsgId];
        } catch (err) {
          console.error(" Gửi message từ bot đến backend thất bại:", err);
        }
      }
    });

  };

  const handleAlwaysAcceptFirstTime = async (currentBlock: CodegenBlock) => {
    alwaysAcceptRef.current = true;
    // setAlwaysAccept(true);
    localStorage.setItem("alwaysAccept", "true");

    await autoRunBlock(currentBlock, toolID);

    const rest = codegenDialogQueue.slice(1);
    for (const b of rest) {
      await autoRunBlock(b, toolID);
    }

    // đóng dialog + clear queue
    setShowCodegenDialog(false);
    setCodegenDialogBlock(null);
    setCodegenDialogQueue([]);
  };

  const autoRunBlock = async (block: CodegenBlock, toolCallId?: string) => {
    try {
      const parsed = JSON.parse(block.content);
      const electronAPI = (window as any).electronAPI;
      if (!electronAPI?.runToolViaMCP) throw new Error('Electron API not available');

      const result = await electronAPI.runToolViaMCP(parsed.tool, parsed.args, toolStatus, parsed.config);
      console.log('[AutoRun] Run result:', result);

      sendToolResult({ tool: parsed.tool, args: parsed.args, result }, toolCallId || toolID);
    } catch (err) {
      console.error('[AutoRun] Error:', err);
      sendToolResult({ error: String(err) }, toolCallId || toolID);
    }
  };


  const handleModelChange = (event: SelectChangeEvent<string>) => {
    setSelectedModel(event.target.value);
  };

  const handleCodeClick = (index: number) => {
    setShowCodePanel(true);
    setSelectedMessageIndex(index);
  };

  const handleExitCodePanel = () => {
    setShowCodePanel(false);
    setSelectedMessageIndex(null);
  };

  return (
    <Box
      sx={{
        display: 'flex',
        width: '100%',
        height: '100%',
        overflow: 'hidden',
      }}
    >
      {/* Chat Area */}
      <Box
        sx={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          height: '100vh',
          overflow: 'hidden',
        }}
      >

        {/* UI in mobile mode */}
        {isMobile && (
          showCodePanel ? (
            <AnimatePresence>
              <motion.div
                key="code-panel"
                initial={{ x: '100%', opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                exit={{ x: '100%', opacity: 0 }}
                transition={{ duration: 0.4, ease: 'easeOut' }}
                style={{
                  width: '100%',
                  maxWidth: '100%',
                  overflowX: 'hidden',
                  height: '100%',
                  overflowY: 'auto',
                  padding: '0',
                  borderLeft: '1px solid #ccc',
                  backgroundColor: theme.palette.mode === 'dark' ? '#1e1e1e' : '#ffffff',
                  boxShadow: '0px 2px 8px rgba(0,0,0,0.1)',
                  paddingBottom: fullscreenCodeBlock ? '0' : '20px',
                  position: 'relative',
                }}
              >
                {/* Fixed header for code panel */}
                <Box
                  sx={{
                    position: 'sticky',
                    top: 10,
                    width: '100%',
                    height: '40px',
                    backgroundColor: theme.palette.mode === 'dark' ? '#1e1e1e' : '#ffffff',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    zIndex: 1000,
                    marginTop: "40px",
                  }}
                >
                  <Box
                    sx={{
                      backgroundColor: theme.palette.mode === 'dark' ? '#1e1e1e' : '#fff',
                      border: `1px solid ${theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545'}`,
                      borderRadius: '8px',
                      padding: '4px 8px',
                      marginLeft: 2,
                    }}
                  >
                    <Typography
                      variant="body2"
                      sx={{
                        color: theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545',
                        fontWeight: 'bold',
                      }}
                    >
                      Generated Code
                    </Typography>
                  </Box>
                  <Tooltip title="Close">
                    <IconButton
                      size="small"
                      onClick={handleExitCodePanel}
                      sx={{
                        marginRight: 2,
                        color: theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545',
                        '&:hover': {
                          color: theme.palette.mode === 'dark' ? '#ffffff' : '#000000',
                        },
                      }}
                    >
                      <ClearRoundedIcon fontSize="medium" />
                    </IconButton>
                  </Tooltip>
                </Box>
                {fullscreenCodeBlock && fullscreenCodeBlock.content ? (
                  <FullscreenCodeViewer
                    block={fullscreenCodeBlock}
                    onExit={() => {
                      if (fullscreenCodeBlock) {
                        setFullscreenCodeBlock(null);
                      }
                    }}
                    onSave={(newContent) => {
                      if (fullscreenCodeBlock) {
                        const updatedBlock = {
                          ...fullscreenCodeBlock,
                          content: newContent,
                        };
                        setCodegenDialogBlock(updatedBlock);
                        setFullscreenCodeBlock(null);
                      }
                    }}
                  />
                ) : (
                  selectedMessageIndex !== null &&
                  messages[selectedMessageIndex]?.code && (
                    <Box sx={{ mb: 2, padding: '0px 8px 8px 8px' }}>
                      <CodeBlock
                        code={[messages[selectedMessageIndex].code]}
                        onEdit={() => {}}
                        onSave={() => {}}
                        highlightedIndex={0}
                      />
                    </Box>
                  )
                )}
                <div ref={codeEndRef} />
              </motion.div>
            </AnimatePresence>
          ) : (
            <Box
              sx={{
                width: '100%',
                maxWidth: '100%',
                overflowX: 'hidden',
                overflowY: 'auto',
                height: '100vh',
                p: 2,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                position: 'relative',
                backgroundColor: theme.palette.background.default,
              }}
            >
              <Box sx={{ width: '100%', pb: 20 }}>
                <List sx={{ width: '100%', p: 0 }}>
                  {messages.map((msg, idx) => (
                    <ListItem
                      key={idx}
                      sx={{
                        mb: 2,
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: msg.sender === 'user' ? 'flex-end' : 'flex-start',
                      }}
                    >
                      {/* Model name */}
                      {msg.sender === 'bot' && msg.model && (
                        <Typography variant="caption" sx={{ mb: 0.5, color: '#888', m: '5px' }}>
                          {msg.model}
                        </Typography>
                      )}
                      <Box
                        sx={{
                          p: 1.5,
                          borderRadius: 3,
                          maxWidth: '100%',
                          overflowX: 'hidden',
                          backgroundColor:
                            msg.sender === 'user'
                              ? theme.palette.mode === 'dark'
                                ? '#1aa7a0'
                                : '#22e3d6'
                              : theme.palette.mode === 'dark'
                              ? '#2c2c2c'
                              : '#ffffff',
                          color: theme.palette.mode === 'dark' ? '#ffffff' : 'text.primary',
                          boxShadow: 2,
                        }}
                      >
                        {/* Bot message */}
                        {msg.sender === 'bot' ? (
                          <Typography variant="body1" component="span" sx={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit' }}>
                            {msg.text || ''}
                            {!msg.is_final && (
                              <Box
                                key="typing-indicator1"
                                sx={{ display: 'flex', justifyContent: 'flex-start', mt: 1, ml: 2 }}
                              >
                                <TypingIndicator />
                              </Box>
                            )}
                          </Typography>
                        ) : (
                          <>
                            {/* User message */}
                            <Typography variant="body1" sx={{ whiteSpace: 'pre-wrap' }}>
                              {msg.text}
                            </Typography>
                            {msg.fileName && (
                              <UploadedFileTag
                                fileName={msg.fileName}
                                fileType={msg.fileType || 'Unknown'}
                                onRemove={() => {}}
                              />
                            )}
                          </>
                        )}
                      </Box>
                      {/* Display codegen below message text */}
                      {msg.sender === 'bot' && msg.codegen && msg.codegen.length > 0 && (
                        <Box sx={{ mt: 1, width: '100%', maxWidth: '100%', overflowX: 'hidden' }}>
                          <CodeBlock code={msg.codegen} />
                        </Box>
                      )}
                      {/* Display code tag for messages with code field */}
                      {msg.sender === 'bot' && msg.code && (
                        <CodeTag
                          fileName={msg.code.fileName}
                          onClick={() => handleCodeClick(idx)}
                          selected={selectedMessageIndex === idx}
                        />
                      )}
                    </ListItem>
                  ))}
                  <div ref={chatEndRef} />
                </List>
              </Box>
              {/* Input */}
              <Box
                sx={{
                  position: 'fixed',
                  bottom: 10,
                  margin: 0,
                  p: 0,
                  zIndex: 1000,
                  width: isMobile ? '90%' : '33%',
                  boxSizing: 'border-box',
                }}
              >
                <ChatInput
                  input={input}
                  setInput={setInput}
                  handleSend={handleSend}
                  selectedModel={selectedModel}
                  onModelChange={handleModelChange}
                />
              </Box>
            </Box>
          )
        )}

        {/* Two-column layout when code panel is shown in desktop */}
        {!isMobile && (
          showCodePanel && hasCode ? (
            <PanelGroup direction="horizontal" style={{ width: '99.99%', height: '100vh', maxWidth: '100vw', overflow: 'hidden' }}>
              <Panel defaultSize={50} minSize={30}>
                {/* Left: Chat */}
                <Box
                  sx={{
                    width: '100%',
                    maxWidth: '100%',
                    overflowX: 'hidden',
                    overflowY: 'auto',
                    height: '100vh',
                    p: 2,
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    position: 'relative',
                    backgroundColor: theme.palette.background.default,
                  }}
                >
                  <Box sx={{ width: '100%', pb: 20 }}>
                    <List sx={{ width: '100%', p: 0 }}>
                      {messages.map((msg, idx) => (
                        <ListItem
                          key={idx}
                          sx={{
                            mb: 2,
                            display: 'flex',
                            flexDirection: 'column',
                            alignItems: msg.sender === 'user' ? 'flex-end' : 'flex-start',
                          }}
                        >
                          {/* Model name */}
                          {msg.sender === 'bot' && msg.model && (
                            <Typography variant="caption" sx={{ mb: 0.5, color: '#888', m: '5px' }}>
                              {msg.model}
                            </Typography>
                          )}
                          <Box
                            sx={{
                              p: 1.5,
                              borderRadius: 3,
                              maxWidth: '100%',
                              overflowX: 'hidden',
                              backgroundColor:
                                msg.sender === 'user'
                                  ? theme.palette.mode === 'dark'
                                    ? '#1aa7a0'
                                    : '#22e3d6'
                                  : theme.palette.mode === 'dark'
                                  ? '#2c2c2c'
                                  : '#ffffff',
                              color: theme.palette.mode === 'dark' ? '#ffffff' : 'text.primary',
                              boxShadow: 2,
                            }}
                          >
                            {/* Bot message */}
                            {msg.sender === 'bot' ? (
                              <Typography variant="body1" component="span" sx={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit' }}>
                                {msg.text || ''}
                                {!msg.is_final && (
                                  <Box
                                    key="typing-indicator1"
                                    sx={{ display: 'flex', justifyContent: 'flex-start', mt: 1, ml: 2 }}
                                  >
                                    <TypingIndicator />
                                  </Box>
                                )}
                              </Typography>
                            ) : (
                              <>
                                {/* User message */}
                                <Typography variant="body1" sx={{ whiteSpace: 'pre-wrap' }}>
                                  {msg.text}
                                </Typography>
                                {msg.fileName && (
                                  <UploadedFileTag
                                    fileName={msg.fileName}
                                    fileType={msg.fileType || 'Unknown'}
                                    onRemove={() => {}}
                                  />
                                )}
                              </>
                            )}
                          </Box>
                          {/* Display codegen below message text */}
                          {msg.sender === 'bot' && msg.codegen && msg.codegen.length > 0 && (
                            <Box sx={{ mt: 1, width: '100%', maxWidth: '100%', overflowX: 'hidden' }}>
                              <CodeBlock code={msg.codegen} />
                            </Box>
                          )}
                          {/* Display code tag for messages with code field */}
                          {msg.sender === 'bot' && msg.code && (
                            <CodeTag
                              fileName={msg.code.fileName}
                              onClick={() => handleCodeClick(idx)}
                              selected={selectedMessageIndex === idx}
                            />
                          )}
                        </ListItem>
                      ))}
                      <div ref={chatEndRef} />
                    </List>
                  </Box>
                  {/* Input */}
                  <Box
                    sx={{
                      position: 'fixed',
                      bottom: 10,
                      margin: 0,
                      p: 0,
                      zIndex: 1000,
                      width: isMobile ? '90%' : '33%',
                      boxSizing: 'border-box',
                    }}
                  >
                    <ChatInput
                      input={input}
                      setInput={setInput}
                      handleSend={handleSend}
                      selectedModel={selectedModel}
                      onModelChange={handleModelChange}
                    />
                  </Box>
                </Box>
              </Panel>
              {/* Resize handle */}
              { <PanelResizeHandle style={{ width: '0px' }} />}
              
              {/* Right: Code panel */}
              <Panel defaultSize={50} minSize={30}>
                <AnimatePresence>
                  <motion.div
                    key="code-panel"
                    initial={{ x: '100%', opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    exit={{ x: '100%', opacity: 0 }}
                    transition={{ duration: 0.4, ease: 'easeOut' }}
                    style={{
                      width: '100%',
                      maxWidth: '100%',
                      overflowX: 'hidden',
                      height: '100%',
                      overflowY: 'auto',
                      padding: '0',
                      borderLeft: '1px solid #ccc',
                      backgroundColor: theme.palette.mode === 'dark' ? '#1e1e1e' : '#ffffff',
                      boxShadow: '0px 2px 8px rgba(0,0,0,0.1)',
                      paddingBottom: fullscreenCodeBlock ? '0' : '20px',
                      position: 'relative',
                    }}
                  >
                    {/* Fixed header for code panel */}
                    <Box
                      sx={{
                        position: 'sticky',
                        top: 0,
                        width: '100%',
                        height: '40px',
                        backgroundColor: theme.palette.mode === 'dark' ? '#1e1e1e' : '#ffffff',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        zIndex: 1000,
                      }}
                    >
                      <Box
                        sx={{
                          backgroundColor: theme.palette.mode === 'dark' ? '#1e1e1e' : '#fff',
                          border: `1px solid ${theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545'}`,
                          borderRadius: '8px',
                          padding: '4px 8px',
                          marginLeft: 2,
                        }}
                      >
                        <Typography
                          variant="body2"
                          sx={{
                            color: theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545',
                            fontWeight: 'bold',
                          }}
                        >
                          Generated Code
                        </Typography>
                      </Box>
                      <Tooltip title="Close">
                        <IconButton
                          size="small"
                          onClick={handleExitCodePanel}
                          sx={{
                            marginRight: 2,
                            color: theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545',
                            '&:hover': {
                              color: theme.palette.mode === 'dark' ? '#ffffff' : '#000000',
                            },
                          }}
                        >
                          <ClearRoundedIcon fontSize="medium" />
                        </IconButton>
                      </Tooltip>
                    </Box>
                    {fullscreenCodeBlock && fullscreenCodeBlock.content ? (
                      <FullscreenCodeViewer
                        block={fullscreenCodeBlock}
                        onExit={() => {
                          if (fullscreenCodeBlock) {
                            setFullscreenCodeBlock(null);
                          }
                        }}
                        onSave={(newContent) => {
                          if (fullscreenCodeBlock) {
                            const updatedBlock = {
                              ...fullscreenCodeBlock,
                              content: newContent,
                            };
                            setCodegenDialogBlock(updatedBlock);
                            setFullscreenCodeBlock(null);
                          }
                        }}
                      />
                    ) : (
                      selectedMessageIndex !== null &&
                      messages[selectedMessageIndex]?.code && (
                        <Box sx={{ mb: 2, padding: '0px 8px 8px 8px' }}>
                          <CodeBlock
                            code={[messages[selectedMessageIndex].code]}
                            onEdit={() => {}}
                            onSave={() => {}}
                            highlightedIndex={0}
                          />
                        </Box>
                      )
                    )}
                    <div ref={codeEndRef} />
                  </motion.div>
                </AnimatePresence>
              </Panel>
            </PanelGroup>
          ) : (
          // Layout without code panel
          <Box
            sx={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'flex-start',
              width: '100%',
              height: '100%',
              overflowY: 'auto',
              p: 2,
            }}
          >
            <Box sx={{ width: isMobile ? '100%' : '60%', maxWidth: '800px', pb: 20 }}>
              {messages.length === 0 ? (
                <Fade in={true} timeout={1000}>
                  <Box
                    key={threadId}
                    sx={{
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                      width: '100%',
                      height: '100vh',
                    }}
                  >
                    <Typography variant="h4" component="span" sx={{ mb: 4, color: 'text.secondary' }}>
                      <Typewriter
                        options={{
                          delay: 30,
                          cursor: '',
                          skipAddStyles: true,
                        }}
                        onInit={(typewriter) => {
                          typewriter
                            .typeString('Welcome to Chatbot Hwi.n! What can I help with?')
                            .start();
                        }}
                      />
                    </Typography>
                    <Box sx={{ width: '30%' }}>
                      <Logo />
                    </Box>
                  </Box>
                </Fade>
              ) : (
                <List sx={{ width: '100%', p: 0 }}>
                  {messages.map((msg, idx) => (
                    <ListItem
                      key={idx}
                      sx={{
                        mb: 2,
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: msg.sender === 'user' ? 'flex-end' : 'flex-start',
                      }}
                    >
                      {/* Model name */}
                      {msg.sender === 'bot' && msg.model && (
                        <Typography variant="caption" sx={{ mb: 0.5, color: '#888', m: '5px' }}>
                          {msg.model}
                        </Typography>
                      )}
                      <Box
                        sx={{
                          p: 1.5,
                          borderRadius: 3,
                          maxWidth: '100%',
                          backgroundColor:
                            msg.sender === 'user'
                              ? theme.palette.mode === 'dark'
                                ? '#1aa7a0'
                                : '#22e3d6'
                              : theme.palette.mode === 'dark'
                              ? '#2c2c2c'
                              : '#ffffff',
                          color: theme.palette.mode === 'dark' ? '#ffffff' : 'text.primary',
                          boxShadow: 2,
                        }}
                      >
                        {/* Bot message */}
                        {msg.sender === 'bot' ? (
                          <Typography variant="body1" component="span" sx={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit' }}>
                            {msg.text || ''}
                            {!msg.is_final && (
                              <Box
                                key="typing-indicator3"
                                sx={{ display: 'flex', justifyContent: 'flex-start', mt: 1, ml: 2 }}
                              >
                                <TypingIndicator />
                              </Box>
                            )}
                          </Typography>
                        ) : (
                          <>
                            {/* User message */}
                            <Typography variant="body1" sx={{ whiteSpace: 'pre-wrap' }}>
                              {msg.text}
                            </Typography>
                            {msg.fileName && (
                              <UploadedFileTag
                                fileName={msg.fileName}
                                fileType={msg.fileType || 'Unknown'}
                                onRemove={() => {}}
                              />
                            )}
                          </>
                        )}
                      </Box>
                      {/* Display codegen below message text */}
                      {msg.sender === 'bot' && msg.codegen && msg.codegen.length > 0 && (
                        <Box sx={{ mt: 1, width: '100%', maxWidth: '100%', overflowX: 'hidden' }}>
                          <CodeBlock code={msg.codegen} />
                        </Box>
                      )}
                      {/* Display code tag for messages with code field */}
                      {msg.sender === 'bot' && msg.code && (
                        <CodeTag
                          fileName={msg.code.fileName}
                          onClick={() => handleCodeClick(idx)}
                          selected={selectedMessageIndex === idx}
                        />
                      )}
                    </ListItem>
                  ))}
                  <div ref={chatEndRef} />
                </List>
              )}
            </Box>
            {/* Input */}
            <Box
              sx={{
                position: 'fixed',
                bottom: 10,
                margin: 0,
                p: 0,
                zIndex: 1000,
                width: isMobile ? '90%' : '60%',
                maxWidth: '800px',
                boxSizing: 'border-box',
              }}
            >
              <ChatInput
                input={input}
                setInput={setInput}
                handleSend={handleSend}
                selectedModel={selectedModel}
                onModelChange={handleModelChange}
              />
            </Box>
          </Box>
        ))}
      </Box>
      <CodegenDialog
        open={showCodegenDialog}
        codegenBlock={codegenDialogBlock ?? { content: '', fileName: '' } as CodegenBlock}
        onClose={(_, reason) => {
          if (reason === 'backdropClick' || reason === 'escapeKeyDown') {
            return;
          }
          setShowCodegenDialog(false);
          setCodegenDialogBlock(null);
          setCodegenDialogQueue((prev) => prev.slice(1));
        }}
        onRun={async (block) => {
          try {
            const parsed = JSON.parse(block.content);
            const electronAPI = (window as any).electronAPI;
            if (!electronAPI?.runToolViaMCP) throw new Error('Electron API not available');
            const result = await electronAPI.runToolViaMCP(parsed.tool, parsed.args, toolStatus, parsed.config);
            sendToolResult(
              {
                tool: parsed.tool,
                args: parsed.args,
                result: result,
              },
              toolID
            );
          } catch (err) {
            console.error('[Dialog] Error running code:', err);
            sendToolResult(
              {
                error: String(err),
              },
              toolID
            );
          } finally {
            setShowCodegenDialog(false);
            setCodegenDialogBlock(null);
            setCodegenDialogQueue((prev) => prev.slice(1));
          }
        }}
        onDecline={(block) => {
          try {
            const parsed = JSON.parse(block.content);
            sendToolResult(
              {
                tool: parsed.tool,
                args: parsed.args,
                result: "decline",
              },
              toolID
            );
          } catch (err) {
            console.log('error in decline tool', err);
            sendToolResult(
              {
                error: String(err),
              },
              toolID
            );
          } finally {
            setShowCodegenDialog(false);
            setCodegenDialogBlock(null);
            setCodegenDialogQueue((prev) => prev.slice(1));
          }
        }}
        onAlwaysAccept={handleAlwaysAcceptFirstTime}
      />
    </Box>
  );
};

export default ChatWindow;