// ToolContext.tsx
import React, { createContext, useContext, useState } from 'react';

export type ToolStatus = {
  [serverName: string]: {
    [toolName: string]: boolean;
  };
};

interface ToolContextProps {
  toolStatus: ToolStatus;
  setToolStatus: (status: ToolStatus) => void;
}

const ToolContext = createContext<ToolContextProps | undefined>(undefined);

export const ToolProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toolStatus, setToolStatus] = useState<ToolStatus>({});

  return (
    <ToolContext.Provider value={{ toolStatus, setToolStatus }}>
      {children}
    </ToolContext.Provider>
  );
};

export const useToolContext = () => {
  const context = useContext(ToolContext);
  if (!context) throw new Error('useToolContext must be used within ToolProvider');
  return context;
};
