# envaudit-cli

Compares a `.env` file against a schema file and lists the keys that are
missing or empty.

```
python -m envaudit .env .env.example
```

Exit code 0 means the file matches the schema.
