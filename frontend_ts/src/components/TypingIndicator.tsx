// components/TypingIndicator.tsx

import React from 'react';
import { Box, keyframes } from '@mui/material';
import { styled } from '@mui/system';

const blink = keyframes`
  0% { opacity: 0.2; transform: scale(1); }
  20% { opacity: 1; transform: scale(1.5); }
  100% { opacity: 0.2; transform: scale(1); }
`;

const Dot = styled('span')(({ delay }: { delay: string }) => ({
  width: 5,
  height: 5,
  borderRadius: '50%',
  backgroundColor: '#ccc',
  animation: `${blink} 1.4s infinite ease-in-out`,
  animationDelay: delay,
}));

const TypingIndicator = () => {
  return (
    <Box
      sx={{
        display: 'flex',
        gap: '6px',
        alignItems: 'center',
        height: '30px',
        padding: '8px 14px 8px 0px',

      }}
    >
      <Dot delay="0s" />
      <Dot delay="0.2s" />
      <Dot delay="0.4s" />
    </Box>
  );
};

export default TypingIndicator;
