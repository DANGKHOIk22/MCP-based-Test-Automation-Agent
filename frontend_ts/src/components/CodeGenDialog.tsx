// src/components/CodegenDialog.tsx
import React from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  useTheme,
} from '@mui/material';

interface CodegenBlock {
  content: string;
  fileName: string;
  config?: string;
}

interface CodegenDialogProps {
  open: boolean;
  codegenBlock: CodegenBlock;
  onClose: (event: object, reason: string) => void;
  onRun: (block: CodegenBlock) => void;
  onDecline: (block: CodegenBlock) => void;
  onAlwaysAccept: (block: CodegenBlock) => void; // 🔧 nhận block hiện tại
}

const CodegenDialog: React.FC<CodegenDialogProps> = ({
  open,
  codegenBlock,
  onClose,
  onRun,
  onDecline,
  onAlwaysAccept,
}) => {
  const theme = useTheme();

  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="md" disableEscapeKeyDown>
      <DialogTitle>Execute Generated Code?</DialogTitle>
      <DialogContent dividers>
        {codegenBlock && (
          <pre
            style={{
              backgroundColor: theme.palette.mode === 'dark' ? '#2c2c2c' : '#f4f4f4',
              padding: '1em',
              borderRadius: '8px',
              overflowX: 'auto',
              fontSize: '0.95rem',
            }}
          >
            <code>{codegenBlock.content}</code>
          </pre>
        )}
      </DialogContent>
      <DialogActions>
        <Button
          onClick={() => {
            onClose({}, 'decline');
            onDecline(codegenBlock);
          }}
          color="secondary"
          variant="outlined"
        >
          Decline
        </Button>

        {/* 🔧 Chỉ gọi onAlwaysAccept(block), không onClose ở đây */}
        <Button
          onClick={() => {
            if (codegenBlock) {
              onAlwaysAccept(codegenBlock);
            }
          }}
          color="success"
          variant="outlined"
        >
          Always Accept
        </Button>

        <Button
          onClick={() => {
            if (codegenBlock) {
              onRun(codegenBlock);
              onClose({}, 'accept');
            }
          }}
          variant="contained"
          color="primary"
        >
          Accept
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default CodegenDialog;
