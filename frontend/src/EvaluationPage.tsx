import Box from "@mui/material/Box";
import Stack from "@mui/material/Stack";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";
import comparisonMd from "../../results/comparison.md?raw";
import type { HealthState } from "./api.ts";
import {
  parseComparison,
  type MethodScores,
  type PairedTest,
  parseQuestions,
  type Comparison,
} from "./evaluation.ts";
import Alert from "@mui/material/Alert";
import Link from "@mui/material/Link";
import labelsCsv from "../../eval/labels.csv?raw";
import { alpha, type Theme } from "@mui/material/styles";

const comparison = parseComparison(comparisonMd);
const questionText = parseQuestions(labelsCsv);

export default function EvaluationPage({ health }: { health: HealthState }) {
  const defaultMethod =
    health.status === "ok" ? health.report.search.default_method : null;

  return (
    <Stack spacing={4}>
      <Typography variant="h5" component="h2">
        Evaluation
      </Typography>
      <Stack component="section" spacing={2}>
        <Typography variant="h6" component="h3">
          Search methods
        </Typography>
        <Typography color="text.secondary">
          {comparison.methods.length} methods on {comparison.questions.length}{" "}
          labelled questions, top 10 sections each. nDCG@10 rewards putting the
          sections that answer the question near the top: 1 is a perfect
          ranking, 0 means nothing relevant in the top 10.
        </Typography>
        <MethodBars methods={comparison.methods} highlight={defaultMethod} />
      </Stack>
      <Stack component="section" spacing={2}>
        <Typography variant="h6" component="h3">
          All measures
        </Typography>
        <MeasuresTable
          measures={comparison.measures}
          methods={comparison.methods}
          highlight={defaultMethod}
        />
        <Typography variant="caption" color="text.secondary">
          Best in each column in bold. P@k: share of the top k that is relevant.
          R@10: share of the relevant sections found in the top 10. MAP and
          gMAP: mean and geometric-mean average precision. MRR: how high the
          first relevant section is. nDCG@k: graded ranking quality, 1 is
          perfect.
        </Typography>
      </Stack>
      <Stack component="section" spacing={2}>
        <Typography variant="h6" component="h3">
          Is the difference real?
        </Typography>
        <Typography color="text.secondary">
          Paired tests on nDCG@10 over the same {comparison.questions.length}{" "}
          questions. A p-value above 0.05 means the test didn't detect a
          difference on these questions, not that the two methods are equal.
        </Typography>
        <Comparisons tests={comparison.tests} />
        <Typography variant="caption" color="text.secondary">
          * p &lt; 0.05, two-sided, not corrected for multiple comparisons.
        </Typography>
      </Stack>
      <Stack component="section" spacing={2}>
        <Typography variant="h6" component="h3">
          Per question
        </Typography>
        <Typography color="text.secondary">
          nDCG@10 for each labelled question. Click a question to ask it.
        </Typography>
        <QuestionHeatmap
          methods={comparison.methods.map((m) => m.method)}
          questions={comparison.questions}
        />
      </Stack>
      <Stack component="section" spacing={2}>
        <Typography variant="h6" component="h3">
          Answer grounding
        </Typography>
        <Alert severity="info">
          Not run yet. The answer evaluation (answer/eval.py) will check each
          answer's citations with bespoke-minicheck and save citation recall and
          precision to results/answer_eval.csv and .md.
        </Alert>
      </Stack>
    </Stack>
  );
}

function MethodBars({
  methods,
  highlight,
}: {
  methods: MethodScores[];
  highlight: string | null;
}) {
  const ranked = [...methods].sort(
    (a, b) => b.scores["nDCG@10"] - a.scores["nDCG@10"],
  );

  return (
    <Stack
      component="ol"
      spacing={1}
      sx={{ m: 0, p: 0, listStyle: "none", maxWidth: 640 }}
    >
      {ranked.map(({ method, scores }) => {
        const score = scores["nDCG@10"];
        const emphasis = method === highlight;
        return (
          <Stack
            key={method}
            component="li"
            direction="row"
            spacing={1.5}
            sx={{ alignItems: "center" }}
          >
            <Typography
              variant="body2"
              sx={{ width: 110, fontWeight: emphasis ? 600 : 400 }}
            >
              {method}
            </Typography>
            <Box
              sx={{
                flexGrow: 1,
                bgcolor: "grey.100",
                borderRadius: "0 4px 4px 0",
              }}
            >
              <Box
                sx={{
                  width: `${score * 100}%`,
                  height: 14,
                  borderRadius: "0 4px 4px 0",
                  bgcolor: emphasis ? "primary.main" : "grey.400",
                }}
              />
            </Box>
            <Typography
              variant="body2"
              sx={{ width: 120, fontVariantNumeric: "tabular-nums" }}
            >
              {score.toFixed(3)}
              {emphasis && " · default"}
            </Typography>
          </Stack>
        );
      })}
    </Stack>
  );
}

const fixed = (n: number) => n.toFixed(3);
const signed = (n: number) => (n > 0 ? "+" : "") + fixed(n);
const numberCell = { fontVariantNumeric: "tabular-nums" } as const;

function MeasuresTable({
  measures,
  methods,
  highlight,
}: {
  measures: string[];
  methods: MethodScores[];
  highlight: string | null;
}) {
  const best = Object.fromEntries(
    measures.map((measure) => [
      measure,
      Math.max(...methods.map((m) => m.scores[measure])),
    ]),
  );

  return (
    <TableContainer>
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>Method</TableCell>
            {measures.map((measure) => (
              <TableCell key={measure} align="right">
                {measure}
              </TableCell>
            ))}
          </TableRow>
        </TableHead>
        <TableBody>
          {methods.map(({ method, scores }) => (
            <TableRow key={method} selected={method === highlight}>
              <TableCell component="th" scope="row">
                {method}
                {method === highlight && " · default"}
              </TableCell>
              {measures.map((measure) => (
                <TableCell
                  key={measure}
                  align="right"
                  sx={{
                    ...numberCell,
                    fontWeight: scores[measure] === best[measure] ? 700 : 400,
                  }}
                >
                  {fixed(scores[measure])}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
}

function Comparisons({ tests }: { tests: PairedTest[] }) {
  const p = (value: number) =>
    value < 0.05 ? `${fixed(value)}*` : fixed(value);

  return (
    <TableContainer>
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>Comparison</TableCell>
            <TableCell align="right">Mean difference</TableCell>
            <TableCell align="right">Better / worse / tie</TableCell>
            <TableCell align="right">Sign test p</TableCell>
            <TableCell align="right">Wilcoxon p</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {tests.map((t) => (
            <TableRow key={`${t.a} vs ${t.b}`}>
              <TableCell component="th" scope="row">
                {t.a} vs {t.b}
              </TableCell>
              <TableCell align="right" sx={numberCell}>
                {signed(t.diff)}
              </TableCell>
              <TableCell align="right" sx={numberCell}>
                {t.wins} / {t.losses} / {t.ties}
              </TableCell>
              <TableCell
                align="right"
                sx={{ ...numberCell, fontWeight: t.signP < 0.05 ? 700 : 400 }}
              >
                {p(t.signP)}
              </TableCell>
              <TableCell
                align="right"
                sx={{
                  ...numberCell,
                  fontWeight: t.wilcoxonP < 0.05 ? 700 : 400,
                }}
              >
                {p(t.wilcoxonP)}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
}

const bands = [
  { label: "0-0.2", below: 0.2, shade: 0.06, light: false },
  { label: "0.2-0.4", below: 0.4, shade: 0.22, light: false },
  { label: "0.4-0.6", below: 0.6, shade: 0.42, light: false },
  { label: "0.6-0.8", below: 0.8, shade: 0.74, light: true },
  { label: "0.8-1", below: Infinity, shade: 0.9, light: true },
];

function band(score: number) {
  return bands.find((b) => score < b.below) ?? bands[bands.length - 1];
}

function cellSx({ shade, light }: (typeof bands)[number]) {
  return {
    bgcolor: (theme: Theme) => alpha(theme.palette.primary.main, shade),
    color: light ? "common.white" : "text.primary",
  };
}

function QuestionHeatmap({
  methods,
  questions,
}: {
  methods: string[];
  questions: Comparison["questions"];
}) {
  return (
    <Stack spacing={1}>
      <TableContainer>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Question</TableCell>
              {methods.map((method) => (
                <TableCell key={method} align="center">
                  {method}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {questions.map(({ id, scores }) => (
              <TableRow key={id}>
                <TableCell component="th" scope="row" sx={{ minWidth: 280 }}>
                  <Link
                    href={
                      "/?" + new URLSearchParams({ q: questionText[id] ?? id })
                    }
                  >
                    {id} · {questionText[id] ?? "(not in labels.csv)"}
                  </Link>
                </TableCell>
                {methods.map((method) => (
                  <TableCell
                    key={method}
                    align="center"
                    sx={{
                      ...numberCell,
                      ...cellSx(band(scores[method])),
                      border: "1px solid",
                      borderColor: "background.default",
                    }}
                  >
                    {scores[method].toFixed(2)}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
      <Stack
        direction="row"
        spacing={2}
        sx={{ alignItems: "center", flexWrap: "wrap" }}
      >
        <Typography variant="caption" color="text.secondary">
          nDCG@10:
        </Typography>
        {bands.map((b) => (
          <Stack
            key={b.label}
            direction="row"
            spacing={0.5}
            sx={{ alignItems: "center" }}
          >
            <Box
              sx={{ width: 14, height: 14, borderRadius: 0.5, ...cellSx(b) }}
            />
            <Typography variant="caption" color="text.secondary">
              {b.label}
            </Typography>
          </Stack>
        ))}
      </Stack>
    </Stack>
  );
}
