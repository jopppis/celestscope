# Scene Interpreter Service

LLM-powered service for analyzing satellite imagery and detecting monitored events.

## Responsibilities

- Process `NEW_IMAGE_AVAILABLE` events from message queue
- Analyze satellite scenes using vision-language models (GPT-4o, Claude)
- Convert natural language monitoring definitions to structured rules
- Generate structured JSON interpretations following strict schemas
- Store interpretation results in database
- Emit `NEW_IMAGE_INTERPRETED` events

## Key Features

- OpenAI Vision API integration (GPT-4o)
- Fallback LLM providers (Claude, open-source models)
- Strict JSON schema validation with Pydantic
- Natural language monitoring definition support
- Prompt engineering for reliable scene analysis
- Confidence scoring and multiple analysis support

## Structure

```
scene_interpreter/
├── app/
│   ├── llm/          # LLM provider integrations
│   ├── prompts/      # Prompt templates and engineering
│   ├── schemas/      # JSON output schemas
│   ├── processors/   # Image preprocessing for LLM
│   └── main.py       # Service entry point
├── tests/
│   ├── synthetic/    # Synthetic scene tests
│   └── real_world/   # Real imagery validation
├── Dockerfile
└── requirements.txt
```
