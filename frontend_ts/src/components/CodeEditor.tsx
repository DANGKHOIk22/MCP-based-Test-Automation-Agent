import React, { useState, useEffect } from 'react';
import { Box, Typography, useTheme, IconButton, Tooltip } from '@mui/material';
import ClearTwoToneIcon from '@mui/icons-material/ClearTwoTone';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import SaveAsRoundedIcon from '@mui/icons-material/SaveAsRounded';
import CodeMirror from '@uiw/react-codemirror';
import { javascript } from '@codemirror/lang-javascript';
import { python } from '@codemirror/lang-python';

type CodeEditorProps = {
  value?: string;
  onChange?: (newCode: string) => void;
  language?: 'javascript' | 'python';
  onCancelEdit?: () => void;
  onSave?: (code: string) => void;
  fileName?: string;
};

const CodeEditor: React.FC<CodeEditorProps> = ({
  value = '',
  onChange,
  language = 'javascript',
  onCancelEdit,
  onSave,
  fileName,
}) => {
  const theme = useTheme();
  const [code, setCode] = useState<string>(value);
  const [tooltipTitle, setTooltipTitle] = useState<string>('Copy');
  const [saveTooltip, setSaveTooltip] = useState<string>('Save');

  useEffect(() => {
    setCode(value);
  }, [value]);

  const handleCodeChange = (newCode: string) => {
    setCode(newCode);
    onChange?.(newCode);
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setTooltipTitle('Copied');
  };

  const handleSave = () => {
    onSave?.(code);
    setSaveTooltip('Saved');
  };

  useEffect(() => {
    if (tooltipTitle === 'Copied') {
      const timer = setTimeout(() => setTooltipTitle('Copy'), 2000);
      return () => clearTimeout(timer);
    }
    if (saveTooltip === 'Saved') {
      const timer = setTimeout(() => setSaveTooltip('Save'), 2000);
      return () => clearTimeout(timer);
    }
  }, [tooltipTitle, saveTooltip]);

  const getLanguage = () => {
    return language === 'python' ? python() : javascript();
  };

  return (
    <Box
      sx={{
        position: 'relative',
        mt: 1,
        backgroundColor: theme.palette.mode === 'dark' ? '#2c2c2c' : '#f4f4f4',
        borderRadius: '12px',
        p: 2,
        width: '100%',
        boxShadow: 2,
      }}
    >
      <IconButton
        size="small"
        onClick={onCancelEdit}
        sx={{
          position: 'absolute',
          top: 10,
          right: 10,
          color: theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545',
        }}
      >
        <ClearTwoToneIcon fontSize="medium" />
      </IconButton>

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

      <Tooltip title={saveTooltip}>
        <IconButton
          size="small"
          onClick={handleSave}
          sx={{
            position: 'absolute',
            top: 10,
            right: 70,
            color: theme.palette.mode === 'dark' ? '#e8e1e1' : '#474545',
          }}
        >
          <SaveAsRoundedIcon fontSize="small" />
        </IconButton>
      </Tooltip>

      <Typography variant="caption" sx={{ color: '#888', paddingLeft: '5px' }}>
        {fileName}
      </Typography>

      <CodeMirror
        value={code}
        onChange={handleCodeChange}
        extensions={[getLanguage()]}
        className="custom-codemirror"
        height="auto"
        theme={theme.palette.mode === 'dark' ? 'dark' : 'light'}
        basicSetup={{
          lineNumbers: true,
          foldGutter: false,
          highlightActiveLine: false,
        }}
        style={{
          border: 'none',
          outline: 'none',
          boxShadow: 'none',
          fontFamily: '"Fira code", "Fira Mono", monospace',
          fontSize: '0.9rem',
          lineHeight: '1.6',
        }}
      />
    </Box>
  );
};

export default CodeEditor;
