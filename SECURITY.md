# Security Policy

## Reporting a vulnerability

Please open a private security advisory on GitHub (Security tab → Report a vulnerability) or contact HumanAPI Lab through the GitHub profile [@lsszz2100](https://github.com/lsszz2100). Do not open a public issue for security reports.

## Design notes

- **No secrets in the repository.** The CLI reads `YOUCOM_API_KEY`, `NIMBLE_API_KEY` and `MURF_API_KEY` from the environment at call time. The bundled `fixtures/dry_run/` files are synthetic and contain no credentials.
- **No secret echoing.** `ProviderError` messages contain the variable name and the HTTP status only, never a key value or request headers.
- **HTTPS only.** All three providers are called over HTTPS with the standard library `urllib`; there is no shell invocation and no dynamic code execution.
- **Untrusted input.** Search results and extracted page text are treated as data. The renderer escapes pipe characters in Markdown table-like lines, strips images and link-only navigation lines, and truncates excerpts. Review the brief before publishing it.
- **CI permissions.** The GitHub Actions workflow requests `contents: read` only, runs on `pull_request` and `push`, and does not use repository secrets.
- **Pinned environment.** The project intentionally has zero third-party dependencies to keep the supply chain surface minimal.

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |
