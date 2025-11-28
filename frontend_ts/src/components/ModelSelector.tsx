import React, { useEffect, useState } from 'react';
import {
  FormControl,
  Select,
  MenuItem,
  useMediaQuery,
  CircularProgress,
} from '@mui/material';
import { useTheme } from '@mui/material/styles';
import type { SelectChangeEvent } from '@mui/material';

type ModelSelectorProps = {
  selectedModel: string;
  onModelChange: (event: SelectChangeEvent<string>, child: React.ReactNode) => void;
};

const ModelSelector: React.FC<ModelSelectorProps> = ({ selectedModel, onModelChange }) => {
  const theme = useTheme();
  const isSmallScreen = useMediaQuery(theme.breakpoints.down('sm'));
  const [availableModels, setAvailableModels] = useState<string[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    const fetchModels = async () => {
      try {
        const res = await fetch("http://localhost:8000/model/get_available_versions");
        const data = await res.json();
        setAvailableModels(data.available_versions || []);
        selectedModel = data.available_versions[0]
        // console.log(">>>model data", data);
      } catch (error) {
        console.error("Failed to fetch models", error);
      } finally {
        setLoading(false);
      }
    };

    fetchModels();
  }, []);

  // Hàm xử lý khi chọn model
  const handleModelChange = async (event: SelectChangeEvent<string>, child: React.ReactNode) => {
    const newModel = event.target.value;

    try {
      await fetch("http://localhost:8000/model/set_selected", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model: newModel }), // khớp schema backend
      });
    } catch (error) {
      console.error("Failed to set model:", error);
    }

    // Gọi callback để cha biết model đã đổi
    onModelChange(event, child);
  };

  return (
    <FormControl
      variant="standard"
      sx={{
        minWidth: isSmallScreen ? 40 : 100,
        m: 0,
        borderRadius: 2,
        '&:hover': {
          backgroundColor: 'action.selected',
        },
      }}
    >
      <Select
        value={selectedModel}
        onChange={handleModelChange}
        disableUnderline
        displayEmpty
        sx={{
          padding: '4px 6px',
          fontSize: '0.9rem',
          borderRadius: 2,
          minHeight: '32px',
          borderColor: 'divider',
          width: isSmallScreen ? '40px' : 'auto',
          '&:hover': {
            backgroundColor: 'action.hover',
          },
          '.MuiSelect-select': {
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            paddingRight: '20px',
          },
          '.MuiSelect-icon': {
            marginLeft: '0px',
          },
          '& .MuiOutlinedInput-notchedOutline': {
            border: 'none',
          },
        }}
        renderValue={() =>
          loading ? (
            <CircularProgress size={16} />
          ) : isSmallScreen ? (
            ''
          ) : (
            selectedModel
          )
        }
      >
        {availableModels.map((model) => (
          <MenuItem key={model} value={model}>
            {model}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );
};

export default ModelSelector;
