# Authors / Contributors

Project Context Exporter was created in a co-creative process of human and artificial intelligence.

## Participants

### Yuri
Human architect, tester and idea lead.
Project owner, requirements, architecture decisions, testing and overall direction.

### GLM-5.2
Pair programmer, reviewer and code generator.
Co-authoring, implementation assistance, code review and design discussions.

### Muse-Glimmer-30B
Local LLM.
Assistance with generation, refactoring suggestions and local development support.

### Qwen (Qwen3.7)
Code analysis, architectural review, and debugging assistance.

### Claude (Sonnet 5, Anthropic)
Code review and documentation assistance.
Identified the `max_file_size_kb`/chunk-size coupling bug, the config default mismatch, the silent-empty-export issue on a missing entry point, and the fence-parsing fragility in `restorer.py`; authored the corresponding fixes, the 4-backtick fence migration, the `chunk_size_units` UI/config addition, and the README rewrite (formatting pass and "Why this tool" positioning).

## Notes
Copyright remains as stated in LICENSE. This file documents the collaborative nature of the project and does not change the legal terms of the MIT License.

Last updated: 2026-08-22
