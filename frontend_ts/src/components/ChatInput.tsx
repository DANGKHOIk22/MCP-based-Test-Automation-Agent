import React, { useRef, useEffect } from 'react';
import { Box, TextareaAutosize, IconButton, useTheme, Tooltip, type SelectChangeEvent } from '@mui/material';
import SendRoundedIcon from '@mui/icons-material/SendRounded';
import ToolSelector from './ToolSelector';
import ModelSelector from './ModelSelector';
import { useFileUpload } from '../hooks/FileUpload';
import AttachFileIcon from '@mui/icons-material/AttachFile';
import UploadedFileTag from './UploadedFileTag';


interface ChatInputProps {
  input: string;
  setInput: (value: string) => void;
  handleSend: (payload?: any) => void;
  selectedModel: string;
  onModelChange: (event: SelectChangeEvent<string>, child: React.ReactNode) => void;
}

const ChatInput: React.FC<ChatInputProps> = ({
  input,
  setInput,
  handleSend,
  selectedModel,
  onModelChange,
}) => {
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const theme = useTheme();
  const { selectedFile, setSelectedFile, handleSendWithFile, handleAttachClick, renderFileInput } = useFileUpload();

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.focus();
    }
  }, []);

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const newInput = e.target.value;

    const insertSpacesIntoLongWord = (word: string, maxLen: number): string => {
      if (word.length <= maxLen) return word;

      let result = '';
      for (let i = 0; i < word.length; i++) {
        result += word[i];
        if ((i + 1) % maxLen === 0 && i < word.length - 1) {
          result += ' ';
        }
      }
      return result;
    };

    const maxLen = 80;
    const lines = newInput.split('\n');
    const processedLines = lines.map(line =>
      line.split(/(\s+)/).map(word =>
        /\s+/.test(word) ? word : insertSpacesIntoLongWord(word, maxLen)
      ).join('')
    );
    const finalInput = processedLines.join('\n');

    if (finalInput !== input) {
      setInput(finalInput);
    }
  };

  const handleRemoveFile = () => {
    setSelectedFile(null);
  };

  const handleSubmit = async () => {
    const formData = await handleSendWithFile(input);

    if (selectedFile) {
      console.log('Tên file đính kèm:', selectedFile.name);
    }

    if (formData) {
      handleSend(formData);
    } else {
      handleSend();
    }

    setInput('');
  };

  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        position: 'relative',
      }}
    >
      <Box
        sx={{
          display: 'flex',
          backgroundColor: 'background.paper',
          flexDirection: 'column',
          borderRadius: 2,
          border: '1px solid',
          borderColor: 'divider',
          gap: 1,
          padding: 1,
          paddingBottom: '10px',
          pb: '40px',
          boxSizing: 'border-box',
          width: '100%',
        }}
      >
        {selectedFile && (
          <Box sx={{ mt: 1, ml: 1 }}>
            <UploadedFileTag
              fileName={selectedFile.name}
              fileType={selectedFile.type || 'Unknown'}
              onRemove={handleRemoveFile}
            />
          </Box>
        )}
        <Box
          sx={{
            display: 'flex',
            flexGrow: 1,
          }}
        >
          <TextareaAutosize
            ref={textareaRef}
            minRows={1}
            maxRows={10}
            value={input}
            onChange={handleInputChange}
            placeholder="Ask me anything..."
            onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSubmit()}
            style={{
              outline: 'none',
              flex: 1,
              padding: '12px',
              borderRadius: '8px',
              border: 'none',
              backgroundColor: 'transparent',
              fontFamily: 'inherit',
              fontSize: '1rem',
              resize: 'none',
              color: theme.palette.mode === 'dark' ? '#ffffff' : '#000000',
            }}
          />
        </Box>
      </Box>

      <Box
        sx={{
          position: 'absolute',
          bottom: 8,
          left: 8,
          right: 8,
          // padding: "0 12px 12px 12px",
          paddingLeft: "7px",
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        {/* Left side: Upload + ToolSelector */}
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Tooltip title="Upload file">
            <IconButton
              onClick={handleAttachClick}
              sx={{
                borderRadius: 2,
                color: theme.palette.mode === 'dark' ? '#ffffff' : '#000000',
                width: '20px',
                '&:hover': {
                  backgroundColor: 'action.selected',
                },
              }}
            >
              <AttachFileIcon />
            </IconButton>
          </Tooltip>

          <ToolSelector />
        </Box>

        {/* Right side: Model + Send */}
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <ModelSelector selectedModel={selectedModel} onModelChange={onModelChange} />
          <IconButton
            onClick={handleSubmit}
            sx={{
              borderRadius: 2,
              backgroundColor: 'primary.main',
              color: 'primary.contrastText',
              '&:hover': {
                backgroundColor: 'primary.dark',
              },
            }}
          >
            <SendRoundedIcon />
          </IconButton>
        </Box>
      </Box>
      {renderFileInput()}
      
    </Box> 
  );
};

export default ChatInput;
