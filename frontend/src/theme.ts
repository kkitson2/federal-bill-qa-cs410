import { createTheme } from '@mui/material/styles'

// success/error/grey are also the citation verdict colours: supported, unsupported, still checking.
export const theme = createTheme({
  palette: {
    primary: { main: '#1f3a5f' },
    secondary: { main: '#b5523b' },
    success: { main: '#2e7d4f' },
    error: { main: '#c62828' },
    background: { default: '#f6f7f9' },
  },
  typography: {
    fontFamily: 'Inter, system-ui, sans-serif',
  },
  shape: { borderRadius: 8 },
})
