# SkillUp · Smart Interview Evaluator 2.0

Practice a timed interview by text or voice, review the evidence behind each score and compare attempts. The default scorer is trained in this repository. It requires no GPU, external scoring API or model download.

The original September 2025 SkillUp source remains in [ml.zip](ml.zip). The new service replaces its Express and Flask processes and placeholder grammar and transcription functions. The original four programming tracks and 22 questions come from `ml/ml/web-app/src/advanced_question_generator.py`, with several ambiguous prompts and answers corrected. The new interface uses HTML, CSS and browser JavaScript served by FastAPI. There is no Node build or MongoDB dependency. Run the files at the repository root, without unpacking the old archive.

## Run locally

Use Python 3.11. In PowerShell, from the repository root, run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r speech.txt
$env:ALLOW_MODEL_DOWNLOAD="1"
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open [SkillUp](http://127.0.0.1:8000). For a smaller text-only install omit `-r speech.txt`. On macOS or Linux use `.venv/bin/python` and `export ALLOW_MODEL_DOWNLOAD=1`. Local storage defaults to SQLite in the working directory. The first voice request can take time while Faster-Whisper downloads its CPU model. Set `WHISPER_MODEL=tiny.en` for a smaller English model or set it to a local CTranslate2 model directory. Remove `ALLOW_MODEL_DOWNLOAD` for cached-only use. Audio inference stays on the application server.

### Docker and PostgreSQL

Create an untracked `.env` containing `POSTGRES_PASSWORD=` followed by a long random URL-safe password. Run `docker compose up --build` and open the same address. Compose stores PostgreSQL data and speech weights in named volumes. Run `docker compose down` to stop the containers. For a text-only image use `docker build --build-arg VOICE=0 -t skillup-text .`. To use an existing database supply `DATABASE_URL=postgresql+psycopg://user:password@host/db`. Tables are created at startup.

## Try an interview

1. Create a candidate account. Upload a text PDF, DOCX or plain text resume in **Interview**. Use section headings such as Projects, Education, Experience and Certifications. Inspect the extraction. Scanned PDFs need OCR first.
2. Choose Technical, HR, Coding, Cybersecurity, DevOps or Resume. Add a role and job description. You can focus topics, set a time limit and edit the six percentages. Choose up to three questions per topic and twelve in total.
3. Answer by typing, recording or uploading audio. Microphone and optional local camera preview require localhost or HTTPS. Edit the transcription before submission. The question bank has 33 prompts across 11 topics. Adaptation moves the target difficulty up at 75 and down below 45. The closest unused question is selected, so the requested difficulty can run out.
4. Inspect the report, print to PDF and revisit **Progress**. Scores average submitted responses. Expired or unfinished rounds show the actual number answered. Coding questions assess explanations without executing candidate code. **Courses** offers separate Python, Java, JavaScript and C quizzes.
5. A reviewer registers separately and gives the candidate a reviewer code. The candidate can share one completed report with one reviewer at a time and revoke access. Reviewers cannot browse candidate profiles. Shared reports contain names, questions, responses and speech metrics. Project details may appear in questions.

## Scoring and model limitations

- `bank.py` contains three concept groups per question with alternate wording. A local matcher extracts short evidence spans, checks simple negation and handles TCP packet order. Retrieval prioritizes role and resume overlap. The standard setup uses curated questions with personalized context.
- `train.py` fits a logistic regression from scratch using batch gradient descent. The committed `weights.json` has a bias and five learned weights. Its 1,232 synthetic examples combine rubrics into fuller, partial, negated, repeated and unrelated answers. No candidate submissions enter training. The prediction estimates whether an answer covers multiple concepts. It contributes to correctness and relevance alongside explicit evidence. It does not establish factual truth.
- Default weights are 35% correctness, 20% relevance, 15% completeness, 15% reasoning, 10% clarity and 5% structure. HR and Coding have presets. Clarity and structure use limited grammar, repetition and organization heuristics. Filler counts, pauses, audio clipping, tone, pace and recognizer confidence are excluded from the score. The transcript edit rate compares initial recognition to the submitted text. It only measures word error rate when the submitted text is a verified verbatim reference.
- `python validate.py` runs 22 hand-written checks at a classifier threshold of 0.5. The development set was used to refine negation handling. It is small and not independent. Expect mistakes with unfamiliar paraphrases, contradictions, keywords without understanding, and unusual wording. Compare transcripts and evidence with a human before drawing conclusions. Do not use these estimates for automatic hiring or rejection. No cross-accent fairness or expert agreement study has been performed.

### Optional local models

Install `optional-nlp.txt` only for these higher-memory features. Set each environment variable to a compatible local model directory. Use trusted model files and test them before use. Leave all unset for the lightweight path.

| Variable | Purpose |
| --- | --- |
| EMBEDDING_MODEL | Sentence Transformers encoder. Cosine similarity to the reference contributes 30% of the relevance dimension. |
| QUESTION_MODEL | A safetensors instruction-tuned encoder-decoder model such as FLAN-T5 for a short follow-up to a bank question. |
| SER_MODEL | A safetensors speech emotion classifier. Opt-in, private experimental label on the first ten seconds. This cannot reliably identify a person's emotions or suitability. The label is discarded and never shared. |

## Verification and operations

```sh
python -m pip install -r requirements-test.txt
python train.py
python validate.py
python -m pytest -q -rs
```

Set `TEST_AUDIO` to a clean English voice recording and optionally `TEST_REFERENCE` to its transcript. Without a fixture the speech test skips. Set `TEST_DATABASE_URL` only to a disposable test database. The workflow exercises SQLite and PostgreSQL and checks the Docker health endpoint. API routes are listed at `/openapi.json`. `/health` checks database connectivity. `/metrics` exposes Prometheus counters for answers and completed interviews.

Use this as a local practice application. Accounts use Argon2 hashes and revocable, random 12-hour bearer sessions. Audio and resume files are processed without archiving originals. Extracted fields and interview history persist until removed. Removing a profile does not erase earlier interviews. Before public hosting configure TLS, request limits, rate limiting, private monitoring, database backups and a retention policy. Account email ownership is not verified. Keep model caches, credentials, recordings, databases and personal data out of Git.
