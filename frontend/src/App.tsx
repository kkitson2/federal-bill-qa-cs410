import AppBar from '@mui/material/AppBar'
import Box from '@mui/material/Box'
import Container from '@mui/material/Container'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import Toolbar from '@mui/material/Toolbar'
import Typography from '@mui/material/Typography'
import AskPage from './AskPage.tsx'
import EvaluationPage from './EvaluationPage.tsx'

const pages = [
  { path: '/', label: 'Ask', Page: AskPage },
  { path: '/evaluation', label: 'Evaluation', Page: EvaluationPage },
]

export default function App() {
  const current = pages.find((p) => p.path === window.location.pathname) ?? pages[0]

  return (
    <>
      <AppBar position="static" elevation={0}>
        <Toolbar sx={{ gap: 3 }}>
          <Typography variant="h6" component="h1" sx={{ fontWeight: 600 }}>
            BillBridge
          </Typography>
          <Tabs value={current.path} textColor="inherit" indicatorColor="secondary">
            {pages.map((p) => (
              <Tab key={p.path} value={p.path} label={p.label} href={p.path} component="a" />
            ))}
          </Tabs>
          <Box sx={{ flexGrow: 1 }} />
        </Toolbar>
      </AppBar>
      <Container component="main" maxWidth="lg" sx={{ py: 4 }}>
        <current.Page />
      </Container>
    </>
  )
}
