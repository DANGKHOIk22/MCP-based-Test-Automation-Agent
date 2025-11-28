import React from 'react';
import logoURL from '../assets/favicon.svg';

const Logo: React.FC = () => {
  return (
    <img
      src={logoURL}
      alt="Logo"
      style={{
        width: '70%',
        height: 'auto',
        objectFit: 'contain',
      }}
    />
  );
};

export default Logo;
