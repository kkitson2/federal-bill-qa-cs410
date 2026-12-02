import Alert from "@mui/material/Alert";
import AlertTitle from "@mui/material/AlertTitle";
import Box from "@mui/material/Box";
import Card from "@mui/material/Card";
import CardContent from "@mui/material/CardContent";
import Chip from "@mui/material/Chip";
import Link from "@mui/material/Link";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useEffect, useReducer } from "react";
import {
  answerReducer,
  initialAnswer,
  segments,
  splitCitations,
  markerRuns,
  type Run,
  type AnswerError,
  type AnswerState,
  billCounts,
  citationsIn,
  withoutCitations,
  answerStep,
  STEPS,
} from "./answer.ts";
import {
  askQuestion,
  type Ask,
  type Sentence,
  type Source,
  type Verdict,
} from "./api.ts";
import CheckIcon from "@mui/icons-material/Check";
import CloseIcon from "@mui/icons-material/Close";
import { alpha, type SxProps, type Theme } from "@mui/material/styles";
import RadioButtonUncheckedIcon from "@mui/icons-material/RadioButtonUnchecked";
import CircularProgress from "@mui/material/CircularProgress";
import Step from "@mui/material/Step";
import StepLabel from "@mui/material/StepLabel";
import Stepper from "@mui/material/Stepper";

const errorTitles: Record<AnswerError["stage"], string> = {
  request: "Couldn't ask the question",
  llm: "The model couldn't answer",
  server: "The server hit an error",
  checker: "The citations weren't checked",
};

export default function AnswerPage({ ask }: { ask: Ask }) {
  const [state, dispatch] = useReducer(answerReducer, initialAnswer);
  const { question, k, method } = ask;

  useEffect(() => {
    const controller = new AbortController();
    (async () => {
      try {
        for await (const event of askQuestion(
          { question, k, method },
          controller.signal,
        ))
          dispatch(event);
        dispatch({ type: "end" });
      } catch (error) {
        if (controller.signal.aborted) return;
        dispatch({
          type: "fail",
          message: error instanceof Error ? error.message : String(error),
        });
      }
    })();
    return () => controller.abort();
  }, [question, k, method]);

  const { status, error, text, sources, cited } = state;

  return (
    <Stack spacing={2}>
      <Stack spacing={1}>
        <Progress state={state} />
        <Typography role="status" color="text.secondary">
          {statusLine(state)}
        </Typography>
      </Stack>

      {error && (
        <Alert severity={error.stage === "checker" ? "warning" : "error"}>
          <AlertTitle>{errorTitles[error.stage]}</AlertTitle>
          {error.message}
        </Alert>
      )}
      {status === "interrupted" && (
        <Alert severity="warning">
          <AlertTitle>The answer was cut off</AlertTitle>
          Ask again to retry.
        </Alert>
      )}
      {text &&
        (state.support ? (
          <SentenceList
            sentences={state.support.sentences}
            sourceCount={sources.length}
          />
        ) : (
          <AnswerText
            text={text}
            sentences={null}
            sourceCount={sources.length}
          />
        ))}
      {state.support && <SupportBar sentences={state.support.sentences} />}
      {sources.length === 0 &&
        (status === "answering" ||
          status === "checking" ||
          status === "done") && (
          <Alert severity="info">
            <AlertTitle>No sections matched this question</AlertTitle>
            Try rephrasing it, or the hybrid search method, which also matches
            by meaning.
          </Alert>
        )}
      {sources.length > 0 && (
        <Stack spacing={1}>
          <Typography variant="subtitle2" component="h3">
            Sources
            <BillsLine sources={sources} />
          </Typography>
          <Stack
            component="ol"
            spacing={1.5}
            sx={{ m: 0, p: 0, listStyle: "none" }}
          >
            {sources.map((source) => (
              <SourceCard
                key={source.n}
                source={source}
                cited={cited && cited.includes(source.n)}
              />
            ))}
          </Stack>
        </Stack>
      )}
    </Stack>
  );
}

const sentenceSx: Record<Verdict, SxProps<Theme>> = {
  supported: {},
  unsupported: {
    bgcolor: (theme) => alpha(theme.palette.error.main, 0.1),
    borderRadius: 0.5,
  },
  uncited: {
    textDecoration: "underline dotted",
    textUnderlineOffset: "3px",
    textDecorationColor: (theme) => theme.palette.text.disabled,
  },
};

const sentenceTitles: Record<Verdict, string | undefined> = {
  supported: undefined,
  unsupported: "The cited source doesn't support this sentence",
  uncited: "This sentence has no citation",
};

function AnswerText({
  text,
  sentences,
  sourceCount,
}: {
  text: string;
  sentences: Sentence[] | null;
  sourceCount: number;
}) {
  return (
    <Typography sx={{ whiteSpace: "pre-wrap" }}>
      {segments(text, sentences).map((segment, i) => (
        <Box
          key={i}
          component="span"
          sx={segment.verdict ? sentenceSx[segment.verdict] : undefined}
          title={segment.verdict ? sentenceTitles[segment.verdict] : undefined}
        >
          {splitCitations(segment.text).map((part, j) =>
            typeof part === "number" ? (
              <CitationChip
                key={j}
                n={part}
                verdict={segment.verdict}
                valid={part >= 1 && part <= sourceCount}
              />
            ) : (
              part
            ),
          )}
        </Box>
      ))}
    </Typography>
  );
}

function SentenceList({
  sentences,
  sourceCount,
}: {
  sentences: Sentence[];
  sourceCount: number;
}) {
  return (
    <Stack component="ul" spacing={1} sx={{ m: 0, p: 0, listStyle: "none" }}>
      {sentences.map((sentence, i) => {
        const numbers = citationsIn(sentence.text);
        return (
          <Typography component="li" key={i}>
            <Box
              component="span"
              sx={sentenceSx[sentence.verdict]}
              title={sentenceTitles[sentence.verdict]}
            >
              {withoutCitations(sentence.text)}
            </Box>
            {numbers.map((n) => (
              <CitationChip
                key={n}
                n={n}
                verdict={sentence.verdict}
                valid={n >= 1 && n <= sourceCount}
              />
            ))}
            {numbers.length === 0 && (
              <RadioButtonUncheckedIcon
                fontSize="small"
                titleAccess="No citation"
                sx={{
                  ml: 0.5,
                  color: "text.disabled",
                  verticalAlign: "text-bottom",
                }}
              />
            )}
          </Typography>
        );
      })}
    </Stack>
  );
}

const chipSx: SxProps<Theme> = {
  height: 20,
  mx: 0.25,
  verticalAlign: "text-bottom",
};

function CitationChip({
  n,
  verdict,
  valid,
}: {
  n: number;
  verdict: Verdict | null;
  valid: boolean;
}) {
  if (!valid) {
    return (
      <Chip
        component="span"
        label={`${n}?`}
        size="small"
        variant="outlined"
        title={`There is no source ${n}`}
        sx={chipSx}
      />
    );
  }

  return (
    <Chip
      component="a"
      href={`#source-${n}`}
      clickable
      label={n}
      size="small"
      color={
        verdict === "supported"
          ? "success"
          : verdict === "unsupported"
            ? "error"
            : "default"
      }
      icon={
        verdict === "supported" ? (
          <CheckIcon />
        ) : verdict === "unsupported" ? (
          <CloseIcon />
        ) : undefined
      }
      aria-label={verdict ? `Source ${n}, ${verdict}` : `Source ${n}`}
      sx={chipSx}
    />
  );
}

const verdictParts = [
  {
    verdict: "supported",
    label: "supported",
    color: "success.main",
    Icon: CheckIcon,
  },
  {
    verdict: "unsupported",
    label: "not supported",
    color: "error.main",
    Icon: CloseIcon,
  },
  {
    verdict: "uncited",
    label: "uncited",
    color: "grey.400",
    Icon: RadioButtonUncheckedIcon,
  },
] as const;

function SupportBar({ sentences }: { sentences: Sentence[] }) {
  if (sentences.length === 0) return null;
  const parts = verdictParts.map((part) => ({
    ...part,
    count: sentences.filter((s) => s.verdict === part.verdict).length,
  }));

  return (
    <Stack spacing={1}>
      <Stack
        direction="row"
        aria-hidden
        sx={{ height: 8, gap: "2px", maxWidth: 480 }}
      >
        {parts.map(
          ({ verdict, color, count }) =>
            count > 0 && (
              <Box
                key={verdict}
                sx={{ flexGrow: count, bgcolor: color, borderRadius: 1 }}
              />
            ),
        )}
      </Stack>
      <Stack direction="row" spacing={2} sx={{ flexWrap: "wrap" }}>
        {parts.map(({ verdict, label, color, Icon, count }) => (
          <Stack
            key={verdict}
            direction="row"
            spacing={0.5}
            sx={{ alignItems: "center" }}
          >
            <Icon fontSize="small" sx={{ color }} />
            <Typography variant="body2">
              {count} {label}
            </Typography>
          </Stack>
        ))}
      </Stack>
    </Stack>
  );
}

function BillsLine({ sources }: { sources: Source[] }) {
  const bills = billCounts(sources);

  return (
    <Typography variant="body2" color="text.secondary">
      From {bills.length} {bills.length === 1 ? "bill" : "bills"}:{" "}
      {bills
        .map(({ bill, count }) =>
          count > 1 ? `${bill} (${count} sources)` : bill,
        )
        .join(" · ")}
    </Typography>
  );
}

function SourceCard({
  source,
  cited,
}: {
  source: Source;
  cited: boolean | null;
}) {
  const { n, bill, number, heading, text, text_version, versions } = source;
  const shown = versions.filter(
    (v, i) => versions.findIndex((w) => w.package_id === v.package_id) === i,
  );

  const title = [bill, number && `Sec. ${number.replace(/\.$/, "")}`, heading]
    .filter(Boolean)
    .join(" · ");
  const runs = markerRuns(text);
  const length = runs.reduce((sum, run) => sum + run.text.length, 0);
  const marked = runs.some((run) => run.added || run.deleted);

  return (
    <Card
      component="li"
      id={`source-${n}`}
      variant="outlined"
      sx={{ opacity: cited === false ? 0.7 : 1 }}
    >
      <CardContent>
        <Stack direction="row" spacing={1.5} sx={{ alignItems: "baseline" }}>
          <Typography sx={{ fontWeight: 600 }}>[{n}]</Typography>
          <Box sx={{ flexGrow: 1 }}>
            <Typography component="h4" sx={{ fontWeight: 600 }}>
              {title}
            </Typography>
            <Stack direction="row" spacing={1.5} sx={{ flexWrap: "wrap" }}>
              {shown.map((v) => (
                <Link
                  key={v.package_id}
                  href={v.source_url}
                  target="_blank"
                  rel="noreferrer"
                  variant="body2"
                >
                  {v.version_label} ↗
                </Link>
              ))}
            </Stack>
          </Box>
          {cited && (
            <Chip
              label="Cited"
              size="small"
              color="primary"
              variant="outlined"
            />
          )}
        </Stack>
        <Box component="details" sx={{ mt: 1.5 }}>
          <Box
            component="summary"
            sx={{
              cursor: "pointer",
              color: "text.secondary",
              typography: "body2",
            }}
          >
            Section text ({text_version}, {length.toLocaleString()} characters)
          </Box>
          {marked && (
            <Typography
              variant="caption"
              color="text.secondary"
              sx={{ display: "block", mt: 1 }}
            >
              Underlined text was added in this version. Struck-through text was
              deleted.
            </Typography>
          )}
          <Typography variant="body2" sx={{ whiteSpace: "pre-wrap", mt: 1 }}>
            {runs.map((run, i) => (
              <Box
                key={i}
                component={run.deleted ? "del" : run.added ? "ins" : "span"}
                sx={runSx(run)}
              >
                {run.text}
              </Box>
            ))}
          </Typography>
        </Box>
      </CardContent>
    </Card>
  );
}

function runSx(run: Run): SxProps<Theme> {
  return {
    ...(run.table && { fontFamily: "monospace" }),
    ...(run.added && {
      textDecorationColor: (theme: Theme) => theme.palette.success.main,
      bgcolor: (theme: Theme) => alpha(theme.palette.success.main, 0.08),
    }),
    ...(run.deleted && { color: "text.disabled" }),
  };
}

function statusLine(state: AnswerState): string {
  switch (state.status) {
    case "searching":
      return "Searching bills…";
    case "answering": {
      if (state.text) return "Writing the answer…";
      const len = state.sources.length;
      return len === 0
        ? ""
        : `Reading ${len} ${len === 1 ? "source" : "sources"}…`;
    }
    case "checking":
      return "Checking citations…";
    case "done":
      return state.support && state.support.total > 0
        ? `${state.support.supported} of ${state.support.total} sentences supported by their citations`
        : "";
    case "error":
    case "interrupted":
      return "";
  }
}

function Progress({ state }: { state: AnswerState }) {
  const step = answerStep(state);
  const failed = state.status === "error" || state.status === "interrupted";

  return (
    <Stepper activeStep={step} aria-hidden sx={{ maxWidth: 480 }}>
      {STEPS.map((label, i) => (
        <Step key={label}>
          <StepLabel
            error={failed && i === step}
            icon={
              !failed && i === step ? <CircularProgress size={22} /> : undefined
            }
          >
            {label}
          </StepLabel>
        </Step>
      ))}
    </Stepper>
  );
}
