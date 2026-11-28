# SQLTrust AI — Experimental Configuration

## Research Title

Evaluating Agreement-Based Abstention for Text-to-SQL on Multi-Table Databases

## Dataset

- Benchmark: BIRD Mini-Dev PostgreSQL
- Original benchmark questions: 500
- Database domains: 11
- PostgreSQL tables: 75
- Development questions: 100
- Held-out evaluation questions: 200
- Random seed: 42
- Sampling method: Stratified sampling by database domain and difficulty
- Preliminary troubleshooting question excluded: 1471

## Local AI Model

- Model: Qwen2.5-Coder 3B
- Deployment framework: Ollama
- Temperature: 0.7
- Candidates per question: 5
- Context window: 8192
- Maximum output tokens: 512
- Structured JSON output: Enabled
- Candidate seeds: 43, 44, 45, 46, 47

## Execution Configuration

- Database: PostgreSQL
- SQL parser: SQLGlot
- Database access: Restricted read-only user
- Statement timeout: 10 seconds
- Maximum returned rows: 10,000

## Experimental Conditions

- A: First generated query
- B: First valid and executable query
- C: Majority execution-result selection
- D: Majority selection with agreement-based abstention

## Thresholds

- 40%
- 60%
- 80%
- 100%

## Evaluation Metrics

- Accepted-answer accuracy
- Coverage
- Correct-answer yield

## Threshold Selection

Select the threshold with the highest development coverage while achieving at least 90% accepted-answer accuracy. If no threshold satisfies this requirement, use 100% agreement as the predetermined fallback and report that the accuracy target was not achieved.

## Preliminary Performance

The local model generated 50 SQL candidates across 10 development questions, with an average generation time of 12.139 seconds per candidate.

## Reproducibility

Generated SQL candidates, evaluation results, dataset identifiers and experimental configuration hashes are retained to support reproducibility.

## Evaluation Adaptations

Agreement scoring preserves duplicate rows and column positions while ignoring row ordering. Correctness evaluation uses an adapted BIRD set-based result comparison.

Mandatory safety and domain isolation checks apply to every experimental condition.

Reference execution failures are recorded separately and are not automatically classified as incorrect model answers.