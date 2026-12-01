import Button from "@mui/material/Button";
import Link from "@mui/material/Link";
import MenuItem from "@mui/material/MenuItem";
import Slider from "@mui/material/Slider";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { type Health, type HealthState } from "./api.ts";
import AnswerPage from "./AnswerPage.tsx";

const MAX_SOURCES = 10;

const examples = [
  "Can I make my bank delete the personal information it has about me?",
  "Do data brokers have to register with the government?",
  "Would TikTok be banned in the United States?",
  "Can companies show targeted ads to teenagers based on their personal data?",
];

export default function AskPage({ health }: { health: HealthState }) {
  const params = new URLSearchParams(window.location.search);
  const question = params.get("q")?.trim();
  const k = params.get("k");
  const method = params.get("method");

  return (
    <Stack spacing={3}>
      <Typography variant="h5" component="h2">
        Ask about 20 federal bills (118th Congress)
      </Typography>
      <AskForm
        question={question}
        k={k}
        method={method}
        health={health.status === "ok" ? health.report : null}
      />
      {question ? (
        <AnswerPage
          ask={{
            question,
            k: k === null ? undefined : Number(k),
            method: method ?? undefined,
          }}
        />
      ) : (
        <Examples />
      )}{" "}
    </Stack>
  );
}

type AskFormProps = {
  question?: string;
  k: string | null;
  method: string | null;
  health: Health | null;
};

function AskForm({ question, k, method, health }: AskFormProps) {
  return (
    <Stack component="form" method="get" spacing={2}>
      <Stack direction="row" spacing={1} sx={{ alignItems: "flex-start" }}>
        <TextField
          name="q"
          label="Question"
          defaultValue={question}
          required
          fullWidth
        />
        <Button
          type="submit"
          variant="contained"
          size="large"
          sx={{ height: 56 }}
        >
          Ask
        </Button>
      </Stack>
      {health && <Settings search={health.search} k={k} method={method} />}
    </Stack>
  );
}

type SettingsProps = {
  search: Health["search"];
  k: string | null;
  method: string | null;
};





function Settings({ search, k, method }: SettingsProps) {
  const shownMethod =
    method && search.methods.includes(method) ? method : search.default_method;
  const asked = Number(k);
  const shownK =
    Number.isInteger(asked) && asked >= 1 && asked <= MAX_SOURCES
      ? asked
      : search.default_k;

  return (
    <Stack direction="row" spacing={4} sx={{ alignItems: "center" }}>
      <TextField
        select
        name="method"
        label="Search method"
        defaultValue={shownMethod}
        size="small"
        sx={{ minWidth: 160 }}
      >
        {search.methods.map((m) => (
          <MenuItem key={m} value={m}>
            {m}
          </MenuItem>
        ))}
      </TextField>
      <Stack
        direction="row"
        spacing={2}
        sx={{ alignItems: "center", flexGrow: 1, maxWidth: 360 }}
      >
        <Typography id="sources-label" color="text.secondary">
          Sources
        </Typography>
        <Slider
          name="k"
          defaultValue={shownK}
          min={1}
          max={MAX_SOURCES}
          step={1}
          marks
          valueLabelDisplay="auto"
          aria-labelledby="sources-label"
        />
      </Stack>
    </Stack>
  );
}

function Examples() {
  return (
    <Stack spacing={1} sx={{ alignItems: "flex-start" }}>
      <Typography variant="subtitle2" color="text.secondary">
        Try:
      </Typography>
      {examples.map((q) => (
        <Link key={q} href={"/?" + new URLSearchParams({ q })}>
          {q}
        </Link>
      ))}
    </Stack>
  );
}
