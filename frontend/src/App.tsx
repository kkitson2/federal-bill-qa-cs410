import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Container from "@mui/material/Container";
import Stack from "@mui/material/Stack";
import Tab from "@mui/material/Tab";
import Tabs from "@mui/material/Tabs";
import Toolbar from "@mui/material/Toolbar";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useEffect, useState, type ComponentType } from "react";
import { getHealth, type HealthState, type ModelStatus } from "./api.ts";
import AskPage from "./AskPage.tsx";
import EvaluationPage from "./EvaluationPage.tsx";

type Page = {
  path: string;
  label: string;
  Page: ComponentType<{ health: HealthState }>;
};

const pages: Page[] = [
  { path: "/", label: "Ask", Page: AskPage },
  { path: "/evaluation", label: "Evaluation", Page: EvaluationPage },
];

export default function App() {
  const current =
    pages.find((p) => p.path === window.location.pathname) ?? pages[0];
  const [health, setHealth] = useState<HealthState>({ status: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal).then(
      (report) => setHealth({ status: "ok", report }),
      () => {
        if (!controller.signal.aborted) setHealth({ status: "unreachable" });
      },
    );
    return () => controller.abort();
  }, []);

  return (
    <>
      <AppBar position="static" elevation={0}>
        <Toolbar sx={{ gap: 3 }}>
          <Typography variant="h6" component="h1" sx={{ fontWeight: 600 }}>
            BillBridge
          </Typography>
          <Tabs
            value={current.path}
            textColor="inherit"
            indicatorColor="secondary"
          >
            {pages.map((p) => (
              <Tab
                key={p.path}
                value={p.path}
                label={p.label}
                href={p.path}
                component="a"
              />
            ))}
          </Tabs>
          <Box sx={{ flexGrow: 1 }} />
          <HealthDots health={health} />
        </Toolbar>
      </AppBar>
      <Container component="main" maxWidth="lg" sx={{ py: 4 }}>
        <current.Page health={health} />
      </Container>
    </>
  );
}

type Dot = { label: string; status: ModelStatus; tip: string };

const dotColors: Record<ModelStatus, string> = {
  ok: "success.light",
  stub: "warning.light",
  "not pulled": "warning.light",
  unreachable: "error.light",
};

function HealthDots({ health }: { health: HealthState }) {
  if (health.status === "loading") return null;

  const dots: Dot[] =
    health.status === "unreachable"
      ? [
          {
            label: "API",
            status: "unreachable",
            tip: "The answer service is not running: python -m answer serve",
          },
        ]
      : [
          {
            label: "Search",
            status: health.report.search.status,
            tip: `${health.report.search.sections} sections indexed`,
          },
          {
            label: "Answer",
            status: health.report.llm.status,
            tip: modelTip(health.report.llm),
          },
          {
            label: "Checker",
            status: health.report.checker.status,
            tip: modelTip(health.report.checker),
          },
        ];

  return (
    <Stack
      direction="row"
      spacing={2}
      component="ul"
      sx={{ m: 0, p: 0, listStyle: "none" }}
    >
      {dots.map((dot) => (
        <Tooltip key={dot.label} title={dot.tip}>
          <Stack
            component="li"
            direction="row"
            spacing={0.75}
            tabIndex={0}
            sx={{ alignItems: "center" }}
          >
            <Box
              sx={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                bgcolor: dotColors[dot.status],
              }}
            />
            <Typography variant="body2">{dot.label}</Typography>
          </Stack>
        </Tooltip>
      ))}
    </Stack>
  );
}

function modelTip({
  status,
  model,
}: {
  status: ModelStatus;
  model: string;
}): string {
  switch (status) {
    case "ok":
      return `${model} is ready`;
    case "stub":
      return "Sample answers, no model (ANSWER_BACKEND=stub)";
    case "not pulled":
      return `${model} is not pulled: ollama pull ${model}`;
    case "unreachable":
      return "Ollama is not running: ollama serve";
  }
}
