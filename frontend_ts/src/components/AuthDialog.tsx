import React, { useState } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  Tabs,
  Tab,
  Box,
  TextField,
  Button,
  Typography,
  IconButton,
  Tooltip,
} from '@mui/material';
import AccountCircleRoundedIcon from '@mui/icons-material/AccountCircleRounded';
import { useAuth } from '../context/AuthContext';
import Avatar from '@mui/material/Avatar';


const AuthDialog: React.FC = () => {
  const [open, setOpen] = useState(false);
  const [tabIndex, setTabIndex] = useState(0);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const { user, login, logout, isAuthenticated } = useAuth();

  const handleTabChange = (_event: React.SyntheticEvent, newValue: number) => {
    setTabIndex(newValue);
  };

  const handleLogin = async () => {
    try {
      const response = await fetch('http://localhost:8000/user/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
  
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Login failed');
      }
  
      const data = await response.json();
      login({ id: data.id, email: data.email, token: data.token, avatar: data.avatar  });
      setOpen(false);
    } catch (error: any) {
      alert(error.message);
    }
  };

  const handleRegister = async () => {
    try {
      const response = await fetch('http://localhost:8000/user/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
  
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Registration failed');
      }
  
      const data = await response.json();
      console.log("register result", data);
      login({ id: data.id, email: data.email, token: data.token, avatar: data.avatar  }); // tự đăng nhập sau khi đăng ký
      setOpen(false);
    } catch (error: any) {
      alert(error.message);
    }
  };
  

  return (
    <>
      <Tooltip title="Login / Register">
        <IconButton onClick={() => setOpen(true)}>
          <AccountCircleRoundedIcon />
        </IconButton>
      </Tooltip>

      <Dialog open={open} onClose={() => setOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle textAlign="center">Welcome</DialogTitle>

        <DialogContent>
          {isAuthenticated ? (
            <Box textAlign="center" py={2}>
              <Avatar
                src={user?.avatar}
                alt={user?.email}
                sx={{ width: 80, height: 80, mx: 'auto', mb: 2 }}
              />
              <Typography variant="h6" gutterBottom>
                Logged in as:
              </Typography>
              <Typography variant="subtitle1" sx={{ mb: 2 }}>
                {user?.email}
              </Typography>
              <Button
                variant="outlined"
                color="secondary"
                onClick={() => {
                  logout();
                  setTabIndex(0);
                }}
              >
                Logout
              </Button>
            </Box>
          ) : (
            <>
              <Tabs value={tabIndex} onChange={handleTabChange} variant="fullWidth" sx={{ mb: 2 }}>
                <Tab label="Login" />
                <Tab label="Register" />
              </Tabs>

              <Box component="form" noValidate autoComplete="off">
                <TextField
                  fullWidth
                  margin="normal"
                  label="Email"
                  type="email"
                  variant="outlined"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
                <TextField
                  fullWidth
                  margin="normal"
                  label="Password"
                  type="password"
                  variant="outlined"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <Button
                  fullWidth
                  variant="contained"
                  color="primary"
                  onClick={tabIndex === 0 ? handleLogin : handleRegister}
                  sx={{ mt: 2 }}
                >
                  {tabIndex === 0 ? 'Login' : 'Register'}
                </Button>
              </Box>

              <Typography variant="caption" display="block" textAlign="center" sx={{ mt: 2 }}>
                {tabIndex === 0
                  ? "Don't have an account? Switch to Register"
                  : 'Already have an account? Switch to Login'}
              </Typography>
            </>
          )}
        </DialogContent>

      </Dialog>
    </>
  );
};

export default AuthDialog;
