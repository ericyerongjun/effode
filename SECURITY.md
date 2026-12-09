# Reporting a vulnerability

Use [private vulnerability reporting](https://github.com/ericyerongjun/effode/security/advisories/new). Include the affected revision, platform, impact, and minimal reproduction steps. Remove credentials, private papers, and restricted data. Keep exploit details out of public issues while maintainers investigate.

During initial development, fixes target the main branch. Maintainers will assess the report, coordinate a fix and disclosure with the reporter, and document affected versions when known.

Treat downloaded research artifacts as untrusted. Recipe validation checks the declaration only. Review the source and isolate unfamiliar code before running it.

Local prediction runs with your account's permissions. Pass only public inputs to external workers. Some third-party graders can execute generated expressions, including a decoder in the [pinned BFCL evaluator](docs/bfcl.md). Run such graders in an isolated, credential-free environment and review native score files for private references before sharing.
