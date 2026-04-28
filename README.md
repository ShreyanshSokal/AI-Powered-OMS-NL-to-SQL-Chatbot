# AI-Powered OMS NL-to-SQL Chatbot

Production-oriented natural-language chatbot for Order Management System analytics.

The product name uses NL-to-SQL because that is familiar to business users, but the implementation is intentionally safer than classic NL2SQL:

- The LLM never generates SQL.
- The LLM never modifies the database.
- The LLM only selects predefined tools and reasons over returned data.
- SQL lives only inside backend-owned, parameterized, read-only tools.

## What It Does

Users can ask questions like:

- `Compare last week vs this week orders`
- `Top 5 products with declining sales`
- `Which category is performing worst and why?`
- `Show orders from last week`
- `Compare last week vs this week sales`

The system understands intent, creates a structured execution plan, normalizes dates and limits, calls safe backend tools, analyzes the results, and returns a business-friendly response.

## Architecture

```text
User question
  -> Planner Agent
  -> Parameter Normalization
  -> Tool Execution Layer
  -> Read Replica DB
  -> Reasoning Agent
  -> Final response
```

## Project Structure

```text
api/
  main.py
agents/
  planner_agent.py
  reasoning_agent.py
services/oms/
  parameter_normalizer.py
  query_validator.py
  tool_executor.py
registry/
  tool_registry.py
tools/
  orders.py
  analytics.py
db/
  read_replica_connection.py
llm/
  llm_client.py
  prompts.py
config/
  settings.py
sql/
  schema.sql
  seed.sql
  99_create_readonly_user.sh
tests/
  test_planner_agent.py
  test_query_validator.py
```

## Safety Model

- Planner emits JSON plans only.
- Tool registry controls every available capability.
- Tools use parameterized SQL.
- Dynamic dimensions and metrics are allowlisted.
- `sqlglot` validates every query as a single `SELECT`.
- Database connection sets `default_transaction_read_only = on`.
- `oms_readonly` user receives only `SELECT` grants.
- Unsafe queries raise `UnsafeQueryError`, return a safe API error, and are logged.

## API

### `POST /query`

Request:

```json
{
  "question": "Compare last week vs this week orders"
}
```

Response:

```json
{
  "plan": {
    "steps": [
      {
        "tool": "get_sales_analytics",
        "params": {
          "start_date": "2026-04-20",
          "end_date": "2026-04-26",
          "group_by": "day",
          "metric": "orders"
        }
      }
    ]
  },
  "data": [],
  "insights": "Business explanation based on tool outputs.",
  "summary": "Short answer."
}
```

## Environment

Create `.env` from `.env.example` and configure:

```env
READ_REPLICA_DATABASE_URL=postgresql+psycopg://oms_readonly:CHANGE_ME@localhost:5433/oms_read_replica
OMS_POSTGRES_PASSWORD=CHANGE_ME
OMS_READONLY_PASSWORD=CHANGE_ME
DATABASE_STATEMENT_TIMEOUT_MS=5000
QUERY_ROW_LIMIT=500
LLM_PROVIDER=heuristic
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
APP_TIMEZONE=Asia/Calcutta
RATE_LIMIT_PER_MINUTE=60
```

Use `LLM_PROVIDER=heuristic` for deterministic local development. In production, set `LLM_PROVIDER=openai` and `OPENAI_API_KEY`; the same read-only guardrails still apply.

## Run Locally

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the OMS database and API:

```bash
docker compose up oms-postgres oms-api --build
```

Open:

- API: `http://127.0.0.1:8010`
- Docs: `http://127.0.0.1:8010/docs`

Run without Docker once PostgreSQL is available:

```bash
uvicorn api.main:app --reload --port 8010
```

## Database

The schema includes:

- `users`
- `orders`
- `order_items`
- `products`
- `inventory`
- `payments`

Local Docker initializes the database from:

- `sql/schema.sql`
- `sql/seed.sql`
- `sql/99_create_readonly_user.sh`

In production, point `READ_REPLICA_DATABASE_URL` to a real read replica, never the primary database.
Do not reuse local Docker credentials in shared, staging, or production environments.

## Tests

```bash
pytest tests
```

Current tests cover:

- planner behavior
- SQL safety validation
- mutation query rejection

Add integration tests against disposable PostgreSQL before production rollout.

## Production Notes

- Use a dedicated read-only database role.
- Keep SQL templates in backend tools only.
- Never expose SQL generation to the LLM.
- Enforce API gateway rate limiting in front of `/query`.
- Ship logs to your observability platform.
- Alert on rejected unsafe queries and repeated planner failures.
