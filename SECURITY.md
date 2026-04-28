# Security

## Public Repository Safety

This project is designed so no real secrets are required in source control.

- Keep `.env` local. It is ignored by Git and Docker.
- Commit `.env.example` only with placeholders such as `CHANGE_ME`.
- Do not commit API keys, database passwords, private keys, certificates, dumps, or production logs.
- Rotate any credential immediately if it was ever committed publicly.

## Database Safety

The chatbot must connect to a read replica using a dedicated read-only role.

The LLM is not allowed to generate SQL. It can only select registered backend tools. The backend validates SQL templates with `sqlglot`, uses parameterized queries, and configures database sessions as read-only.

## Reporting Issues

If you find a vulnerability, do not open a public issue with exploit details. Share the affected file, impact, and reproduction steps privately with the project maintainer.
