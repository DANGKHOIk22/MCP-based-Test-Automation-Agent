import { createContext, useState, useContext, useEffect } from 'react';
import { type ReactNode } from 'react';

interface User {
  id: string;
  email: string;
  token: string;
  user_id?: string;
  avatar?: string;
}

interface AuthContextType {
  user: User | null;
  login: (userData: User) => void;
  logout: () => void;
  isAuthenticated: boolean;
  userEmail: string | null;
  currentChatId: string;
  setCurrentChatId: (id: string) => void;
  fetchAndUpdateLatestChatId: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user, setUser] = useState<User | null>(null);
  const [currentChatId, setCurrentChatId] = useState<string>("");

  useEffect(() => {
    const storedUser = localStorage.getItem('authUser');
    if (storedUser) {
      try {
        const parsedUser: User = JSON.parse(storedUser);
        setUser(parsedUser);
      } catch (e) {
        console.error("Failed to parse stored user", e);
      }
    }
  }, []);

  const login = (userData: User) => {
    setUser(userData);
    localStorage.setItem('authUser', JSON.stringify(userData));
  };

  const logout = () => {
    setUser(null);
    setCurrentChatId("");
    localStorage.removeItem('authUser');
  };

  const isAuthenticated = !!user;
  const userEmail = user?.email || null;

  const fetchAndUpdateLatestChatId = async () => {
    if (!user) return;
  
    try {
      const res = await fetch(`http://localhost:8000/chat/get_chat_user/${user.id}`);
      const data = await res.json();
  
      if (Array.isArray(data) && data.length > 0) {
        const latestChat = data[data.length - 1];
        setCurrentChatId(latestChat._id);
      }
      // console.log("current chat id, update by context", currentChatId);
    } catch (err) {
      console.error("❌ Không thể lấy chat mới nhất:", err);
    }
  };
  

  return (
    <AuthContext.Provider value={{ user, login, logout, isAuthenticated, userEmail, currentChatId, setCurrentChatId, fetchAndUpdateLatestChatId }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
