import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  IconButton,
  Tooltip,
  Typography,
  useTheme,
} from '@mui/material';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import CreateRoundedIcon from '@mui/icons-material/CreateRounded';
import SaveAsRoundedIcon from '@mui/icons-material/SaveAsRounded';
import TerminalRoundedIcon from '@mui/icons-material/TerminalRounded';
// import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
// import { oneLight, oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import Editor from '@monaco-editor/react';
import OpenInFullRoundedIcon from '@mui/icons-material/OpenInFullRounded';
import { useToolContext } from '../context/ToolContext';

type CodeBlockItemProps = {
  block: {
    content: string;
    fileName?: string;
    config?: string;
  };
  onEdit?: (block: { content: string; fileName?: string }, index: number) => void;
  onSave?: (content: string) => void;
  highlighted?: boolean;
  index: number;
  highlightedIndex?: number | null;
};

const CodeBlockItem: React.FC<CodeBlockItemProps> = ({ block, onEdit, onSave, index }) => {
  const theme = useTheme();
  const { toolStatus } = useToolContext();
  const [tooltipTitle, setTooltipTitle] = useState('Copy');
  const [runStatus, setRunStatus] = useState('');
  const [isElectron, setIsElectron] = useState(false);
  const [electronAPI, setElectronAPI] = useState<any>(null);
  const [isEditing, setIsEditing] = useState(false);
  const [editableContent, setEditableContent] = useState(block.content);
  const editorRef = useRef<any>(null);
  const [editorHeight, setEditorHeight] = useState(150);



  const handleEdit = () => {
    if (isEditing && onEdit) {
      const updated = {
        ...block,
        content: editableContent
      };
      onEdit(updated, index);
    }
    setIsEditing(!isEditing);
  };

  const handleSave = () => {
    onSave?.(editableContent); // Use the edited content, not the original
    setIsEditing(false);
  };
  
  const handleCopy = () => {
    navigator.clipboard.writeText(block.content);
    setTooltipTitle('Copied');
  };

  useEffect(() => {
    if ((window as any).electronAPI) {
      setIsElectron(true);
      setElectronAPI((window as any).electronAPI);
    }
  }, []);

  useEffect(() => {
    if (tooltipTitle === 'Copied') {
      const timer = setTimeout(() => {
        setTooltipTitle('Copy');
      }, 2000);
      return () => clearTimeout(timer);
    }
  }, [tooltipTitle]);

  // Keep editableContent in sync with block.content
  useEffect(() => {
    setEditableContent(block.content);
  }, [block.content]);

  const dispatchFullscreenCodeBlock = () => {
    const event = new CustomEvent('open-fullscreen-codeblock', { detail: block });
    window.dispatchEvent(event);
  };
  
  const handleOpenFull = () => {
    dispatchFullscreenCodeBlock();
  };

  const handleRunCode = async () => {
    setRunStatus('Running...');
    try {
      const codeToRun = isEditing ? editableContent : block.content;
      const parsed = typeof codeToRun === 'string' ? JSON.parse(codeToRun) : codeToRun;
      console.log('[CodeBlock] Parsed content:', parsed);

      if (!parsed.tool || !parsed.args) {
        throw new Error('Invalid format: missing tool or args');
      }

      if (!isElectron || !electronAPI || typeof electronAPI.runToolViaMCP !== 'function') {
        throw new Error('Electron API not available');
      }

      const result = await electronAPI.runToolViaMCP(parsed.tool, parsed.args, toolStatus );
      console.log('[CodeBlock] MCP Result:', result);

      if (result.success) {
        setRunStatus(`Successful`);
      } else {
        setRunStatus(result.error)
      }
      
     
    } catch (err: any) {
      console.error('[CodeBlock] RunCode Error:', err);
      setRunStatus(`Error: ${err.message}`);
    }
  };
  return (
    <Box
      sx={{
        mt: 1,
        // backgroundColor: (highlightedIndex !== undefined && highlightedIndex === index)
        // backgroundColor: (highlightedIndex === index)
        //   ? (theme.palette.mode === 'dark' ? '#3a4a5a' : '#e0f7fa')
        //   : (theme.palette.mode === 'dark' ? '#2c2c2c' : '#fff'),
        backgroundColor: (theme.palette.mode === 'dark' ? '#1e1e1e' : '#ffffff'),
        borderRadius: 3,
        p: 2,
        overflowX: 'hidden',
        width: '100%',
        position: 'relative',
        // boxShadow: (highlightedIndex !== undefined && highlightedIndex === index) ? 6 : 2,
        // border: (highlightedIndex !== undefined && highlightedIndex === index) ? `2px solid ${theme.palette.primary.main}` : undefined,
        transition: 'background 0.2s, box-shadow 0.2s, border 0.2s',
      }}
    >
      <Typography variant="caption" sx={{ mb: 0.5, color: '#888', m: '5px' }}>
        {block.fileName || ''}
      </Typography>

      <Editor
        height={editorHeight}
        defaultLanguage="javascript"
        value={editableContent}
        onChange={(value) => setEditableContent(value ?? '')}
        theme={theme.palette.mode === 'dark' ? 'vs-dark' : 'light'}
        options={{
          readOnly: !isEditing,
          minimap: { enabled: false },
          fontSize: 14,
          scrollBeyondLastLine: false,
          lineNumbers: 'on',
          wordWrap: 'on',
        }}
        onMount={(editor) => {
          editorRef.current = editor;
          const height = editor.getContentHeight();
          setEditorHeight(height);

          // Tự động resize mỗi khi nội dung thay đổi
          editor.onDidContentSizeChange(() => {
            const newHeight = editor.getContentHeight();
            setEditorHeight(newHeight);
          });
        }}
      />

      <Tooltip title={tooltipTitle}>
        <IconButton
          size="small"
          onClick={handleCopy}
          sx={{
            position: 'absolute',
            top: 10,
            right: 40,
            color: theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545',
          }}
        >
          <ContentCopyIcon fontSize="small" />
        </IconButton>
      </Tooltip>
      {!isEditing ? (
        <Tooltip title="Edit">
          <IconButton
            size="small"
            onClick={handleEdit}
            sx={{
              position: 'absolute',
              top: 10,
              right: 10,
              color: theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545',
            }}
          >
            <CreateRoundedIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      ) : (
        <Tooltip title="Save">
          <IconButton
            size="small"
            onClick={handleSave}
            sx={{
              position: 'absolute',
              top: 10,
              right: 10,
              color: theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545',
            }}
          >
            <SaveAsRoundedIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      )}

      <Tooltip title="Open in full screen">
        <IconButton size="small" onClick={handleOpenFull} sx={{ position: 'absolute', top: 10, right: 70 }}>
          <OpenInFullRoundedIcon fontSize="small" />
        </IconButton>
      </Tooltip>

      {isElectron && (
        <Tooltip title="Run Code">
          <IconButton
            size="small"
            onClick={handleRunCode}
            sx={{
              position: 'absolute',
              top: 10,
              right: 100,
              color: theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545',
            }}
          >
            <TerminalRoundedIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      )}

      {runStatus && (
        <Typography
          variant="caption"
          sx={{
            mt: 1,
            color: runStatus.startsWith('Error') ? 'red' : 'green',
          }}
        >
          {runStatus}
        </Typography>
      )}
    </Box>
  );
};

type CodeBlockProps = {
  code: string | { content: string; fileName?: string }[];
  onEdit?: (block: { content: string; fileName?: string }, index: number) => void;
  highlightedIndex?: number | null;
};

const CodeBlock: React.FC<CodeBlockProps & { onSave?: (content: string, block: { content: string; fileName?: string }) => void }> = ({ code, onEdit, onSave, highlightedIndex }) => {
  const codeArray = Array.isArray(code) ? code : [{ content: code, fileName: 'code.js' }];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3, borderRadius: '16px' }}>
      {codeArray.map((block, index) => (
        <CodeBlockItem
          key={index}
          block={block as { content: string; fileName?: string }}
          onEdit={onEdit}
          onSave={onSave ? (content) => onSave(content as string, block as { content: string; fileName?: string }) : undefined}
          index={index}
          highlightedIndex={highlightedIndex}
        />
      ))}
    </Box>
  );
};

export default CodeBlock;
