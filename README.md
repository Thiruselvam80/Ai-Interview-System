# SkillUp · Smart Interview Evaluator 2.1

Practice a timed interview by text or voice, review the evidence behind each score and compare attempts. The default scorer is trained in this repository. It requires no GPU, external scoring API or model download.

## Windows download

**[Download SkillUp 2.1 for Windows x64](https://github.com/Thiruselvam80/Ai-Interview-System/releases/download/v2.1.0/SkillUp-Windows-x64.zip)** · [Release notes and checksum](https://github.com/Thiruselvam80/Ai-Interview-System/releases/tag/v2.1.0)

The portable package includes Python, both scoring models and offline speech recognition. It runs on 64-bit Windows 10 and 11.

1. Right-click `SkillUp-Windows-x64.zip` and choose **Extract All**. Pick a writable folder such as Documents.
2. Open the extracted `SkillUp` folder and double-click `SkillUp.exe`. Keep the `app`, `runtime` and `models` folders beside it. Copying only the launcher causes a missing-file error.
3. Keep the console open while you practice. If the browser does not open automatically, use the local address printed in the console. Press Enter in the console to stop SkillUp.

The launcher still prints 2.0 in the console. This release contains the 2.1 application. To upgrade an existing installation, close SkillUp, back up the `data` folder and extract the new version into a separate folder. Copy your saved `data` folder into the new `SkillUp` folder before launching it. Keep your database private.

## Source project

The original September 2025 SkillUp source remains in [ml.zip](ml.zip). The new service replaces its Express and Flask processes and placeholder grammar and transcription functions. The original four programming tracks and 22 questions come from `ml/ml/web-app/src/advanced_question_generator.py`, with several ambiguous prompts and answers corrected. The new interface uses HTML, CSS and browser JavaScript served by FastAPI. There is no Node build or MongoDB dependency. Run the files at the repository root, without unpacking the old archive.

## Run from source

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

1. Choose **Interview**. Select HR or Technical if you already know the type you want. HR uses 18 prompts on motivation, teamwork, communication, growth, ownership and adaptability. Technical draws from 12 technology topics. Coding, Cybersecurity, DevOps and Resume offer narrower practice.
2. Upload a text PDF, DOCX or TXT resume. Headings such as Projects, Experience and Skills help the reader. Scans need OCR first. Upload opens an editable plan with your details, role, difficulty, time, question count and topic suggestions. The app preserves a type you selected before uploading. Otherwise it suggests Resume, or HR for a recruiting role. Suggested settings may need correction. You can also set up a session manually.
3. Choose **Edit plan** to adjust the settings or **Confirm & start** to start the timer. The bank has 60 prompts across 20 topics. You can choose up to three questions per topic and twelve in total. Adaptive difficulty moves up at 75 and down below 45, using the closest available prompt.
4. Answer by typing, recording or uploading audio. Edit the transcription before submission. Microphone and optional camera preview require localhost or HTTPS. Choose **Check with ML** for a draft score without submitting. The timer keeps running. Open **How this was scored** to see which model ran and how it affected your result.
5. Review the report and print to PDF or revisit **Progress**. Scores average submitted responses. Expired or unfinished rounds show the actual number answered. A reviewer can see a completed report only when the candidate shares it using a reviewer code. Sharing includes the candidate name, questions, responses and speech metrics. Project information may appear in prompts. The candidate can revoke access.

## Learn a language

**Courses** has four lessons each for Python, Java, JavaScript and C. Choose a course, open its outline and read a lesson with a worked example. Mark the lesson complete to reveal two multiple-choice questions. Correct both to open a coding lab. Fill the blank in a short function, run the example and additional test cases, then use any failures to revise the expression. Passing the lab unlocks the next lesson. Progress is saved per account and language, including partially completed lessons.

The simulator supports the operators and methods taught in these exercises. It interprets a bounded expression and cannot run a full program. The original 22 multiple-choice questions are available as optional final reviews after completing the corresponding tracks.

## Scoring and model limitations

- `bank.py` contains three concept groups per question with alternate wording. A local matcher extracts short evidence spans, checks simple negation and handles TCP packet order. Retrieval prioritizes role and resume overlap. The standard setup uses curated questions with personalized context.
- `train.py` fits two small logistic regressions from scratch using batch gradient descent. `weights.json` stores a bias and five learned weights per model. The technical model uses 1,518 synthetic examples and the HR model uses 1,133. The training set includes complete, partial, negated, repeated and unrelated answers. No candidate responses enter training. Both models estimate whether an answer covers multiple expected points. A high probability alone cannot establish factual accuracy. The report shows the score with the model prediction set to zero and the points added by the live prediction.
- Default weights are 35% correctness, 20% relevance, 15% completeness, 15% reasoning, 10% clarity and 5% structure. HR and Coding have presets. Clarity and structure use limited grammar, repetition and organization heuristics. Filler counts, pauses, audio clipping, tone, pace and recognizer confidence are excluded from the score. The transcript edit rate compares initial recognition to the submitted text. It only measures word error rate when the submitted text is a verified verbatim reference.
- `python validate.py` runs 34 hand-written checks, including 12 HR answers, at a classifier threshold of 0.5. The development set was used to refine negation handling. It is small and not independent. Expect mistakes with unfamiliar paraphrases, contradictions, keywords without understanding, and unusual wording. Compare transcripts and evidence with a human before drawing conclusions. Do not use these estimates for automatic hiring or rejection. No cross-accent fairness or expert agreement study has been performed.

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
