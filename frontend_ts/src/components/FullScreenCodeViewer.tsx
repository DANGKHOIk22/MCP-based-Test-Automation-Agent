import React, { useEffect, useState } from 'react';
import {
  Box,
  Button,
  IconButton,
  Tooltip,
  Typography,
  useTheme,
} from '@mui/material';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import SaveAsRoundedIcon from '@mui/icons-material/SaveAsRounded';
import Editor from '@monaco-editor/react';

interface FullscreenCodeViewerProps {
  block: {
    content: string;
    fileName?: string;
  };
  onExit: (updatedContent: string) => void;
  onSave?: (content: string) => void;
}

const FullscreenCodeViewer: React.FC<FullscreenCodeViewerProps> = ({ block, onExit, onSave }) => {
  const theme = useTheme();
  const [content, setContent] = useState(block.content);
  const [tooltipTitle, setTooltipTitle] = useState('Copy');
  const [editorHeight, setEditorHeight] = useState(window.innerHeight - 120);

  useEffect(() => {
    const handleResize = () => {
      setEditorHeight(window.innerHeight - 100);
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  useEffect(() => {
    setContent(block.content); // Sync when block changes
  }, [block]);

  const handleCopy = () => {
    navigator.clipboard.writeText(content);
    setTooltipTitle('Copied');
    setTimeout(() => setTooltipTitle('Copy'), 2000);
  };

  const handleSave = () => {
    if (onSave) {
      onSave(content);
    }
  };

  return (
    <Box
      sx={{
        p: 3,
        height: '100vh',
        backgroundColor: theme.palette.mode === 'dark' ? '#1e1e1e' : '#fafafa',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
      }}
    >
      {/* Top Bar */}
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          mb: 2,
        }}
      >
        <Typography variant="body2" sx={{ color: '#888' }}>
          {block.fileName || 'code.js'}
        </Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Tooltip title={tooltipTitle}>
            <IconButton onClick={handleCopy} size="small">
              <ContentCopyIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Save">
            <IconButton onClick={handleSave} size="small">
              <SaveAsRoundedIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Button
            onClick={() => onExit(content)} 
            variant="contained"
            size="small"
            sx={{ textTransform: 'none', fontWeight: 'bold', ml: 1 }}
          >
            Exit Fullscreen
          </Button>
        </Box>
      </Box>

      {/* Monaco Editor */}
      <Editor
        value={content}
        language="javascript"
        onChange={(v) => setContent(v ?? '')}
        theme={theme.palette.mode === 'dark' ? 'vs-dark' : 'light'}
        options={{
          fontSize: 16,
          minimap: { enabled: false },
          wordWrap: 'on',
          scrollBeyondLastLine: false,
          automaticLayout: true,
        }}
        height={`${editorHeight}px`}
      />
    </Box>
  );
};

export default FullscreenCodeViewer;
