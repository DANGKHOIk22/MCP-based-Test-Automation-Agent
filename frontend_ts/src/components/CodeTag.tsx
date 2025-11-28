import React from 'react';
import { Chip, useTheme } from '@mui/material';

type CodeTagProps = {
  fileName: string;
  onClick?: () => void;
  selected?: boolean;
};

const CodeTag: React.FC<CodeTagProps> = ({ fileName, onClick, selected }) => {
  const theme = useTheme();

  return (
    <Chip
      label={fileName}
      onClick={onClick}
      sx={{
        mt: 1,
        cursor: 'pointer',
        backgroundColor: selected
          ? theme.palette.mode === 'dark'
            ? '#161616ff'
            : '#818181ff'
          : theme.palette.mode === 'dark'
          ? '#3c3c3c'
          : '#e0e0e0',
        color: theme.palette.mode === 'dark' ? '#fff' : '#000',
        '&:hover': {
          backgroundColor: theme.palette.mode === 'dark'
            ? '#5c5c5c'
            : '#c0c0c0',
        },
      }}
    />
  );
};

export default CodeTag;
