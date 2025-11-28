import React from 'react';
import { Box, Typography, IconButton, Tooltip, Paper, useTheme } from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import CodeIcon from '@mui/icons-material/Code';

interface UploadedFileTagProps {
  fileName: string;
  fileType: string;
  onRemove: () => void;
}

const UploadedFileTag: React.FC<UploadedFileTagProps> = ({ fileName, fileType, onRemove }) => {
  const theme = useTheme();
  const isDark = theme.palette.mode === 'dark';
  return (
    <Paper
      elevation={3}
      sx={{
        display: 'flex',
        alignItems: 'center',
        borderRadius: '12px',
        padding: '8px 12px',
        backgroundColor: isDark ? '#23272e' : '#fff4f0',
        width: 'fit-content',
        maxWidth: 320,
        boxShadow: 1,
      }}
    >
      <Box
        sx={{
          backgroundColor: isDark ? '#ff6f43' : '#ff6f43',
          color: isDark ? '#23272e' : 'white',
          borderRadius: 2,
          padding: '6px',
          marginRight: 1,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <CodeIcon fontSize="small" />
      </Box>

      <Box sx={{ flexGrow: 1, overflow: 'hidden' }}>
        <Typography variant="body2" noWrap sx={{ fontWeight: 500, color: isDark ? '#fff' : undefined }}>
          {fileName}
        </Typography>
        <Typography variant="caption" color={isDark ? 'grey.400' : 'text.secondary'} noWrap>
          {fileType}
        </Typography>
      </Box>

      <Tooltip title="Remove">
        <IconButton onClick={onRemove} size="small" sx={{ color: isDark ? '#fff' : undefined }}>
          <CloseIcon fontSize="small" />
        </IconButton>
      </Tooltip>
    </Paper>
  );
};

export default UploadedFileTag;
